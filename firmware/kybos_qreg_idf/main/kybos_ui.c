// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0

#include "kybos_ui.h"

#ifdef KYBOS_FACE

#include "driver/gpio.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "kybos_ble.h"
#include "kybos_piezo.h"
#include "kybos_pips.h"
#include "kybos_sampler.h"
#include "kybos_time.h"

static const char *TAG = "kybos-ui";

// ------------------------------------------------------------ UI state --

// roll state machine
typedef enum { ROLL_IDLE, ROLL_ROLLING, ROLL_HOLD, ROLL_FADE } roll_state_t;
static roll_state_t s_roll_state = ROLL_IDLE;
static uint32_t s_roll_t0, s_roll_next_frame;
static bool s_roll_verdict_requested;
static uint8_t s_roll_verdict;
static uint32_t s_rolls_done;
static int8_t s_last_roll = -1;          // -1 until the first roll
// Roll theater, retuned at rev A bring-up 2026-08-22 (owner decision; the R7
// spec's 40->8 Hz over 1.0 s read as a blink rather than a measurement).
//
// The frame period ramps QUADRATICALLY, not linearly: it holds a 56 Hz blur
// through the first half of the spin and then falls off a cliff, so the
// deceleration reads as a roulette wheel losing momentum rather than an even
// slow-down. Last frame lands at ~3.3 Hz — slow enough to teeter visibly.
//
//   period(e) = ROLL_BASE_MS + ROLL_SPAN_MS * (e / ROLL_MS)^2
//
//   0.0 s -> 18 ms (56 Hz)   1.5 s -> 88 ms (13 Hz)
//   2.4 s -> 199 ms (5 Hz)   3.0 s -> 300 ms (3.3 Hz)
//
// Bit cost: ~58 diverted frames plus one verdict bit, against ~25,000
// conditioned bits per second. Still nothing — see the NIST-comparability note
// in kybos_sampler.h. The bits are diverted, never streamed, never reused.
#define ROLL_MS 3000u                    // flicker duration
#define ROLL_BASE_MS 18u                 // fastest frame period (start)
#define ROLL_SPAN_MS 282u                // added at the end of the ramp
#define ROLL_HOLD_MS 6000u               // verdict hold
#define ROLL_FADE_MS 2000u               // verdict fade-out (slower exhale)

// button (active-low, external 10k pullup + RC; ~20 ms firmware debounce)
#define BTN_DEBOUNCE_MS 20u
#define BTN_PAIR_MS 3000u                // long-press: BLE pairing
static bool s_btn_last_raw, s_btn_stable_pressed, s_btn_pairing_fired;
static uint32_t s_btn_raw_change_ms, s_btn_press_start_ms;
static uint32_t s_se_blink_until_ms;     // SE pip pairing-feedback window

// STATUS breathing: LEDC hardware fades scheduled back-to-back through a
// waypoint cycle. Asymmetric exhale: rise in 0.30 of the period (two
// segments), fall in 0.70 (four geometric segments — reads as a decaying
// exhale). Trough is ~8% duty: never fully off while powered.
// State changes (roll hold / health alarm) take effect at the next segment
// boundary — worst case ~0.7 s at the idle period, then a 200 ms settle.
#define STATUS_TROUGH_B 20               // ~8% of full scale
static const uint8_t STATUS_CYCLE_B[6] = {71, 255, 135, 71, 38, STATUS_TROUGH_B};
static const uint16_t STATUS_CYCLE_PM[6] = {150, 150, 175, 175, 175, 175};
static int8_t s_status_seg = -1;         // -1 = start of cycle (rise next)
static uint32_t s_status_seg_end_ms;
static uint8_t s_status_cur_b = STATUS_TROUGH_B;
static bool s_status_parked, s_status_alarm, s_status_blanked;

// Theater blackout: for the whole roll (spin, verdict hold and fade) every pip
// except the two roll pips goes dark, so the answer is the only thing lit on
// the face. Owner decision 2026-08-22 — with the power and link pips solid and
// STATUS parked at its trough, the verdict had to compete with three other
// lights for attention, and a fault-blinking NW pip actively fought it.
//
// The truth-tellers stop *displaying*, they do not stop *sensing*: the no-cell
// edge counter, the VBAT gauge and the link state all keep updating underneath,
// so nothing is missed across the ~11 s a roll takes and the pips resume
// telling the truth the instant it ends.
static inline bool face_blackout(void) { return s_roll_state != ROLL_IDLE; }

