// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0
//
// Kybos QREG — dual-channel avalanche random event generator, ESP-IDF build.
//
// The product firmware. Build profiles: reva | revb | server | bench | benchpins.
//
// Hardware: TWO independent quantum avalanche noise channels, each: noise source ->
// band-pass amp -> comparator with self-tracking RC reference -> digital bit
// (channel A on BIT_PIN_A, channel B on BIT_PIN_B; see schematics/). The
// firmware half of the stack is:
//   1. Timer-driven sampling at a runtime-selectable rate (20-100 kHz; kept
//      below the noise bandwidth so successive bits are decorrelated)
//   2. XOR of the two channels: environmental interference (mains, RF) hits
//      both channels as common mode and cancels; the quantum avalanche noise doesn't
//   3. Von Neumann debiasing (00/11 discarded, 10 -> 1, 01 -> 0)
//   4. Not on rev B: XOR with a PRNG bit (xorshift32) — a deliberately light-touch
//      whitening, deliberately NO hashing, so raw statistics stay comparable
//      with classic REG instruments
//   5. Continuous health monitoring: per-channel raw duty guard and a +/-2.5
//      sigma z-score check on output bits, per calibration block
// (Steps 1-5 live in kybos_sampler.c.)
//
// Transports — both stream the SAME conditioned byte stream:
//   USB Serial/JTAG. The ESP32-C6 has no USB-OTG controller: what the Arduino
//     build called "USB CDC On Boot" is this peripheral, so there is no
//     TinyUSB here and no CDC descriptor to get wrong. Baud is meaningless
//     over it (~95 kB/s real, far above the ~3 kB/s we produce).
//   BLE GATT (off at boot unless BLE_ON_BOOT) — see kybos_ble.c.
//
// Host commands (serial or BLE CTRL), one byte each:
//   's' pause streaming and print status JSON on serial
//   'r' resume streaming
//   'w' start BLE (advertise; irreversible until reboot — keeps the
//       experiment conditions unambiguous: power-cycle to return to
//       radio-silent)
//   '2'/'4'/'6'/'8'/'0'  set sample rate 20/40/60/80/100 kHz (resets counters,
//       flushes buffers — discard ~1 s of data after switching)
//   'v'/'V' (product boards) avalanche rail off/on. With no rail there is no
//       avalanche and the stream dies: the proof that the source is physical.
//   'f'/'F' (rev B) hold the face dark and static / release it
//   't' (rev B) lamp and sounder test; the stream pauses while it runs

#include <stdio.h>
#include <string.h>

#include "driver/gpio.h"
#include "driver/usb_serial_jtag.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "kybos_ble.h"
#include "kybos_hv.h"
#include "kybos_piezo.h"
#include "kybos_pins.h"
#include "kybos_pips.h"
#include "kybos_sampler.h"
#include "kybos_time.h"
#include "kybos_ui.h"
#include "nvs_flash.h"

// Flip to true for plug-and-play BLE (radio on from boot).
#define BLE_ON_BOOT false

// Rate validated 2026-08-07 by the self-run NIST-style battery (see
// docs/VALIDATION.md); runtime-selectable via the rate commands.
#define DEFAULT_SAMPLE_HZ 100000u

static bool s_streaming = true;
// Commands arrive from two places: bytes read off USB on this task, and CTRL
// writes delivered on the NimBLE host task. Both are queued and executed on
// the main task, so a rate change can never tear down the sampler's timer
// while this loop is draining its ring buffer. (The Arduino build ran BLE
// commands straight off the Bluedroid callback; this closes that race.)
static QueueHandle_t s_cmd_queue;

// ---- BLE framing ----
// [seq_lo, seq_hi, entropy bytes...] so the host can detect dropped
// notifications. 180 payload bytes fit a 247-byte negotiated MTU.
#define BLE_PAYLOAD 180
static uint8_t s_ble_buf[2 + BLE_PAYLOAD];
static size_t s_ble_len = 2;
static uint16_t s_ble_seq;
static uint32_t s_ble_last_flush_ms;
static bool s_ble_was_connected;

// ---- status JSON ----
static char s_status[512];           // also the longest value a BLE read can carry

// ------------------------------------------------------------- transports --

static inline bool usb_link_up(void) { return usb_serial_jtag_is_connected(); }

// Never block on USB writes: with no host reading (a BLE-only session, or a
// port opened and abandoned) a blocking write would stall the drain loop and
// overflow the ring buffer. A zero timeout drops what will not fit, which is
// exactly what the Arduino build's Serial.setTxTimeoutMs(0) did.
static uint32_t s_usb_taken_ms;      // last time the driver accepted a write
static bool s_usb_taken;

