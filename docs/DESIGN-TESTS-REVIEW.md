# Adversarial review of `docs/DESIGN-TESTS.md`

**Reviewer: second hardware engineer, reading cold. Written 2026-08-29 on
`keycap-tight`, against `DESIGN-TESTS.md` as of `ad759f0`.** Nothing was
implemented and no design file was touched. `DESIGN-TESTS.md` is deliberately
left unedited so the two can be read side by side.

---

## Verdict, in plain language

**The plan is right about the big thing and wrong about several of the
numbers, and the numbers are what someone would spend 3.5 days building.**

1. **Build test #1 (the netlist threshold checker). It is the right test.**
   But it needs about **two days, not one**, because three of its nine
   assertions are wrong as written and two of the datasheets it depends on are
   not on disk.
2. **The headline claim is half true.** The checker really would have caught
   **`Q5`**. It would **not** reliably have caught **`R52`** — the assertion
   that catches `R52` only exists because someone had already found `R52`, and
   its threshold (5 mA) appears nowhere in the record. A checker written
   before the defect, from ABLIC's own datasheet, would have passed 330 Ω.
   That is worth knowing, because the whole case for the suite rests on it.
3. **Cut or rescope test #2 (the pump).** I ran four published `1N4148` model
   cards through one identical Dickson deck and got **22.5 V to 27.9 V** — a
   **24 % spread**, against an assertion band of ±8 %. The plan's claim that
   the 1N4148 model is "identical across every SPICE distribution" is **false**,
   and this particular circuit is the worst possible place for it to be false.
   As specified, test #2 tests the model, not the board.
4. **The filter's 70 dB floor detects nothing.** I reproduced the plan's own
   figures, then ran its own fault injection: **`C2` 10 µF → 100 nF still gives
   84.7 dB at 2 MHz and passes.** So does deleting the ferrite bead (94 dB), so
   does deleting `C24` (76 dB). The injection table says that row must go red.
   It does not.
5. **Do not build the 0.61 % / mV number, and do not put it in the compliance
   file.** It is exactly `0.399 / σ`, where σ is the signal size at the
   comparator — a quantity nobody knows, because it comes from the avalanche
   diode the same document says cannot be modelled. Halve the assumed signal
   and the number doubles. It is a right-looking invented figure, which is the
   failure this project has logged twice.
6. **The `setseed` finding is correct and I reproduced it exactly.** Keep it,
   keep the meta-injection.
7. **Roughly 2.5 days of the 4.5 is worth building.** The rest is either
   busywork or actively misleading.

---

## What I verified, and how

Everything below was re-derived or re-run from primary sources on this machine
— `ngspice-47`, Python, and the PDFs already in `docs/datasheets/`. Where I
could not check something I say so.

| claim | status |
|---|---|
| 84.8 dB at 648.15 kHz through the `+5VA` filter | **REPRODUCED** — I get 84.69 dB on an independently built deck |
| ~122 dB at 2 MHz through the full network | **REPRODUCED to within 3 dB** (119.4 dB with my parasitics) — and it is as meaningless as the plan says |
| ngspice's default seed is not fixed | **VERIFIED by experiment** — no `setseed`: two runs differ; `setseed 12345`: byte-identical |
| eFuse `R_ILM` 1780 Ω → `I_LIMIT` 1.09 / 1.17 / 1.24 A | **VERIFIED** against `docs/datasheets/TPS2595_TI.pdf`, Electrical Characteristics, on disk |
| `V_CLAMP(max)` 5.7 V → 7.07 W | **VERIFIED**, same document (note: `V_CLAMP` 5.2/5.45/5.7 V is a different row from `V_OVC` 5.5/5.7/5.9 V; the plan uses the right one) |
| `R43` 4.02 kΩ → 248.8 mA nominal | **VERIFIED** arithmetic |
| JEITA hot trip = 45.0 °C | **VERIFIED** — I derive 44.98 °C independently |
| JEITA cold trip = 0.0 °C | **REFUTED at typicals** — see finding 3 |
| front-end DC: 350 µA emitter, 3.21 V collector, 2.50 V `N_CMP` | **VERIFIED** by hand from the netlist (I get 353 µA, 3.20 V, 2.500 V). No SPICE needed for any of it |
| the naive pump run is ~37 minutes | **arithmetic confirmed** (202 kΩ × 9.4 µF = 1.90 s, 5τ = 9.5 s, ÷ 4.3 ms/s = 36.8 min) |
| the 1N4148 model is identical across distributions | **REFUTED** — see finding 4 |
| `MMSZ5240B` `V_Z` at 8 µA is unspecified | **CONFIRMED**, and nothing short of a bench measurement helps — see finding 8 |
| TI WEBENCH power-IC models are encrypted | **not re-checked.** The plan is scrupulous about the scope of its own evidence (`TPS63900`, not the eFuse) and I have no reason to doubt it |
| the Diodes portal 403 | **not re-checked** |

---

## Finding 1 — the `Q5` claim stands; the `R52` claim does not

This is the load-bearing claim of the whole document, so I reconstructed both
defects from the commits rather than from the prose.

### `Q5` — the claim holds, but the assertion is a tautology at its top end

`DMG1024UV` (450 mΩ per FET, ~0.9 Ω round trip) was replaced by
`DMG9926UDM-7` in `f9244d5`. The record is explicit that the defect had first
been **logged as a footprint mismatch** and that this was the wrong reason.

**Would a threshold checker have fired?** *Yes, honestly yes.* The S-8240A's
central design equation is `I_trip = V_DIOV / R_DS(on)_total`. Anyone writing a
checker for a battery protector writes that equation, because it is the whole
point of the part — not because they already knew the answer. 0.9 Ω → 56 mA
against a 249 mA charge current fails any sane bound. **This claim survives.**