// power pip (NW): TP4056 senses + VBAT ADC.
//
// The TP4056's two open-drain status pins are mutually exclusive BY
// CONSTRUCTION: charging = CHRG low / STDBY hi-Z; terminated = STDBY low /
// CHRG hi-Z; unpowered = both hi-Z. "Both low at once" is therefore not a
// state the chip produces; it is kept below only as a WIRING check.
//
// The real no-cell signature is ALTERNATION, not simultaneity. With USB in and
// no cell fitted the charger cycles at ~3 Hz (1-5 Hz on a bare bench module),
// which would make the pip flip between "breathing" and "solid" several times
// a second — erratic, and a lie. The VBAT gauge cannot catch it either: the
// oscillating node reads as a healthy full cell. So we detect the cycling
// directly, by counting sense edges.
typedef enum { PWR_BATTERY, PWR_CHARGING, PWR_FULL, PWR_FAULT, PWR_NO_CELL } power_state_t;
static power_state_t s_power_state = PWR_BATTERY;
static bool s_usb_present;
static uint32_t s_ui_last_ms;            // 10 ms tick for the truth-tellers

// no-cell (charger-cycling) detector — TUNING CONSTANTS, with reasoning:
//   One no-cell cycle produces FOUR edges (CHRG falls and rises, STDBY falls
//   and rises). At the slowest rate we expect anywhere (1 Hz, bare bench
//   module) that is 8 edges per 2 s window; ~3 Hz gives 24. Legitimate
//   transitions are one-shot: plugging USB in is at most 2 edges, termination
//   is 2, unplugging is at most 2. The worst legitimate burst is a plug-in
//   that terminates immediately (a full cell) = 4 edges, so the test is
//   strictly greater-than 4 and the margin to the slowest fault case is 2x.
//   The clear delay is longer than one full cycle at the slowest rate, so the
//   latch cannot drop out between edges of a live oscillation, and short
//   enough that fitting a cell clears the pip while you are still looking.
#define NOCELL_WINDOW_MS 2000u
#define NOCELL_EDGES_MAX 4
#define NOCELL_CLEAR_MS 3000u
static bool s_nocell_latched;
#ifdef KYBOS_REV_B
// rev B ships without a cell, so running from USB alone is a normal state. The
// charger reports a temperature or timer fault identically.
#define PWR_ON_NO_CELL PWR_NO_CELL
#define CHARGER_IDLE_MS 1000u
static uint32_t s_charger_seen_ms;
#else
#define PWR_ON_NO_CELL PWR_FAULT
#endif
static bool s_sense_prev_chrg, s_sense_prev_stdby, s_sense_init;
static uint8_t s_sense_edges;
static uint32_t s_sense_window_ms, s_sense_last_edge_ms;

// VBAT monitor: one-shot calibrated read every few seconds (the divider's
// 100 nF reservoir makes a plain read fine), median-of-3 against ADC pops, x2
// for the 1M/1M divider. TUNING CONSTANTS for first build: warn below ~3.5 V
// under light load; clear at 3.6 V (hysteresis, so the pip cannot flicker at
// the boundary).
#define VBAT_PERIOD_MS 3000u
#define VBAT_LOW_MV 3500u
#define VBAT_CLEAR_MV 3600u

// No-cell by over-voltage — added at rev A bring-up, 2026-08-22, after the
// edge-counting detector below failed to catch a real no-cell board.
//
// The edge counter assumes that with USB in and no cell fitted the TP4056
// cycles (charge to 4.2 V, terminate, decay to the 4.05 V recharge threshold,
// repeat) at 1-5 Hz. On the assembled rev A board it does not: it terminates
// once and stays there, because an unloaded BAT node with no cell has nothing
// to discharge it. The device then reported "power":"full" and lit the NW pip
// solid — claiming a fully charged battery that was not present. That is
// exactly the lie the detector exists to prevent.
//
// The unloaded BAT node instead floats up toward VIN, and the measured value
// is decisive: 5.2 V. No lithium cell can exceed ~4.25 V (the TP4056
// terminates at 4.2 V +/-1.5%), so anything above this threshold means no cell
// — or a charger fault, which also deserves the fault pip.
//
// Gated on USB being present, so it cannot fire on bench hardware where the
// ADC pin has no divider and floats: with no TP4056 powered there is no claim
// being made about a cell in the first place.
#define VBAT_NOCELL_MV 4350u
static uint32_t s_vbat_next_ms;          // 0 = read on the first UI tick
static uint32_t s_vbat_mv;
static bool s_vbat_low;

