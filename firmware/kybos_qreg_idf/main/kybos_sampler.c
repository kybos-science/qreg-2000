// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0

#include "kybos_sampler.h"

#include <math.h>

#include "driver/gptimer.h"
#include "esp_attr.h"
#include "esp_random.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "kybos_pins.h"
#include "soc/gpio_struct.h"

// ---- ring buffer: ISR producer, sampler task consumer, lock-free ----
#define RB_SIZE 4096                 // power of two; ~1.3 s of output at 100 kHz
static volatile uint8_t s_ring[RB_SIZE];
static volatile uint32_t s_head, s_tail;

// ---- ISR state ----
static volatile int8_t s_vn_prev = -1;   // -1 = no pending sample
static volatile uint8_t s_pack_byte;
static volatile uint8_t s_pack_count;
static volatile uint32_t s_raw_ones_a, s_raw_ones_b, s_raw_count;
static volatile uint32_t s_out_ones, s_out_count;
static volatile uint32_t s_dropped;

#ifdef KYBOS_FACE
// Single-producer/single-consumer, one bit in flight: the task sets req, the
// ISR answers with val and sets ready. No lock is needed because neither side
// ever writes a field the other may be writing.
static volatile bool s_tap_req, s_tap_ready;
static volatile uint8_t s_tap_val;
#endif

#ifdef KYBOS_WHITENING
static uint32_t s_prng;              // xorshift32 whitening state
static volatile bool s_prng_on = true;      // diagnostic: bypassable, see header
#endif

// Raw diagnostic capture. s_raw_left is the ISR's own countdown; when it hits
// zero the ISR clears s_raw_mode itself, so the mode cannot outlive the
// requested sample count even if the host disconnects mid-capture.
static volatile bool s_raw_mode;
static volatile uint32_t s_raw_left;
static uint8_t s_raw_byte;
static uint8_t s_raw_n;
static gptimer_handle_t s_timer;
static uint32_t s_rate_hz;
static uint32_t s_last_block_ms;     // stall watchdog, see kybos_health_tick()
static kybos_health_t s_health = {.raw_duty_a = 0.5f, .raw_duty_b = 0.5f, .ok = true};

// The ESP32-C6 is single-core, so entering a critical section masks interrupts
// on the only core there is — the exact semantics of the sketch's
// noInterrupts()/interrupts() pair. The ISR is the sole writer of the counters
// and never contends for this lock.
static portMUX_TYPE s_mux = portMUX_INITIALIZER_UNLOCKED;

#ifdef KYBOS_WHITENING
static inline uint8_t prng_bit(void) {
  s_prng ^= s_prng << 13;
  s_prng ^= s_prng >> 17;
  s_prng ^= s_prng << 5;
  return s_prng & 1u;
}
#endif