**But the assertion as written has two defects.**

- **The upper bound of 64 mΩ is the incumbent part's own datasheet maximum**
  (2 × 32 mΩ at `V_GS` = 2.5 V), not a derived limit. The part therefore sits
  **exactly on the boundary**, not inside it. Any rounding, or a decision to
  use the 4.5 V figure (2 × 28 = 56 mΩ) or a hot-corner value, flips the test
  arbitrarily.
- **The stated reason does not produce the stated number.** The plan says
  "trip must stay above the 276 mA worst-case charge current". Solve that and
  you get `R_pair ≤ ~165 mΩ`, not 64 mΩ — a factor of 2.6 out. Also
  `EU-COMPLIANCE.md` §4.7.6 gives the same bound with **249 mA**, not 276 mA.
  A red test whose failure message states a reason that is wrong by 2.6× is
  how a legitimate substitution gets waved through as a false alarm.
- Related: **the repo carries two different `R_DS(on)` figures for the same
  part** — §4.7.6 says "44 mΩ typical / 56 mΩ max", `gen_qreg_sch.py` and two
  commit messages say "32 mΩ max @ V_GS 2.5 V". Resolve that against
  `docs/datasheets/DMG9926UDM_Diodes.pdf` **before** writing the constant
  table, or the test will bless whichever number went in.

**Fix:** state the two bounds with the constraints that actually generate
them — lower = the 15 W PS1 inversion (17 mΩ, which *is* properly derived in
§4.7.3); upper = the largest `R_pair` at which `I_trip(min)` still clears the
worst-case **discharge** current with a stated margin. And say which gate
drive the datasheet figure is read at.

### `R52` — this is the weak claim, and it is the one being advertised

`R52` 330 Ω → 1 kΩ plus a new clamp `D14` (`PMEG2010AEH`), landed in `f9244d5`.
Three problems with "the checker would have caught it":

1. **The threshold is invented.** `(4.2 − V_F)/R52 ≤ 5 mA` — I searched
   `EU-COMPLIANCE.md`; **"5 mA" appears nowhere.** The figures actually in the
   record are 9.1/10.6 mA (the defect), ~3.5–4 mA (the fix), and 10 mA (a
   datasheet test condition). 5 mA is a round number chosen between the two.
   Rule: *cite the document, not the number.* This is a number with no
   document.
2. **It is the wrong physical quantity.** The IC is not damaged by current; it
   is damaged by `V_DD` going more than 300 mV below `V_SS`. The binding chain
   is `I_fault → V_F(D14, I, T) → must stay under 300 mV`, and §4.3 says the
   margin at the declared 0 °C floor is about **40 mV**. The plan's assertion
   treats `V_F` as a fixed input and asserts the current instead — it checks
   the intermediate variable and skips the one that bites.
3. **It is retrospective.** 330 Ω is ABLIC's own Table 15 typical, and it is
   inside ABLIC's stated 270 Ω–1 kΩ range. A checker written from the ABLIC
   datasheet, before anyone noticed the connector, **would have passed 330 Ω
   and been right to**. The assertion only exists because the fault case —
   a user-fittable reversible connector — was already known. That is a
   perfectly good *regression* test. It is not evidence that the method
   discovers this class of defect.

**Say that plainly in the test file.** The suite is a regression net over
faults someone has already thought of. That is worth building. Claiming it
would have found `R52` cold oversells it, and this repo's whole culture is
about not doing that.

**Also, the assertion is one-sided.** `R52` = 4.7 kΩ passes it comfortably and
puts the part outside ABLIC's qualified 270 Ω–1 kΩ range and breaks the
`R52 × C29` filter footnote. Make it two-sided: `270 Ω ≤ R52 ≤ 1 kΩ`.

**And `D14` is checked only for presence.** Substitute a `1N4148` for the
`PMEG2010AEH` — same designator, same SOD-123F land, same net — and the test
goes green while a 0.65 V forward drop drives the S-8240A **350 mV past its
absolute maximum, continuously**. That is `Q5` in a third costume, it is
already a listed injection risk in spirit, and the plan's assertion cannot see
it. **Assert the part identity and `V_F` at ~4 mA and 0 °C, not the presence
of a designator.**

**Blocker, practical:** requirement §4.4 says a missing PDF must fail the
test. `docs/datasheets/` currently holds DMG9926UDM, S-8240A, MCP73833,
TPS2595, LM2775, TLV755P, PCA9955B, ESP32-C6. It does **not** hold
`PMEG2010AEH` or `LM393`. So the `R52`/`D14` assertion — the headline one —
cannot run on day one. Acquire those two first.

---

## Finding 2 — the eFuse assertion is hard-coded where it should be derived

`I_LIMIT(min) > 695 mA` is right, and I verified both halves of the sizing
against TI's own table on disk. But **695 mA is a constant typed into the
test**, while the two largest contributors to it are set by resistors in the
netlist: `R43` (charger, 276 mA) and `R54` = 3.0 kΩ (five pips, ~196 mA
through `U11`). Change `R54` to 1.5 kΩ and the budget goes to ~890 mA, above
`I_LIMIT(min)`, and **the test stays green** because it never recomputes the
sum. That is the `verify_fab_package.py` shape: a check comparing an artefact
to a number that no longer describes it.

**Fix:** derive the current budget from `qreg.net` — `R43` → charger,
`R54` → pip current — and add the fixed datasheet figures for `U1`/`U10`. Then
add `R54` 3.0 k → 1.5 k as an injection.