static adc_oneshot_unit_handle_t s_adc;
static adc_cali_handle_t s_adc_cali;

// ---------------------------------------------------------------- init --

static void adc_init(void) {
  adc_oneshot_unit_init_cfg_t unit = {.unit_id = ADC_UNIT_1};
  ESP_ERROR_CHECK(adc_oneshot_new_unit(&unit, &s_adc));
  // 12 dB attenuation covers VBAT/2 <= ~2.15 V with margin.
  adc_oneshot_chan_cfg_t chan = {.atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_12};
  ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc, VBAT_ADC_CHAN, &chan));

  adc_cali_curve_fitting_config_t cali = {
      .unit_id = ADC_UNIT_1,
      .chan = VBAT_ADC_CHAN,
      .atten = ADC_ATTEN_DB_12,
      .bitwidth = ADC_BITWIDTH_12,
  };
  // Uncalibrated silicon is not a fault: the gauge degrades to a raw-count
  // estimate rather than refusing to boot. Log it so a bad batch is visible.
  if (adc_cali_create_scheme_curve_fitting(&cali, &s_adc_cali) != ESP_OK) {
    ESP_LOGW(TAG, "no ADC calibration on this chip; VBAT is approximate");
    s_adc_cali = NULL;
  }
}

void kybos_ui_init(void) {
  gpio_config_t in = {
      .pin_bit_mask = (1ULL << BUTTON_PIN) | (1ULL << CHRG_SENSE_PIN) |
                      (1ULL << STDBY_SENSE_PIN),
      .mode = GPIO_MODE_INPUT,
#ifdef KYBOS_BENCH_PINS
      // Bench: no external pullup/RC on the button, and no external 100k
      // pullups on the senses. Unwired, the internal ones read both senses
      // high -> PWR_BATTERY, no false FAULT blink. Wired to a real TP4056
      // module, the internal ~45k is a fine load for its open-drain outputs,
      // so the no-cell detector works on the bench too.
      .pull_up_en = GPIO_PULLUP_ENABLE,
#else
      // rev A has external 10k (button) and 100k (senses) pullups.
      .pull_up_en = GPIO_PULLUP_DISABLE,
#endif
      .pull_down_en = GPIO_PULLDOWN_DISABLE,
      .intr_type = GPIO_INTR_DISABLE,
  };
  ESP_ERROR_CHECK(gpio_config(&in));

  pips_init();
  adc_init();
#ifdef KYBOS_REV_B
  kybos_piezo_init();
#endif
  // The 500k divider into 100 nF needs 250 ms before its first valid reading.
  s_vbat_next_ms = kybos_millis() + 300u;
}

// ---------------------------------------------------------------- roll --

// show a roll frame: bit 0 = red only, bit 1 = emerald only, -1 = both off
static void roll_show(int bit) {
  pip_write(PIP_ROLL0, bit == 0 ? 255 : 0);
  pip_write(PIP_ROLL1, bit == 1 ? 255 : 0);
}

static void roll_start(uint32_t now) {
#ifdef KYBOS_REV_B
  kybos_piezo_stop();
#endif
  s_roll_state = ROLL_ROLLING;
  s_roll_t0 = now;
  s_roll_next_frame = now;
  s_roll_verdict_requested = false;
  kybos_tap_discard();             // drop any stale tapped bit
  kybos_tap_request();             // prime the side tap for frame 1
}