static inline void usb_write(const uint8_t *data, size_t len) {
  if (usb_serial_jtag_write_bytes(data, len, 0) > 0) {
    s_usb_taken_ms = kybos_millis();
    s_usb_taken = true;
  }
}

static void ble_flush(void) {
  if (s_ble_len <= 2 || !kybos_ble_connected()) {
    s_ble_len = 2;
    return;
  }
  s_ble_buf[0] = (uint8_t)(s_ble_seq & 0xFF);
  s_ble_buf[1] = (uint8_t)(s_ble_seq >> 8);
  kybos_ble_notify(s_ble_buf, s_ble_len);
  s_ble_seq++;
  s_ble_len = 2;
  s_ble_last_flush_ms = kybos_millis();
}

// ----------------------------------------------------------------- status --

void kybos_status_rebuild(void) {
  const kybos_health_t *h = kybos_health();
  int n = snprintf(s_status, sizeof(s_status),
                   "{\"raw_duty_a\":%.4f,\"raw_duty_b\":%.4f,\"z\":%.3f,\"vn_yield\":%.3f,"
                   "\"yield_gap\":%.4f,\"stalled\":%s,"
                   "\"healthy\":%s,\"blocks\":%lu,\"failed\":%lu,"
                   "\"dropped_bytes\":%lu,\"sample_hz\":%lu,\"ble\":\"%s\","
                   "\"stream\":\"%s\",\"raw\":%s,\"prng\":%s,\"hv\":%s,"
                   "\"burst_n\":%u,\"burst_us\":%lu",
                   h->raw_duty_a, h->raw_duty_b, h->z, h->vn_yield,
                   h->yield_gap, h->stalled ? "true" : "false",
                   h->ok ? "true" : "false",
                   (unsigned long)h->blocks, (unsigned long)h->failed,
                   (unsigned long)kybos_dropped_bytes(), (unsigned long)kybos_sampler_rate(),
                   !kybos_ble_started() ? "off"
                                        : (kybos_ble_connected() ? "connected" : "advertising"),
                   // Who OWNS the stream, not whether it happens to be
                   // running: the 's' command pauses before building this
                   // JSON, so a "paused" value here would be true always and
                   // tell the host nothing.
                   kybos_raw_active() ? "raw"
                                      : (kybos_ble_consuming() ? "ble" : "usb"),
                   kybos_raw_active() ? "true" : "false",
                   kybos_prng_enabled() ? "true" : "false",
#ifdef KYBOS_PRODUCT_BOARD
                   kybos_hv_on() ? "true" : "false",
#else
                   "true",    // no boost on bench hardware; the rail is fixed
#endif
                   (unsigned)KYBOS_BURST_N, (unsigned long)kybos_burst_micros());
  if (n < 0 || n >= (int)sizeof(s_status)) n = (int)sizeof(s_status) - 1;
#ifdef KYBOS_FACE
  // Additive fields only — host/capture.py parses the JSON generically, so the
  // schema stays backward compatible. "rolls" lets a formal capture verify
  // that no roll touched the session (it must not change mid-capture).
  int m = snprintf(s_status + n, sizeof(s_status) - (size_t)n,
                   ",\"rolls\":%lu,\"last_roll\":%d,\"power\":\"%s\",\"vbat\":%.1f,\"usb\":%s",
                   (unsigned long)kybos_ui_rolls(), kybos_ui_last_roll(),
                   kybos_ui_power_name(), (double)kybos_ui_vbat_mv() / 1000.0,
                   kybos_ui_usb_present() ? "true" : "false");
  n = (m < 0 || n + m >= (int)sizeof(s_status)) ? (int)sizeof(s_status) - 1 : n + m;
#endif
#ifdef KYBOS_REV_B
  m = snprintf(s_status + n, sizeof(s_status) - (size_t)n,
               ",\"board\":\"revb\",\"ready\":%s,\"pump_hz\":%lu,\"pips\":%s,"
               "\"pip_open\":%u,\"pip_short\":%u,\"face_held\":%s",
               kybos_hv_settled(kybos_millis()) ? "true" : "false",
               (unsigned long)kybos_hv_pump_hz(), pips_present() ? "true" : "false",
               pips_open_mask(), pips_short_mask(), pips_held() ? "true" : "false");
  n = (m < 0 || n + m >= (int)sizeof(s_status)) ? (int)sizeof(s_status) - 1 : n + m;
#endif
  snprintf(s_status + n, sizeof(s_status) - (size_t)n, "}");
  kybos_ble_set_status(s_status);
}

