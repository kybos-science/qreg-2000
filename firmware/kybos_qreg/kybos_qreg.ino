// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0
// Kybos QREG — dual-channel avalanche random event generator.
//
// Board profiles (compile-time; two independent flags, KYBOS_REV_A selects the
// FEATURE SET, KYBOS_BENCH_PINS relocates the two pins the XIAO can't provide):
//
//   (a) plain bench — no flags (the default). Seeed Studio XIAO ESP32-C6.
//       - Arduino IDE: install the "esp32" boards package (3.x), pick "XIAO_ESP32C6"
//       - USB is native (no serial driver needed); macOS port looks like /dev/cu.usbmodem...
//       - Comparator A -> pad D0, comparator B -> pad D1, both pulled up to the 3V3 pin
//       - No button, no pip LEDs: the collapse-button feature is compiled out and
//         the build behaves exactly like the validated 2026-08-07 firmware.
//       - This is the profile the NIST-style validation captures were taken on.
//
//   (b) rev A product board — -DKYBOS_REV_A (generic ESP32-C6 board profile).
//       Adds the 5-pip LED face, the collapse button and the TP4056 charge
//       senses, and drives HV_EN (GPIO3) high for the TPS61040 boost.
//       *** This profile REQUIRES USB CDC On Boot enabled (CDCOnBoot=cdc). ***
//       rev A wires the C6's native USB (USB_DP/USB_DN) to the USB-C connector,
//       so Serial must be the USB peripheral. Built without it, Serial maps to
//       a UART: the sketch fails to compile on setTxTimeoutMs(), and if that
//       call were removed it would build and then not stream over USB at all.
//
//   (c) rev A features on bench hardware — -DKYBOS_REV_A -DKYBOS_BENCH_PINS
//       (board profile still XIAO_ESP32C6). Same feature set and same
//       semantics as (b), with three hardware accommodations:
//         - VBAT_ADC_PIN 6 -> 2   (GPIO6 is not broken out on the XIAO; ADC1 is
//                                  GPIO0-6 only and the XIAO exposes just 0/1/2,
//                                  and 0/1 are the comparator inputs.
//                                  GPIO2 = ADC1_CH2 and is not a strapping pin)
//         - BUTTON_PIN    2 -> 17 (displaced by VBAT; GPIO17 = UART0 RX, undriven
//                                  and not a strapping pin. NOT GPIO16 — the boot
//                                  ROM drives UART0 TX high at reset, so a button
//                                  to GND there would short a driven output)
//         - HV_EN is NOT written. GPIO3 on the XIAO is Seeed's WIFI_ENABLE (the
//           FM8625H RF-switch enable) and must stay LOW or the radio is deaf;
//           there is no boost converter on the bench anyway (18 V from 2x9 V).
//       The bench has no external pullups on BUTTON/CHRG/STDBY, so this profile
//       enables the internal ones (rev A keeps plain INPUT + its 10k/100k parts).
//       Expect the NW "power" pip to blink slow low-battery on the bench: there
//       is no divider on GPIO2, so the VBAT gauge reads ~0 mV. That is the
//       feature working correctly on absent hardware, not a fault.
//
// Anything not listed above is identical between (b) and (c): pins BIT_A 0,
// BIT_B 1, STATUS 15, LED_SW 18, LED_NE 19, LED_NW 20, LED_SE 21, CHRG 22,
// STDBY 23 are broken out on the XIAO at the same GPIO numbers.
//
// Hardware: TWO independent avalanche noise channels, each: noise source ->
// band-pass amp -> comparator with self-tracking RC reference -> digital bit
// (channel A on BIT_PIN_A, channel B on BIT_PIN_B; see schematics/).
// This sketch does the firmware half of the stack:
//   1. Timer-driven sampling at a runtime-selectable rate (20-100 kHz; keep it
//      below the noise bandwidth so successive bits are decorrelated)
//   2. XOR of the two channels: environmental interference (mains, RF) hits both
//      channels as common mode and cancels; the independent quantum noise doesn't
//   3. Von Neumann debiasing (00/11 discarded, 10 -> 1, 01 -> 0)
//   4. XOR with a PRNG bit (xorshift32), a deliberately light-touch whitening —
//      deliberately NO hashing, so raw statistics stay comparable with classic REG instruments
//   5. Continuous health monitoring: per-channel raw duty cycle guard and a
//      +/-2.5 sigma z-score check on output bits, per calibration block
//
// Transports (both stream the SAME conditioned byte stream):
//   USB CDC serial, 115200 nominal (native USB ignores baud; ~95 kB/s real).
//   BLE GATT (off at boot unless BLE_ON_BOOT): service SVC_UUID with
//     DATA notify char  — frames of [seq_lo, seq_hi, entropy bytes...] so the
//                         host can detect dropped notifications
//     CTRL write char   — same one-byte command set as serial
//     STAT read char    — latest status JSON
//   Radio stays powered down until BLE is started: a plain power-on gives a
//   radio-silent USB baseline for entropy comparisons against BLE sessions.
//
// Host commands (serial or BLE CTRL), one byte each:
//   's' pause streaming and print status JSON on serial
//   'r' resume streaming
//   'w' start BLE (advertise; irreversible until reboot — keeps the experiment
//       conditions unambiguous: power-cycle to return to radio-silent)
//   '2'/'4'/'6'/'8'/'0'  set sample rate 20/40/60/80/100 kHz (resets counters,
//       flushes buffers — discard ~1 s of data after switching)
// The status LED lights while the health check is failing (bench: plain LED;
// rev A: the STATUS pip goes solid full-bright, overriding the breathing).
//
// ---- Collapse button (rev A only; spec: enclosure/concepts/CONCEPTS.md R7/R8) ----
// Instant press = roll (no hold gate): 1.0 s of live conditioned bits flicker
// the red(SW)/emerald(NE) pips, decelerating 40 -> 8 Hz; the verdict is ONE
// fresh conditioned bit drawn at T0+1.0 s (red = 0/NO, emerald = 1/YES); the
// winner holds 6 s, then fades out over 1.2 s. Press during a roll is ignored;
// press during hold/fade re-rolls. Hold the button 3 s for BLE pairing
// (start/restart advertising; the SE white pip blinks feedback).
//
// Bit-consumption design (NIST comparability): the roll bits come from a SIDE
// TAP in the ISR — when the roll asks for a bit, the next conditioned output
// bit is DIVERTED to the roll (never packed, never streamed) and the stream
// continues with the bit after it. No bit is ever used twice, streaming never
// stalls, and since the conditioned stream is i.i.d. by construction, deleting
// ~15 bits out of ~25,000/s during a roll leaves the streamed statistics
// untouched. Diverted bits still count in the health-block statistics. Rolls
// are visible to the host as "rolls"/"last_roll" in the status JSON (additive,
// schema-compatible) — a formal capture can verify rolls == 0. No event frames
// are injected into the entropy stream, ever.
//
// Verified build invocations (arduino-cli 1.5.1, esp32 core 3.3.11, 2026-08-13 —
// all three compile clean):
//
//   (a) arduino-cli compile -b esp32:esp32:XIAO_ESP32C6 firmware/kybos_qreg
//
//   (b) arduino-cli compile -b esp32:esp32:esp32c6:CDCOnBoot=cdc \
//         --build-property "compiler.cpp.extra_flags=-DKYBOS_REV_A" \
//         firmware/kybos_qreg
//
//   (c) arduino-cli compile -b esp32:esp32:XIAO_ESP32C6 \
//         --build-property "compiler.cpp.extra_flags=-DKYBOS_REV_A -DKYBOS_BENCH_PINS" \
//         firmware/kybos_qreg
//
//   Upload: same board argument, `upload -p /dev/cu.usbmodemXXXX`.
//   In the Arduino IDE, (b) needs Tools > USB CDC On Boot > Enabled.
//

