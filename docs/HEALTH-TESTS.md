# Health testing — specification

**Status: specification only. No code written. Nothing in this document has been implemented.**

This specifies moving the QREG's health monitoring from "has a health check" to
"has SP 800-90B-shaped health testing", without changing a single output byte.

## The question this answers first: is NIST-compatible a mode?

Partly. The confusion is that "NIST-compatible" and "research-grade" are not
one axis but three, and only one of them is a mode.

| Axis | NIST wants | Research wants | Mode? |
|---|---|---|---|
| **Health testing** on the raw noise source | Mandatory (RCT + APT, pre-conditioning) | Wants it too — you cannot publish a session you cannot show was healthy | **No. Always on.** |
| **Output conditioning** | Vetted extractor (HMAC/CMAC/hash-df) before any use as key material | Un-hashed, so structure survives and captures stay comparable | **No — and it belongs on the host, not the device** |
| **Behaviour on health failure** | `shall not output` | Flag it, keep capturing, mark the block | **Yes. This is the only real mode.** |

So:

1. **Health tests are always on.** They are pure observers — they read the raw
   channel bits inside the existing ISR, keep a handful of integers, and never
   touch a conditioned bit. There is no cost to leaving them on and no reason
   to switch them off. Both NIST SP 800-90B and BSI AIS 20/31 v3.0 require the
   online test to run on *raw* random numbers; two independent standards bodies
   converge on exactly this point.

2. **The device always emits the same bytes.** Adding a "crypto mode" that
   emits extracted output would be a trap: a capture taken in one mode is
   useless for the other, and the mode is not visible in the bytes. One stream,
   always the same conditioning, forever — that is what keeps every capture in
   `docs/VALIDATION.md` comparable with every future one.

   **Extraction happens on the host.** For cryptographic use the SDK runs a
   vetted extractor (or, better, feeds the OS entropy pool and lets its CSPRNG
   extract). This is the shape OneRNG converged on after years of shipping, and
   it keeps the device a measurement instrument rather than a crypto module.

3. **The mode is what happens when a test fails.** `KYBOS_HEALTH_HALT`:
   - **off (default, research):** the failure sets a flag and increments a
     counter, streaming continues, and the flag is recorded per block so a
     session can be audited afterwards. A researcher needs the data around a
     fault more than they need the fault to stop the run.
   - **on (crypto):** output stops on failure, per 90B §4.3 and AIS-31 PTG.2.5.

   Whichever way this is set, the SDK must refuse to hand bytes from a
   flagged block to any crypto-facing path. Enforcement lives on the host;
   the device reports the truth either way.

> Say **"90B-shaped health testing"**, never "90B validated". Validation is a
> lab-mediated, five-figure ESV process aimed at FIPS module vendors, requires
> revalidation on every BOM change, and is neither required nor proportionate
> for a research instrument that makes no cryptographic claim.

## What is wrong today

`z` is computed from `s_out_ones / s_out_count` — the **post-XOR,
post-Von-Neumann, post-PRNG** stream. Von Neumann already forces that stream
unbiased by construction for any i.i.d. source, so a monobit test downstream of
it is close to tautological. It is a fine output-quality readout and a poor
health test. It should be kept and **relabelled**, not deleted.

The raw duty guard (`0.02 < duty < 0.98`) is correctly placed — pre-XOR, on the
raw channels — but is far too loose. At duty 0.98 a channel retains
`-log2(0.98)` = **0.029 bits of min-entropy per sample**, a 97% entropy loss,
and the guard waves it through. It is a *channel-alive indicator*, and calling
it that is both accurate and fair to what it does well.

### The failure mode nothing currently catches

A channel that **oscillates** rather than dies. Injection-locking to the sample
clock, ringing, or digital feedthrough gives a `0101…` pattern with duty
exactly 0.5, a high Von Neumann yield, and a clean `z`. Every present check
passes while the channel carries zero entropy.

Worth knowing: **neither RCT nor APT catches this either.** `0101…` has no
repeats (RCT blind) and sits at 512 of 1024 (APT cutoff 589 — blind). SP 800-90B
§4.3 requirement 8 names this exact case and obliges the developer to add their
own test for it. So step 3 below is not optional garnish; it is the requirement.