bool kybos_healthy(void) { return kybos_health()->ok; }

#ifdef KYBOS_REV_B
// An application reading the USB port keeps the transmit buffer draining. With
// the port closed the buffer fills within seconds and refuses every write.
#define USB_READER_MS 500u
static bool usb_reader(void) {
  return usb_link_up() && s_streaming && s_usb_taken &&
         (uint32_t)(kybos_millis() - s_usb_taken_ms) < USB_READER_MS;
}

// A host is genuinely listening: a BLE central is connected, or a program is
// reading the USB port.
bool kybos_link_active(void) { return kybos_ble_connected() || usb_reader(); }
#else
bool kybos_link_active(void) {
  // A host is genuinely listening: a BLE central is connected, or the USB port
  // is open and streaming is on.
  return kybos_ble_connected() || (usb_link_up() && s_streaming);
}
#endif

#ifdef KYBOS_FACE
bool kybos_usb_attached(void) { return usb_link_up(); }
#endif

#ifdef KYBOS_REV_B
bool kybos_acquiring(void) { return kybos_link_active() || kybos_raw_active(); }

// Lights each pip in turn, then all of them, then sounds the piezo. Every
// sample taken meanwhile is discarded.
static void self_test(void) {
  if (kybos_raw_active()) return;
  bool held = pips_held();
  pips_hold(false);
  pips_lamp_test();
  for (int step = 0; step <= PIP_COUNT; step++) {
    for (int p = 0; p < PIP_COUNT; p++)
      pip_write((pip_t)p, step == PIP_COUNT || p == step ? 255 : 0);
    for (int i = 0; i < 400; i++) {
      pips_tick(kybos_millis());
      kybos_sampler_reset();
      vTaskDelay(1);
    }
  }
  kybos_piezo_test();
  while (kybos_piezo_busy()) {
    kybos_piezo_tick(kybos_millis());
    kybos_sampler_reset();
    vTaskDelay(1);
  }
  for (int p = 0; p < PIP_COUNT; p++) pip_write((pip_t)p, 0);
  pips_hold(held);
  vTaskDelay(pdMS_TO_TICKS(50));
  kybos_sampler_reset();
}
#endif

// --------------------------------------------------------------- commands --

static void set_rate(uint32_t hz) {
  kybos_sampler_set_rate(hz);
  s_ble_len = 2;                   // drop any half-filled BLE frame too
}

// Called from either task; never executes anything itself.
void kybos_handle_command(char c) {
  if (s_cmd_queue != NULL) xQueueSend(s_cmd_queue, &c, 0);
}

static void execute_command(char c) {
  switch (c) {
    case 's':
      s_streaming = false;
      kybos_status_rebuild();
      // Straight onto the USB stream, NOT through printf: the console is on
      // UART0 precisely so that no ESP_LOG line can ever land in the entropy
      // byte stream. The status reply is the one thing that must.
      usb_write((const uint8_t *)"\n", 1);
      usb_write((const uint8_t *)s_status, strlen(s_status));
      usb_write((const uint8_t *)"\n", 1);
      break;
    case 'r': s_streaming = true; break;
    case 'w': kybos_ble_start(); kybos_status_rebuild(); break;
    case '2': set_rate(20000); break;
    case '4': set_rate(40000); break;
    case '6': set_rate(60000); break;
    case '8': set_rate(80000); break;
    case '0': set_rate(100000); break;

    // ---- diagnostics (see host/selftest.py) ----
    // Bounded and self-reverting; all are reported in the status JSON.
    case 'X': kybos_raw_capture(1000000); break;   // 1M raw pairs = 250 kB
    case 'Y':                                      // correlation-time burst
      kybos_burst_capture();
      // Emitted straight out, not through the ring: the ring is 4096 bytes and
      // this is a one-shot 4096-sample trace that must not be interleaved with
      // conditioned output.
      usb_write((const uint8_t *)kybos_burst_data(), KYBOS_BURST_N);
      break;
#ifdef KYBOS_WHITENING
    case 'p': kybos_prng_set(false); break;        // bypass the whitening XOR
    case 'P': kybos_prng_set(true); break;         // restore it
#endif
#ifdef KYBOS_PRODUCT_BOARD
    case 'v': kybos_hv_set(false); break;
    case 'V': kybos_hv_set(true); break;
#endif
#ifdef KYBOS_REV_B
    case 'f': pips_hold(true); break;
    case 'F': pips_hold(false); break;
    case 't': self_test(); break;
#endif
    // EXPERIMENTAL high rates, added 2026-08-22 to find the analog
    // decorrelation ceiling. NOT characterised, NOT validated — the 20-100 kHz
    // set above is. Above some rate the noise source stops decorrelating
    // between samples, at which point von Neumann's i.i.d. premise fails and
    // the output is autocorrelated. vn_yield is the sensitive indicator: for
    // i.i.d. input it equals 2q(1-q) computed from the raw duties, and
    // positive autocorrelation pushes the measured value below that.
    case 'A': set_rate(150000); break;
    case 'B': set_rate(200000); break;
    // 300 kHz and above are REMOVED, not merely uncharacterised: measured
    // 2026-08-22, 300 kHz saturates the CPU. At a 3.33 us period the gptimer
    // ISR (dispatcher entry/exit plus the sampler) does not complete before
    // the next alarm, the IDLE task never runs, and the task watchdog fires
    // continuously — the device stops answering commands and has to be reset.
    // The practical ISR ceiling is between 200 and 300 kHz. Do not re-add
    // these without first measuring the ISR's actual execution time.
    default: break;
  }
}