static bool IRAM_ATTR on_sample(gptimer_handle_t timer,
                                const gptimer_alarm_event_data_t *edata,
                                void *ctx) {
  (void)timer; (void)edata; (void)ctx;

  // One register read so both channels are sampled at the same instant; the
  // whole XOR defence rests on that simultaneity.
  uint32_t in = GPIO.in.val;
  uint8_t bit_a = (uint8_t)((in >> BIT_PIN_A) & 1u);
  uint8_t bit_b = (uint8_t)((in >> BIT_PIN_B) & 1u);
  uint8_t bit = bit_a ^ bit_b;      // common-mode interference cancels
  s_raw_ones_a += bit_a;
  s_raw_ones_b += bit_b;
  s_raw_count++;

  // Raw diagnostic path: emit the two channels unconditioned and take no part
  // in the Von Neumann pipeline. The duty counters above still advance, so the
  // health statistics stay continuous across a raw capture.
  if (s_raw_mode) {
    s_raw_byte |= (uint8_t)(bit_a << s_raw_n) | (uint8_t)(bit_b << (4 + s_raw_n));
    if (++s_raw_n == 4) {
      uint32_t next = (s_head + 1u) & (RB_SIZE - 1u);
      if (next != s_tail) {
        s_ring[s_head] = s_raw_byte;
        s_head = next;
      } else {
        s_dropped++;
      }
      s_raw_byte = 0;
      s_raw_n = 0;
    }
    if (--s_raw_left == 0) s_raw_mode = false;   // self-reverting
    return false;
  }

  // Von Neumann: consume samples in non-overlapping pairs
  if (s_vn_prev < 0) {
    s_vn_prev = (int8_t)bit;
    return false;
  }
  uint8_t first = (uint8_t)s_vn_prev;
  s_vn_prev = -1;
  if (first == bit) return false;   // 00 or 11: discard
  uint8_t out = first;              // 10 -> 1, 01 -> 0
#ifdef KYBOS_WHITENING
  if (s_prng_on) out ^= prng_bit();
#endif

  s_out_ones += out;
  s_out_count++;

#ifdef KYBOS_FACE
  if (s_tap_req) {                  // divert to the collapse-button roll
    s_tap_val = out;
    s_tap_req = false;
    s_tap_ready = true;
    return false;
  }
#endif

  s_pack_byte = (uint8_t)((s_pack_byte << 1) | out);
  if (++s_pack_count == 8) {
    uint32_t next = (s_head + 1u) & (RB_SIZE - 1u);
    if (next != s_tail) {
      s_ring[s_head] = s_pack_byte;
      s_head = next;
    } else {
      s_dropped++;                  // consumer too slow; count, never block
    }
    s_pack_byte = 0;
    s_pack_count = 0;
  }
  return false;                     // no task woken, no context switch needed
}

// ------------------------------------------------------------- lifecycle --

static void timer_start(uint32_t hz) {
  gptimer_config_t cfg = {
      .clk_src = GPTIMER_CLK_SRC_DEFAULT,
      .direction = GPTIMER_COUNT_UP,
      .resolution_hz = 1000000,     // 1 MHz tick base, as in the sketch
  };
  ESP_ERROR_CHECK(gptimer_new_timer(&cfg, &s_timer));
  gptimer_event_callbacks_t cbs = {.on_alarm = on_sample};
  ESP_ERROR_CHECK(gptimer_register_event_callbacks(s_timer, &cbs, NULL));
  gptimer_alarm_config_t alarm = {
      .alarm_count = 1000000u / hz,
      .reload_count = 0,
      .flags.auto_reload_on_alarm = true,
  };
  ESP_ERROR_CHECK(gptimer_set_alarm_action(s_timer, &alarm));
  ESP_ERROR_CHECK(gptimer_enable(s_timer));
  ESP_ERROR_CHECK(gptimer_start(s_timer));
}

void kybos_sampler_init(uint32_t hz) {
#ifdef KYBOS_WHITENING
  // Seeds the whitening PRNG only — the entropy comes from the avalanche
  // channels. esp_random() is reduced-quality with the radio off; fine here.
  s_prng = esp_random();
  if (s_prng == 0) s_prng = 0xDEADBEEFu;   // xorshift must not be zero
#endif
  s_rate_hz = hz;
  timer_start(hz);
}

void kybos_sampler_set_rate(uint32_t hz) {
  ESP_ERROR_CHECK(gptimer_stop(s_timer));
  ESP_ERROR_CHECK(gptimer_disable(s_timer));
  ESP_ERROR_CHECK(gptimer_del_timer(s_timer));
  s_timer = NULL;
  s_rate_hz = hz;
  kybos_sampler_reset();
  timer_start(hz);
}

uint32_t kybos_sampler_rate(void) { return s_rate_hz; }

void kybos_sampler_reset(void) {
  portENTER_CRITICAL(&s_mux);
  s_vn_prev = -1;
  s_pack_byte = 0;
  s_pack_count = 0;
  s_tail = s_head;
  s_raw_ones_a = s_raw_ones_b = s_raw_count = 0;
  s_out_ones = s_out_count = 0;
  portEXIT_CRITICAL(&s_mux);
}