static void roll_update(uint32_t now) {
  switch (s_roll_state) {
    case ROLL_IDLE:
      break;

    case ROLL_ROLLING: {
      uint32_t e = now - s_roll_t0;
      if (e < ROLL_MS) {
        // flicker: each frame shows one freshly tapped conditioned bit; the
        // frame period ramps quadratically, 18 -> 300 ms (56 -> 3.3 Hz)
        uint8_t b;
        if (now >= s_roll_next_frame && kybos_tap_take(&b)) {
          kybos_tap_request();     // tap the next bit for the next frame
          roll_show(b);
          // (e * e) / (ROLL_MS * ROLL_MS) in integer arithmetic, scaled so the
          // intermediate cannot overflow: e <= 3000, so e*e <= 9e6.
          uint32_t ramp = (e * e) / (ROLL_MS * ROLL_MS / 1000u);   // 0..1000
          s_roll_next_frame = now + ROLL_BASE_MS + (ROLL_SPAN_MS * ramp) / 1000u;
        }
      } else {
        // verdict: one conditioned bit drawn AT T0 + 1.0 s. Any bit tapped
        // earlier for a frame that never displayed is discarded, not reused.
        if (!s_roll_verdict_requested) {
          kybos_tap_discard();
          kybos_tap_request();
          s_roll_verdict_requested = true;
        }
        uint8_t b;
        if (kybos_tap_take(&b)) {  // arrives within ~4 VN pairs (<1 ms)
          s_roll_verdict = b;
          s_last_roll = (int8_t)b;
          s_rolls_done++;
          roll_show(b);
          s_roll_state = ROLL_HOLD;
          s_roll_t0 = now;
          kybos_status_rebuild();  // expose the result on STAT/status
#ifdef KYBOS_REV_B
          kybos_piezo_play(b ? SOUND_ROLL1 : SOUND_ROLL0);   // the bit is already drawn
#endif
        }
      }
      break;
    }

    case ROLL_HOLD:
      if (now - s_roll_t0 >= ROLL_HOLD_MS) {
        s_roll_state = ROLL_FADE;
        s_roll_t0 = now;
      }
      break;

    case ROLL_FADE: {
      uint32_t e = now - s_roll_t0;
      if (e >= ROLL_FADE_MS) {
        roll_show(-1);
        s_roll_state = ROLL_IDLE;  // breathing resumes from here
      } else {
        uint8_t b = (uint8_t)(255u - (255u * e) / ROLL_FADE_MS);
        pip_write(s_roll_verdict == 0 ? PIP_ROLL0 : PIP_ROLL1, b);
      }
      break;
    }
  }
}

// -------------------------------------------------------------- button --

static void button_update(uint32_t now) {
  bool raw = gpio_get_level(BUTTON_PIN) == 0;
  if (raw != s_btn_last_raw) {
    s_btn_last_raw = raw;
    s_btn_raw_change_ms = now;
  }
  if (now - s_btn_raw_change_ms >= BTN_DEBOUNCE_MS && raw != s_btn_stable_pressed) {
    s_btn_stable_pressed = raw;
    if (raw) {
      // Press edge: arm, show nothing. The roll fires on RELEASE.
      s_btn_press_start_ms = now;
      s_btn_pairing_fired = false;
    } else {
      // Release edge. A release that already fired pairing does NOT also roll:
      // that is the whole point of rolling on release rather than on press.
      //
      // R8 originally specified "press = instant roll" with pairing firing IN
      // ADDITION on a 3 s hold, because with roll-on-press the two cannot be
      // separated — the verdict lands at T0+1.0 s, two seconds before pairing
      // fires at T0+3.0 s, so by then the roll has already completed and is
      // sitting in its hold. Nothing can retract it. Rolling on release costs
      // the "instant" feel and buys a pairing gesture that does not throw a
      // die every time you reach for it. Owner decision, 2026-08-22.
      //
      // A release during an active ROLLING is still ignored: a measurement in
      // progress cannot be re-asked. During HOLD/FADE it starts a fresh roll.
      if (!s_btn_pairing_fired && s_roll_state != ROLL_ROLLING) roll_start(now);
    }
  }
  if (s_btn_stable_pressed && !s_btn_pairing_fired &&
      now - s_btn_press_start_ms >= BTN_PAIR_MS) {
    s_btn_pairing_fired = true;    // once per press
#ifdef KYBOS_REV_B
    kybos_piezo_play(SOUND_PAIRING);
#endif
    if (!kybos_ble_started()) {
      kybos_ble_start();                           // same one-way semantics as 'w'
      kybos_status_rebuild();                      // STAT must not still say "off"
    } else {
      kybos_ble_advertise();                       // already up: rediscoverable
    }
    s_se_blink_until_ms = now + 2000u;             // SE white blinks feedback
  }
}

// ------------------------------------------------------------- breathe --