// ------------------------------------------------------------------- boot --

static void board_init(void) {
  gpio_config_t in = {
      .pin_bit_mask = (1ULL << BIT_PIN_A) | (1ULL << BIT_PIN_B),
      .mode = GPIO_MODE_INPUT,
      .pull_up_en = GPIO_PULLUP_DISABLE,     // external 10k pullups on both
      .pull_down_en = GPIO_PULLDOWN_DISABLE,
      .intr_type = GPIO_INTR_DISABLE,
  };
  ESP_ERROR_CHECK(gpio_config(&in));

#ifdef KYBOS_PRODUCT_BOARD
  kybos_hv_init();
#else
  // XIAO bench hardware: keep the FM8625H RF switch enabled on the ceramic
  // antenna. NEVER drive GPIO3 high here — that is HV_EN on the product board
  // only, and on the XIAO it turns the radio deaf.
  gpio_config_t rf = {
      .pin_bit_mask = (1ULL << RF_SW_EN_PIN) | (1ULL << RF_SW_ANT_PIN),
      .mode = GPIO_MODE_OUTPUT,
      .pull_up_en = GPIO_PULLUP_DISABLE,
      .pull_down_en = GPIO_PULLDOWN_DISABLE,
      .intr_type = GPIO_INTR_DISABLE,
  };
  ESP_ERROR_CHECK(gpio_config(&rf));
  gpio_set_level(RF_SW_EN_PIN, 0);           // enable the RF switch
  gpio_set_level(RF_SW_ANT_PIN, 0);          // onboard ceramic antenna
#endif

#ifdef KYBOS_FACE
  kybos_ui_init();
#else
  gpio_config_t led = {
      .pin_bit_mask = 1ULL << LED_PIN,
      .mode = GPIO_MODE_OUTPUT,
      .pull_up_en = GPIO_PULLUP_DISABLE,
      .pull_down_en = GPIO_PULLDOWN_DISABLE,
      .intr_type = GPIO_INTR_DISABLE,
  };
  ESP_ERROR_CHECK(gpio_config(&led));
  gpio_set_level(LED_PIN, 1);                // active-low: dark = healthy
#endif

  usb_serial_jtag_driver_config_t usb = {
      .tx_buffer_size = 2048,                // ~0.6 s of output at 100 kHz
      .rx_buffer_size = 256,
  };
  ESP_ERROR_CHECK(usb_serial_jtag_driver_install(&usb));
}