#include "soc/gpio_struct.h"   // the GPIO register block (not auto-included on the C6)
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>

// ---- board profile ----
// Uncomment (or pass -DKYBOS_REV_A) for the rev A feature set; the default
// bench build compiles the collapse-button/pip feature out entirely.
// Add -DKYBOS_BENCH_PINS to run that feature set on XIAO bench hardware (see
// the profile table at the top of this file).
// #define KYBOS_REV_A
// #define KYBOS_BENCH_PINS
#if !defined(KYBOS_REV_A)
#define KYBOS_BENCH
#endif
// True only for the real rev A product board: the one place where GPIO3 is the
// TPS61040 boost enable rather than the XIAO's RF-switch control.
#if defined(KYBOS_REV_A) && !defined(KYBOS_BENCH_PINS)
#define KYBOS_PRODUCT_BOARD
#endif

// Raw GPIO numbers so the same firmware runs on the XIAO ESP32-C6 (D0=GPIO0,
// D1=GPIO1, LED_BUILTIN=15) AND the Kybos QREG board (IO0/IO1/IO15) with any
// generic ESP32-C6 board profile — no XIAO-only macros.
const int BIT_PIN_A = 0;         // GPIO0 — channel A comparator (10k pullup to 3V3)
const int BIT_PIN_B = 1;         // GPIO1 — channel B comparator (10k pullup to 3V3)
const int LED_PIN = 15;          // GPIO15 — STATUS LED (rev A: blue center pip), ACTIVE LOW

#ifdef KYBOS_PRODUCT_BOARD
const int HV_EN_PIN = 3;         // GPIO3 — rev A board ONLY: TPS61040 boost enable (100k pullup)
#else
// XIAO bench hardware: GPIO3/GPIO14 are Seeed's FM8625H RF-switch controls
// (WIFI_ENABLE / WIFI_ANT_CONFIG in variants/XIAO_ESP32C6/pins_arduino.h).
// GPIO3 must be driven LOW to power the switch at all, then GPIO14 selects the
// antenna: LOW = onboard ceramic, HIGH = u.FL. Driving GPIO3 HIGH (as the old
// unconditional HV_EN write did) leaves the switch off and BLE degraded or dead.
// The XIAO_ESP32C6 variant's initVariant() already sets both LOW before setup();
// we re-assert them with raw GPIO numbers so the bench build is also correct if
// it is ever compiled under a generic ESP32-C6 board profile.
const int RF_SW_EN_PIN = 3;      // GPIO3 — RF switch enable, ACTIVE LOW
const int RF_SW_ANT_PIN = 14;    // GPIO14 — LOW = onboard ceramic antenna
#endif

#ifdef KYBOS_REV_A
// rev A face pins (ruled & final; all LEDs active-low sink)
const int LED_ROLL0_PIN = 18;    // IO18 — red SW pip: roll result 0 / NO
const int LED_ROLL1_PIN = 19;    // IO19 — emerald NE pip: roll result 1 / YES
const int LED_NW_PIN = 20;       // IO20 — white NW pip: power truth-teller
const int LED_SE_PIN = 21;       // IO21 — white SE pip: link truth-teller
const int CHRG_SENSE_PIN = 22;   // IO22 — TP4056 CHRG, open-drain + 100k pullup (low = charging)
const int STDBY_SENSE_PIN = 23;  // IO23 — TP4056 STDBY, open-drain + 100k pullup (low = full)
#ifdef KYBOS_BENCH_PINS
// the only two rev A pins the XIAO cannot provide — see the profile table above
const int BUTTON_PIN = 17;       // GPIO17 (UART0 RX, undriven) — button to GND, internal pullup
const int VBAT_ADC_PIN = 2;      // GPIO2 / ADC1_CH2 — the only spare ADC1 pad on the XIAO
#else
const int BUTTON_PIN = 2;        // IO2 — collapse button, active low, ext. 10k pullup + RC
const int VBAT_ADC_PIN = 6;      // IO6 / ADC1_CH6 — battery voltage, VBAT/2
                                 // (1M/1M divider + 100 nF on the cell node:
                                 // reads even with the rocker off, 2.1 uA standing)
#endif
#endif