**Second, smaller:** TI tabulates `I_LIMIT` at exactly **three** resistor
values (487 Ω, 1780 Ω, 4420 Ω). Both proposed injections (`R64` → 4.7 k and
→ 0.75 k) land off that table, so the test needs a documented equation path
with its own (worse) tolerance. Either move the injections onto 487 Ω and
4420 Ω, or — cleaner — assert `R64 == 1780 Ω` outright, because being on one
of TI's three tabulated points is itself the reason this value is good.

**Third, and this one is new:** the same datasheet page tabulates two rows
labelled *"Single Point Failure Test IEC 62368-1"* — `R_ILM` **open** → 0 A
(safe), `R_ILM` **shorted to GND** → circuit-breaker threshold **3 A**. At
5.7 V that is **17.1 W — outside PS1**. A single solder defect on `R64`
therefore undoes the PS1 argument the eFuse exists to make. Nothing in the
plan, and nothing I found in §4.7.9, covers the shorted case. This belongs in
the compliance file more than in the test suite, but the test can assert it
cheaply.

---

## Finding 3 — the JEITA assertion is tighter than the IC's own tolerance

The plan holds this up as the clean finding — "demonstrably re-derived, not
copied" — and proposes to assert **0.0 °C / 45.0 °C ± 0.5 °C**.

I re-derived it independently from `docs/datasheets/MCP73833-4_Microchip_2009.pdf`
(`I_THERM` 50 µA, `V_T1` 1.20/1.23/1.26 V, `V_T2` 0.235/0.25/0.265 V) against
the netlist topology (`R58` 249 Ω in series, `R59` 150 kΩ and `RT1` in
parallel to GND):

| corner | cold trip | hot trip |
|---|---|---|
| **typical** `V_T1` 1.23 / `V_T2` 0.25 | **−0.65 °C** | **44.98 °C** |
| datasheet min | 0.00 °C | 47.01 °C |
| datasheet max | −1.29 °C | 43.10 °C |

**The hot trip is confirmed: 45.0 °C at typicals.** The cold trip at typicals
is **−0.65 °C**, not 0.0 °C — 0.0 °C comes out only at `V_T1` = 1.20 V, the
datasheet **minimum**. So the quoted pair mixes a typical for one end with a
minimum for the other. That may have been deliberate worst-casing, but it is
not what "0.0 °C and 45.0 °C" reads as.

**More importantly, the assertion as specified is red on a correct board.**
±0.5 °C is narrower than the spread the MCP73833's own thresholds produce:
**1.3 °C at the cold end and 3.9 °C at the hot end.** Add the NTC's own beta
tolerance (typically ±1 %, worth another ~0.4 °C) and the netlist's part
identity — `RT1` is only `"10k_B3380"`, with no MPN and no R/T table — and the
number cannot be evaluated reproducibly at all.

**Fix:** name the NTC part, take its R/T table or beta-with-tolerance from its
datasheet, and assert the *window*, e.g. cold trip in −2…+1 °C and hot trip in
42…48 °C — or better, assert the thing that actually matters: that the trips
bracket the declared 0–40 °C operating range. Then add an injection that
substitutes a 100 kΩ NTC, which passes every presence check and moves the
window by 40 °C.

---

## Finding 4 — the pump test measures the diode model, not the design

This is the finding I would act on hardest.

