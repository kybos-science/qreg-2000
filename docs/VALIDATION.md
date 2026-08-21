# Validation record — Kybos QREG-2000

The QREG's analog front-end and conditioning stack were first validated on the
breadboard prototype (XIAO ESP32-C6, dual avalanche channels — electrically
identical topology to the rev A product board) on 2026-08-07. Everything from
"Live radio" onward was measured on **assembled rev A hardware** from
2026-08-21. Power source differs by section and is stated in each: the live-radio
captures ran on battery, the pre-XOR capture on USB.

Method: capture conditioned output, run the NIST SP 800-22-style battery
(randomness_testsuite submodule) — today both steps are one command,
`host/validate.py`. Pass threshold p ≥ 0.01 per test.

Sections are in the order they were measured, and superseded conclusions are
struck through rather than deleted: what was believed and then withdrawn is
part of the record.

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
> interference, and its original conclusion is withdrawn.** *(Superseded
> 2026-08-21: the test has now been run, on rev A hardware — see "Live
> radio" below. This correction stands as an accurate description of what
> these 20 kHz captures are: radio-quiet references, not interference
> tests.)*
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
switching period; see the bench guide, stage 11. **That check was run on rev A
hardware on 2026-08-21 and found none — see "Pre-XOR, per-channel" below.**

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

## Live radio, 100 kHz, rev A board on battery — 2026-08-21

**The open item below is now closed.** This is the first measurement in the
project's history taken with the 2.4 GHz transmitter actually radiating.
Every earlier "BLE" capture had the antenna path switched off by the
GPIO3/`WIFI_ENABLE` collision described in the correction above.

Conditions: **assembled rev A product board** — not the breadboard — running
on a lithium cell through the board's own TPS61040 boost, BLE started by the
3 s button hold, host capturing over BLE. 500 kB per capture, 100 kHz.
The USB baseline was taken the same evening on the same board.

| Test | USB baseline | BLE run 1 | BLE run 2 | BLE run 3 |
|---|---|---|---|---|
| Frequency | 0.726 | 0.654 | 0.208 | 0.758 |
| Block Frequency | 0.373 | 0.726 | 0.719 | 0.763 |
| Runs | 0.713 | 0.181 | **0.008** | 0.122 |
| Longest Run of Ones | 0.138 | 0.503 | 0.889 | 0.167 |
| Binary Matrix Rank | 0.281 | 0.903 | 0.968 | 0.497 |
| Spectral (DFT) | 0.070 | 0.500 | 0.080 | 0.371 |
| Non-overlapping Template | 0.424 | 0.076 | 0.655 | 0.195 |
| Overlapping Template | 0.621 | 0.436 | 0.141 | 0.339 |
| Universal Statistical | 0.032 | 0.259 | 0.744 | 0.200 |
| Linear Complexity | 0.277 | 0.856 | 0.370 | 0.738 |
| Serial | 0.173 | 0.050 | 0.060 | 0.639 |
| Approximate Entropy | 0.761 | 0.510 | 0.806 | 0.257 |
| Cumulative Sums (fwd/bwd) | 0.454 / 0.762 | 0.933 / 0.624 | 0.063 / 0.384 | 0.920 / 0.675 |
| Random Excursions (worst) | 0.040 | **0.007** | 0.230 | 0.119 |
| Excursions Variant (worst) | 0.166 | 0.015 | 0.166 | 0.012 |
| **verdict** | 16/16 | 15/16 | 15/16 | **16/16** |
| **mean p** | **0.376** | **0.452** | **0.406** | **0.423** |

**Verdict: an actively radiating 2.4 GHz transmitter 25 mm from the
avalanche nodes costs no measurable entropy.**

Two independent reasons to read the two flags as chance rather than signal:

1. **They moved.** Run 1 flagged Random Excursions, run 2 flagged Runs, run
   3 flagged nothing. A real interference mechanism produces a consistent
   signature; chance wanders. Note also that two of the sixteen reported
   "tests" are worst-of-N — Random Excursions is the minimum of 8 state
   p-values, Excursions Variant the minimum of 18 — so the per-file
   probability of at least one sub-0.01 flag is roughly 25–30%, not 6%.
   Two flags in three runs is unremarkable at that rate.
