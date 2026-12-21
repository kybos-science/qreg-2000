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

## Native ESP-IDF firmware, 100 kHz, rev A board on USB — 2026-08-22

The firmware was rewritten from the Arduino sketch to native ESP-IDF
(`firmware/kybos_qreg_idf/`, see [`FIRMWARE-IDF.md`](FIRMWARE-IDF.md)). The
conditioning pipeline is a line-for-line port — same XOR order, same Von
Neumann discard rule, same xorshift32 constants — but the sampling ISR
(`gptimer`), the BLE stack (NimBLE, not Bluedroid) and the USB path
(USB Serial/JTAG driver, not the Arduino core) all changed underneath it.
This is the run that establishes the port did not cost anything.

Conditions: **assembled rev A product board**, USB powered, no cell fitted.
500 kB per capture, 100 kHz, `rolls` 0 and `dropped_bytes` 0 throughout. BLE
was started by the host `'w'` command; four BLE captures were taken because the
first flagged (see below).

| Test | USB | BLE run 1 | BLE run 2 | BLE run 3 | BLE run 4 |
|---|---|---|---|---|---|
| Frequency | 0.711 | 0.971 | 0.648 | 0.981 | 0.779 |
| Block Frequency | 0.059 | 0.957 | 0.533 | 0.950 | 0.350 |
| Runs | 0.963 | 0.880 | 0.158 | 0.010 | 0.101 |
| Longest Run of Ones | 0.017 | 0.385 | 0.554 | 0.570 | 0.866 |
| Binary Matrix Rank | 0.900 | 0.214 | 0.339 | 0.537 | 0.070 |
| Spectral (DFT) | 0.923 | 0.909 | 0.680 | 0.720 | 0.066 |
| Non-overlapping Template | 0.498 | 0.725 | 0.450 | 0.070 | 0.488 |
| Overlapping Template | 0.635 | 0.463 | 0.808 | 0.191 | 0.024 |
| Universal Statistical | 0.365 | 0.854 | 0.257 | 0.693 | 0.064 |
| Linear Complexity | 0.823 | 0.783 | 0.656 | 0.912 | 0.862 |
| Serial | 0.696 | 0.922 | 0.571 | 0.121 | 0.658 |
| Approximate Entropy | 0.306 | 0.750 | 0.247 | 0.433 | 0.435 |
| Cumulative Sums (fwd/bwd) | 0.862 / 0.744 | 0.339 / 0.318 | 0.368 / 0.748 | 0.546 / 0.526 | 0.347 / 0.558 |
| Random Excursions (worst) | 0.118 | 0.130 | 0.480 | 0.128 | 0.156 |
| Excursions Variant (worst) | 0.069 | **0.001** | 0.317 | 0.018 | 0.012 |
| **verdict** | **16/16** | 15/16 | **16/16** | **16/16** | **16/16** |
| **mean p** | **0.543** | **0.600** | **0.488** | **0.463** | **0.365** |

**Verdict: the ESP-IDF port costs no measurable entropy on either transport.**

`idf-20260822-ble.bin` is run 4, following the 2026-08-21 convention of
archiving a passing run as the canonical capture; all four runs are kept as
`idf-20260822-ble-run{1..4}.bin` so the flagged one stays checkable.

### On BLE run 1's flag

Excursions Variant reported p = 0.001 on run 1 and did not reproduce in three
subsequent runs. This statistic is noisy **by construction**: `validate.py`
reports `min()` across all 18 excursion states and flags below 0.01, so under
the null hypothesis it flags on 1 - 0.99^18 = **16.5% of captures**. A p of
0.001 as a minimum of 18 is only about 1.8% surprising. The 2026-08-21 record
shows the same pattern — BLE runs 1 and 2 flagged, run 3 was clean. One flag
across 80 tests here is squarely at chance.

### Controls

The comparison is against the Arduino firmware **on the same physical board on
the same day**, not against the older record, because the analog operating
point had moved: `raw_duty_a`/`raw_duty_b` read ~0.46/0.46 on this session
against 0.374/0.421 on 2026-08-21, which is the supply (USB here, lithium cell
through the TPS61040 boost there). Both firmwares agreed:

| | raw_duty_a | raw_duty_b | vn_yield | dropped |
|---|---|---|---|---|
| Arduino sketch, 2026-08-22 | 0.4597 | 0.4606 | 0.501 | 0 |
| ESP-IDF port, 2026-08-22 | 0.4619 | 0.4666 | 0.499 | 0 |

Throughput matched the yield arithmetic: 100000 x 0.499 / 2 / 8 = 3119 B/s
predicted, 3040-3109 B/s measured. A 20-100 kHz sweep was linear
(621/1223/1920/2578/3109 B/s) with `vn_yield` flat at 0.496-0.505 and
`dropped_bytes` 0 at every rate.

### Stream purity

New with this firmware, and the check that motivated `host/purity.py`. The USB
Serial/JTAG port must carry conditioned entropy and nothing else. During
bring-up it did not: ESP-IDF's *secondary* console defaults to that peripheral,
so setting only the primary console still emitted boot banners and every
`ESP_LOG` into the capture stream — including one on every BLE connect. Fixed
with `CONFIG_ESP_CONSOLE_SECONDARY_NONE=y`. Every capture in this run was
verified clean:

```sh
just purity captures/usb.bin captures/ble.bin
```

## A dead entropy source passes the NIST battery — 2026-08-22

The sharpest result in this record, and an uncomfortable one. It is kept here
because it is the empirical argument for everything in
[`HEALTH-TESTS.md`](HEALTH-TESTS.md), and because a project whose distinguishing
virtue is withdrawing conclusions that turned out to be wrong should publish the
demonstration that its own health monitoring was inadequate.

The rev A board drives the TPS61040 boost that biases the avalanche diodes from
GPIO3 (`HV_EN`). Switching it off removes the physical noise source entirely.
With it off, a 500 kB capture was taken over USB in the normal way.

| | HV on (healthy) | **HV off (no noise source)** |
|---|---|---|
| `raw_duty_a` | 0.462 | 0.868 — inside the 0.02-0.98 guard |
| `raw_duty_b` | 0.462 | 0.451 — barely moved |
| `z` (output monobit) | −0.262 | −0.325 — clean |
| `vn_yield` | 0.498 | 0.182 |
| `healthy` (as shipped) | true | **true** |
| purity | clean | clean |
| **NIST SP 800-22** | **16/16 PASS** | **16/16 PASS** |

`captures/hv-off-20260822.bin` is committed. It contains no physical entropy
and it passes every test in the battery.

**Why.** Von Neumann debiasing forces its output unbiased by construction for
any i.i.d. input, and the xorshift32 whitening XOR then hides what remains. A
monobit test computed downstream of both — which is what `z` was — cannot fail
in a way that reflects the source. The duty guard is correctly placed on the raw
channels but at 0.02/0.98 is far too loose: at 0.98 duty a channel retains
0.029 bits of min-entropy per sample and the guard passes it.

**This is the "no hashing" argument turned on its own firmware.** The README has
always said a SHA-based whitener makes any source look perfect including a
broken one. The same is true, to a lesser but sufficient degree, of von Neumann
plus a PRNG mask — and the health check was reading the laundered stream.

**The fix, and why this signal.** For independent i.i.d. channels the Von
Neumann acceptance rate is exactly `2q(1-q)`, where `q = pa(1-pb) + pb(1-pa)`
follows from the two raw duties. It relates a measured rate to a prediction made
from the raw channels alone, so nothing downstream of the conditioning can fake
it. `healthy` is now gated on the gap, gated at 0.02:

| | HV on | HV off | restored |
|---|---|---|---|
| `vn_yield` | 0.498 | 0.181 | 0.500 |
| `yield_gap` | −0.0018 | **−0.3168** | −0.0000 |
| `healthy` | true | **false** | true |