const bool BLE_ON_BOOT = false;  // flip to true for plug-and-play BLE (radio on from boot)
const char *BLE_NAME = "Kybos QREG";
#define SVC_UUID  "51b10001-8e4e-4b8a-9e0b-2a1d3c6f9d42"
#define DATA_UUID "51b10002-8e4e-4b8a-9e0b-2a1d3c6f9d42"
#define CTRL_UUID "51b10003-8e4e-4b8a-9e0b-2a1d3c6f9d42"
#define STAT_UUID "51b10004-8e4e-4b8a-9e0b-2a1d3c6f9d42"

uint32_t sampleHz = 100000;              // rate validated 2026-08-07, self-run NIST-style battery (see
                                         // docs/VALIDATION.md); runtime-selectable, see rate commands
const uint32_t CAL_BLOCK_BITS = 20000;   // output bits per health-check block
const float Z_LIMIT = 2.5f;              // ±2.5σ calibration criterion

// ---- lock-free ring buffer: ISR producer, loop() consumer ----
const int RB_SIZE = 4096;                // power of two; ~1.3 s of output at 100 kHz
volatile uint8_t ringBuf[RB_SIZE];
volatile uint32_t rbHead = 0, rbTail = 0;

// ---- ISR state ----
volatile int8_t vnPrev = -1;             // -1 = no pending bit
volatile uint8_t packByte = 0;
volatile uint8_t packCount = 0;
volatile uint32_t rawOnesA = 0, rawOnesB = 0, rawCount = 0;  // per-channel duty guard
volatile uint32_t outOnes = 0, outCount = 0;      // post-VN+XOR, z-score check
volatile uint32_t droppedBytes = 0;               // ring buffer overruns

#ifdef KYBOS_REV_A
// roll side tap (single-producer/single-consumer flags, one bit at a time):
// loop() sets rollBitReq; the ISR answers by diverting the NEXT conditioned
// output bit into rollBitVal (and NOT packing it), then sets rollBitReady.
volatile bool rollBitReq = false;
volatile bool rollBitReady = false;
volatile uint8_t rollBitVal = 0;
#endif

uint32_t prngState;                      // xorshift32, seeded from esp_random()

hw_timer_t *timer = nullptr;

static inline uint8_t prngBit() {
  prngState ^= prngState << 13;
  prngState ^= prngState >> 17;
  prngState ^= prngState << 5;
  return prngState & 1;
}

void IRAM_ATTR onSample() {
  // direct register read: IRAM-safe and fast (both pins must be < 32);
  // one read so the two channels are sampled at the same instant
  uint32_t in = GPIO.in.val;     // ESP32-C6 register layout
  uint8_t bitA = (uint8_t)((in >> BIT_PIN_A) & 1);
  uint8_t bitB = (uint8_t)((in >> BIT_PIN_B) & 1);
  uint8_t bit = bitA ^ bitB;             // common-mode interference cancels
  rawOnesA += bitA;
  rawOnesB += bitB;
  rawCount++;

  // Von Neumann: consume samples in non-overlapping pairs
  if (vnPrev < 0) {
    vnPrev = bit;
    return;
  }
  uint8_t first = (uint8_t)vnPrev;
  vnPrev = -1;
  if (first == bit) return;              // 00 or 11: discard
  uint8_t out = first ^ prngBit();       // 10 -> 1, 01 -> 0, then XOR whitening

  outOnes += out;
  outCount++;

#ifdef KYBOS_REV_A
  // collapse-button side tap: divert this conditioned bit to the roll instead
  // of the stream. It is counted in the health stats above, never packed,
  // never streamed, never reused. Streaming continues with the next bit.
  if (rollBitReq) {
    rollBitVal = out;
    rollBitReq = false;
    rollBitReady = true;
    return;
  }
#endif

  packByte = (packByte << 1) | out;
  if (++packCount == 8) {
    uint32_t next = (rbHead + 1) & (RB_SIZE - 1);
    if (next != rbTail) {
      ringBuf[rbHead] = packByte;
      rbHead = next;
    } else {
      droppedBytes++;                    // consumer too slow; count, don't block
    }
    packByte = 0;
    packCount = 0;
  }
}

// ---- health state (maintained in loop()) ----
bool healthOK = true;
float lastZ = 0.0f;
float lastYield = 0.0f;                  // VN acceptance: output bits per raw pair
float lastRawDutyA = 0.5f, lastRawDutyB = 0.5f;
uint32_t blocksChecked = 0, blocksFailed = 0;
bool streaming = true;

// ---- BLE state ----
bool bleStarted = false;
bool bleConnected = false;   // polled from the server each loop() pass — the
                             // C6's BLE server callbacks proved unreliable
BLEServer *bleServer = nullptr;
BLECharacteristic *dataChar = nullptr, *statChar = nullptr;
const size_t BLE_PAYLOAD = 180;          // fits a 247-byte negotiated MTU
uint8_t bleBuf[2 + BLE_PAYLOAD];
size_t bleLen = 2;
uint16_t bleSeq = 0;
uint32_t lastBleFlushMs = 0;

#ifdef KYBOS_REV_A
// ---- UI state (rev A face) ----

// All five pips run on LEDC PWM, 8-bit duty at 5 kHz, active-low (duty is
// inverted at the write). Brightness is always expressed 0..255 "logical" and
// scaled per pip below.
const uint32_t PIP_PWM_HZ = 5000;
const uint8_t PIP_PWM_RES = 8;           // duty 0..255

// Per-pip brightness calibration — the LEDs differ in mcd and light-guide
// length, so each pip gets a 0..255 scale applied to every write (255 = full
// drive). DEFAULTS ARE FIRST-BUILD GUESSES: tune on the first assembled board
// by eye — bring all five up together (e.g. temporarily write 255 to each in
// setup()) and trim until the face reads uniform at arm's length. Whites are
// usually the offenders (start low); red tends to run hot for its mcd rating.
uint8_t PIP_SCALE_STATUS = 180;          // blue center
uint8_t PIP_SCALE_ROLL0 = 140;           // red SW
uint8_t PIP_SCALE_ROLL1 = 200;           // emerald NE
uint8_t PIP_SCALE_NW = 90;               // white NW
uint8_t PIP_SCALE_SE = 90;               // white SE