static void status_breathe(uint32_t now) {
  if ((int32_t)(now - s_status_seg_end_ms) < 0) return;  // let the fade land

  // health alarm outranks everything: solid full-bright (matches the bench
  // "LED lit = alarm" semantics; never halts streaming)
  if (!kybos_healthy()) {
    if (!s_status_alarm) {
      pip_write(PIP_STATUS, 255);
      s_status_cur_b = 255;
      s_status_seg = -1;
      s_status_alarm = true;
    }
    return;
  }
  s_status_alarm = false;

  // roll in progress (any phase): hold the breath — settle to the trough and
  // freeze dim until the verdict fade completes
  if (face_blackout()) {
    if (!s_status_parked) {
      // Graceful 200 ms dim-down rather than a snap: the breath exhales into
      // the roll instead of being cut off.
      pip_fade(PIP_STATUS, 0, 200);
      s_status_cur_b = 0;
      s_status_seg_end_ms = now + 200u;
      s_status_seg = -1;
      s_status_parked = true;
    } else if (!s_status_blanked) {
      // The early return above means the fade has landed by the time we get
      // here. pip_fade cannot reach true off (it targets duty 255, leaving a
      // 1/256 glow), so latch full scale explicitly.
      pip_write(PIP_STATUS, 0);
      s_status_blanked = true;
    }
    return;
  }
  s_status_parked = false;
  s_status_blanked = false;

  // schedule the next hardware-fade segment of the breathing cycle
  uint32_t period = kybos_link_active() ? 2000u : 4000u;   // streaming vs idle
  int8_t seg = (s_status_seg < 0 || s_status_seg >= 5) ? 0 : (int8_t)(s_status_seg + 1);
  uint32_t dur = ((uint32_t)STATUS_CYCLE_PM[seg] * period) / 1000u;
  pip_fade(PIP_STATUS, STATUS_CYCLE_B[seg], dur);
  s_status_cur_b = STATUS_CYCLE_B[seg];
  s_status_seg = seg;
  s_status_seg_end_ms = now + dur;
}

// -------------------------------------------------------- truth-tellers --

static void vbat_update(uint32_t now) {
  if (s_vbat_next_ms != 0 && (int32_t)(now - s_vbat_next_ms) < 0) return;
  s_vbat_next_ms = now + VBAT_PERIOD_MS;

  // median of 3 reads (each ~100 us; negligible against the ring buffer's
  // ~1.3 s of slack), then x2 for the VBAT/2 divider
  uint32_t mv[3];
  for (int i = 0; i < 3; i++) {
    int raw = 0;
    if (adc_oneshot_read(s_adc, VBAT_ADC_CHAN, &raw) != ESP_OK) return;
    int out = raw;
    if (s_adc_cali != NULL) adc_cali_raw_to_voltage(s_adc_cali, raw, &out);
    mv[i] = (uint32_t)out;
  }
  uint32_t lo = mv[0] < mv[1] ? mv[0] : mv[1];
  uint32_t hi = mv[0] < mv[1] ? mv[1] : mv[0];
  uint32_t med = mv[2] < lo ? lo : (mv[2] > hi ? hi : mv[2]);
  s_vbat_mv = med * 2u;

  if (s_vbat_low) {
    if (s_vbat_mv > VBAT_CLEAR_MV) s_vbat_low = false;
  } else {
    if (s_vbat_mv < VBAT_LOW_MV) s_vbat_low = true;
  }
}

