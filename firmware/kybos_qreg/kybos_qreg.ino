// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0
// Kybos QREG — dual-channel avalanche random event generator.
//
// Board: Seeed Studio XIAO ESP32-C6.
//   - Arduino IDE: install the "esp32" boards package (3.x), pick "XIAO_ESP32C6"
//   - USB is native (no serial driver needed); macOS port looks like /dev/cu.usbmodem...
//   - Comparator A -> pad D0, comparator B -> pad D1, both pulled up to the 3V3 pin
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
// The onboard LED lights while the health check is failing.

#include "soc/gpio_struct.h"   // the GPIO register block (not auto-included on the C6)
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>

// Raw GPIO numbers so the same firmware runs on the XIAO ESP32-C6 (D0=GPIO0,
// D1=GPIO1, LED_BUILTIN=15) AND the Kybos QREG board (IO0/IO1/IO15) with any
// generic ESP32-C6 board profile — no XIAO-only macros.
const int BIT_PIN_A = 0;         // GPIO0 — channel A comparator (10k pullup to 3V3)
const int BIT_PIN_B = 1;         // GPIO1 — channel B comparator (10k pullup to 3V3)
const int LED_PIN = 15;          // GPIO15 — status LED, ACTIVE LOW (LOW = lit)
const int HV_EN_PIN = 3;         // GPIO3 — QREG only: TPS61040 boost enable (100k pullup;
                                 // XIAO bench build: unconnected, harmless)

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

char statusBuf[256];

void buildStatus() {
  snprintf(statusBuf, sizeof(statusBuf),
           "{\"raw_duty_a\":%.4f,\"raw_duty_b\":%.4f,\"z\":%.3f,\"vn_yield\":%.3f,"
           "\"healthy\":%s,\"blocks\":%lu,\"failed\":%lu,"
           "\"dropped_bytes\":%lu,\"sample_hz\":%lu,\"ble\":\"%s\"}",
           lastRawDutyA, lastRawDutyB, lastZ, lastYield,
           healthOK ? "true" : "false",
           (unsigned long)blocksChecked, (unsigned long)blocksFailed,
           (unsigned long)droppedBytes, (unsigned long)sampleHz,
           !bleStarted ? "off" : (bleConnected ? "connected" : "advertising"));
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
  digitalWrite(LED_PIN, healthOK ? HIGH : LOW);   // active-low LED: lit = alarm
  buildStatus();
}

void setup() {
  pinMode(BIT_PIN_A, INPUT);
  pinMode(BIT_PIN_B, INPUT);
  pinMode(LED_PIN, OUTPUT);
  pinMode(HV_EN_PIN, OUTPUT);
  digitalWrite(HV_EN_PIN, HIGH);   // analog HV rail on by default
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

  // run a health check once per calibration block
  uint32_t oc;
  noInterrupts(); oc = outCount; interrupts();
  if (oc >= CAL_BLOCK_BITS) checkHealth();
}
