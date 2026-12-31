<!--
SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
SPDX-License-Identifier: CC-BY-4.0
-->

# Firmware platform notes — Arduino, ESP-IDF, and Zig

Research note, 2026-08-15. Not a plan; a record of what was looked at and what
was concluded, so the question doesn't have to be re-researched from zero.

> **SUPERSEDED.** The conclusion below was reversed: the ESP-IDF firmware
> became the product firmware and `firmware/kybos_qreg/` was deleted on
> 2026-09-05. Both builds existed side by side for ten days, both compiled,
> both flashed, and nothing said which was live — a board was flashed with
> the wrong one. The live firmware is `firmware/kybos_qreg_idf/`, built with
> `just build` and `just flash`. This file is kept as the record of why the
> port was considered, not as guidance.

**Conclusion at the time: keep the Arduino build for rev A. Revisit only if
Arduino becomes the actual constraint.** Details and reasoning below.

## Where the firmware sits today

`firmware/kybos_qreg/kybos_qreg.ino` (935 lines) is an Arduino sketch built
against the esp32 Arduino core 3.x. That core is itself a library layered on
ESP-IDF: `ledcWrite()` wraps IDF's `ledc_set_duty()`, `Serial` wraps the USB
serial driver, `BLEDevice` is a C++ class over Bluedroid. The firmware already
runs on ESP-IDF — it just talks to it through Arduino, and drops to raw IDF in
one place already (`GPIO.in.val` via `soc/gpio_struct.h` in the ISR).

## State of Zig on the ESP32 (August 2026)