`DESIGN-TESTS.md` §2 says: *"the 1N4148 Gummel-Poon/diode model is
public-domain and identical across every SPICE distribution."* **That is not
true.** I built one 7-stage Dickson deck (68 pF flying caps, 648.15 kHz, the
netlist's own 1.24 M / zener load), settled it, and swapped only the diode
model card:

| `1N4148` model card | settled `+HV_RAW` |
|---|---|
| ngspice default `D()` | 27.4 V |
| Philips/NXP-style (`CJO` 7.0 p) | **22.5 V** |
| Fairchild/onsemi-style (`CJO` 4 p) | 25.9 V |
| Vishay-style (`CJO` 0.9 p) | **28.0 V** |

**A 5.5 V / 24 % spread from four equally legitimate published cards, on an
identical deck.** The proposed assertion band is 18.0–21.0 V (±8 %). Whichever
card you pin, three of the other four fail the test on a correct board.

The mechanism is specific and it makes this circuit the *worst* candidate for
a generic model: the flying capacitors are **68 pF**, and the diodes' own
junction capacitance ranges from 0.9 pF to 7 pF across those cards. That is
1–10 % of charge stolen per stage, compounded seven times. On top of which the
part fitted is **`1N4148W` in SOD-123**, whose junction capacitance is not the
DO-35 part's, and none of these cards is for it.

Two further consequences the plan does not draw:

- **The bias assertion (6.5–9.5 µA per chain) is worse, not better.** It is
  `(V_18 − V_Z)/1.24 M`, so it is set by the diode card *and* by the admittedly
  fabricated zener model. The plan calls it "the assertion that catches
  'changed the rail, left `R2` alone'". It cannot, because it cannot
  distinguish that change from a model choice.
- **My own deck lands at 22.5–28 V, the plan's at 18.69 V, and the generator
  comment says 19.87 V.** Three decks, three answers, a 9 V span. Any of them
  can be defended. That is exactly the "beautiful number from a cartoon"
  problem the plan correctly identifies for the 122 dB filter result — and then
  does not apply to its own pump.

**Fix, if it is built at all.** Assert only the model-independent content:
- output impedance against the closed form `R_out ≈ N/(f·C_fly)` (which the
  plan already computed as 159 kΩ vs 202 kΩ — that comparison is the real
  test),
- the *scaling*: removing a stage must change the open-circuit rail by
  approximately one stage's worth, which holds across every model card,
- the clock-alias margin, which is pure arithmetic and needs no deck at all.

And if an absolute voltage is asserted, **commit the exact model card with its
SHA-256 alongside the datasheet constants**, and label the number as
model-determined. The plan pins the simulator version; it does not pin the
model, and the model is the bigger variable by far.

**Cost verdict: this is the two-day item, and as specified it is negative
value.** The model-independent version is half a day.

---

## Finding 5 — the capacitor-shrink trick is sound, for a reason the plan does not give, and its self-check is nearly vacuous

**Is it sound?** Yes, here, to about half a percent. I measured it directly by
settling the same deck at three smoothing values:

| smoothing capacitance | settled rail |
|---|---|
| 100 pF | 26.32 V |
| 1 nF | 25.89 V |
| 10 nF | 25.80 V |

Converging geometrically on ≈25.78 V, so shrinking to 1 nF costs about
**+0.4 %**, and 100 pF costs +2.1 %. The error is **systematic and one-signed**,
not noise.

**The mechanism, which the plan should state:** shrinking the output capacitor
enlarges the output ripple, and the load is not linear (zeners near their
knee, plus the last ladder diode). A nonlinear load rectifies ripple, so the
mean current at a given mean voltage changes. That is Jensen's inequality, and
it is the general condition under which this trick silently gives a wrong
answer.

**State the conditions where it fails:**
- a load with real curvature over the enlarged ripple (a diode knee, a
  transistor turning on, anything logarithmic) — the smaller you shrink, the
  more the answer moves, and it moves in one direction;
- **any feedback loop**, where the smoothing capacitor is a compensation
  element and removing it changes the operating point or the stability;
- **startup.** The small-cap run answers *"where does it sit once it gets
  there"*, never *"does it get there"*. A pump that cannot start into 9.4 µF —
  or a `HV_EN` sequencing problem — is invisible to both runs. If startup time
  is ever a question, the 37 minutes is the honest price.

**The self-check does not work.** The plan says *"run 2 is also a check on
run 1: if the primed values were wrong, the node drifts instead of holding"*,
and calls that the house rule of two independent statements. Do the arithmetic:
over a 500 µs window against τ = 1.9 s, a priming error `ΔV` drifts by only
`ΔV × 2.6 × 10⁻⁴`. For that drift to break the **1 mV** ripple assertion you
need `ΔV > 3.8 V`. **Run 2 cannot detect a 1 V priming error.** It is a check
that passes by not looking — which is the specific failure this repo keeps
logging, appearing inside the argument for how to avoid it.

**Fix, and it is cheap:** run the DC solve at **two** shrink factors (1 nF and
10 nF) and assert the two answers agree to within 1 %. That is a genuine
independent statement, it costs another 1.4 s, and it directly measures the
one error the trick can introduce.

**One inconsistency worth naming:** the filter deck derates `C2` from 10 µF to
6 µF for DC bias, correctly. The pump deck uses the nameplate 4.7 µF for
`C19`/`C1`, which are 50 V ceramics at 18 V — the repo's own doctrine says
those lose roughly half their capacitance. Two decks in one document, two
derating policies.

---

## Finding 6 — the filter's 70 dB floor cannot detect a single-element failure

I built the network from `qreg.net` (`+5V0_UI` → `R66` 47 Ω → `+5VA_REG`
[`C24` 1 µF] → `FB1` → `+5VA` [`C2`, `C14`, **`C8`**], loaded by the analogue
rail's ~2.3 kΩ). I reproduce the plan's figures: **84.69 dB at 648.15 kHz**
(plan: 84.8) and ~119 dB at 2 MHz (plan: 122.7). Both stand.

Then I ran the corruptions. The `C2` row is on the plan's own stated network
(no `C8`, unloaded), so it is directly comparable to its 122 dB figure; the
other rows are on the full netlist-derived network. Both give the same verdict:

| corruption | attenuation at 2 MHz | vs the proposed ≥ 70 dB |
|---|---|---|
| baseline | 119.4 dB | pass |
| **`C2` 10 µF → 100 nF** — *the plan's own listed injection* | **84.7 dB** | **PASSES — the injection does not fire** |
| `FB1` replaced by a 0 Ω link | 94.4 dB | passes |
| `C24` removed | 76.3 dB | passes |
| `R66` 47 Ω → 0.5 Ω | 80.4 dB | passes |
| `C14` removed | 119.4 dB | passes |
| `C8` removed | 119.4 dB | passes |

**No single-element failure in this filter fires the 2 MHz assertion.** The
row in §4's injection table — *"`C2` 10 µF → 100 nF → must fail §3.3 2 MHz
attenuation"* — is false. It would have been discovered on the day the table
was run, which is the plan's own strongest argument for having the table; but
it means the table has not been run, and the plan presents it as the deliverable.

**The 648.15 kHz assertion, by contrast, works.** `C2` → 100 nF gives 50.9 dB
against a ≥ 60 dB floor: **red.** The genuinely new frequency is also the
genuinely useful assertion. That is a good call by the plan and it should be
kept.

**Is the layout-dominance argument sound?** Directionally yes — above roughly
60–80 dB the achieved isolation on a real board is set by ground impedance and
stray coupling, not by the lumped network — and refusing to publish 122 dB is
correct. But the plan then uses that argument to set the assertion **50 dB
below what the network delivers**, which converts a good instinct about
publication into a test that checks nothing. The two jobs are different and
should be separated:

- **The board claim** stays the conservative single-pole **75.8 dB**, which is
  what `VALIDATION.md` already publishes. Nothing needs to change there.
- **The test** should bound the *network*, tightly, and be labelled as such:
  "≥ 110 dB at 2 MHz — this bounds the lumped network, not the board." Plus
  the values and topology read from `qreg.net`, plus the no-peaking sweep.

**And cut the bead-curve acquisition.** The plan budgets half a day for three
vendor impedance curves. On the pass conditions as written, deleting the bead
entirely still passes; even under a tightened bound the bead's exact curve
moves the answer far less than `C2` does. Buy the curve when someone proposes
changing the bead, not before.

**Cost verdict: this is a two-hour test, not half a day plus curves.**

---

## Finding 7 — the 0.61 % / mV figure is an artefact of an invented amplitude

This is the number the plan calls "the first number on the comparator-offset →
bit-bias sensitivity" and expects to land in `EU-COMPLIANCE.md` §4.3. **It
should not be built and it must not be quoted.**

The comparator compares the signal against its own 1 ms moving average, so the
duty cycle at offset `V_os` is `P(x − ⟨x⟩ > V_os)`, and the slope at zero is
just the probability density at zero:

```
d(duty)/d(V_os)  =  1 / (σ √(2π))   =   0.399 / σ      [Gaussian]
```

where **σ is the RMS of the signal at the comparator input**. I checked this
numerically over 2 M samples per point:

| σ at the comparator | measured slope | closed form `0.399/σ` |
|---|---|---|
| 28 mV | 1.417 % / mV | 1.425 |
| **65 mV** | **0.614 % / mV** | 0.614 |
| 130 mV | 0.308 % / mV | 0.307 |

So **0.61 % / mV is precisely the statement "σ = 65 mV"** — and nothing else.
Three consequences:

1. **It is inversely proportional to a number nobody knows.** σ is set by the
   amplitude of the injected stimulus times the front-end gain. The stimulus
   amplitude is, by the plan's own §3.4, uncalibrated — it is "a plausible
   signal" — and the real amplitude comes from the avalanche diode, which
   §1.1 and §3.4.4 correctly say cannot be modelled. Halve the assumed
   amplitude and you publish 1.2 % / mV; double it and you publish 0.3 %.
2. **It also depends on the stimulus's distribution shape.** Same σ, uniform
   instead of Gaussian: **0.446 % / mV**, 27 % lower. Another free parameter.
3. **It needs no simulator.** It is one line of arithmetic given σ. SPICE
   contributes nothing here except σ, and σ is the one thing SPICE cannot know.

**This is the project's own logged failure mode, exactly:** a plausible number,
carrying a decimal place, about to be cited. It is worse than the 122 dB case,
because 122 dB is obviously too good and this one looks reasonable.

**What to say instead**, and it is a genuinely useful sentence:

> Raw-bit bias sensitivity to comparator offset is `0.399/σ` per volt, where σ
> is the RMS signal at `U2`'s input. **σ has not been measured.** Once it is
> (one scope measurement at `TP2` on the first article), the ±5 mV `LM393`
> offset spec converts to a bias figure directly, with no simulation.

**The assertion built on it is also weaker than it looks.** "≤ 1.5 % duty per
mV" is the statement "σ ≥ 26.6 mV" — i.e. it permits the front-end gain to
fall by **2.4×** before firing. It catches the proposed `R7` 5.1 k → 510 R
injection (a 10× collapse) and would sail through a 2× one. If gain is what
you want to guard, measure gain.

**The rest of §3.4.3 is the good part and should survive.** *No clipping at
10× nominal*, *still transitions at 1/10× with ≥ 100 transitions*, *`N_REF`
tracks `N_CMP` within 25 mV*, *A/B channels within 5 %*, *DC-drift rejection* —
none of these depends on the absolute stimulus amplitude, all of them catch
real silent failures, and the clipping-rectifies-into-bias argument is the
best single insight in the document. Keep them; drop the slope.

---

## Finding 8 — `MMSZ5240B` at 8 µA: confirmed, and what would actually help

**Confirmed.** The datasheet characterises `V_Z` at `I_ZT` = 20 mA. At 8 µA —
2500× lower — the part is in the soft knee and its voltage is neither specified
nor extractable from the curves. No SPICE model rescues this, because there is
nothing to fit to. The plan is right.

**Two things worth adding.**

- **State the coupling to §3.2.** Bias current is `(V_18 − V_Z)/1.24 M`, so
  `dI/dV_Z` = −0.81 µA/V. A 1.5 V error in `V_Z` is a **19 % bias error** —
  which is the whole width of the proposed 6.5–9.5 µA assertion band. So the
  pump's bias assertion cannot distinguish a real design change from the
  unknown it is sitting on. That makes the bench measurement a *prerequisite*
  for test #2 having meaning, not an unrelated to-do.
- **Nothing short of a bench measurement helps, but the measurement is
  trivial.** A DMM across `D1` (`TP1` to GND) with the pump running, on the
  first article. Five minutes. It also directly yields σ for finding 7 if a
  scope is used instead. **Both of the front end's unsupported numbers fall out
  of one bring-up step**, and that is a better use of a day than any simulation
  in this document.

I looked for a literature or family figure to bound `V_Z` at 8 µA and did not
find one I would cite. **[UNVERIFIED — I have no document giving `MMSZ5240B`
`V_Z` below `I_ZT`, and I am not going to supply a plausible one.]**

---

## Finding 9 — what the suite is missing entirely

Ranked by how badly it would hurt.

1. **`BIT_A`/`BIT_B` pull-up rail.** `R13`/`R23` pull the `LM393`'s
   open-collector outputs to **`+3V3`** while `U2` runs off `+5VA`. If either
   pull-up ever moved to `+5VA`, the board puts 5 V on an ESP32-C6 3.3 V input
   — a dead module, and DRC, ERC and the netlist audit are all green. The plan
   names this in §1.1 prose as "exactly the kind of thing a rail change would
   break silently" and then **writes no assertion for it.** One line of netlist
   reading. Highest value-per-character in the whole suite.
2. **The VBUS current budget** — finding 2.
3. **`D14`'s identity and `V_F`, not its presence** — finding 1.
4. **`R64` single-point failure** (shorted `ILM` → 3 A → 17.1 W, out of PS1) —
   finding 2.
5. **The eFuse enable divider.** `R65` 100 kΩ / `R67` 43.2 kΩ from `VBUS` sets
   the turn-on threshold at ≈4.0 V and keeps `V_EN` at 0.302 × `V_IN`. I
   checked it: at the TPS2595's 20 V absolute-maximum input, `V_EN` = 6.03 V
   against a 7 V pin maximum — **it holds, with ~1 V to spare**, which is a
   clean result worth recording. Nothing checks it, and a swapped divider is a
   silent part-killer under a USB overvoltage.
6. **Part-identity assertions in general** — the `U9` variant suffix
   (`S-8240ADQ` vs `ADZ`/`AEA`/`AEH`/`ACS`/`ACT`/`AGJ`), `RT1`'s NTC MPN. These
   are string parses against netlist values, and **a string parse that matches
   nothing is precisely this repo's `.dru` failure.** Every one needs its own
   injection proving it can match.
7. **`Q4`, the reverse-polarity FET** (`DMP2045U`, ±8 V `V_GS`, 58 mΩ at
   `V_GS` −2.5 V). Safety-critical, value-load-bearing, twice-corrected in the
   record, and absent from the suite.
8. **`R41`/`R42` 5.1 kΩ CC pulldowns.** They are what makes the product
   advertise as a plain 5 V sink, which is a premise of the §4.7.7 PS1
   argument. A wrong value changes what a source may offer.

**Was it right to scope out the eFuse and JEITA?** Partly. Their *arithmetic*
is in test #1 and belongs there — the plan does recommend that, and it is
right to. What it scoped out is the eFuse **transient**, on the grounds that
simulating TI's own encrypted model to confirm TI's own datasheet number is
circular. **That reasoning is sound and I would not reopen it.**

---

## Finding 10 — the injection table, judged against this repo's standard

The plan makes the table the primary deliverable and says *"a test suite
without it is a claim about itself"*. Agreed, and that makes the table's own
correctness the thing to check first.

**It has at least one false row** (finding 6: `C2` → 100 nF does not fire the
2 MHz assertion). Assume there are others until each has been run.

**It needs one structural change.** Each row must name the **specific
assertion** that goes red, and the harness must verify *that* assertion failed
— not merely that the test exited non-zero. Otherwise a corruption that fires
the wrong assertion counts as a pass, which is the "assert the shape, not the
count" rule the repo already applies to `just pcb-verify`.

**Missing corruptions, all of which this board's own history motivates:**

| injection | must turn red |
|---|---|
| `D14` `PMEG2010AEH` → `1N4148` (same land, same net) | `D14` identity / `V_F` — *the `Q5` failure repeated* |
| `R52` 1 k → 4.7 k ("safer") | `R52` upper bound |
| `R54` 3.0 k → 1.5 k | the derived VBUS budget vs `I_LIMIT(min)` |
| `R13`/`R23` pull-up moved `+3V3` → `+5VA` | the logic-rail assertion |
| `RT1` `10k_B3380` → a 100 k NTC | the JEITA window |
| `U9` `S-8240ADQ` → `S-8240ACS` | `V_DIOV` / PS1 |
| `R64` shorted to GND | PS1 under single-point failure |
| `R65`/`R67` divider swapped | `V_EN` maximum |
| a different but legitimate `1N4148` model card | **should NOT turn red** — the inverse injection, proving the pump assertion is about the design |
| the DC-solve shrink factor changed 1 nF → 100 pF | the two-shrink-factor agreement check |

That last pair matters as much as the rest: **an injection that must leave the
test green is the only way to show an assertion is not merely tight.**

---

## Where this is busywork — plainly

- **Test #1 is not busywork**, even though it re-derives arithmetic that is
  already correct. The board is on rev G, §4.3 logged three corrections in one
  day, and two of the nine assertions turned out to be wrong when I checked
  them — which is itself the argument. **Build it.**
- **Test #2 as specified is worse than busywork**, because it produces a
  confident voltage that four legitimate model cards disagree about by 24 %.
  Either build the half-day model-independent version or skip it. Do not spend
  two days on it.
- **Test #3 is a two-hour test that has been costed at half a day plus vendor
  data acquisition.** Keep the 648 kHz assertion and the no-peaking sweep, drop
  the bead-curve purchase, and either raise the 2 MHz bound or delete it.
- **Test #4's structural assertions are worth half a day. Its headline number
  is worth nothing and costs credibility.**
- **The `just design-tests` / injection harness (~1 day) is the part that is
  unambiguously worth it**, and it should be built *first*, against test #1
  only, so that every later test is born fault-injected rather than retrofitted.

**Revised budget: about 2.5 days**, delivering a stronger suite than the 4.5-day
plan.

---

## Two documentation defects found on the way

- **`docs/EU-COMPLIANCE.md` has two sections numbered `4.7.9`** (the VBUS
  limiter, and the three unknowns), with `4.7.8` sitting between them. The plan
  cites "§4.7.9(a)" and "§4.7.9(b)" for the eFuse; a test file that carries
  these as citations will be ambiguous from day one. Renumber before the
  constants table is written.
- **The `+5VA` node carries `C8` (100 nF) as well as `C2` and `C14`,** and the
  plan's filter network omits it. Harmless to the result, but it shows the
  topology was typed rather than read. **The decks must build their networks
  from `qreg.net`**, or they will drift from the board — which is the entire
  premise of the suite.

---

## Method note

`ngspice-47` (Homebrew, already installed by the study under review). All decks
are throwaway and live in the session scratchpad, not the repo. Datasheet
figures are read from the PDFs already in `docs/datasheets/` with
`pdftotext -layout`; no distributor page or vendor portal was consulted, and no
figure here is quoted from memory. The `1N4148` model cards used in finding 4
are the four in common circulation (ngspice's default, and Philips/NXP-,
Fairchild/onsemi- and Vishay-style parameter sets); **the point is the spread
between them, not the authority of any one** — I am not asserting which is
correct for `1N4148W`, and that is itself the finding. The zener model in my
pump deck is fabricated, exactly as in the document under review, and none of
my absolute pump voltages is a design claim. Finding 7's numbers are a
2-million-sample Monte Carlo of the comparator's own decision rule, not a
circuit simulation, and they agree with the closed form to three digits.

---

# Part 2 — what was built

**Owner approved the revised plan on 2026-08-29 ("do the 2.5 day version").
This section records what exists, what was cut, and the injection results.**
Where this suite and `docs/DESIGN-TESTS.md` disagree, this document wins, and
every place they do is marked `REVIEW:` in the source so nobody re-derives the
discarded version.

## The files

| file | what it does | runtime |
|---|---|---|
| `schematics/dt_lib.py` | netlist reader, datasheet pinning, assertion recorder | — |
| `schematics/test_thresholds.py` | **27 assertions**, no simulator, no vendor model | 0.05 s |
| `schematics/sim_5va.py` | 5 assertions, ngspice AC, network read from `qreg.net` | 0.4 s |
| `schematics/sim_pump.py` | 6 assertions, ngspice transient, ladder walked out of `qreg.net` | 6.5 s |
| `schematics/inject_design_tests.py` | **30 corruptions + 2 meta-checks** | 34 s |
| `just design-tests` / `just design-tests-inject` | the gates | 7 s / 34 s |

**38 assertions, all green on the board as built. 30 injections, every one
executed, every one behaving as declared.**

**Where it sits: beside `just gates` and `just pcb-verify`, not inside
either.** `gates` is the enclosure asking *does it fit*; `pcb-verify` is the
board asking *is it legal*; this is the schematic asking *are the values
right*. They fail for unrelated reasons and a maintainer needs to know which
one went red. All three should pass before a fab order. `just design-tests` is
the only one of the three that does not need KiCad installed.

## Three rules the suite is built on

1. **Nothing compares two repo artefacts to each other.** Every threshold is
   stated outright against a figure with a document behind it. A datasheet
   constant whose PDF is missing or whose SHA-256 has moved makes the
   assertion **RED**, never skipped — injection 21 proves it, and it *failed
   the first time it was run*, because the hash result was cached across runs
   and hiding the PDF silently changed nothing. That is the bug this whole
   suite exists to catch, found in the suite itself, by the table.
2. **A part or connection the test needs and cannot find is a FAILURE.** A
   deleted `D14` must never read as "nothing to check".
3. **Cheap checks must not shadow expensive ones.** `PUMP-PHASE` and
   `PUMP-CFLY-EQUAL` are separate assertions rather than fatal errors,
   because as fatal errors they marked `PUMP-LADDER` unevaluable and *no
   injection would ever have exercised the ladder-uniformity assertion at
   all*. Also found by running the table.

## What was cut, and why

- **The seeded-stimulus test (`sim_frontend.py`) and the 0.61 %/mV figure.**
  The number is exactly `0.399/σ` where σ is the RMS signal at the
  comparator — verified over 2 M samples, and it needs no simulator. σ is set
  by an uncalibrated stimulus amplitude, so the figure scales 1:1 with an
  invented constant. **It is not in the suite and it must not be quoted.** What
  replaces it is a bring-up step: one scope reading at `TP2` converts the
  LM393's ±5 mV offset spec into a bias figure with one line of arithmetic.
  `test_thresholds.py` prints that instruction on every successful run.
- **Any absolute pump voltage.** See finding 4 — it is a measurement of the
  diode model. Injection 30 is the proof the remaining assertions are not:
  they stay green across all four model cards.
- **The vendor bead impedance curve** (half a day in the original scope).
  Measured: FB1's *resistive* value moves the 2 MHz result by <0.05 dB, and
  removing the bead entirely still leaves 94 dB — so no attenuation assertion
  at these frequencies can guard it, and no pass condition needs the curve.
  FB1 is guarded as a component instead. Its inductance is now *derived from
  its own nameplate* in the netlist (600 R at 100 MHz → 0.955 µH), not
  invented, and every threshold must survive a 0.7–1.5× box around it.
- **The eFuse and protector transients.** Model-blocked or circular, exactly
  as the original scope argued. That reasoning was right and is not reopened.

## Two datasheets acquired

`test_thresholds.py` fails rather than falling back, so the two documents the
`R52`/`D14` and `LM393` assertions cite had to be on disk. Both were fetched
with `curl` and verified by reading the PDF, not by trusting the URL:

- `docs/datasheets/PMEG2010AEH_Nexperia.pdf` — **V_F 200 typ / 220 max at
  I_F = 10 mA**, which is the figure §4.3 quotes. Confirmed.
- `docs/datasheets/LM393_TI.pdf` — operating free-air **0 to +70 °C**, which is
  the zero-headroom bottom end §4.3 records. Confirmed.

## A correction to Part 1 of this review

I wrote that the `R64` single-point failure was "covered nowhere". That is
**too strong**. `EU-COMPLIANCE.md` §4.7.9(c) *cites* TI's single-point-failure
characterisation as evidence — it is one of the reasons the eFuse was chosen
over a PTC. What it never did was **multiply it out**: `I_CB` 3 A × `V_CLAMP`
5.7 V = **17.1 W**, above the 15 W PS1 line. That arithmetic has now been added
to §4.7.9(c), together with why it does not change the determination (the
pre-eFuse exposure was 15.0 W with *no limit of any kind*; the faulted exposure
is 17.1 W *with one*), and `test_thresholds.py` computes it on every run.

Also done: `EU-COMPLIANCE.md`'s **two sections numbered 4.7.9** are resolved —
the VBUS limiter keeps 4.7.9 (every existing cross-reference in the repo points
at it) and "the three unknowns" becomes **4.7.10**.

## The injection table, as executed

Baseline first: all three tests green on the real netlist, or the rows below
would be meaningless.

| # | corruption | must turn red | result |
|---|---|---|---|
| 1 | `Q5` → `DMG1024UV` (the rev-B defect, 0.9 Ω) | `THR-Q5-TRIP-CHG`, `THR-Q5-TRIP-DIS` | PASS |
| 2 | `Q5` → an MPN the R_DS(on) table does not know | `THR-Q5-*` unevaluable | PASS |
| 3 | `Q5` → a "better" 6 mΩ pair | `THR-Q5-PS1-MARGIN` | PASS |
| 4 | `R53` 470 → 100 | `THR-R53` | PASS |
| 5 | `U9` → `S-8240ACS` (`V_DIOV` 0.200 V) | `THR-U9-VARIANT` | PASS |
| 6 | `R52` 1 k → 330 (ABLIC's own typical) | `THR-R52-FAULT`, `THR-R52-C29` | PASS |
| 7 | `R52` 1 k → 4.7 k ("safer") | `THR-R52-RANGE` | PASS |
| 8 | `D14` deleted | `THR-D14-PRESENT` | PASS |
| 9 | **`D14` → `1N4148W`, same land, same net** | `THR-D14-PART` | PASS |
| 10 | `R64` → 4.42 k | `THR-EFUSE-ILIM-MIN` | PASS |
| 11 | `R64` → 487 Ω | `THR-EFUSE-PS1` | PASS |
| 12 | `R64` → 1.5 k (off TI's tabulated points) | `THR-EFUSE-RILM-TABULATED` | PASS |
| 13 | `R65`/`R67` EN divider swapped | `THR-EN-ABSMAX` | PASS |
| 14 | **`R54` 3.0 k → 1.2 k** | `THR-EFUSE-ILIM-MIN` | PASS |
| 15 | `R43` 4.02 k → 2.0 k | `THR-CHG-IREG`, `THR-EFUSE-ILIM-MIN` | PASS |
| 16 | `RT1` → `100k_B3380` | `THR-JEITA-COLD` | PASS |
| 17 | `RT1` → `10k` (beta undeclared) | `THR-JEITA-NTC` | PASS |
| 18 | `R59` 150 k → 15 k (window ceases to exist) | `THR-JEITA-*` | PASS |
| 19 | **`R13` pull-up moved +3V3 → +5VA** | `THR-LOGIC-BIT_A` | PASS |
| 20 | `U2` V+ moved +5VA → +3V3 | `THR-LOGIC-U2-RAIL` | PASS |
| 21 | **the S-8240A datasheet removed from disk** | `THR-Q5-PS1`, `THR-VCU-VREG`, `THR-R52-FAULT` | PASS *(failed first run — see rule 1)* |
| 22 | **`C2` 10 µF → 100 nF** — the row that used to go green | `FLT-648K` | PASS |
| 23 | `C24` deleted | `FLT-2M` | PASS |
| 24 | `R66` 47 → 1 Ω | `FLT-2M` | PASS |
| 25 | `FB1` → a 0 Ω link | `FLT-FB1-PART` | PASS |
| 26 | `C42` moved to the wrong clock phase | `PUMP-PHASE`, `PUMP-LADDER` | PASS |
| 27 | `C42` 68 pF → 680 pF | `PUMP-CFLY-EQUAL`, `PUMP-LADDER` | PASS |
| 28 | one Dickson stage removed (`D9`) | `PUMP-TOPOLOGY` | PASS |
| 29 | `C14` 100 nF → 220 nF | **must stay GREEN** | PASS |
| 30 | **the `1N4148` model card swapped** | **must stay GREEN** on all four cards | PASS |

Plus two meta-checks: `DT-SETSEED` (no deck may use `trrandom` without
`setseed` — ngspice's default seed is not fixed, verified by experiment) and
`DT-SETSEED-INJECT`, which proves that guard fires on a deck without `setseed`
and stays quiet on one with it. The seeded-stimulus test was cut, but the
finding it produced is kept live so that if anyone ever adds a random source,
it cannot be silently non-deterministic.

**Every row above was executed. The original scope's table had a row that
passes, which is how we know it never was.**

## What this suite still cannot do

Unchanged from Part 1, and worth restating where a reader will meet it:

- **It says nothing about randomness.** `just validate`, the NIST battery and
  `docs/HEALTH-TESTS.md` remain the only instruments there.
- **It cannot see layout.** `audit_plane.py`, `audit_gnd_continuity.py` and
  `audit_analog_core.py` remain the instruments there.
- **It does not know `V_Z` of `MMSZ5240B` at 8 µA, or σ at the comparator.**
  Both are five-minute bench readings on the first article, both are printed by
  `test_thresholds.py` on every successful run, and neither is simulated
  around.
- **A green suite is a claim about the circuits it covers and no others.** The
  radio, the LED driver, `Q4`, `U4` and the CC pulldowns are not in it.