// roll state machine
enum RollState : uint8_t { ROLL_IDLE, ROLL_ROLLING, ROLL_HOLD, ROLL_FADE };
RollState rollState = ROLL_IDLE;
uint32_t rollT0 = 0;                     // entry time of the current state
uint32_t rollNextFrameMs = 0;
bool rollVerdictRequested = false;
uint8_t rollVerdict = 0;
uint32_t rollsDone = 0;                  // exposed in status JSON
int8_t lastRollResult = -1;              // -1 until the first roll
const uint32_t ROLL_MS = 1000;           // flicker duration
const uint32_t ROLL_HOLD_MS = 6000;      // verdict hold
const uint32_t ROLL_FADE_MS = 1200;      // verdict fade-out

// button (active-low, external 10k pullup + RC; ~20 ms firmware debounce)
const uint32_t BTN_DEBOUNCE_MS = 20;
const uint32_t BTN_PAIR_MS = 3000;       // long-press: BLE pairing
bool btnLastRaw = false;
uint32_t btnRawChangeMs = 0;
bool btnStablePressed = false;
uint32_t btnPressStartMs = 0;
bool btnPairingFired = false;
uint32_t seBlinkUntilMs = 0;             // SE pip pairing-feedback window

// STATUS breathing: LEDC hardware fades scheduled back-to-back through a
// waypoint cycle. Asymmetric exhale: rise in 0.30 of the period (two
// segments), fall in 0.70 (four geometric segments — reads as a decaying
// exhale). Trough is ~8% duty: never fully off while powered.
// Core 3.x LEDC has no safe mid-fade cancel, so segments are kept short and
// state changes (roll hold / health alarm) take effect at the next segment
// boundary — worst case ~0.7 s at the idle period, then a 200 ms settle.
const uint8_t STATUS_TROUGH_B = 20;      // ~8% of full scale
const uint8_t STATUS_CYCLE_B[6] = {71, 255, 135, 71, 38, STATUS_TROUGH_B};
const uint16_t STATUS_CYCLE_PM[6] = {150, 150, 175, 175, 175, 175};  // per-mille of period
int8_t statusSeg = -1;                   // -1 = start of cycle (rise next)
uint32_t statusSegEndMs = 0;             // when the in-flight fade lands
uint8_t statusCurB = STATUS_TROUGH_B;    // brightness the last fade targeted
bool statusParked = false;               // held at trough during a roll
bool statusAlarm = false;                // solid full-bright while unhealthy

// power pip (NW): TP4056 senses + VBAT ADC.
//
// The TP4056's two open-drain status pins are mutually exclusive BY
// CONSTRUCTION: charging = CHRG low / STDBY hi-Z; terminated = STDBY low /
// CHRG hi-Z; unpowered = both hi-Z. "Both low at once" is therefore not a
// state the chip produces, and testing for it (as this code used to) is a
// test for a ~1 us race between two sequential digitalReads straddling an
// edge. It is kept below only as a WIRING check — both senses read low when
// the 100k pullups are missing or the pins are shorted to GND, which really
// is a fault, and is what the bench guide's jumper-to-GND drill exercises.
//
// The real no-cell signature is ALTERNATION, not simultaneity. With USB in
// and no cell fitted, the charger cycles: it charges the ~10 uF on the BAT
// node to 4.2 V, terminates (STDBY low), the node decays to the 4.05 V
// recharge threshold in ~0.3 s, and it recharges (CHRG low). That is ~3 Hz
// on the product board and 1–5 Hz on a bare bench module (less capacitance
// on that node). Rendered as power states it makes the pip flip between
// "breathing" and "solid" several times a second — erratic, and a lie. The
// VBAT gauge cannot catch it either: the oscillating node reads as a healthy
// full cell. So we detect the cycling directly, by counting sense edges.
enum PowerState : uint8_t { PWR_BATTERY, PWR_CHARGING, PWR_FULL, PWR_FAULT };
PowerState powerState = PWR_BATTERY;
bool usbPresent = false;                 // chrg || stdby — see powerPipUpdate()
uint32_t uiLastMs = 0;                   // 10 ms tick for the truth-teller pips

// no-cell (charger-cycling) detector — TUNING CONSTANTS, with reasoning:
//   One no-cell cycle produces FOUR edges (CHRG falls and rises, STDBY falls
//   and rises). At the slowest rate we expect to see anywhere (1 Hz, bare
//   bench module) that is 8 edges per 2 s window; the product board's ~3 Hz
//   gives 24. Legitimate transitions are one-shot: plugging USB in is at most
//   2 edges, termination is 2, unplugging is at most 2. The worst legitimate
//   burst is a plug-in that terminates immediately (a full cell) = 4 edges,
//   so the test is strictly greater-than 4 and the margin to the slowest
//   fault case is still 2x.
//   The clear delay is longer than one full cycle at the slowest rate (1 s),
//   so the latch cannot drop out between edges of a live oscillation, and
//   short enough that fitting a cell clears the pip while you are still
//   looking at it.
const uint32_t NOCELL_WINDOW_MS = 2000;  // edge-counting window
const uint8_t NOCELL_EDGES_MAX = 4;      // MORE than this in a window = no cell
const uint32_t NOCELL_CLEAR_MS = 3000;   // stable (edge-free) time that unlatches
bool noCellLatched = false;              // latched no-cell fault
bool sensePrevChrg = false, sensePrevStdby = false;
bool senseInit = false;                  // first tick seeds prev without an edge
uint8_t senseEdges = 0;                  // edges seen in the current window
uint32_t senseWindowMs = 0;              // window start
uint32_t senseLastEdgeMs = 0;            // last edge on either sense

// VBAT monitor: one-shot calibrated read every few seconds (the divider's
// 100 nF reservoir makes a plain analogRead fine), median-of-3 against ADC
// pops, x2 for the 1M/1M divider. Li-ion low-battery threshold with
// hysteresis so the pip doesn't flicker at the boundary — TUNING CONSTANTS
// for first build: warn below ~3.5 V under light load; clear at 3.6 V.
const uint32_t VBAT_PERIOD_MS = 3000;    // read cadence
const uint32_t VBAT_LOW_MV = 3500;       // enter low-battery below this
const uint32_t VBAT_CLEAR_MV = 3600;     // leave low-battery above this