Normal operation runs ±0.003 across 100-200 kHz; the fault is −0.317. A
hundredfold margin on one side and fifteenfold on the other. Four lines of
firmware, no change to any output byte, and the rev A STATUS pip now goes solid
full-bright when the source dies.

**What this does not fix.** The yield gate catches a dead or strongly correlated
source. It does not catch a channel oscillating at `0101…`, and neither do
SP 800-90B's own RCT and APT — 90B §4.3 requirement 8 obliges a developer-defined
test for exactly that case. See [`HEALTH-TESTS.md`](HEALTH-TESTS.md) steps 1-4,
still unimplemented.

**The general lesson, worth stating plainly:** passing SP 800-22 is evidence
about output quality and is not evidence about entropy. A seeded xorshift32
passes most of the battery and contains 32 bits of entropy in total. Entropy is
assessed on the raw noise source, per SP 800-90B; the battery is a sanity check
on what comes out.

## The whitening PRNG contributes nothing measurable — 2026-08-22

The conditioning chain is `XOR(A,B) -> von Neumann -> XOR with xorshift32`. The
firmware can bypass the last step (`'p'`/`'P'`), leaving `XOR(A,B) -> von
Neumann` — which is exactly the stack that both reallyreallyrandom.com's golden
rules and the Randonaut/Wilber doctrine endorse, and that the latter says
deterministic whitening actively harms. 500 kB captured each way, same board,
same session:

| | PRNG bypassed | PRNG engaged |
|---|---|---|
| NIST SP 800-22 | **16/16 PASS** | 16/16 PASS |
| mean p | 0.526 | 0.543 |
| throughput | 3021 B/s | 3030 B/s |
| `yield_gap` | −0.0008 | −0.0018 |
| purity | clean | clean |

`captures/prng-off-20260822.bin` is committed.

