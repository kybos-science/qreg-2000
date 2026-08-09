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

## Boost power, 100 kHz (500 kB each) — the gating experiment, 2026-08-09

The open item below is now closed for the USB transport. The bench was moved
onto the product's own power topology: a 3.7 V lithium cell → MT3608 boost →
18 V avalanche rail → 78L05 → +5VA, standing in for the rev A chain
(TPS61040 + 78L05) with the same parts doing the same jobs. The 9 V alkaline
stack was removed entirely. Baseline and boost captures were taken the same
evening on the same breadboard, differing only in the supply.

| | baseline (9 V) | boost ×4 |
|---|---|---|
| NIST battery | 16/16 pass | 16/16 pass, all four |
| mean p-value | 0.58 | 0.40 / 0.44 / 0.44 / 0.46 |
| raw duty A / B | not recorded | 0.3801/0.3221, 0.3782/0.3220, 0.3787/0.3214 |
| Von Neumann yield | not recorded | 0.492, 0.492, 0.491 |
| dropped bytes | 0 | 0 |

**Verdict: a switching converter on the avalanche rail costs no measurable
entropy.** The boost runs' mean p-value sits below 0.5, but the gap is ~1.8
standard errors and did **not** strengthen as runs accumulated (0.40 → 0.46);
the sixteen tests within a file are computed on the same bytes and are not
independent, so the true evidence is weaker still. Duty held to two parts in
a thousand across all four captures, and the measured Von Neumann yield
matches the value predicted from those duty figures (2·p·(1−p) on the XOR of
the two channels ≈ 0.496) to within half a percent — the conditioning chain
is behaving as designed, not merely producing plausible output.

Caveat, stated because it is structural: the battery runs on the **conditioned**
stream, downstream of an XOR whose purpose is cancelling interference common
to both channels — which is exactly what converter noise coupling into both
would be. Passing is real but is not proof of absence. The per-channel,
pre-XOR check is a logic-analyzer capture looking for a comb at the converter's
switching period; see the bench guide, stage 11.

### Onod3000 second opinion, and a defect in it

The optional Onod3000 battery returns **14/15 on every file, failing
Kolmogorov–Smirnov every time** (D ≈ 0.004–0.005, z ≈ 2.8–3.3). This is a
defect in the test, not in the device:

- `/dev/urandom` fails it identically (z = 2.86, 2.99, 3.73 over three samples).
- **Perfectly uniform bytes — every value 0–255 repeated equally, containing no
  randomness whatsoever — give D = 0.00391, which is exactly 1/256.**

KS assumes a continuous distribution. Byte data is discrete with 256 levels, so
comparing a step-function empirical CDF against a continuous uniform CDF leaves
a sawtooth residue of up to one quantisation step. That step *is* the reported
statistic. The test cannot pass on byte-valued data from any source, and at
n = 500 kB the floor lands just past the rejection threshold. Chi-square over
the same bytes (`ChiByte`) is the correct discrete test and passes comfortably
on every file. Worth reporting upstream.

Ignoring that one test, the device is statistically indistinguishable from
`/dev/urandom` on this battery. Note also that one `/dev/urandom` sample failed
Monobit (z = −2.78) — a useful reminder of the false-positive rate when reading
any single flag.

## Open item

BLE on boost power has not been measured. It is now a genuinely new experiment
rather than a repeat: until the RF-switch fix in a58aced the radio was never
actually transmitting, so no capture in this project's history has had a live
2.4 GHz transmitter beside the analog front end. Charging-while-capturing on
the product's topology also remains untested, and cannot be tested on the
bench — the charger module has no power path, so the load must be disconnected
while charging (rev A's Q1 handover is what removes that restriction).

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