- **[kassane/zig-esp-idf-sample](https://github.com/kassane/zig-esp-idf-sample)**
  is the only serious option. Active (last push 2026-08-13, "Updated to Zig
  v0.17.0-dev"), ~276 stars, self-labelled **experimental**, effectively one
  maintainer. CMake stays in charge; `idf.py` invokes `zig build`, which emits
  an object file linked into the `main` component.
- **The C6 is the good case**: RISC-V works with *upstream* Zig
  (`-Dtarget=riscv32-freestanding-none -Dcpu=generic_rv32+m+a+c+zicsr+zifencei`).
  Only Xtensa (classic ESP32/S2/S3) needs the Espressif Zig fork. We would not
  need the fork.
- Ships hand-written bindings in `imports/` for `gpio`, `ledc`, `timer`,
  `uart`, `spi`, `nvs`, `rtos`, `bluetooth` (Bluedroid) and `nimble`, plus a
  `sys` module that is a raw `@cImport` of the whole IDF — anything unwrapped
  is still reachable. There is a `main/examples/ble-gatt-server.zig` (334
  lines) that is structurally what `startBLE()` does.
- Needs Zig 0.17.0-dev or master. Stable Zig is still **0.15.1** (Aug 2025), so
  this means pinning a nightly.
- **[MicroZig](https://github.com/ZigEmbeddedGroup/microzig)** has an
  `port/espressif/esp` but it is **ESP32-C3 only**, bare-metal, own HAL, no
  BLE host. Not usable here.
- Espressif officially supports **Rust** (esp-rs) as the alternative language.
  Zig is community-only, no first-party support.

## Two things that are often confused

1. **Using `zig cc` to compile the existing C/C++.** Possible, pointless. The
   firmware stays C++, compiled by a different frontend, and we inherit the
   risk that ESP-IDF is developed and tested against GCC (GCC-specific
   attributes and inline asm in places). All pain, no Zig.
2. **Writing firmware in Zig calling IDF's C API.** The interesting one, and
   the SDK being C is exactly why it works — `@cImport` reads IDF headers
   directly, no glue.

The blocker is not the SDK's language, it is ours: **Zig cannot call C++.**
`BLEDevice`, `BLEServer`, `BLECharacteristic`, `BLE2902`, and
`class CtrlCB : public BLECharacteristicCallbacks` are unreachable from Zig,
full stop. Same for `timerBegin`, `ledcAttach`, `analogReadMilliVolts`,
`Serial`. So a Zig port is not a translation — it is an Arduino→ESP-IDF
rewrite, of which Zig is the last and easiest 20%.

## Port difficulty, function by function

### Trivial (an afternoon, all of it)

| Arduino | ESP-IDF |
|---|---|
| `pinMode` / `digitalRead` / `digitalWrite` | `gpio_config()` once (pin bitmask + pull flags), then `gpio_get_level()` / `gpio_set_level()`. `INPUT_PULLUP` → `.pull_up_en = GPIO_PULLUP_ENABLE` |
| `millis()` | `esp_timer_get_time() / 1000` (µs, int64) |
| `delay()` | `vTaskDelay(pdMS_TO_TICKS(...))` |
| `esp_random()` | unchanged — already IDF |
| `GPIO.in.val` in the ISR | unchanged — already raw IDF |

### Mechanical (a few days)

**Timer + ISR → `gptimer`.** `gptimer_new_timer()` with
`resolution_hz = 1000000` (our 1 MHz tick base), `gptimer_set_alarm_action()`
with `alarm_count = 1000000/sampleHz` and `auto_reload_on_alarm`,
`gptimer_register_event_callbacks()`, `gptimer_enable()`, `gptimer_start()`.
Callback is `bool on_alarm(gptimer_handle_t, const gptimer_alarm_event_data_t*,
void *user_ctx)`, runs in ISR context — `onSample()` transplants nearly
unchanged. ~40 lines replacing our 5-line `startTimer()`. `setSampleRate()`
becomes a live `gptimer_set_alarm_action()`, *cleaner* than the current
teardown/rebuild.

Espressif recommends not going below ~5 µs alarm period. We are at 10 µs at
100 kHz — comfortable, but not by a mile. Same as today.

**LEDC pips → `ledc_*`.** `ledc_timer_config()` (5 kHz, 8-bit) once, then
`ledc_channel_config()` per pip, `ledc_set_duty()` + `ledc_update_duty()`.
The hardware breathing needs `ledc_fade_func_install()` and
`ledc_set_fade_time_and_start()` — what `ledcFade()` wraps. ~60 lines
replacing ~15. Budget bench time to re-confirm fade segment timing, since
`statusBreathe()` schedules segments back-to-back against wall-clock.

**ADC → `adc_oneshot` + calibration.** `analogReadMilliVolts()` does two
things. Natively: `adc_oneshot_new_unit()` / `adc_oneshot_config_channel()`
(12-bit, 12 dB atten) for the read, plus
`adc_cali_create_scheme_curve_fitting()` (the C6's scheme, not line fitting)
and `adc_cali_raw_to_voltage()`. ~40 lines of setup; the median-of-3 logic is
unchanged.

**`Serial` → `usb_serial_jtag` driver.** `usb_serial_jtag_driver_install()`
with TX/RX buffer sizes, then `usb_serial_jtag_write_bytes(buf, len,
ticks_to_wait)` and `usb_serial_jtag_read_bytes()`. `setTxTimeoutMs(0)`
becomes `ticks_to_wait = 0`.

Two improvements available: batching (we currently `Serial.write(b)` one byte
at a time draining the ring buffer; natively we would hand the driver a
contiguous run), and clarity about *why* the TX timeout matters — with no host
reading, the controller does a documented one-time ~50 ms wait when the buffer
fills. That is the thing `setTxTimeoutMs(0)` defends against.

One loss: `if ((bool)Serial)` in `linkActive()`. Arduino's `operator bool()`
reports whether the host has the CDC port open; the IDF driver has no direct
equivalent. Liveness would be inferred from write success or recent commands.
Small design decision, but it changes what the SE "link" pip means.

### The hard parts (weeks — where the risk lives)

**BLE is ~80% of the difficulty.** Our ~90 lines become a NimBLE or Bluedroid
GATT server: with Bluedroid, a static `esp_gatts_attr_db_t` attribute table, a
profile event handler, and a switch over ~20 event types
(`ESP_GATTS_REG_EVT`, `ESP_GATTS_CONNECT_EVT`, `ESP_GATTS_WRITE_EVT`,
`ESP_GATTS_MTU_EVT`…). NimBLE is nicer (declarative service tree) but a
different mental model. 300–400 lines either way, plus `sdkconfig`, plus
re-testing MTU negotiation, notify throughput, the CCCD, and advertising
restart on disconnect.

Three things to preserve deliberately: the 247-byte MTU request, the
sequence-numbered 180-byte frames, and whatever is behind the comment at
`kybos_qreg.ino:288` — *"the C6's BLE server callbacks proved unreliable"*, why
we poll `getConnectedCount()`. Going native would reveal whether that was
Arduino's wrapper or the stack underneath. Unknown until you are in it.

**IRAM discipline.** Today `IRAM_ATTR` plus Arduino's timer setup handles this.
Natively we own it: for safety while flash is written, `CONFIG_GPTIMER_ISR_CACHE_SAFE`
requires the callback **and all context data it touches** to live in internal
RAM — `ringBuf`, `rbHead`/`rbTail`, every counter, `prngState`, `vnPrev`,
`packByte`. In C that is `IRAM_ATTR` + `DRAM_ATTR` placed correctly. The
failure mode is nasty: crash or silent garbage *only* during a flash
operation, so it passes every bench test and bites later.

## C or Zig, if we ever do this

Everything above is identical in both. The delta:

**Zig costs:** build wiring (CMake → `zig build` → object); a nightly Zig pin;
and **macros do not translate** — `IRAM_ATTR`, `DRAM_ATTR`, `pdMS_TO_TICKS`,
`ESP_ERROR_CHECK` are C macros, invisible to `@cImport`. They become
`linksection(".iram1.text")`, `linksection(".dram1")`, small Zig functions.
Doable, but that is precisely the IRAM area where mistakes are expensive, and
we would be hand-rolling the safety net instead of using Espressif's.

**Zig buys:** `comptime` instead of the three-way `#ifdef KYBOS_REV_A` /
`KYBOS_BENCH_PINS` maze — genuinely nicer, and the strongest argument in the
whole discussion. And a more honest ISR↔`loop()` handoff: Zig has no `volatile`
variable qualifier, so `rbHead`/`rbTail`/`rollBitReq` would become explicit
atomics. Today's code is probably fine on a single-core C6; "probably" is doing
real work in that sentence.

## Sizing and recommendation

935 lines of sketch → roughly 1,400–1,600 lines of ESP-IDF C. **2–3 focused
weeks** to working firmware, over half of it BLE. Zig adds ~20% on top, mostly
build plumbing and macro replacements.

Then the real bill: **a full re-run of the NIST-style validation battery**
(`host/validate.py`, see [VALIDATION.md](../../docs/VALIDATION.md)). The 2026-08-07
captures certify the conditioning stack *as implemented in this sketch* —
sample → XOR → Von Neumann → xorshift whitening, plus the collapse-button side
tap's bit accounting. New sampler code means the captures no longer describe
shipped firmware.

Also lost: the three verified `arduino-cli` invocations documented in the
sketch header, and the Arduino IDE path for anyone reproducing our build.
Those become `idf.py` + sdkconfig variants. Production docs change too.

**So: not now.** Nothing here is hard in the sense of requiring cleverness —
it is IDF verbosity plus one meaty BLE rewrite. The reason to decline is that
three weeks and a re-validation buys firmware that does exactly what today's
does.

If it ever becomes worth doing, the sequencing is:

1. **Arduino → ESP-IDF in C.** This is the valuable, language-independent half:
   NimBLE (much lighter than Bluedroid-under-Arduino-BLE), real control of the
   timer ISR, a build that is not `arduino-cli`.
2. **Zig afterwards, optionally** — from IDF-in-C the remaining step is mostly
   mechanical.
3. **Cheap experiment, if curious:** clone `zig-esp-idf-sample`, build
   `ble-gatt-server.zig` for the C6, flash the XIAO, two-day timebox. Answers
   "is this pleasant?" without touching the product.

Triggers that would change the answer: needing BLE behaviour Arduino's wrapper
cannot express, hitting a wall on the callback unreliability noted above,
needing power management the Arduino core hides, or a validation re-run being
required anyway for some other reason (at which point the marginal cost drops
a lot).