2. **Mean p is higher with the radio on.** 0.427 across the three BLE runs
   against 0.376 for the radio-silent USB baseline. Interference would push
   BLE *below* the baseline; it sits above. (All four means are under 0.5,
   as the boost captures also were. Sixteen tests computed on the same bytes
   are not independent and the sample is small — no weight should be put on
   that.)

Worth recording that `Serial` read 0.050 and 0.060 on the first two runs,
which looked like the beginning of a trend in exactly the
correlation-sensitive test one would expect RF to disturb. Run 3 returned
0.639. That is what a false alarm looks like, and it is the reason the
third run happened.

### Two limits on this result, stated because they are real

**The comparison confounds transport with power source.** The BLE captures
ran on battery; the USB baseline ran on USB power. Two variables differ, so
a difference between them would not identify its own cause. The 2026-08-09
boost experiment covers the power variable independently — on USB transport
— so the confound is mitigated but not eliminated. A properly matched
control is awkward to reach on rev A: plugging USB for the transport hands
the power path back to USB through Q1, so "battery power, USB transport" is
not directly obtainable.

**The battery cannot demonstrate the absence of common-mode coupling.**
Same structural caveat as the boost result: these tests run on the
**conditioned** stream, downstream of an XOR whose purpose is cancelling
interference common to both channels. Radiated RF coupling equally into two
adjacent avalanche nodes is precisely the class of disturbance that XOR is
designed to remove. Passing is real and it is the right test for the
question "does the shipped output degrade" — it is not proof that nothing
reaches the analog front end. The per-channel, pre-XOR logic-analyzer check
(bench guide, stage 11) is the only measurement that would settle that.
**It was run the same evening and found no periodic component in either raw
channel, and nothing common to both — see "Pre-XOR, per-channel" below.**

## Pre-XOR, per-channel — the common-mode check, 2026-08-21

Every result above runs on the **conditioned** stream, downstream of
`BIT_A XOR BIT_B`. That XOR exists to cancel whatever is common to both
channels, which is exactly what converter or RF coupling would be — so no
amount of passing downstream can establish that nothing reaches the analog
front end. This is the measurement that looks upstream of the cancellation,
and it is the one the boost and live-radio sections both defer to.

Method: 8-channel USB logic analyzer at **24 MHz**, grabber clips on **TP4**
(`BIT_A`) and **TP5** (`BIT_B`), ground on TP8. 800 ms captured on the
assembled rev A board, boost running, radio idle. Analysis over the first
4.19 M samples (175 ms), which resolves to ~6 Hz.

Three captures, 800 ms each, covering the conditions that change what the
converter and the radio are doing:

| | power | boost input | radio |
|---|---|---|---|
| `…-usb-idle.sr` | USB, no cell | ~5 V VBUS | off |
| `…-battery-idle.sr` | battery | 3.7-4.2 V cell | enabled, not advertising |
| `…-battery-ble-live.sr` | battery | 3.7-4.2 V cell | **connected and streaming** |

Power source matters here and is not bookkeeping: on USB the boost converts
from ~5 V rather than a cell's 3.7-4.2 V, which changes its conversion ratio,
duty and burst signature. The third capture is the product's actual operating
mode — on the cell, with a 2.4 GHz transmitter 25 mm from the avalanche nodes
pushing notification frames continuously.

| | USB, idle | Battery, idle | **Battery, streaming** |
|---|---|---|---|
| BIT_A raw duty | 0.3736 | 0.3721 | 0.3707 |
| BIT_B raw duty | 0.4210 | 0.4210 | 0.4200 |
| BIT_A mean interval | 1.045 µs | 1.029 µs | 1.035 µs |
| BIT_B mean interval | 0.961 µs | 0.951 µs | 0.953 µs |
| interval decay / bin, A | 0.758 | 0.754 | 0.754 |
| interval decay / bin, B | 0.749 | 0.746 | 0.747 |
| largest peak, A | 14.9× | 16.8× | 15.3× |
| largest peak, B | 15.6× | 16.0× | 14.3× |
| **frequencies shared A∩B** | **none** | **none** | **none** |

Duty moves by 0.3% across every condition and the interval decay constant is
stable to three decimals. Switching on a transmitter 25 mm from the avalanche
nodes changes nothing measurable in either raw channel.