// No-cell by over-voltage — rev A bring-up, 2026-08-22. The edge-counting
// detector below assumes that with USB in and no cell fitted the TP4056
// cycles at 1-5 Hz. On the assembled rev A board it does NOT: an unloaded BAT
// node has nothing to discharge it, so the charger terminates once and stays
// there. No edges, no latch — and the board reported power "full" with the NW
// pip solid, claiming a fully charged battery that was not fitted. That is
// exactly the lie the detector exists to prevent.
// The unloaded node instead floats toward VIN and measures 5.2 V. No lithium
// cell can exceed ~4.25 V (the TP4056 terminates at 4.2 V +/-1.5%), so a
// POWERED charger reporting a BAT node above this threshold means no cell —
// or a charger fault, which also deserves the fault pip. Gated on usbPresent
// so it cannot fire on bench hardware, where the ADC pin has no divider and
// floats.
const uint32_t VBAT_NOCELL_MV = 4350;    // above any possible cell voltage
uint32_t vbatNextMs = 0;                 // 0 = read on the first UI tick
uint32_t vbatMv = 0;                     // last filtered reading (battery mV)
bool vbatLow = false;                    // hysteretic low-battery flag

// active-low write with per-pip scaling
static inline void pipWrite(int pin, uint8_t scale, uint8_t b) {
  ledcWrite(pin, 255 - ((uint32_t)b * scale) / 255);
}

// inverted LEDC duty for a logical STATUS brightness (for hardware fades)
static inline uint32_t statusInvDuty(uint8_t b) {
  return 255 - ((uint32_t)b * PIP_SCALE_STATUS) / 255;
}

static inline const char *powerName() {
  switch (powerState) {
    case PWR_CHARGING: return "charging";
    case PWR_FULL: return "full";
    case PWR_FAULT: return "fault";
    default: return "battery";
  }
}
#endif  // KYBOS_REV_A

#ifdef KYBOS_REV_A
// rev A carries five extra fields; worst case is ~275 chars with every field
// at max width, and 384 keeps headroom for the next additive one. (The plain
// build keeps its original 320 so that profile is untouched.)
char statusBuf[384];
#else
char statusBuf[320];
#endif

void buildStatus() {
  int n = snprintf(statusBuf, sizeof(statusBuf),
           "{\"raw_duty_a\":%.4f,\"raw_duty_b\":%.4f,\"z\":%.3f,\"vn_yield\":%.3f,"
           "\"healthy\":%s,\"blocks\":%lu,\"failed\":%lu,"
           "\"dropped_bytes\":%lu,\"sample_hz\":%lu,\"ble\":\"%s\"",
           lastRawDutyA, lastRawDutyB, lastZ, lastYield,
           healthOK ? "true" : "false",
           (unsigned long)blocksChecked, (unsigned long)blocksFailed,
           (unsigned long)droppedBytes, (unsigned long)sampleHz,
           !bleStarted ? "off" : (bleConnected ? "connected" : "advertising"));
  if (n < 0 || n >= (int)sizeof(statusBuf)) n = (int)sizeof(statusBuf) - 1;
#ifdef KYBOS_REV_A
  // additive fields only — host/capture.py parses the JSON generically, so
  // the schema stays backward compatible. rolls lets a formal capture verify
  // that no roll touched the session (rolls must not change mid-capture).
  n += snprintf(statusBuf + n, sizeof(statusBuf) - n,
                ",\"rolls\":%lu,\"last_roll\":%d,\"power\":\"%s\",\"vbat\":%.1f"
                ",\"usb\":%s",
                (unsigned long)rollsDone, (int)lastRollResult, powerName(),
                (double)vbatMv / 1000.0, usbPresent ? "true" : "false");
  if (n < 0 || n >= (int)sizeof(statusBuf)) n = (int)sizeof(statusBuf) - 1;
#endif
  snprintf(statusBuf + n, sizeof(statusBuf) - n, "}");
  if (statChar != nullptr) statChar->setValue((uint8_t *)statusBuf, strlen(statusBuf));
}

void startTimer() {
  // ESP32-C6 needs arduino-esp32 core 3.x, which uses this timer API
  timer = timerBegin(1000000);                  // 1 MHz tick base
  timerAttachInterrupt(timer, &onSample);
  timerAlarm(timer, 1000000 / sampleHz, true, 0);
}

void resetPipeline() {
  noInterrupts();
  vnPrev = -1;
  packByte = 0;
  packCount = 0;
  rbTail = rbHead;
  rawOnesA = rawOnesB = rawCount = 0;
  outOnes = outCount = 0;
  interrupts();
  bleLen = 2;                            // drop any half-filled BLE frame too
}

void setSampleRate(uint32_t hz) {
  timerEnd(timer);
  sampleHz = hz;
  resetPipeline();
  startTimer();
}

void bleFlush() {
  if (bleLen <= 2 || !bleConnected || dataChar == nullptr) {
    bleLen = 2;
    return;
  }
  bleBuf[0] = bleSeq & 0xFF;
  bleBuf[1] = bleSeq >> 8;
  dataChar->setValue(bleBuf, bleLen);
  dataChar->notify();
  bleSeq++;
  bleLen = 2;
  lastBleFlushMs = millis();
}

void handleCommand(char c);              // fwd decl (CtrlCB uses it)

class CtrlCB : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic *ch) override {
    String v = ch->getValue();
    for (size_t i = 0; i < v.length(); i++) handleCommand(v[i]);
  }
};

