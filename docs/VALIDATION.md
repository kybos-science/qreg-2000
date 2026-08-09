# Validation record — Kybos QREG-2000 bench circuit

The QREG's analog front-end and conditioning stack were validated on the
breadboard prototype (XIAO ESP32-C6, dual avalanche channels — electrically
identical topology to the rev G product board) on 2026-08-07. Method: capture
conditioned output, run the NIST SP 800-22-style battery
(randomness_testsuite submodule) — today both steps are one command,
`host/validate.py`. Pass threshold p ≥ 0.01 per test.

## Transport equivalence, 20 kHz sampling (500 kB each)

| Test | USB (radio off) | BLE (radio path disabled — see correction) |
|---|---|---|
| Frequency | 0.039 | 0.403 |
| Block Frequency | 0.973 | 0.556 |
| Runs | 0.619 | 0.574 |
| Longest Run of Ones | 0.421 | 0.138 |
| Binary Matrix Rank | 0.466 | 0.049 |
| Spectral (DFT) | 0.686 | 0.808 |
| Non-overlapping Template | 0.340 | 0.773 |
| Overlapping Template | 0.127 | 0.070 |
| Universal Statistical | 0.489 | 0.792 |
| Linear Complexity | 0.442 | 0.135 |
| Serial | 0.135 | 0.921 |
| Approximate Entropy | 0.119 | 0.385 |
| Cumulative Sums (fwd/bwd) | 0.043 / 0.040 | 0.772 / 0.534 |
| Random Excursions (worst state) | 0.034 | 0.013 |
| Excursions Variant (worst state) | 0.085 | 0.0074* |

*Single sub-0.01 state among ~50 p-values per file — chance-level (did not
reproduce at 100 kHz, below).

> **CORRECTION (2026-08-09) — this comparison does not test radio
> interference, and its original conclusion is withdrawn.**
>
> The firmware drove GPIO3 HIGH at startup for `HV_EN`. On the XIAO
> ESP32-C6 that pin is `WIFI_ENABLE`, the FM8625H RF-switch enable, which
> the board's `initVariant()` sets LOW to connect the radio to the
> antenna. `setup()` therefore switched the antenna path back off on
> every bench build (fixed in a58aced). The BLE column above was captured
> with the BLE stack running but the antenna path disabled, so radiated
> RF near the analog front end was heavily attenuated.
>
> What still stands: both files pass the battery, so the **conditioning
> stack and the BLE transport path produce sound entropy**. What is
> **not** established: that an actively radiating 2.4 GHz transmitter
> 25 mm from the avalanche nodes costs no entropy. That test has never
> been run. Re-run `host/validate.py -t both` on a build with the RF
> switch enabled before making any radio-interference claim, and replace
> this section with the result. `captures/ble.bin` is retained as the
> radio-quiet reference it actually is.

## Sample-rate sweep, USB (125 kB per rate)

| Rate | Throughput | Battery verdict |
|---|---|---|
| 20 kHz | 614 B/s | pass |
| 40 kHz | 1235 B/s | pass (one worst-state dip, chance-level) |
| 60 kHz | 1945 B/s | pass (one sub-test dip, chance-level) |
| 80 kHz | 2606 B/s | pass (one worst-state dip, chance-level) |
| 100 kHz | 3156 B/s | **pass, cleanest column of the five** |

Throughput scaled linearly (Von Neumann yield held at ~0.49 throughout) and
the correlation-sensitive tests (Serial, Approximate Entropy, Runs, Spectral)
showed no rate dependence — the analog bandwidth comfortably exceeds 100 kHz.
**100 kHz adopted as the operating rate — 3156 B/s ≈ 25 kbit/s of
conditioned output.**

## Confirmation, 100 kHz (500 kB each)

Every test passed on both transports with zero flags — 30/30 results clear,
p-values well distributed. The 20 kHz chance-flags did not reproduce.

## Open item

The rev G product board powers the avalanche rail from a TPS61040 boost
converter instead of the bench's silent battery stack. The gating experiment
repeats this battery on boost power — USB, BLE, and charging-while-capturing —
before any fabrication order.

## Reproducing

```sh
uv run host/validate.py -t both
```

One command: captures 500 kB on each transport, runs the full battery on
both, and prints a side-by-side table with a verdict.

For an independent second opinion, install
[Onod3000](https://codeberg.org/randogoth/onod3000) (Rust port of ent3000,
MIT) — `cargo install --git https://codeberg.org/randogoth/onod3000.git`
(Rust toolchain from https://rustup.rs) — and `validate.py` will run it
automatically after the main battery.

The captures behind the 100 kHz confirmation are committed as
`captures/usb.bin` and `captures/ble.bin` (see `captures/README.md`), so
this record is verifiable from a bare clone:

```sh
uv run host/validate.py --file captures/usb.bin --file captures/ble.bin
```