**Test 1 — interval histogram.** Both channels give a single broad hump with
a smooth monotonic tail: each 0.25 µs bin is ~0.74× the previous, holding to
within a couple of percent across a decade. That is an exponential interval
distribution, i.e. a Poisson process, i.e. threshold crossings of shot noise.
A switching converter leaking in would put a spike at its period and smaller
ones at multiples. There is none, in either channel.

(The first bin is *lower* than the second in both channels — comparator
hysteresis suppressing the shortest intervals. Expected, not a defect.)

**Test 2 — spectral, against a local background.** The raw channels are
random telegraph signals with a ~1 µs correlation time, so the spectrum is
Lorentzian and rolls off; comparing peaks against a *global* median is
meaningless and will manufacture alarming-looking ratios in the low-frequency
region. Compared against a locally-averaged background instead:

Largest peaks are tabulated above. The reference point: the maximum of 2²¹
exponential draws follows a Gumbel distribution with **mean ≈ 15.2× and
σ ≈ 1.28×**. Every value observed across all three captures falls between
14.3× and 16.8×, i.e. within about 1.3σ of exactly what noise produces.
**And no frequency appears in the top peaks of both channels.** A common-mode
disturbance would land at the same frequency in each — that is what makes it
invisible to the XOR. The peaks are scattered and disjoint.

**Verdict: no detectable periodic component in either raw channel, under any
of the three conditions, and nothing common to both.** The structural caveat
carried by the boost and live-radio results is discharged: those tests could
not have seen common-mode coupling, and this one looked for it — on battery,
with the radio actually transmitting — and did not find it.

The radio-streaming capture is the upstream half of the live-radio result
above. That one showed the *conditioned* output is clean with the transmitter
on, which by construction cannot see common-mode disturbance; this one shows
the raw channels are clean too. Together they answer the question, rather than
each answering half of it.

If BLE were coupling, the expected signature was a comb at the connection
interval (7.5-50 ms, i.e. 20-133 Hz — an 800 ms window resolves to ~1.25 Hz,
so it would have been visible) or at the notification rate, appearing at the
**same** frequency in both channels. Neither appears.

Mean interval ~1 µs against the 10 µs sampling period also confirms the
decorrelation assumption the sample rate rests on — about ten transitions
between consecutive samples.

Not claimed: that coupling is *absent*, only that none is detectable at this
capture length and resolution, with the pips idle and the battery not
charging. Both remain unswept, and the lit pip is the more interesting of the
two — the LED PWM is known to intermodulate with the boost audibly (KYB-28),
so it is the condition most likely to show something.

One observation, recorded rather than chased: a peak near 0.39 kHz appears in
**BIT_B only** on both battery captures, and not on USB. It is not
common-mode, so the XOR would not remove it and the conditioned stream would
carry it — and that stream passes 16/16. So it is either below the battery's
sensitivity or an artefact of detrending at the very bottom of the band.
Worth a look if channel B ever misbehaves; not worth acting on now.

## Open items

~~BLE on boost power has not been measured.~~ **Closed 2026-08-21** — see
"Live radio" above.

Still open:

- **Charging while capturing.** Never tested. It could not be tested on the
  bench, because the charger module has no power path and the load must be
  disconnected while charging. Rev A's Q1 handover removes that restriction,
  so this is now measurable for the first time — USB-C plugged in and
  charging, capturing over BLE.
- ~~**The per-channel, pre-XOR check** (bench guide, stage 11).~~ **Closed
  2026-08-21** across three conditions — USB idle, battery idle, and battery
  with the radio connected and streaming. See "Pre-XOR, per-channel" above.
- **Not captured while charging, under a heavier analog load, or with a pip
  lit.** Each changes what the converter does. The lit pip is the most
  interesting, since the LED PWM is already known to intermodulate with the
  boost audibly (KYB-28) — it is the condition most likely to show coupling
  and the one not yet measured.
- **The pip LEDs audibly change the converter's burst character** on a bare
  board — moving the LED PWM carrier from 5 kHz to 25 kHz made it worse, not
  better, which is the signature of intermodulation rather than a carrier you
  can simply relocate. So LED drive and boost switching demonstrably share a
  path acoustically. Stage 11 above was captured with the pips idle; it has
  not been repeated with a pip held solid. See KYB-28.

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