void startBLE() {
  if (bleStarted) return;
  BLEDevice::init(BLE_NAME);
  BLEDevice::setMTU(247);
  bleServer = BLEDevice::createServer();
  BLEService *svc = bleServer->createService(SVC_UUID);
  dataChar = svc->createCharacteristic(DATA_UUID, BLECharacteristic::PROPERTY_NOTIFY);
  dataChar->addDescriptor(new BLE2902());
  BLECharacteristic *ctrl = svc->createCharacteristic(
      CTRL_UUID, BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_WRITE_NR);
  ctrl->setCallbacks(new CtrlCB());
  statChar = svc->createCharacteristic(STAT_UUID, BLECharacteristic::PROPERTY_READ);
  svc->start();
  BLEAdvertising *adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(SVC_UUID);
  adv->setScanResponse(true);
  adv->start();
  bleStarted = true;
  buildStatus();
}

void handleCommand(char c) {
  switch (c) {
    case 's': streaming = false; buildStatus();
              Serial.printf("\n%s\n", statusBuf); break;
    case 'r': streaming = true; break;
    case 'w': startBLE(); break;
    case '2': setSampleRate(20000); break;
    case '4': setSampleRate(40000); break;
    case '6': setSampleRate(60000); break;
    case '8': setSampleRate(80000); break;
    case '0': setSampleRate(100000); break;
  }
}

#ifdef KYBOS_REV_A
// ---- UI: collapse button, roll theater, breathing, truth-tellers ----

// SE = link truth-teller input: USB host has the port open and streaming is
// on, or a BLE central is connected.
static inline bool linkActive() {
  return bleConnected || ((bool)Serial && streaming);
}

// show a roll frame: bit 0 = red only, bit 1 = emerald only, -1 = both off
void rollShow(int bit) {
  pipWrite(LED_ROLL0_PIN, PIP_SCALE_ROLL0, bit == 0 ? 255 : 0);
  pipWrite(LED_ROLL1_PIN, PIP_SCALE_ROLL1, bit == 1 ? 255 : 0);
}

void rollStart(uint32_t now) {
  rollState = ROLL_ROLLING;
  rollT0 = now;
  rollNextFrameMs = now;
  rollVerdictRequested = false;
  rollBitReady = false;                  // discard any stale tapped bit
  rollBitReq = true;                     // prime the side tap for frame 1
}

void rollUpdate(uint32_t now) {
  switch (rollState) {
    case ROLL_IDLE:
      break;

    case ROLL_ROLLING: {
      uint32_t e = now - rollT0;
      if (e < ROLL_MS) {
        // flicker: each frame shows one freshly tapped conditioned bit;
        // frame period ramps 25 -> 125 ms (40 -> 8 Hz) across the second
        if (now >= rollNextFrameMs && rollBitReady) {
          uint8_t b = rollBitVal;
          rollBitReady = false;
          rollBitReq = true;             // tap the next bit for the next frame
          rollShow(b);
          rollNextFrameMs = now + 25 + (100 * e) / ROLL_MS;
        }
      } else {
        // verdict: one conditioned bit drawn AT T0 + 1.0 s (any bit tapped
        // earlier for a frame that never displayed is discarded, not reused)
        if (!rollVerdictRequested) {
          rollBitReady = false;
          rollBitReq = true;
          rollVerdictRequested = true;
        }
        if (rollBitReady) {              // arrives within ~4 VN pairs (<1 ms)
          rollVerdict = rollBitVal;
          rollBitReady = false;
          lastRollResult = (int8_t)rollVerdict;
          rollsDone++;
          rollShow(rollVerdict);
          rollState = ROLL_HOLD;
          rollT0 = now;
          buildStatus();                 // expose the result on STAT/status
        }
      }
      break;
    }

    case ROLL_HOLD:
      if (now - rollT0 >= ROLL_HOLD_MS) {
        rollState = ROLL_FADE;
        rollT0 = now;
      }
      break;

    case ROLL_FADE: {
      uint32_t e = now - rollT0;
      if (e >= ROLL_FADE_MS) {
        rollShow(-1);
        rollState = ROLL_IDLE;           // breathing resumes from here
      } else {
        uint8_t b = 255 - (uint8_t)((255 * e) / ROLL_FADE_MS);
        if (rollVerdict == 0) {
          pipWrite(LED_ROLL0_PIN, PIP_SCALE_ROLL0, b);
        } else {
          pipWrite(LED_ROLL1_PIN, PIP_SCALE_ROLL1, b);
        }
      }
      break;
    }
  }
}

void buttonUpdate(uint32_t now) {
  bool raw = digitalRead(BUTTON_PIN) == LOW;
  if (raw != btnLastRaw) {
    btnLastRaw = raw;
    btnRawChangeMs = now;
  }
  if (now - btnRawChangeMs >= BTN_DEBOUNCE_MS && raw != btnStablePressed) {
    btnStablePressed = raw;
    if (raw) {                           // debounced press edge
      btnPressStartMs = now;
      btnPairingFired = false;
      // instant roll, no hold gate (R8 owner-locked). A press during an
      // active ROLLING is ignored ("a measurement in progress can't be
      // re-asked"); during HOLD/FADE it starts a fresh roll. The 3 s
      // long-press fires pairing IN ADDITION to this roll — the only way to
      // have both an instant press and a long-press on one button.
      if (rollState != ROLL_ROLLING) rollStart(now);
    }
  }
  if (btnStablePressed && !btnPairingFired && now - btnPressStartMs >= BTN_PAIR_MS) {
    btnPairingFired = true;              // once per press
    if (!bleStarted) startBLE();         // same one-way semantics as 'w'
    else BLEDevice::startAdvertising();  // already up: make discoverable again
    seBlinkUntilMs = now + 2000;         // SE white blinks feedback
  }
}