Two claims that are **not** true, and should not be used to justify this work:

- *"If both channels die the output becomes pure xorshift32 and `z` reports
  healthy."* It does not. Stuck channels make `a ^ b` constant, Von Neumann
  discards every pair, and the stream **stops entirely**. The debiaser is
  itself a strong stuck-at detector, and the duty guard catches it too.
- *"`vn_yield` is unused."* It is reported, and it is already the most
  sensitive signal present — see step 5.

## Step 0 — measure H first. Everything below depends on it.

Every cutoff is a function of the per-channel min-entropy `H`. **Do not guess
it.** Capture ≥1,000,000 raw samples per channel and run NIST's own tool:

```sh
# https://github.com/usnistgov/SP800-90B_EntropyAssessment
ea_non_iid -i -a raw_channel_a.bin 1
```

Raw per-channel bits are already obtainable with the logic-analyser path behind
`host/prexor.py` — the same captures that back the pre-XOR common-mode check in
`docs/VALIDATION.md`. No firmware change is needed to get them. (A diagnostic
raw-streaming command would be more convenient and is worth considering
separately; it is not a prerequisite.)

Use the **non-IID** track unless the IID claim survives §3.1.2 of 90B, which
for a physical avalanche source it generally will not. The non-IID track runs
ten estimators and takes the minimum.

For orientation only — measured raw duty is ~0.46, which if the source were
i.i.d. would give H ≈ 0.889. The real figure will be lower.

| duty | p_max | H (bits) | RCT cutoff | APT cutoff |
|---|---|---|---|---|
| 0.500 | 0.500 | 1.0000 | 21 | 589 |
| 0.480 | 0.520 | 0.9434 | 23 | 609 |
| **0.460** | **0.540** | **0.8890** | **24** | **629** |
| 0.440 | 0.560 | 0.8365 | 25 | 650 |
| 0.400 | 0.600 | 0.7370 | 29 | 689 |
| 0.350 | 0.650 | 0.6215 | 34 | 738 |
| 0.300 | 0.700 | 0.5146 | 40 | 786 |
| 0.200 | 0.800 | 0.3219 | 64 | 879 |
| 0.100 | 0.900 | 0.1520 | 133 | 965 |

`RCT C = 1 + ceil(-log2(α) / H)`, `APT C = 1 + CRITBINOM(1024, 2^-H, 1-α)`,
both at α = 2^-20 (90B §4.4; the acceptable band is 2^-20 to 2^-40).

## Step 1 — Repetition Count Test, per raw channel, pre-XOR

90B §4.4.1. State per channel: last value, run length. Two compares per sample.

```
on each raw sample X for channel c:
    if X == last[c]:
        run[c] += 1
        if run[c] >= RCT_CUTOFF: fail(RCT, c)
    else:
        last[c] = X; run[c] = 1
```

Catches catastrophic failure — rail latch, comparator saturation, HV collapse,
disconnected channel — within ~24 samples (240 µs at 100 kHz) rather than the
current one full 20,000-bit block. 90B is candid that this is all RCT does:
"it is able to detect only catastrophic failures of a noise source."

## Step 2 — Adaptive Proportion Test, per raw channel, pre-XOR

90B §4.4.2. **W = 1024** for a binary source (512 is for non-binary — do not
use it here). Non-overlapping windows.

Use 90B's optional binary extension: count occurrences of the window's first
value `B`, and flag on **either** `B >= C` **or** `W - B >= C`. This catches
either symbol dominating on the first window rather than the second, and costs
one extra compare.

Catches gradual bias drift, which is the failure the current duty guard is
nominally for and is ~30× too loose to detect. At H = 0.889 the APT cutoff is
629 of 1024 — i.e. duty drifting past ~0.61 trips it, against the duty guard's
0.98.

## Step 3 — alternation test, per raw channel, pre-XOR (developer-defined)

Required by 90B §4.3 requirement 8, which names periodic output explicitly, and
the only test here that catches the injection-locking failure mode.

Count transitions (`X != prev`) over a 1024-sample window and bound it on
**both** sides around the expected value:

```
expected transitions ~= 2 * p * (1-p) * W       (p = channel duty)
flag if transitions > ALT_HIGH  (0101... -> 1023)
flag if transitions < ALT_LOW   (long runs RCT might straddle)
```

Set the bounds from the measured duty with the same 2^-20 false-positive
budget. This is a developer-defined test, so if it were ever submitted it would
need §4.5-style simulation evidence — worth generating anyway as a sanity check
on the bounds.

## Step 4 — start-up test

90B §4.3 requirement 4: run the continuous tests over **at least 1024
consecutive samples** before releasing any output. The existing 1 s warm-up in
`app_main` already discards far more than that; this formalises it by gating
output on the tests passing rather than on a timer. Samples used for startup
testing may be released or discarded — either is allowed.

Report as `startup_passed` in the status JSON.

## Step 5 — gate `healthy` on `vn_yield`

Nearly free, and it catches the correlated-channel case that duty, monobit and
RCT all miss. For an i.i.d. source the Von Neumann acceptance rate is exactly
`2q(1-q)` where `q = pa(1-pb) + pb(1-pa)` from the two raw duties. Positive
correlation between successive samples pushes the measured yield below that
prediction; the oscillation case pushes it above.

The prediction is already computable on-device from the raw duty counters.
Flag when `|vn_yield - 2q(1-q)|` exceeds a bound set from the block size. The
2026-08-22 high-rate sweep measured this gap at 0.002-0.003 across 100-200 kHz,
so a bound of ~0.02 is loose enough not to chatter and tight enough to be
meaningful.

## Step 6 — on-demand test

90B §4.3 requirement 5: the source **shall** support on-demand testing, and it
shall include at least the start-up tests. Add a one-byte command (USB and BLE
CTRL) that re-runs them. §4.2 permits implementing this by simply restarting
the sampler, which is close to free.

## Step 7 — tighten and relabel the existing checks

- Narrow the duty guard from 0.02/0.98 to a band derived from the measured
  duty (e.g. ±0.05), still far looser than APT so it cannot chatter. Document
  it as the **total failure test** — which is what AIS-31 PTG.2.5 calls this
  exact thing, and is a fair description of what it does well.
- Keep `z`, rename the field to `z_out`, and document it as an output-quality
  indicator for research use, **not** a health test. For calibration: rngd's
  FIPS 140-2 monobit accepts 9,725-10,275 ones per 20,000 bits, i.e. ±3.89σ.
  The current ±2.5σ is *stricter* than the industry norm and false-flags about
  1.24% of blocks — which matches the ~1.3% observed in every validation run.

## Status JSON additions

Additive only, so `host/capture.py` and every committed capture stay
schema-compatible:

```
"startup_passed": true,
"rct":  {"a": 0, "b": 0},      # failure counts since boot
"apt":  {"a": 0, "b": 0},
"alt":  {"a": 0, "b": 0},
"yield_gap": 0.002,            # measured minus predicted VN yield
"halt_on_fail": false
```

`healthy` becomes the AND of the raw-channel tests. `z` is retained as `z_out`.

## What explicitly does not change

- **Not one output byte.** All tests are observers on the raw channel bits.
- The XOR order, the Von Neumann discard rule, the xorshift32 constants.
- The Von Neumann yield, the roll side-tap, the exactly-once transport rule.
- Comparability of every capture in `docs/VALIDATION.md`.

## Cost

Roughly 70-80 lines in `kybos_sampler.c`, a few dozen bytes of state, under ten
integer operations per sample. At 100 kHz on a 160 MHz C6 that is comfortably
inside the ISR budget — but note the 2026-08-22 finding that the ISR saturates
somewhere between 200 and 300 kHz, so **measure the ISR execution time before
and after**, and re-run the high-rate sweep. If the operating rate is ever
raised, this work consumes part of the headroom.

## Corroboration

macOS runs exactly these two tests on its own entropy source and exposes them:

```
kern.entropy.health.repetition_count_test.failure_count: 0
kern.entropy.health.adaptive_proportion_test.failure_count: 0
kern.entropy.health.startup_done: 1
```

Matching that vocabulary is a credibility win with precisely the audience that
will check.
