# The ESP-IDF firmware

## Dark server build for Rev B

Use `just build server` to build or `just flash server` with the board
attached locally. Restore the illuminated firmware with `just flash revb`.
The server profile disables all five PCA9955B outputs and clears their
current settings at startup. The shared comparator supply stays on.
The startup lamp test is skipped, and neither self-test nor USB command
`F` can light the face. Expect `face_held: true` in USB status. Check
`healthy` and `ready` there for faults. LED fault masks are untested
in this profile. Sound and BLE behavior are unchanged.

`firmware/kybos_qreg_idf/` is the firmware: native
[ESP-IDF](https://github.com/espressif/esp-idf). It began as a port of an
Arduino sketch (`firmware/kybos_qreg/`), which has since been deleted from the
tree; this document is the record of that port, so it still compares against
the sketch throughout. **Where it says `just flash` builds the Arduino
firmware, that recipe no longer exists** — `just build` / `just flash` now
build this firmware, and the Arduino baseline and rollback steps in §0 and
"Rollback" can only be reproduced from git history (before `f9be858`).

**Status: validated on hardware 2026-08-22 — entropy only.** USB 16/16 and
three of four BLE runs 16/16 on the assembled rev A board, against an Arduino
control captured on the same board the same day; see
[`VALIDATION.md`](VALIDATION.md), "Native ESP-IDF firmware". Stream purity
verified clean on every capture.

**Not yet covered:** the rev A face has not been checked by eye against this
build (roll-pip darkness, roll-on-release — [section 6](#6-the-rev-a-face)),
and nothing has been captured on battery through the boost.

## Why a second firmware

Three things the Arduino build could not give us, in the order they matter:

1. **A toolchain that is part of the repository.** The Arduino build depends on
   whatever `arduino-cli` and `esp32` core version happens to be installed on
   the machine; `just doctor` can check that they exist but not that they are
   the ones the validation captures were taken with. The IDF build runs inside
   `espressif/idf:release-v5.5`, pinned in the `Justfile`, so a bare clone on
   any machine produces the same binary. For an open-hardware instrument whose
   claim rests on a reproducible bit stream, that is not a nicety.
2. **No log can enter the entropy stream.** The console is on UART0 (GPIO16 TX,
   unused in every profile). The USB Serial/JTAG peripheral carries conditioned
   bytes and status replies, and nothing else — not a boot banner, not a
   warning, not a stack trace. Under the Arduino core, anything that called
   `log_e()` shared the CDC with the capture.

   This takes **two** config lines, not one. Setting only
   `CONFIG_ESP_CONSOLE_UART_DEFAULT` is a trap: on any chip with a USB
   Serial/JTAG peripheral, IDF's *secondary* console choice defaults to that
   peripheral, so logs go out both ports — and the secondary path writes
   straight to the FIFO with LL calls while `usb_serial_jtag_write_bytes()`
   feeds the same FIFO from the driver, so the two interleave arbitrarily.
   `CONFIG_ESP_CONSOLE_SECONDARY_NONE=y` is what actually closes it. Verify
   after any config change:

   ```sh
   grep ESP_CONSOLE_SECONDARY firmware/kybos_qreg_idf/build/reva/config/sdkconfig
   ```

   Note also that `sdkconfig.defaults` is only consulted when `sdkconfig` does
   not exist, so a stale `sdkconfig` silently masks a defaults change.
   `just idf-check` deletes both.
3. **Configuration that is reviewable.** `sdkconfig.defaults` states, with
   reasons, every decision that used to be a hidden default of the Arduino
   core: tick rate, ISR IRAM safety, BLE role, MTU, printf formatting.

Secondarily, the BLE stack is now NimBLE rather than Bluedroid. The Arduino
build could not trust `BLEServerCallbacks` on the C6 and polled
`getConnectedCount()` from `loop()` every pass; here the connection state comes
from the GAP event handler and nothing polls. Notifications are also gated on
the central having actually subscribed, so no frame is sent into the void.

## Building

```sh
just build                  # rev B product board (default)
just build reva             # rev A product board
just build bench            # plain XIAO bench, no face
just build benchpins        # rev A features on XIAO hardware
just idf-check              # all four, from scratch — the gate
just flash [profile]        # build, then flash from the host
just idf-size [profile]     # per-component flash breakdown
just idf-menuconfig [profile]
```

Builds happen in the container; **flashing happens on the host**. macOS cannot
pass a USB device into a container, and the usual workaround — running
`esp_rfc2217_server` on the host and pointing `idf.py --port rfc2217://...` at
it — adds a daemon you must remember to start for no benefit here. `just
flash` calls `esptool` directly on the host with the `@flash_args` file
that `idf.py` writes, which is the same flash layout by construction.

Profiles are compile definitions, so each gets its own build directory
(`build/revb`, `build/reva`, `build/bench`, `build/benchpins`) and they never collide.

## Layout

| File | What lives there |
|---|---|
| `main/kybos_sampler.c` | The timer ISR, the ring buffer, XOR + Von Neumann (+ PRNG whitening, except on rev B), the health block. **The part that must not drift.** |
| `main/kybos_ble.c` | NimBLE GATT server: service, DATA/CTRL/STAT characteristics, advertising. |
| `main/kybos_hv.c` | The avalanche rail: rev A boost enable, rev B charge pump clock. |
| `main/kybos_pips_*.c` | The five pips: LEDC PWM on rev A, PCA9955B over I²C on rev B. |
| `main/kybos_piezo.c` | rev B sounder, silent during acquisition. |
| `main/kybos_ui.c` | The face: collapse button, roll state machine, breathing, power/link truth-tellers. Compiled out on `bench`. |
| `main/kybos_qreg.c` | `app_main`, the drain loop, both transports, status JSON, command handling. |
| `main/kybos_pins.h` | Board profiles and the pin map. |
| `sdkconfig.defaults` | Every non-default config decision, with its reason. |

The sketch is one 935-line file; this is five modules with explicit interfaces.
The split is not cosmetic — it is what lets the side tap between the sampler and
the roll UI be a three-function contract (`kybos_tap_request` /
`kybos_tap_take` / `kybos_tap_discard`) instead of four shared `volatile`s.

## Platform mapping

| Arduino | ESP-IDF |
|---|---|
| `timerBegin` / `timerAttachInterrupt` / `timerAlarm` | `gptimer`, IRAM-safe ISR |
| `pinMode` / `digitalRead` / `digitalWrite` | `driver/gpio` (the ISR still reads `GPIO.in` directly) |
| `ledcAttach` / `ledcWrite` | `driver/ledc`, `ledc_set_duty` + `ledc_update_duty` |
| `ledcFade` | `ledc_set_fade_with_time` + `ledc_fade_start(LEDC_FADE_NO_WAIT)` |
| `analogReadMilliVolts` | `adc_oneshot` + `adc_cali` (curve fitting) |
| `Serial` (USB CDC On Boot) | `driver/usb_serial_jtag` |
| `BLEDevice` / `BLECharacteristic` (Bluedroid) | NimBLE |
| `millis()` | `esp_timer_get_time() / 1000` |
| `noInterrupts()` / `interrupts()` | `portENTER_CRITICAL` / `portEXIT_CRITICAL` |
| `loop()` | the `for(;;)` in `app_main`, yielding one 1 ms tick per pass |

A note on USB, because it is the single most common mistake made about this
chip: **the ESP32-C6 has no USB-OTG controller.** What the Arduino core calls
"USB CDC On Boot" on a C6 is the USB Serial/JTAG peripheral, not TinyUSB. There
is no CDC descriptor to author and no TinyUSB component in this build.

## Behavioural deltas

Everything the host sees is unchanged: same UUIDs, same
`[seq_lo, seq_hi, payload...]` BLE frames, same one-byte commands, same status
JSON schema and field order. Inside the firmware, these differ:

- **BLE notifications are gated on subscription.** Bluedroid plus a `BLE2902`
  descriptor let `notify()` fire regardless; NimBLE only notifies once the
  central has written the CCCD. `host/capture.py` subscribes before it expects
  data, so this is invisible to it — but a hand-rolled client that reads
  without subscribing will now correctly get nothing.
- **Connection state is event-driven**, not polled once per drain pass. It
  updates within the GAP callback rather than up to one loop later.
- **USB writes are batched** up to 256 bytes per call instead of one byte per
  `Serial.write`. Same bytes, same order, fewer syscalls.
- **The console moved to UART0.** `s` still answers on USB — that reply is
  written to the USB peripheral directly rather than through `printf`, which
  goes to UART0 along with every `ESP_LOG` line.
- **GPIO3/GPIO14 are set explicitly on the bench profiles.** The Arduino build
  inherited this from the XIAO variant's `initVariant()`; under IDF there is no
  variant, so `board_init()` drives the FM8625H RF switch enable low and
  selects the ceramic antenna itself. Same end state, now visible in the source.
- **Commands run on one task.** Bytes read off USB and CTRL writes delivered on
  the NimBLE host task are both queued and executed on the main task. The
  Arduino build ran BLE commands straight off the Bluedroid callback, so a
  rate-change command could tear down the sampler's timer while `loop()` was
  draining its ring buffer; that race is gone.
- **A logically-dark pip is driven at full scale, not max-1.** Arduino's
  `ledcWrite()` promoted a max-scale duty to `max + 1` internally
  (`esp32-hal-ledc.c`), which is why the sketch's `ledcWrite(pin, 255)` was
  genuinely dark. The IDF driver does no such promotion: duty 255 of 256 leaves
  an active-low LED lit for 1/256 of every period — a visible glow on the
  emerald and blue pips through a light guide. `pip_duty()` does the promotion
  explicitly. Fades are exempt and must stay exempt: none targets full-off, and
  the fade hardware walks a duty range rather than latching a level.
- **NVS is initialised.** The PHY layer stores its RF calibration there; the
  Arduino build got `nvs_flash_init()` from `initArduino()`. Without it every
  BLE start pays for a full recalibration.
- **`-Werror`.** `-Wall -Wextra -Wshadow` are errors in `main/`. `-Wconversion`
  is deliberately not enabled: it fires inside IDF's own headers
  (`riscv/csr.h`, NimBLE's `os_mbuf.h`), so narrowing conversions in our code
  are written as explicit casts instead.

One bring-up finding went the other way — discovered on this build, fixed in
**both**. The no-cell detector assumed that with USB in and no cell fitted the
TP4056 cycles at 1-5 Hz, and caught it by counting sense edges. On the
assembled rev A board it does not cycle: an unloaded BAT node has nothing to
discharge it, so the charger terminates once and stays there. No edges, no
latch — and the board reported `"power":"full"` with the NW pip solid,
claiming a fully charged battery that was not fitted. The unloaded node floats
toward VIN and measures 5.2 V, which no lithium cell can reach, so
`VBAT_NOCELL_MV` (4350 mV, gated on USB present) now latches `PWR_FAULT`
independently of the edge counter. Both firmwares carry it.

The conditioning arithmetic in `kybos_sampler.c` is a line-for-line port: same
XOR order, same Von Neumann discard rule, same xorshift32 constants, same
side-tap semantics for the collapse button. That was the point.

## Re-validation

The pipeline is unchanged on paper, but the sampling ISR, the BLE stack, the
USB path and the LEDC duty arithmetic all changed underneath it. None of that
may be assumed benign. This is the runbook.

Do it on the **assembled rev A board**, with the `reva` profile: the
`reva-20260821-*` captures were taken on that same physical board with the
Arduino firmware, so hardware is held constant and the only variable is the
firmware. The bench (XIAO) path is the same runbook with `benchpins` and
`bench-20260807-*` as the reference.

### 0. Preflight — a same-day Arduino baseline

`validate.py` overwrites `captures/usb.bin` and `captures/ble.bin` in place.
Archive whatever is in them first, then take a fresh baseline on the Arduino
firmware **today**, so any delta you measure later is firmware and not months
of drift, temperature, or cell state.

```sh
just doctor                       # board present, toolchain sane, image pulled
just archive pre-idf-$(date +%Y%m%d)
just flash                        # Arduino rev A firmware
just status                       # note raw_duty_a/b, vn_yield, dropped_bytes
just validate both
just archive arduino-$(date +%Y%m%d)
```

Expect roughly `raw_duty_a` 0.371-0.374, `raw_duty_b` ~0.420, `vn_yield` ~0.49,
`dropped_bytes` 0, ~3156 B/s at 100 kHz. Record what you actually see; that is
the number the IDF run must match, not the one in this file.

### 1. Flash

A full erase first, because the two frameworks lay out partitions differently
and stale Arduino partitions serve no purpose:

```sh
uv run --with esptool python -m esptool --chip esp32c6 -p "$(just port)" erase_flash
just flash reva
```

If esptool cannot reset the board into its loader, hold BOOT while plugging in.

### 2. Smoke test

```sh
just status                       # status JSON over USB
just watch                        # live bit texture, monobit z, throughput
```

`sample_hz` must read 100000, `ble` must read `off` (a plain power-on is
radio-silent by design), `dropped_bytes` 0, and throughput ~3156 B/s. A
throughput far below that means the drain loop is starving; `dropped_bytes`
climbing means the ring is overrunning.

### 3. Stream purity — the regression test for the console bug

The single most important check, and the one no statistical battery will catch
for you: **nothing but entropy may come out of the USB port.**

```sh
just capture usb 500000
just capture ble 500000
just purity captures/usb_500kb.bin captures/ble_500kb.bin
```

Note the filenames: `just capture` writes `captures/<transport>_<N>kb.bin`,
while `just validate` writes `captures/<transport>.bin`. Checking the wrong one
means checking a stale capture and getting a meaningless pass — run
`just purity` on whatever the run you care about actually wrote, or on
`captures/*.bin` and read the whole table.

Every line must say `clean`. `host/purity.py` explains the thresholds; the
short version is that 16 consecutive printable bytes has probability ~1 in 90
per 500 kB capture, so a single hit is evidence rather than noise.

Do the BLE capture too, not just USB: `ESP_LOGI("MTU %d")` fires on every BLE
connect, and that was the exact path that leaked.

### 4. The battery

```sh
just validate both
```

16/16 on both transports, mean p in the 0.35-0.50 band. A single flag at
chance level is expected occasionally; rerun before concluding anything. Then
compare against the stage 0 numbers:

- `vn_yield` must match to ~0.01. A changed yield means the sampler is not
  seeing the same bits — that is a sampling bug, not statistical noise, and it
  invalidates everything downstream.
- `raw_duty_a` / `raw_duty_b` must match to ~0.01. These are analog; a drift
  means the front-end, not the firmware.
- `dropped_bytes` must be 0.
- `rolls` must be 0. Do not press the collapse button during a capture.

### 5. Rate sweep

```sh
just sweep
```

20/40/60/80/100 kHz. Throughput must scale linearly and `vn_yield` must hold
~0.49 across all five. This exercises the timer teardown/rebuild path, which is
where the port replaced `timerEnd`/`timerBegin` with gptimer stop/delete/new,
and where commands now execute on the main task instead of the BLE callback.

### 6. The rev A face

Not covered by any capture; check by eye. **Power-cycle with the rocker** (or
unplug USB with no cell fitted — with a cell in, USB out does not power the
board down).

#### What boot actually looks like

All five pips are dark only for the **first ~1 second**, the warm-up window
where `app_main` has started the sampler but the UI is not ticking yet. Then
the loop begins and the steady state is, on USB with a charged cell:

| pip | steady state on USB |
|---|---|
| STATUS (blue, centre) | breathing, ~2 s period while streaming |
| NW (white) | **solid** — `PWR_FULL`, charge complete and plugged |
| SE (white) | **solid** — link active (USB port open and streaming) |
| SW (red) / NE (emerald) | **dark** — no roll running |

So "the two whites and the blue come on a second after plugging in" is the
design working, not a fault. Only the two roll pips are logically off in steady
state.

#### The LEDC full-scale check

The regression test for `pip_duty()`'s 255 -> 256 promotion is therefore **not**
"all five dark at boot" — that window is one second long and easy to miss. Use
the roll pips, which are dark whenever no roll is running:

- **Best test:** trigger a roll and look during the 6 s verdict hold. One roll
  pip is lit, the other must be *utterly black*. They are adjacent, identical
  drive, one on and one off — a 1/256 duty leak is unmistakable side by side.
- SW and NE must also be black in normal streaming, in a dark room.
- With USB out and a healthy cell, NW must be black too (it only blinks below
  the 3.5 V low threshold).

A faint glow on either roll pip means the promotion is not taking.

#### Roll theater

Press **and release** the button (under 3 s):

- ~3 s spin: a fast blur that visibly collapses into a teeter at the end
  (56 Hz -> 3.3 Hz, quadratic ramp — see `kybos_ui.c`)
- one verdict pip held 6 s, then a 2 s fade
- **the rest of the face goes dark** — both whites and STATUS blank for the
  whole sequence, so the verdict is the only thing lit (a health alarm still
  overrides and lights STATUS solid)
- release during an active spin: ignored. During hold/fade: re-rolls.

Then `just status`: `rolls` incremented, `last_roll` is 0 or 1.

#### Pairing

Hold the button 3 s **without releasing**: SE white blinks, BLE starts
advertising, and **no roll fires** — releasing after pairing has fired does not
roll. That separation is the whole reason the roll moved to release; see the
superseded R8 note in `archive/enclosure/concepts/CONCEPTS.md`.

#### Power pip states

Solid on a charged cell with USB in; slow 3 s breath while charging; fast 5 Hz
blink with no cell fitted (the charger-cycling detector); dark on battery,
blinking slowly below 3.5 V.

### 7. BLE specifics

```sh
just capture ble 500000
just status
```

- Reading STAT immediately after connecting must report `"ble":"connected"`,
  not `"off"` — the regression test for the status-staleness fix.
- `capture.py` reports dropped notifications from the sequence counter; expect
  none.
- Disconnect and reconnect: the device must re-advertise and the first frame of
  the new session must not carry bytes buffered for the previous one.

### 8. Commit the record

```sh
just archive idf-$(date +%Y%m%d)
```

Then add the run to `docs/VALIDATION.md` as its own section, with the Arduino
and IDF columns side by side, and only then treat this firmware as the firmware
of record.

### Rollback

`just flash` writes the Arduino bootloader, partition table and app, so going
back is one command. An `erase_flash` first is tidier for the same reason as
above.

## Binary size

Measured with `just idf-check`, IDF v5.5.5, esp32c6:

| Profile | ESP-IDF | Arduino core 3.3.11 |
|---|---|---|
| `reva` | 663,280 B | 766,572 B |
| `bench` | 635,376 B | — |
| `benchpins` | 663,280 B | — |

Roughly 15% smaller, almost entirely NimBLE in place of Bluedroid. Neither
build is close to the 1.5 MB app partition, so this is a data point about what
got dropped, not a constraint anyone was fighting.