void statusBreathe(uint32_t now) {
  if ((int32_t)(now - statusSegEndMs) < 0) return;   // let the in-flight fade land

  // health alarm outranks everything: solid full-bright (matches the bench
  // "LED lit = alarm" semantics; never halts streaming)
  if (!healthOK) {
    if (!statusAlarm) {
      ledcWrite(LED_PIN, statusInvDuty(255));
      statusCurB = 255;
      statusSeg = -1;
      statusAlarm = true;
    }
    return;
  }
  statusAlarm = false;

  // roll in progress (any phase): hold the breath — settle to the trough and
  // freeze dim until the verdict fade completes
  if (rollState != ROLL_IDLE) {
    if (!statusParked) {
      ledcFade(LED_PIN, statusInvDuty(statusCurB), statusInvDuty(STATUS_TROUGH_B), 200);
      statusCurB = STATUS_TROUGH_B;
      statusSegEndMs = now + 200;
      statusSeg = -1;
      statusParked = true;
    }
    return;
  }
  statusParked = false;

  // schedule the next hardware-fade segment of the breathing cycle
  uint32_t period = linkActive() ? 2000 : 4000;      // streaming vs idle
  int8_t seg = (statusSeg < 0 || statusSeg >= 5) ? 0 : (int8_t)(statusSeg + 1);
  uint32_t dur = ((uint32_t)STATUS_CYCLE_PM[seg] * period) / 1000;
  ledcFade(LED_PIN, statusInvDuty(statusCurB), statusInvDuty(STATUS_CYCLE_B[seg]), (int)dur);
  statusCurB = STATUS_CYCLE_B[seg];
  statusSeg = seg;
  statusSegEndMs = now + dur;
}

void vbatUpdate(uint32_t now) {
  if (vbatNextMs != 0 && (int32_t)(now - vbatNextMs) < 0) return;
  vbatNextMs = now + VBAT_PERIOD_MS;
  // median of 3 calibrated reads (each ~100 us; negligible against the ring
  // buffer's ~1.3 s of slack), then x2 for the VBAT/2 divider
  uint32_t a = analogReadMilliVolts(VBAT_ADC_PIN);
  uint32_t b = analogReadMilliVolts(VBAT_ADC_PIN);
  uint32_t c = analogReadMilliVolts(VBAT_ADC_PIN);
  uint32_t lo = min(a, b), hi = max(a, b);
  uint32_t med = max(lo, min(hi, c));
  vbatMv = med * 2;
  if (vbatLow) {
    if (vbatMv > VBAT_CLEAR_MV) vbatLow = false;
  } else {
    if (vbatMv < VBAT_LOW_MV) vbatLow = true;
  }
}

void powerPipUpdate(uint32_t now) {
  bool chrg = digitalRead(CHRG_SENSE_PIN) == LOW;    // open-drain: low = active
  bool stdby = digitalRead(STDBY_SENSE_PIN) == LOW;

  // Exact USB-attached indicator: an unpowered TP4056 cannot pull either
  // open-drain pin low, so either one being low means VBUS is in. The board
  // has no other VBUS sense, so this is the hook for any USB-attached policy.
  usbPresent = chrg || stdby;

  // transition-rate no-cell detector (see the constants above)
  if (!senseInit) {
    sensePrevChrg = chrg;
    sensePrevStdby = stdby;
    senseWindowMs = senseLastEdgeMs = now;
    senseInit = true;
  }
  if (chrg != sensePrevChrg) { sensePrevChrg = chrg; senseEdges++; senseLastEdgeMs = now; }
  if (stdby != sensePrevStdby) { sensePrevStdby = stdby; senseEdges++; senseLastEdgeMs = now; }
  if ((uint32_t)(now - senseWindowMs) >= NOCELL_WINDOW_MS) {
    if (senseEdges > NOCELL_EDGES_MAX) noCellLatched = true;
    senseEdges = 0;
    senseWindowMs = now;
  }
  if (noCellLatched && (uint32_t)(now - senseLastEdgeMs) >= NOCELL_CLEAR_MS) {
    noCellLatched = false;                // settled into a real state again
    senseEdges = 0;
    senseWindowMs = now;
  }

  // FAULT = charger cycling with no cell fitted, or both senses pulled low
  // (missing pullups / short to GND — not a state the TP4056 can produce).
  // A powered charger reporting a BAT node above any possible cell voltage:
  // no cell fitted, or a charger fault. See VBAT_NOCELL_MV. vbatUpdate() runs
  // before this in loop(), so vbatMv is this tick's reading.
  bool noCellVoltage = usbPresent && vbatMv > VBAT_NOCELL_MV;

  powerState = (noCellLatched || noCellVoltage || (chrg && stdby)) ? PWR_FAULT
             : chrg ? PWR_CHARGING
             : stdby ? PWR_FULL
             : PWR_BATTERY;
  uint8_t b = 0;
  switch (powerState) {
    case PWR_CHARGING: {                 // slow software breath, 3 s triangle
      uint32_t ph = now % 3000;
      b = (uint8_t)(ph < 1500 ? (255 * ph) / 1500 : 255 - (255 * (ph - 1500)) / 1500);
      break;
    }
    case PWR_FULL: b = 255; break;       // charge complete and plugged: solid
    case PWR_FAULT: b = ((now / 100) & 1) ? 255 : 0; break;   // fast 5 Hz blink
    default:                             // on battery: dark, unless running low
      b = (vbatLow && (now % 2000) < 500) ? 255 : 0;   // slow 0.5 Hz blink
      break;
  }
  pipWrite(LED_NW_PIN, PIP_SCALE_NW, b);
}

void linkPipUpdate(uint32_t now) {
  uint8_t b;
  if ((int32_t)(now - seBlinkUntilMs) < 0) {
    b = ((now / 100) & 1) ? 255 : 0;     // pairing feedback: fast blink
  } else if (linkActive()) {
    b = 255;                             // linked: solid
  } else if (bleStarted) {
    b = (now % 2000) < 150 ? 255 : 0;    // advertising, nobody home: short wink
  } else {
    b = 0;
  }
  pipWrite(LED_SE_PIN, PIP_SCALE_SE, b);
}
#endif  // KYBOS_REV_A