Von Neumann output is unbiased by construction for i.i.d. input, so this is the
expected result — but it had never been measured, and the README justified the
XOR as "enough to remove bias, not enough to hide a fault". The first half is
redundant and the second half is false: the [dead-source
demonstration](#a-dead-entropy-source-passes-the-nist-battery--2026-08-22) shows
it hid a total fault.

**The cost of keeping it is an argument we cannot win.** A PRNG keystream XORed
onto the output is literally `E_k(x)` with a weak cipher, which is the exact
construction reallyreallyrandom.com's auditability essay says can never be
disproved from output data alone: *"Prove that the output from any black box
TRNG is not just some variant of the encryption E_{k⊕id}(x)… It can't be
mathematically disproved by any analysis of the output data."* Removing it costs
nothing in the tables above and removes the objection entirely.

**The `revb` firmware profile has no PRNG.** Its output is `XOR(A,B) -> von
Neumann`, and the status JSON reports `"prng":false`. Rev A and the bench
profiles keep it, so their captures stay comparable with the record above.

## Zener bias current vs entropy — bench experiment, 2026-08-22

The zener bias resistor was 1 MΩ from an 18 V rail and nothing in the repo said
why. reallyreallyrandom.com measured a range of zeners and reported an optimum
around 50 µA, with 5 µA showing "very little of interest… mainly our 50 Hz mains
hum". Our measured bias is **8.5 µA**, six times under their figure. This tested
whether that is a mistake.

Breadboard, `bench` profile, 3.7 V cell → boost → 17.97 V rail measured. Channel
A's resistor was changed; **channel B was left at 1 MΩ as a control**. Per-channel
min-entropy from `just selftest` (1,000,000 raw samples per channel, SP 800-90B
MCV and Markov estimators).

| R (ch A) | I_A | duty_A | **H_A** | H_B (control) | A↔B r |
|---|---|---|---|---|---|
| 220 kΩ | 38.4 µA | 0.3366 | 0.5894 | 0.5593 | 0.0209 |
| 470 kΩ | 18.0 µA | 0.3594 | 0.6397 | 0.5613 | 0.0266 |
| **1 MΩ** (as designed) | **8.47 µA** | 0.3821 | **0.6916** | 0.5567 | 0.0341 |
| 2 MΩ | 4.2 µA | 0.4013 | 0.7371 | 0.5617 | 0.0464 |
| 4.7 MΩ | 1.80 µA | 0.4413 | 0.8365 | 0.5604 | 0.0781 |

**Less current is better, and the relationship is a law.** Slopes between
adjacent pairs: −0.0461, −0.0477, −0.0450 bits per doubling of bias current,
agreeing to 3% across a 9× range. The last segment steepens to −0.0815. The 2 MΩ
point was **predicted at 0.745 before measurement and came in at 0.7371**.

Control channel B across all five runs: 0.5567 / 0.5613 / 0.5593 / 0.5617 /
0.5604 — a spread of 0.005. The effect on A is attributable to the resistor.

**Replication.** Channel B was then changed to 5.6 MΩ (1.46 µA): H_B went
**0.5593 → 0.6890**, against a pre-registered prediction of 0.67–0.72. Two
independent channels, same direction, predicted magnitude.

**Negative control.** With 4.7 MΩ fitted, the 18 V rail was physically
disconnected. Both channels went to duty = 1.0000, **H = 0.0000 exactly**. There
is no residual amplifier noise floor: at 1.8 µA the entropy is still avalanche
in origin, not the front end measuring itself. That was the live hypothesis and
it is dead.

### The ceiling is channel correlation, not entropy

The A↔B correlation rose monotonically as the diodes were starved, and this sets
the real limit:

| config | H_A | H_B | A↔B r | `yield_gap` | % of the ±0.020 budget |
|---|---|---|---|---|---|
| 1 MΩ / 1 MΩ | 0.6916 | 0.5567 | 0.0341 | −0.0013 | **7%** |
| 4.7 MΩ / 5.6 MΩ | 0.8326 | 0.6890 | 0.1197 | **−0.0136** | **68%** |

Correlated channels agree more often than their duties predict, so `P(A≠B)`
falls, so the von Neumann yield falls below the value computed from the raw
duties — which is exactly what `yield_gap` measures. Predicted from the measured
correlation as −0.010; **measured −0.0136**.

So **+21% per-channel entropy costs 10× the channel correlation and 68% of the
health-check budget.** On this breadboard that is too little margin, and the
1 MΩ configuration is the right one to keep.

**An unplanned result worth more than the planned one:** `yield_gap` was added
three hours earlier to catch a *dead* source. It turns out to be a **channel
independence monitor** as well, and it is the only check on the board that can
see the XOR defence weakening. It now conflates two faults that want different
responses — roughly −0.31 means the source is dead, −0.014 means the channels
have become correlated — and should probably be split.

### Where this does and does not apply

The gain is in **margin and in the provable raw-source entropy figure**, not in
output quality or throughput. Von Neumann already guarantees unbiased output
bytes; the von Neumann yield moved only 0.4964 → 0.4991, about 0.5%. What
improves is headroom before the source is marginal, the number that would go in
an SP 800-90B assessment, and health-test sensitivity — the RCT cutoff tightened
from 30 to 25.

**This contradicts reallyreallyrandom.com's ~50 µA optimum for our circuit.**
Their figure came from 24 V and 51 V parts sampled unamplified at 10 kSa/s; it
does not transfer to a 10 V zener behind a ×50 gain stage.

**Not yet tested on rev A**, and it may not transfer. Rev A reads H = 0.886 at
8.5 µA — higher than this breadboard reached at *any* current — so it sits
somewhere else on the curve, and H cannot exceed 1.0, so the slope must flatten.
Rev A's channel correlation at 8.5 µA is 0.00065, **fifty times better** than the
breadboard's 0.034, which suggests it has far more headroom on the axis that
actually binds.

**Stability is completely unmeasured**, at any current, on any board. That is
[reallyreallyrandom's Golden Rule 1](http://www.reallyreallyrandom.com/golden-rules/stable/index.html)
and it is the larger gap: a source reading 0.83 today and 0.65 next week is
worse than one reading 0.69 every time, and we cannot presently tell those
apart. Ten runs across a weekend at fixed temperature, for a mean and a σ,
should come before any BOM change.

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
- **The rev A face has not been verified by eye against the ESP-IDF build.**
  The 2026-08-22 run validated entropy, not the UI. Two things need a person
  looking at the board: the roll pips must be *completely* dark when no roll is
  running (the regression test for the LEDC full-scale promotion — the IDF
  driver does not promote a max duty to full-on the way Arduino's `ledcWrite`
  did, so a 1/256 duty leak is possible), and the roll must fire on button
  *release* rather than press. Procedure in
  [`FIRMWARE-IDF.md`](FIRMWARE-IDF.md) section 6.
- **No cell was fitted for the 2026-08-22 run.** Nothing has been captured on
  the ESP-IDF firmware on battery through the boost, which is the product's
  actual operating condition and the one the 2026-08-21 "Live radio" entry
  covers for the Arduino build.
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

## Note: Onod3000's Kolmogorov-Smirnov test always fails here

Every capture in this record scores 14/15 on the Onod3000 second-opinion
battery, failing Kolmogorov-Smirnov. That is an artifact of the test, not a
property of the instrument, and it is worth writing down so nobody spends an
evening chasing it.

KS compares an empirical CDF against a *continuous* uniform. Byte-valued data
has 256 discrete atoms, so its empirical CDF cannot come closer to the
continuous CDF than half a quantisation step, and the observed D sits at
~1/256 = 0.0039 for every capture. At n = 500,000 the asymptotic critical
value is 1.63/sqrt(n) = 0.0023 — *below* the quantisation floor. The test
therefore rejects any byte stream at this sample size, however perfect.

Reproduce it against the operating system's own CSPRNG, which scores worse
than any Kybos capture:

```sh
python3 -c "
import os, math
d = os.urandom(500000); n = len(d)
h = [0]*256
for b in d: h[b] += 1
c = 0; D = 0.0
for i in range(256):
    c += h[i]
    D = max(D, abs(c/n - (i+1)/256), abs(c/n - i/256))
print(f'os.urandom KS D = {D:.6f}  crit(0.01) = {1.63/math.sqrt(n):.6f}')"
```

| source | KS D |
|---|---|
| `os.urandom` (OS CSPRNG) | 0.004416 |
| `reva-20260821-usb.bin` | 0.004 |
| `arduino-20260822-usb.bin` | 0.005 |
| `idf-20260822-usb.bin` | 0.004 |
| critical value, n = 500,000 | 0.002305 |

The other 14 Onod tests, and the whole NIST battery, remain meaningful.

---

## What rev B invalidates, and what has to be re-run

*Written 2026-08-26, while rev B was being laid out, so the bring-up plan is a
record rather than a reconstruction. Everything above this line was measured on
**rev A** hardware. Rev B changes the ground reference, the power path and the
indicator drive, so most of it does not carry over.*

**The blunt summary: every entropy measurement from Stage 11 onward must be
re-run on rev B silicon.** Not because anything is suspected to be wrong, but
because the quantities those measurements characterise are properties of a
board that no longer exists.

### What changed, and why each one invalidates something

| Change | What it invalidates | Why |
|---|---|---|
| **2 layers → 4, with a solid unbroken GND plane on In1.Cu directly under the front end** | every noise-floor, coupling and PSD measurement | Return-current paths are different everywhere. This is the single largest change and it is an *improvement* — but an improvement still has to be measured, not assumed |
| **The cell's negative terminal now returns through the protector's FET pair** (`BATT_NEG` → Q5 → `GND`) | all battery-powered measurements | There is now ~30 mΩ of FET in series with the cell's return. On USB this changes nothing; on battery it is a new, current-dependent term in the analogue ground reference |
| **TP4056 → MCP73833** | the charging-condition measurements that were never taken | Different charger, different switching behaviour, different thermal profile. The "not captured while charging" gap in the list above is now a gap against a charger we have never measured at all |
| **Pip drive: PWM from five GPIOs → DC constant current from a PCA9955B** | KYB-28 in its entirety | This is the change that is *supposed* to close it. It must be demonstrated, not asserted — see the sweep below |
| **A second switching converter (LM2775, 2 MHz) on the UI rail** | the "one switching converter total" premise in the rev A schematic header | New source, new frequency, new load. It did not exist when anything above was measured |
| **Everything physically moved** — new outline, new placement, front end relocated | every measurement, weakly | Distances changed: the pump is now 46.8 mm from the zeners against rev A's ~15, and the radio 74.7 mm |
| **The cell protector's over-current trip is now set by a FET R_DS(on) we chose** (`DMG9926UDM`, 2 × 32 mΩ max) | nothing previously measured — this is a **new** measurement, see below | The S-8240A senses over-current as the voltage across the FET pair, so the trip current is a *consequence* of a part choice rather than a declared threshold. Nothing on the board reports it and no gate in this repo can see it |

### What does NOT need re-running

- **The conditioning pipeline.** XOR order, Von Neumann discard rule and
  xorshift32 constants are unchanged, and the ESP-IDF port was already shown
  to cost nothing (2026-08-22 entry). The firmware maths is not in question.
- **The front-end topology itself.** MMSZ5240B zeners, the two-stage band-pass
  chain, MMBT2222A and the LM393 are carried over unchanged and deliberately —
  rethinking them would have bought nothing and cost a full re-validation on
  top of the one rev B already forces.
- **The Onod KS-test finding** and the other 14 tests' interpretation. Those
  are properties of the analysis, not of the board.

  **A constraint on that carry-over, added 2026-08-27.** The `LM393DR` is the plain commercial grade, rated **0…+70 °C** (TI `SLCS005AH`, §5.2 and the `LM393DR` orderable row). The product's declared operating range is **0…+40 °C**, so the comparator's minimum *is* the declared minimum. That is fine as declared, and nothing needs to change — but note what `U2` does here: it digitises the avalanche noise, so **its input offset voltage is the decision threshold against the noise distribution**, and offset drift appears directly as raw-bit bias. Below 0 °C that behaviour is simply unspecified by TI.

  So the carry-over cuts both ways. Keeping the `LM393` is what preserves comparability with the NIST-validated bench build. But **widening the declared temperature range would force a grade change** — `LM2903DR` (−40…+125 °C) or `LM393BIDR` (−40…+85 °C), both Active in the same SOIC-8 `D` package — and those have different input-offset and propagation-delay specifications. **That is a re-characterisation of the entropy source, not a paperwork substitution**, and it would put this whole file back in scope. Anyone proposing a wider range should cost that in.

### Peak cell current vs the protector's trip — a new, load-bearing measurement

**Status: NOT MEASURED. This is an assumption stack, and it is recorded here
so that a measurement can falsify it.**

The S-8240A detects discharge over-current as the voltage across `Q5`'s FET
pair, so the trip current is set by a part we chose, not by a threshold anyone
declared:

| | |
|---|---|
| `V_DIOV` / `V_CIOV`, `S-8240ADQ-M6T1U` | **±0.050 V** (ABLIC Rev.3.3_00, Table 2 — the *variant's* row, **not** the 0.200 V series maximum on the front page) |
| `DMG9926UDM` R_DS(on), V_GS = 2.5 V | 25 mΩ typ / **32 mΩ max** (Diodes DS31770 Rev. 4-2) |
| Pair resistance, worst case | 64 mΩ |
| **Discharge trip, worst case** (V_DIOV at its 45 mV minimum) | **0.703 A** |
| Discharge trip, typical | ~1.0 A |
| `t_DIOV` (delay combination 4) | 8 ms |

Against an **estimated** peak cell current of **465–500 mA**, that is a
**margin of about 1.4–1.5×**. A 1.5× margin on a protection trip is not a
margin.

**The estimate, with its weakest term flagged:**

- **ESP32-C6 radio ≈ 300 mA.** Datasheet v1.5 Table 5-8 gives BLE TX at
  20.0 dBm = 315 mA peak; this product declares 18.46 dBm EIRP. Table 5-7
  gives 802.11b at 21 dBm = **354 mA**, and RED Art. 17(1) covers all
  configurations, so Wi-Fi is the worse case and it is *sustained* rather
  than bursty.
- **LED rail ≈ 150 mA referred to the cell. ⚠ UNVERIFIED.** Five LEDs on
  `+5V0_UI` through the LM2775 doubler, with the PCA9955B's per-channel
  current set by `R54` = 3.0 kΩ. **The PCA9955B datasheet could not be
  fetched**, so the 20 mA/channel figure behind this is an assumption, not a
  reading. At 5 × 20 mA out of a doubler, cell current ≈ 5 × 0.1 / (3.7 ×
  0.9) ≈ 150 mA. **Read the datasheet or measure the rail before trusting
  this number.**
- Mitigating: `C25` (10 µF), `C32` (10 µF) and `C16` (1 µF) buffer
  sub-millisecond bursts, and BLE TX duty is low.
- Aggravating: R_DS(on) rises roughly 1.5× at high junction temperature, and
  802.11b TX is not bursty.

**The procedure.** Measure true peak cell current, in series with the cell,
with a current probe or a sense resistor and a scope — not a multimeter, which
will average the bursts away. Conditions: **radio at maximum TX** (run
802.11b, not only BLE) **and all pips lit at full current**, simultaneously,
with the instrument acquiring. Record the peak and the duration above 0.5 A.

**What would falsify the current design:** any sustained excursion above
**0.70 A** for longer than **8 ms**. If that happens the DQ variant is wrong
for this board, and there is **no clean swap** — `V_DIOV` and `|V_CIOV|` are
both 50 mV on the DQ and cannot be separated. The only variant with real
discharge headroom is `S-8240AGJ` (V_DIOV 0.200 V → ~3.1 A trip, V_CIOV
−0.100 V → 1.56 A), and 3.1 A is arguably no longer protective for a small
pouch cell. **Do not reach for `ADZ`, `AEA` or `AEH`** — all have `V_CU` at or
below 4.25 V and would false-trip against a 4.20 V charger.

**One behaviour to expect if it does trip.** The DQ variant releases
discharge-overcurrent on *load disconnection*, and this board's load is
permanently attached. After a trip the board loses power, load current falls
to zero, `VM` rises past `V_RIOV` and it releases — so an over-current event
presents as a **reboot loop**, not a clean shutdown. Worth knowing before
someone debugs it as a firmware fault.

### The KYB-28 closure sweep — the one new procedure

KYB-28 has never been closed: rev A demonstrated that LED drive and converter
switching share a path acoustically, and moving the PWM carrier from 5 kHz to
25 kHz made it **worse**, which is the signature of intermodulation rather than
a carrier you can relocate. Rev B does not relocate it; it deletes it, by
driving the pips at DC with the PCA9955B's per-channel current DAC and parking
PWM at full scale.

That has to be demonstrated. Battery only, ESP-IDF firmware, 100 kHz sampling,
≥5 MB per condition, each condition repeated at cell 4.1 V and 3.4 V:

1. all pips dark
2. one pip solid at maximum current
3. all five solid
4. all five at 50% via the **current DAC** — DC, the intended mode
5. all five at 50% via **PWM at 5 kHz**  ┐ the two carriers rev A misbehaved
6. all five at 50% via **PWM at 25 kHz** ┘ on, included specifically to show
   that the DC mode is what fixed it
7. charging at full current, pips dark
8. charging at full current, all pips solid

Per condition: pre-XOR per-channel bias and serial correlation on BIT_A and
BIT_B; Welch PSD of each channel 0–50 kHz; the full NIST SP 800-22 battery on
the conditioned stream; and scope traces of +18 V ripple (AC-coupled, 20 MHz
BW) and the N_AV noise floor.

**Falsification criterion — KYB-28 closes only if all three hold in every
condition:** no PSD line in either channel rises more than 3 dB above the
condition-1 floor at the UI pump's 2 MHz alias, at the HV converter's
switching rate, or at any sum or difference of the two; per-channel bias moves
by less than 0.2% between conditions; and 16/16 NIST on the conditioned
stream. Any single failure keeps it open and forces DC-only pip drive with the
PWM path disabled in firmware.

### Two things to measure that rev A never did

- **Charging.** Listed as a gap above and still open. Now it is a gap against
  a charger we have never characterised.
- **The battery return path.** With the protector's FETs in the cell's negative
  leg, compare the front-end noise floor on USB against battery at full load.
  If there is a difference, that is where to look first.

### The charge pump landed — 2026-08-27

**Implemented.** The TPS61040 boost is gone (U5, L1, D4, R28, R29, R30, C18
deleted, and `N_SW` / `N_FB` / `HV_EN` with it) and the HV rail is now a
**7-stage Dickson charge pump**: 8 × 1N4148W, 7 × 68 pF C0G, clocked by an
MCPWM complementary pair at `RC_FAST_CLK ÷ 27` = **648.15 kHz**. There is no
inductor on the board any more.

Two further changes came with it and invalidate their own things:

| Change | What it invalidates | Why |
|---|---|---|
| **Boost → 7-stage Dickson charge pump on the HV rail** | every +18 V rail measurement, and the zener-bias entropy curve at its operating point | No inductor, so no switching magnetic near-field 49 mm from a 1 MΩ bias node — but also a new ripple spectrum, a new source impedance (159 kΩ against the boost's milliohms) and a rail that sits at **19.87 V, not 18.0**. R2/R14 went 1 M → **1.24 M** so the bias current lands back at the bench-validated 7.96 µA; that arithmetic has to be confirmed on silicon, because the 2026-08-22 experiment showed entropy moving 0.59 → 0.84 on bias current alone |
| **+5VA re-sourced from the LM2775 UI rail** through R66 (47 Ω) + FB1, instead of a 78L05 off the HV rail | the analogue supply's noise floor, and KYB-28 again | The analogue rail now shares a source with the pips. Chosen over a second LM2775 because no regulated 5 V charge pump in the survey has a sync input, so two of them would be two free-running ~2 MHz oscillators **beating at a frequency set by manufacturing spread** — which is how you manufacture an intermodulation signature by construction. Chosen over an LDO because an LDO's PSRR at 2 MHz is 20–30 dB against **75.8 dB** for the RC, and the LM2775's fixed 5 V output leaves no headroom to post-regulate anyway |

**The pump's own decorrelation test.** Capture with the pump running and the
radio idle, then sweep the MCPWM divider ±20 % around ÷27 and confirm no
spectral line in the conditioned stream tracks the pump frequency or any of
its first 20 harmonics folded about 100 kHz. The divider was chosen for the
largest *nominal* alias margin (3.70 kHz at the 2nd harmonic); **no divider
holds all 20 harmonics above 3 kHz across the RC's ±5 % drift**, so the test
is looking for a line that *tracks*, which is what a parked harmonic would do
and a sweeping one would not.

**The +5VA falsification test — its own condition, and load-bearing for
KYB-28.** Capture with **the pips changing state at the fastest rate firmware
allows**, against a static-pip control, with +5VA monitored. This is the
moment the shared rail's load actually steps: a 100 mA pip step moves the rail
~50 mV and `N_CMP` by 25 mV, and `N_REF` only tracks that out over
R12·C7 = 1.00 ms. Firmware requirement **F1** (ramp the current DAC over
≥ 10 ms) exists to make this test pass; the test is what proves it does. If
the ramp is ever removed, this is the measurement that should fail.

### Still open at the time of writing

- **Nothing on the HV rail architecture.** The question above is closed.
- The probe row moved: **TP2 and TP3 are no longer on the north edge**. They
  sit next to their own nodes now, which took `N_CMP` from 50.5 mm to 36.0 mm
  and `N_REF` from 53.3 mm to 28.4 mm. Any bring-up procedure that says
  "the probe row along the top" needs updating.