size_t kybos_sampler_read(uint8_t *dst, size_t max_len) {
  size_t n = 0;
  uint32_t head = s_head;           // sampled once: the ISR only grows it
  while (n < max_len && s_tail != head) {
    dst[n++] = s_ring[s_tail];
    s_tail = (s_tail + 1u) & (RB_SIZE - 1u);
  }
  return n;
}

// ----------------------------------------------------------- diagnostics --

void kybos_raw_capture(uint32_t pairs) {
  if (pairs == 0) return;
  kybos_sampler_reset();            // no conditioned bytes may trail into it
  portENTER_CRITICAL(&s_mux);
  s_raw_byte = 0;
  s_raw_n = 0;
  s_raw_left = pairs;
  s_raw_mode = true;
  portEXIT_CRITICAL(&s_mux);
}

bool kybos_raw_active(void) { return s_raw_mode; }

#ifdef KYBOS_WHITENING
void kybos_prng_set(bool enabled) {
  kybos_sampler_reset();            // never straddle the change within a byte
  s_prng_on = enabled;
}

bool kybos_prng_enabled(void) { return s_prng_on; }
#else
bool kybos_prng_enabled(void) { return false; }
#endif

// ---- correlation-time burst ----

static uint8_t s_burst[KYBOS_BURST_N];
static uint32_t s_burst_us;

void kybos_burst_capture(void) {
  // Stop the sampler first: its ISR firing mid-burst would punch gaps of tens
  // of microseconds into a trace whose whole point is sub-microsecond timing.
  ESP_ERROR_CHECK(gptimer_stop(s_timer));

  int64_t t0 = esp_timer_get_time();
  // Deliberately the tightest loop available -- no packing, no conditioning,
  // one register read per sample. Interrupts stay enabled (the burst is short
  // and a stray ISR shows up as a gap, not as false correlation), but the
  // sampler's own 100 kHz interrupt is the one that would matter and it is off.
  for (int i = 0; i < KYBOS_BURST_N; i++) {
    s_burst[i] = (uint8_t)(GPIO.in.val & 0x3u);
  }
  int64_t t1 = esp_timer_get_time();
  s_burst_us = (uint32_t)(t1 - t0);

  ESP_ERROR_CHECK(gptimer_start(s_timer));
  kybos_sampler_reset();            // the pipeline missed samples; start clean
}

const uint8_t *kybos_burst_data(void) { return s_burst; }
uint32_t kybos_burst_micros(void) { return s_burst_us; }

// -------------------------------------------------------------- side tap --

#ifdef KYBOS_FACE
void kybos_tap_request(void) {
  s_tap_ready = false;
  s_tap_req = true;
}

bool kybos_tap_take(uint8_t *bit) {
  if (!s_tap_ready) return false;
  *bit = s_tap_val;
  s_tap_ready = false;
  return true;
}

void kybos_tap_discard(void) {
  s_tap_req = false;
  s_tap_ready = false;
}
#endif

// ---------------------------------------------------------------- health --

uint32_t kybos_dropped_bytes(void) { return s_dropped; }

bool kybos_health_due(void) {
  portENTER_CRITICAL(&s_mux);
  uint32_t oc = s_out_count;
  portEXIT_CRITICAL(&s_mux);
  return oc >= KYBOS_CAL_BLOCK_BITS;
}