static void power_pip_update(uint32_t now) {
  bool chrg = gpio_get_level(CHRG_SENSE_PIN) == 0;    // open-drain: low = active
  bool stdby = gpio_get_level(STDBY_SENSE_PIN) == 0;

  // Exact USB-attached indicator: an unpowered TP4056 cannot pull either
  // open-drain pin low, so either one being low means VBUS is in. The board
  // has no other VBUS sense, so this is the hook for any USB-attached policy.
  s_usb_present = chrg || stdby;
#ifdef KYBOS_REV_B
  // The MCP73833 releases both pins in standby and on a temperature or timer
  // fault. With a USB host attached, staying there means no cell or a fault.
  if (s_usb_present || !kybos_usb_attached()) s_charger_seen_ms = now;
  bool charger_idle = (uint32_t)(now - s_charger_seen_ms) >= CHARGER_IDLE_MS;
  s_usb_present = s_usb_present || kybos_usb_attached();
#else
  const bool charger_idle = false;
#endif

  if (!s_sense_init) {
    s_sense_prev_chrg = chrg;
    s_sense_prev_stdby = stdby;
    s_sense_window_ms = s_sense_last_edge_ms = now;
    s_sense_init = true;
  }
  if (chrg != s_sense_prev_chrg) { s_sense_prev_chrg = chrg; s_sense_edges++; s_sense_last_edge_ms = now; }
  if (stdby != s_sense_prev_stdby) { s_sense_prev_stdby = stdby; s_sense_edges++; s_sense_last_edge_ms = now; }
  if ((uint32_t)(now - s_sense_window_ms) >= NOCELL_WINDOW_MS) {
    if (s_sense_edges > NOCELL_EDGES_MAX) s_nocell_latched = true;
    s_sense_edges = 0;
    s_sense_window_ms = now;
  }
  if (s_nocell_latched && (uint32_t)(now - s_sense_last_edge_ms) >= NOCELL_CLEAR_MS) {
    s_nocell_latched = false;      // settled into a real state again
    s_sense_edges = 0;
    s_sense_window_ms = now;
  }

  // A powered charger reporting a BAT node above any possible cell voltage:
  // no cell fitted, or a charger fault. See VBAT_NOCELL_MV.
  bool nocell_voltage = s_usb_present && s_vbat_mv > VBAT_NOCELL_MV;

  // Both senses low is a wiring fault: missing pullups or a short to GND.
  bool nocell = s_nocell_latched || nocell_voltage || charger_idle;
  s_power_state = (chrg && stdby) ? PWR_FAULT
                : nocell                                ? PWR_ON_NO_CELL
                : chrg                                  ? PWR_CHARGING
                : stdby                                 ? PWR_FULL
                                                        : PWR_BATTERY;
  uint8_t b = 0;
  switch (s_power_state) {
    case PWR_CHARGING: {           // slow software breath, 3 s triangle
      uint32_t ph = now % 3000u;
      b = (uint8_t)(ph < 1500u ? (255u * ph) / 1500u : 255u - (255u * (ph - 1500u)) / 1500u);
      break;
    }
    case PWR_FULL: b = 255; break; // charge complete and plugged: solid
    case PWR_FAULT: b = ((now / 100u) & 1u) ? 255 : 0; break;   // fast 5 Hz blink
    case PWR_NO_CELL: break;       // USB power only: dark
    default:                       // on battery: dark, unless running low
      b = (s_vbat_low && (now % 2000u) < 500u) ? 255 : 0;       // slow 0.5 Hz blink
      break;
  }
  pip_write(PIP_NW, face_blackout() ? 0 : b);
}

static void link_pip_update(uint32_t now) {
  uint8_t b;
  if ((int32_t)(now - s_se_blink_until_ms) < 0) {
    b = ((now / 100u) & 1u) ? 255 : 0;      // pairing feedback: fast blink
  } else if (kybos_link_active()) {
    b = 255;                                // linked: solid
  } else if (kybos_ble_started()) {
    b = (now % 2000u) < 150u ? 255 : 0;     // advertising, nobody home: wink
  } else {
    b = 0;
  }
  pip_write(PIP_SE, face_blackout() ? 0 : b);
}

// ---------------------------------------------------------------- tick --

void kybos_ui_tick(uint32_t now) {
  button_update(now);
  roll_update(now);
  status_breathe(now);
  if (now - s_ui_last_ms >= 10u) {          // truth-tellers on a 10 ms tick
    s_ui_last_ms = now;
    vbat_update(now);                       // internally gated to every 3 s
    power_pip_update(now);
    link_pip_update(now);
  }
  pips_tick(now);
#ifdef KYBOS_REV_B
  kybos_piezo_tick(now);
#endif
}

uint32_t kybos_ui_rolls(void) { return s_rolls_done; }
int kybos_ui_last_roll(void) { return s_last_roll; }
uint32_t kybos_ui_vbat_mv(void) { return s_vbat_mv; }
bool kybos_ui_usb_present(void) { return s_usb_present; }

const char *kybos_ui_power_name(void) {
  switch (s_power_state) {
    case PWR_CHARGING: return "charging";
    case PWR_FULL: return "full";
    case PWR_FAULT: return "fault";
    case PWR_NO_CELL: return "no_battery";
    default: return "battery";
  }
}

#endif  // KYBOS_FACE