void checkHealth() {
  // snapshot & reset counters (ISR-safe enough: 32-bit reads, brief pause)
  noInterrupts();
  uint32_t roA = rawOnesA, roB = rawOnesB, rc = rawCount;
  uint32_t oo = outOnes, oc = outCount;
  rawOnesA = rawOnesB = rawCount = 0;
  outOnes = outCount = 0;
  interrupts();

  if (rc == 0 || oc == 0) return;

  lastRawDutyA = (float)roA / (float)rc;
  lastRawDutyB = (float)roB / (float)rc;
  lastZ = ((float)oo - (float)oc / 2.0f) / sqrtf((float)oc / 4.0f);
  lastYield = 2.0f * (float)oc / (float)rc;   // accepted bits per VN pair
  blocksChecked++;

  // BOTH channels must be alive: a stuck one silently disables the XOR defense
  bool dutyOK = lastRawDutyA > 0.02f && lastRawDutyA < 0.98f &&
                lastRawDutyB > 0.02f && lastRawDutyB < 0.98f;
  bool zOK = fabsf(lastZ) < Z_LIMIT;
  healthOK = dutyOK && zOK;
  if (!healthOK) blocksFailed++;
#ifdef KYBOS_BENCH
  digitalWrite(LED_PIN, healthOK ? HIGH : LOW);   // active-low LED: lit = alarm
#endif
  // rev A: statusBreathe() renders the alarm (STATUS solid full-bright)
  buildStatus();
}

void setup() {
  pinMode(BIT_PIN_A, INPUT);
  pinMode(BIT_PIN_B, INPUT);
#ifdef KYBOS_PRODUCT_BOARD
  pinMode(HV_EN_PIN, OUTPUT);
  digitalWrite(HV_EN_PIN, HIGH);   // analog HV rail on by default
#else
  // XIAO bench hardware: keep the RF switch enabled on the ceramic antenna.
  // NEVER drive GPIO3 high here — that is HV_EN on the product board only.
  pinMode(RF_SW_EN_PIN, OUTPUT);
  digitalWrite(RF_SW_EN_PIN, LOW);     // enable the FM8625H RF switch
  pinMode(RF_SW_ANT_PIN, OUTPUT);
  digitalWrite(RF_SW_ANT_PIN, LOW);    // onboard ceramic antenna
#endif
#ifdef KYBOS_REV_A
#ifdef KYBOS_BENCH_PINS
  pinMode(BUTTON_PIN, INPUT_PULLUP);   // bench: no external pullup/RC, wire button to GND
  // bench: no external 100k pullups. Unwired, the internal ones read both
  // senses high -> PWR_BATTERY, no false FAULT blink. Wired to a real TP4056
  // module's CHRG/STDBY pads, the internal ~45k pullup is a fine load for the
  // open-drain outputs, so the no-cell detector works on the bench too.
  pinMode(CHRG_SENSE_PIN, INPUT_PULLUP);
  pinMode(STDBY_SENSE_PIN, INPUT_PULLUP);
#else
  pinMode(BUTTON_PIN, INPUT);        // external 10k pullup + RC
  pinMode(CHRG_SENSE_PIN, INPUT);    // external 100k pullups on both senses
  pinMode(STDBY_SENSE_PIN, INPUT);
#endif
  analogReadResolution(12);          // VBAT ADC; default 12 dB attenuation
                                     // covers VBAT/2 <= ~2.15 V with margin
  ledcAttach(LED_PIN, PIP_PWM_HZ, PIP_PWM_RES);
  ledcAttach(LED_ROLL0_PIN, PIP_PWM_HZ, PIP_PWM_RES);
  ledcAttach(LED_ROLL1_PIN, PIP_PWM_HZ, PIP_PWM_RES);
  ledcAttach(LED_NW_PIN, PIP_PWM_HZ, PIP_PWM_RES);
  ledcAttach(LED_SE_PIN, PIP_PWM_HZ, PIP_PWM_RES);
  ledcWrite(LED_PIN, 255);           // all off (active low) until the UI runs
  ledcWrite(LED_ROLL0_PIN, 255);
  ledcWrite(LED_ROLL1_PIN, 255);
  ledcWrite(LED_NW_PIN, 255);
  ledcWrite(LED_SE_PIN, 255);
#else
  pinMode(LED_PIN, OUTPUT);
#endif
  Serial.begin(115200);
  // never block on USB writes: with no host reading (e.g. BLE-only sessions)
  // a blocked write would crawl the loop and overflow the ring buffer
  Serial.setTxTimeoutMs(0);

  // Seeds the whitening PRNG only — the entropy comes from the avalanche
  // channels. (esp_random() is reduced-quality while the radio is off; fine here.)
  prngState = esp_random();
  if (prngState == 0) prngState = 0xDEADBEEF;   // xorshift must not be zero

  startTimer();
  if (BLE_ON_BOOT) startBLE();

  // warm-up: startup calibration, discard the first second
  delay(1000);
  resetPipeline();
}

void loop() {
  // host commands
  while (Serial.available()) handleCommand(Serial.read());

  // poll the real connection state (server callbacks don't fire reliably here)
  if (bleStarted) {
    bool nowConnected = bleServer->getConnectedCount() > 0;
    if (nowConnected != bleConnected) {
      bleConnected = nowConnected;
      bleLen = 2;                        // drop any half-frame across the edge
      if (!nowConnected) BLEDevice::startAdvertising();   // stay discoverable
      buildStatus();
    }
  }

  // drain ring buffer to whichever transports are live
  while (rbTail != rbHead) {
    uint8_t b = ringBuf[rbTail];
    rbTail = (rbTail + 1) & (RB_SIZE - 1);
    if (!streaming) continue;
    Serial.write(b);
    if (bleConnected) {
      bleBuf[bleLen++] = b;
      if (bleLen == sizeof(bleBuf)) bleFlush();
    }
  }

  // don't sit on a partial BLE frame at low rates
  if (bleConnected && bleLen > 2 && millis() - lastBleFlushMs > 50) bleFlush();

#ifdef KYBOS_REV_A
  // face UI: never blocks, never touches the sampler or the stream
  uint32_t now = millis();
  buttonUpdate(now);
  rollUpdate(now);
  statusBreathe(now);
  if (now - uiLastMs >= 10) {            // truth-tellers on a 10 ms tick
    uiLastMs = now;
    vbatUpdate(now);                     // internally gated to every 3 s
    powerPipUpdate(now);
    linkPipUpdate(now);
  }
#endif

  // run a health check once per calibration block
  uint32_t oc;
  noInterrupts(); oc = outCount; interrupts();
  if (oc >= CAL_BLOCK_BITS) checkHealth();
}