// Stall watchdog — the case every other check is structurally blind to.
//
// Found on the bench 2026-08-22 by disconnecting the 18 V rail with both
// channels live. Both comparators railed high, so bit = A ^ B was constant,
// von Neumann discarded every pair, s_out_count never advanced, no calibration
// block ever completed, and kybos_health_check() therefore never ran. The
// health struct kept its last good values and the device reported
// healthy = true with a completely dead entropy source, indefinitely.
//
// Every other check in this firmware is driven by the stream. A total source
// failure stops the stream, so nothing driven by it can fire. This one is
// driven by the clock instead, which is the only thing that still moves.
//
// A block is KYBOS_CAL_BLOCK_BITS output bits; at yield ~0.5 that is
// sampleHz/4 bits per second, so a block takes 80000/sampleHz seconds. The
// timeout is ten times that — 8 s at 100 kHz, 40 s at 20 kHz — which no
// healthy source comes close to, and which a dead one always exceeds.
void kybos_health_tick(uint32_t now_ms) {
  if (s_last_block_ms == 0) s_last_block_ms = now_ms;   // first call seeds it
  uint32_t limit_ms = (10u * 80000000u) / s_rate_hz;
  if ((uint32_t)(now_ms - s_last_block_ms) > limit_ms) {
    if (s_health.ok) s_health.failed++;
    s_health.ok = false;
    s_health.stalled = true;
  }
}

void kybos_health_check(void) {
  portENTER_CRITICAL(&s_mux);
  uint32_t ro_a = s_raw_ones_a, ro_b = s_raw_ones_b, rc = s_raw_count;
  uint32_t oo = s_out_ones, oc = s_out_count;
  s_raw_ones_a = s_raw_ones_b = s_raw_count = 0;
  s_out_ones = s_out_count = 0;
  portEXIT_CRITICAL(&s_mux);

  if (rc == 0 || oc == 0) return;

  s_health.raw_duty_a = (float)ro_a / (float)rc;
  s_health.raw_duty_b = (float)ro_b / (float)rc;
  s_health.z = ((float)oo - (float)oc / 2.0f) / sqrtf((float)oc / 4.0f);
  s_health.vn_yield = 2.0f * (float)oc / (float)rc;
  s_health.blocks++;
  s_health.dropped = s_dropped;

  // BOTH channels must be alive: a stuck one silently disables the XOR defence.
  bool duty_ok = s_health.raw_duty_a > 0.02f && s_health.raw_duty_a < 0.98f &&
                 s_health.raw_duty_b > 0.02f && s_health.raw_duty_b < 0.98f;

  // Von Neumann yield against the yield the raw duties PREDICT.
  //
  // This is the check that catches a dead noise source, and it was added after
  // a demonstration on hardware (2026-08-22): with the HV rail switched off —
  // the avalanche bias physically removed — the duty guard passed, |z| passed,
  // the device reported healthy, and the resulting 500 kB capture went on to
  // pass the full NIST SP 800-22 battery 16/16. Von Neumann plus the whitening
  // XOR launder a dead source into something that looks perfect, which is
  // precisely why a health test must not live downstream of them.
  //
  // For independent, i.i.d. channels the Von Neumann acceptance rate is exactly
  // 2q(1-q), where q = P(A xor B = 1) follows from the two raw duties. Nothing
  // downstream can fake this: it relates a measured rate to a prediction made
  // from the raw channels alone. In normal operation the gap runs +/-0.003; in
  // the HV-off demonstration it was -0.314, a hundredfold separation.
  float pa = s_health.raw_duty_a, pb = s_health.raw_duty_b;
  float q = pa * (1.0f - pb) + pb * (1.0f - pa);
  s_health.yield_pred = 2.0f * q * (1.0f - q);
  s_health.yield_gap = s_health.vn_yield - s_health.yield_pred;
  bool yield_ok = fabsf(s_health.yield_gap) < KYBOS_YIELD_GAP_LIMIT;

  s_health.ok = duty_ok && yield_ok && fabsf(s_health.z) < KYBOS_Z_LIMIT;
  if (!s_health.ok) s_health.failed++;

  // A block completed, so the stream is moving: clear the stall watchdog.
  s_health.stalled = false;
  s_last_block_ms = (uint32_t)(esp_timer_get_time() / 1000);
}

const kybos_health_t *kybos_health(void) { return &s_health; }