void app_main(void) {
  // NVS first: the PHY layer loads and stores its RF calibration there, and
  // without it every BLE start pays for a full recalibration (and logs about
  // it). The Arduino build got this for free from initArduino().
  esp_err_t nvs = nvs_flash_init();
  if (nvs == ESP_ERR_NVS_NO_FREE_PAGES || nvs == ESP_ERR_NVS_NEW_VERSION_FOUND) {
    ESP_ERROR_CHECK(nvs_flash_erase());
    nvs = nvs_flash_init();
  }
  ESP_ERROR_CHECK(nvs);

  // Before anything that can produce a command.
  s_cmd_queue = xQueueCreate(16, sizeof(char));
  ESP_ERROR_CHECK(s_cmd_queue != NULL ? ESP_OK : ESP_ERR_NO_MEM);

  board_init();
  kybos_sampler_init(DEFAULT_SAMPLE_HZ);
  if (BLE_ON_BOOT) kybos_ble_start();
  kybos_status_rebuild();

  // warm-up: startup calibration, discard the first second
  vTaskDelay(pdMS_TO_TICKS(1000));
  kybos_sampler_reset();

  uint8_t chunk[256];
  bool was_ready = true;
  for (;;) {
    // host commands: read USB into the queue, then run whatever is queued
    // (from USB or from a BLE CTRL write) on this task.
    uint8_t rx[16];
    int got = usb_serial_jtag_read_bytes(rx, sizeof(rx), 0);
    for (int i = 0; i < got; i++) kybos_handle_command((char)rx[i]);
    char cmd;
    while (xQueueReceive(s_cmd_queue, &cmd, 0) == pdTRUE) execute_command(cmd);

    // A connection edge invalidates any half-filled frame — a central must
    // never be handed bytes buffered for its predecessor — and changes what
    // the status JSON's "ble" field says, which a central may read the moment
    // it connects.
    bool connected = kybos_ble_connected();
    if (connected != s_ble_was_connected) {
      s_ble_was_connected = connected;
      s_ble_len = 2;
      kybos_status_rebuild();
    }

    // EXACTLY-ONCE: every conditioned bit reaches exactly one consumer.
    //
    // This is the same rule the collapse button already follows — a bit
    // diverted to a roll is never packed and never streamed — applied to the
    // transports. Two consumers holding identical bytes are not two random
    // sources; they are one source counted twice. For research that silently
    // turns correlated data into "independent" trials; for key material it is
    // a shared secret. So the stream has one owner at a time.
    //
    // BLE wins when a central is subscribed, because BLE cannot start by
    // accident: it takes an explicit 'w' or a 3 s button hold, and is one-way
    // until reboot. USB cannot claim ownership symmetrically — the USB
    // Serial/JTAG "connected" signal is a start-of-frame heuristic that is
    // true whenever a host is physically attached, so the device cannot tell
    // an application reading the port from a cable left plugged in.
    //
    // The command channel is NOT affected: USB still accepts commands and
    // still answers 's' with the status JSON while BLE owns the entropy.
    bool ble_owns = kybos_ble_consuming();

    // The ring is drained even when paused, and even when the owning transport
    // is elsewhere — the bits are discarded, not backed up, so a resume starts
    // on fresh entropy rather than on a second of stale bits.
    // Samples taken while the avalanche rail is still charging are not entropy.
    bool ready = true;
#ifdef KYBOS_PRODUCT_BOARD
    ready = kybos_hv_settled(kybos_millis()) || kybos_raw_active();
    if (!ready || !was_ready) kybos_sampler_reset();
#endif
    if (ready != was_ready) {
      was_ready = ready;
      kybos_status_rebuild();
    }
    size_t n;
    while ((n = kybos_sampler_read(chunk, sizeof(chunk))) > 0) {
      if (!s_streaming) continue;
      if (ble_owns) {
        for (size_t i = 0; i < n; i++) {
          s_ble_buf[s_ble_len++] = chunk[i];
          if (s_ble_len == sizeof(s_ble_buf)) ble_flush();
        }
      } else {
        usb_write(chunk, n);
      }
    }

    // don't sit on a partial BLE frame at low rates
    if (kybos_ble_connected() && s_ble_len > 2 &&
        kybos_millis() - s_ble_last_flush_ms > 50u) {
      ble_flush();
    }

#ifdef KYBOS_FACE
    // face UI: never blocks, never touches the sampler or the stream
    kybos_ui_tick(kybos_millis());
#endif

    // Clock-driven stall watchdog: catches a source failure so total that the
    // stream stops and no calibration block ever completes.
    bool was_ok = kybos_healthy();
    if (ready) kybos_health_tick(kybos_millis());

    // run a health check once per calibration block
    bool checked = kybos_health_due();
    if (checked) kybos_health_check();

    // Render and publish on ANY change of verdict, not only when a block
    // completes — a stall is precisely the case where no block ever will.
    if (checked || kybos_healthy() != was_ok) {
#ifdef KYBOS_BENCH
      gpio_set_level(LED_PIN, kybos_healthy() ? 1 : 0);   // active-low: lit = alarm
#endif
      // rev A: status_breathe() renders the alarm (STATUS solid full-bright)
      kybos_status_rebuild();
    }

    // 1 ms of slack per pass against a ring that holds ~1.3 s, so the drain
    // can never fall behind; it also gives the idle task its watchdog feed.
    vTaskDelay(1);
  }
}
