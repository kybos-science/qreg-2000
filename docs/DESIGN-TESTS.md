> ## SUPERSEDED IN PART — read `DESIGN-TESTS-REVIEW.md` first
>
> **This document is the scoping study. It was reviewed on 2026-08-29, four of
> its numbers did not survive, and what was actually built follows the review,
> not this file.** It is kept unedited because the review is written against
> it and the two are meant to be read together.
>
> Where they disagree, **the review wins**. The four that matter:
>
> | this file says | what was found |
> |---|---|
> | the `+5VA` filter asserts **≥ 70 dB at 2 MHz** | that floor is green on every single-element failure in the filter, **including this file's own fault-injection row** (`C2` 10 µF → 100 nF measures 84.7 dB and passes). Rebuilt around the 648 kHz assertion, which does work |
> | the pump asserts the loaded rail at **18.0–21.0 V** | four published `1N4148` model cards give 22.5 / 25.9 / 27.4 / 28.0 V on one identical deck — a 24 % spread against a ±8 % band. §2's "identical across every SPICE distribution" is **false**. The pump test now asserts ladder uniformity and output impedance, which are model-independent by measurement |
> | **0.61 % of raw-bit bias per mV** of comparator offset | this is exactly `0.399/σ`, i.e. a restatement of the injected stimulus amplitude, which is uncalibrated by this file's own §3.4. **Not built, and it must not be quoted.** See the review's §7 |
> | the JEITA window asserts **0.0 °C / 45.0 °C ± 0.5 °C** | red on correct hardware: the MCP73833's own `V_T1`/`V_T2` tolerance spreads the trips by 1.3 °C and 3.9 °C, and 0.0 °C comes out only at `V_T1` **minimum** (typical gives −0.65 °C) |
>
> Also corrected: "run 2 is a check on run 1" for the capacitor-shrink trick
> cannot see a 1 V priming error, and `695 mA` was a typed constant that had
> stopped following `R43` and `R54`.
>
> Built: `schematics/test_thresholds.py`, `sim_5va.py`, `sim_pump.py`,
> `inject_design_tests.py`; `just design-tests` and `just design-tests-inject`.

# Design tests — can the circuits have a unit-test suite?

**A scoping study. Nothing here has been implemented; no board file, netlist or
generator was touched.** Written 2026-08-29 on `keycap-tight`, in answer to the
owner's question: *"for an open hardware project it may be interesting to have
'unit tests' of the designs."*

**Recommendation in one line: yes, build three tests, and only one of them is a
simulation.** The cheapest and by far the highest-value test in this document
is not SPICE at all — it is 200 lines of Python that re-derives every
safety threshold from the component values in `qreg.net` and fails if one has
moved. That single test would have caught `Q5`, `R52` and the `R64` sizing
argument, and it runs in milliseconds with no vendor model of any kind.

---

## 0. Starting position, corrected

The brief handed to this study made four claims. Three stand; one is wrong by
two orders of magnitude and the correction changes the plan.

| claim | verdict |
|---|---|
| The repo has **no circuit simulation of any kind** — no ngspice, no PySpice, no LTspice, no Qucs; the `.net` files are KiCad netlists, not SPICE decks; every electrical claim is closed-form arithmetic | **Confirmed.** `ngspice` was not installed on this machine before this study (`brew install ngspice` → ngspice-47) and `PySpice` is not importable. Nothing under `schematics/` emits a SPICE deck |
| **The real cost is models, not runtime** | **Confirmed, and sharpened** — see §2. It is worse than "PSpice does not always load": the vendor model *portals* are bot-gated **and TI's power-IC models are encrypted**. `https://www.diodes.com/design/tools/spice-models/` returns **HTTP 403 behind a Cloudflare challenge**; a TI WEBENCH transient model that *does* download turns out to be `**$ENCRYPTED_LIB` — ciphertext ngspice can never read (§2.1). Model acquisition is a manual, browser, human task, and for some parts it has no answer at all |
| SPICE noise analysis gives a **spectral density, not an entropy stream** | **Confirmed, and it is worse than that for this circuit** — see §1.1 |
| **Runtime is not the constraint**; a full battery **under 30 seconds**, dominated by the Dickson pump | **WRONG for the obvious deck, right for the deck you should actually write.** Measured below |

### 0.1 The runtime correction, measured

A 7-stage Dickson deck was built and run (`ngspice-47`, this laptop, batch mode).
Throughput on the pump: **6 ms of simulated time in 1.39 s of wall time**, i.e.
**≈4.3 ms of circuit per wall-second**, at ~36 timesteps/µs.

The pump's settling time is the problem. Measured from the deck: open-circuit
**21.6 V**, loaded **18.69 V** at 14.4 µA, so output impedance **≈202 kΩ**
(closed-form `N/(f·C)` = 159 kΩ — same order, the difference is diode drops).
Against `C19` 4.7 µF + `C23` 100 nF + `C1` 4.7 µF ≈ **9.4 µF**, that is
**τ ≈ 1.9 s**, and 5τ ≈ **9.5 s of simulated time**.

> **9.5 s of circuit ÷ 4.3 ms per wall-second = ~37 minutes**, for one run of
> one circuit. Not 30 seconds. **The estimate was out by ~75×.**

**But you never have to run that.** Two runs answer the same question in
**1.6 seconds combined**, both measured here:

1. **DC solve** — replace `C19`/`C23`/`C1` with 1 nF each. The pump's operating
   point does not depend on the smoothing capacitors, only on the flying caps.
   Settles in ~4 ms of circuit. **Measured wall time: 1.39 s.**
   Result: `+HV_RAW` **18.69 V**, `+18V` **18.68 V**, zener node **9.75 V**,
   avalanche bias **7.20 µA per chain**.
2. **Ripple** — restore the real capacitors and `.ic`-prime every node to the
   values run 1 found. 500 µs is then plenty. **Measured wall time: 0.13 s.**
   Result: **15.5 µV pp** on `+HV_RAW`, **11.8 µV pp** on `+18V`.

Run 2 is also a *check on* run 1: if the primed values were wrong, the node
drifts instead of holding. Two statements of one intent, which is the house
rule (`audit_plane.py` vs `qreg.kicad_dru`).

**So: runtime genuinely is not the constraint — but only because of a
technique, not because the circuit is small. Write that technique down or the
first person to open a pump deck will wait 37 minutes and conclude simulation
is impractical.**

---

## 1. Which circuits are worth a test, ranked

### 1.1 The avalanche front end — **do not test it as an entropy source. Test its bias.**

This is the honest answer and it is not the flattering one.

**What SPICE cannot say.** The entropy comes from avalanche multiplication
noise in `D1`/`D2` (`MMSZ5240B`, 10 V zener) biased at ~8 µA through
`R2`/`R14` (1.24 M). Standard SPICE diode models have **no avalanche noise
model at all** — the `.noise` analysis knows shot noise, thermal noise and
flicker noise, and avalanche multiplication noise is none of the three. There
is no vendor noise model for this part. **A SPICE deck of this circuit will
report a noise floor that is wrong by orders of magnitude and will look
perfectly plausible while doing it.** That is precisely the shape of failure
this repo keeps logging, and it would be self-inflicted.

**It is worse than "spectral density, not an entropy stream".** Even the
spectral density is not obtainable here.

**A second, separate problem that is worth knowing.** The bias point is
**8 µA**. `MMSZ5240B` is specified at `I_ZT` = **20 mA** — 2500× higher. At
8 µA the diode is barely into avalanche, its `V_Z` is far below the nameplate
10 V, and *no datasheet specifies it there*. The deck built for this study used
an invented zener model and returned 9.75 V; that number is **fabricated and
must not be quoted**. It is included only to show the deck runs. **[UNVERIFIED
— the operating `V_Z` of `MMSZ5240B` at 8 µA is not in any document we hold,
and it is the number the entire front-end bias derivation rests on.]** That is
a finding in its own right, and it is a *bench measurement*, not a simulation.

**What is worth testing, and is cheap.** The DC operating point of everything
*around* the noise source, which is ordinary circuit arithmetic and which a
value substitution can silently move:

- `N_CMP` sits at `+5VA × R11/(R10+R11)` = **2.50 V** (100 k / 100 k).
- `N_REF` is `N_CMP` through `R12` (10 k) into `C7` (100 nF) — the threshold is
  the signal's **own 1 ms moving average**. There is no hysteresis, by design.
- Collector DC through `R7` (5.1 k) at ~350 µA; emitter through `R8`/`R9`.
- `BIT_A`/`BIT_B` pulled to `+3V3` by `R13`/`R23` (10 k) — the `LM393` runs off
  `+5VA` with an open-collector output into a 3.3 V logic input, which is
  correct and is exactly the kind of thing a rail change would break silently.

**Verdict: test the bias network, state in the test file that it does not test
randomness, and leave randomness to `just validate` and the NIST battery, which
already do that job properly.**

**And there is a way to do more than the bias point without crossing that
line — see §3.4.** You can inject a *seeded pseudo-random stimulus* and ask
whether everything downstream of the source behaves. That tests the circuit
around the source. It does not test the source, and §3.4 is written so that
nobody can later read it as though it did.

### 1.2 The 7-stage Dickson pump — **highest simulation value. Build this one.**

The one circuit here whose behaviour is genuinely emergent rather than a
one-line formula, and the one where the repo's own comment records a value
that was *nearly* got wrong for a good reason:

> *"1.24M, not the bench's 1M. The pump's rail settles at 19.87 V, not 18.0 …
> Changing the RAIL and leaving the resistor would have moved the noise
> source's operating point by 24%."*

That is a documented near-miss of exactly the class a test catches. The deck
built for this study returns **18.69 V** where the comment says **19.87 V** —
a 6 % disagreement. **That is not a claim that the comment is wrong**: the deck
uses a generic `1N4148` model and a fabricated zener, and either could account
for 1.2 V. It *is* a demonstration that a deck built in an afternoon lands in
the right place and would scream if someone changed the stage count, the
flying-cap value or the clock divider.

Assertions and thresholds in §3.

### 1.3 The `+5VA` filter's "75.8 dB at 2 MHz" — **cheap, and the claim is wrong in the safe direction**

Measured, in **0.024 seconds** of ngspice:

| what | result |
|---|---|
| `R66` (47 Ω) into an ideal 10 µF, at 2 MHz | **75.4 dB** — this reproduces the repo's 75.8 dB, so the origin of the number is now known: single-pole arithmetic on one ideal capacitor |
| the **actual network** — `R66` + `C24` (1 µF) + `FB1` (600 R bead) + `C2` (10 µF, derated to 6 µF for bias) + `C14` (100 nF), all with ESR/ESL | **122.7 dB at 2 MHz** |
| the same network at **648.15 kHz**, the Dickson clock | **84.8 dB** |

Three things follow.

1. **The repo's 75.8 dB credits only `R66` and `C2` and ignores `C24` and
   `FB1`.** It is a floor, not the figure — conservative, which is the right
   direction, but it is not what the comment says it is.
2. **122 dB is not a physical number and must not be asserted.** Past roughly
   60–80 dB the attenuation of a real board is set by ground impedance,
   capacitive coupling across the filter and layout, none of which is in a
   lumped deck. **This is the clearest example in the document of a simulation
   that would manufacture confidence**: it is a cartoon that returns a
   beautiful number. The assertion must be a *floor* with a stated reason
   (§3), never the simulated value.
3. **648 kHz was never quoted anywhere** and is arguably the more interesting
   frequency, because the pump clock is on this board deliberately and the
   `LM2775`'s 2 MHz is the one the comment worries about. Worth recording.

The `FB1` model used here (0.9 µH ∥ 600 Ω) is **invented**. A real test needs
the bead's impedance-vs-frequency curve from the vendor, which is a data
point, not a SPICE model — a cheap acquisition.

### 1.4 The comparator thresholds — **fold into §1.1, do not build separately**

There is no hysteresis network to verify: `U2` is an `LM393` with `N_REF`
derived from `N_CMP` through `R12`/`C7`. The thresholds *are* the bias
arithmetic of §1.1. A separate test would be duplicate work.

One thing a transient deck *could* do that arithmetic cannot: show the 1 ms
`R12`/`C7` settling after power-up, i.e. how long the threshold takes to find
the signal. That is a real, answerable question and worth a **study**, not a
gate.

### 1.5 The cell protection network (`U9` + `Q5`) — **test the arithmetic, not the transistors**

§4.7 of `docs/EU-COMPLIANCE.md` has already done this work by hand, correctly,
including the `R53` divider correction that lifts the real trip **+4.7 %** at
`R_VMS`(min). **There is no vendor SPICE model for the `S-8240A`** — ABLIC do
not publish one for battery protectors, and a behavioural stand-in would be
*us* writing the thresholds we are trying to test, which is circular and would
pass by construction.

**But the arithmetic is exactly what a test should assert**, because it is a
chain of component values ending in a regulatory claim:

```
R_pair(Q5) → I_trip = V_DIOV(max)/R_pair(min) × (1 + R53/R_VMS(min))
           → P = V_oc(max) × I_trip  →  PS1 (≤ 15 W)?
```

Every input is a value in `qreg.net` or a figure in an archived datasheet.
**This is the highest-value test in the document** and it is not a simulation.
See §3.1.

### 1.6 The eFuse `U12` (TPS259531) — **worth a test; the test is arithmetic, the simulation is optional and expensive**

The 5.7 V clamp response (`t_OVC` 5 µs) and the turn-off transient are the
things a transient deck would show. They need a **TI PSpice model**, which is
distributed as a zip behind `ti.com` and — see §2 — could not be retrieved
non-interactively from here. The clamp behaviour is also the part of the part
we are *buying on TI's specification*; simulating TI's own encrypted model to
confirm TI's own datasheet number is close to circular.

What is **not** circular and *is* a live risk is the sizing chain:

```
R64 = 1.78 kΩ → I_LIMIT = 1.09 / 1.17 / 1.24 A  (TI SLVSE57C, tabulated at
                                                  that exact resistor value)
must satisfy:  I_LIMIT(min) > worst-case board draw 695 mA   [1.57×]
               I_LIMIT(max) × V_CLAMP(max) 5.7 V ≤ 15 W      [7.1 W, 2.1×]
```

Both sides bite. `R64` too large → the eFuse throttles a radio burst and the
product browns out; `R64` too small → the USB input leaves PS1 and the
enclosure question reopens. **Two-sided, silent, and no check on this board can
see it today.** §3.1.

### 1.7 The charger `U3` (MCP73833) and the JEITA window — **test the arithmetic; the network is already right**

Said out loud because a document that records only defects teaches the next
reader that nothing was ever right: **the thermistor network is demonstrably
re-derived, not copied.** 249 Ω / 150 kΩ gives **0.0 °C and 45.0 °C**, the
JEITA window, against Microchip's own worked example of 1.54 kΩ / 69.8 kΩ —
i.e. somebody did the algebra rather than lifting the application circuit. The
ABLIC network is ABLIC's typicals **with all three footnotes checked**.

There is **no vendor SPICE model for the MCP73833** and there is no reason to
want one. The testable content is `R43` → `I_REG` (Equation 5-1, ±10 %) and the
thermistor divider → trip temperatures, both of which land in the same
arithmetic test as everything else.

### 1.8 Ranked

| # | circuit | test kind | value | cost |
|---|---|---|---|---|
| **1** | safety-threshold chain (`Q5`/`U9`/`R53`/`R52`, `U12`/`R64`, `U3`/`R43`/`RT1`) | **arithmetic, from `qreg.net`** | **highest — catches the class of defect this project actually has** | ~1 day |
| **2** | Dickson pump | ngspice transient | high — emergent, documented near-miss | ~2 days |
| **3** | `+5VA` filter | ngspice AC | medium — verifies an unverified number, near-zero runtime | ~½ day + bead curve |
| **4** | front-end DC bias **+ seeded stimulus sweep** (§3.4) | ngspice transient, **no vendor model needed** | medium-high — cheaper and stronger than first scoped. Reproduces four independently hand-derived DC numbers, and puts the first number on the comparator-offset → bit-bias sensitivity that `EU-COMPLIANCE.md` §4.3 states only in prose | **~1 day**; runs in **0.31 s** |
| 5 | eFuse clamp/turn-off transient | ngspice, **needs a TI model that is probably encrypted** (§2.1) | low-medium — confirms a bought specification | **possibly impossible without OrCAD** |
| 6 | protector trip transient | ngspice, **needs a model that does not exist** | **low — would be us testing our own assumptions** | don't |
| 7 | avalanche noise / entropy | — | **impossible in SPICE** | don't |

---

## 2. Model availability, part by part

**Read this section's status column literally.** Nothing in it was confirmed by
downloading a model, because it could not be: vendor model portals are
bot-gated. `curl` on `diodes.com/design/tools/spice-models/` returns **403
with a Cloudflare challenge token**. This is the same wall that produced the
fabricated *"AS7805ADTR-E1, 1,523 in stock"* report against a Digi-Key page,
and it is the reason every row below that is not marked VERIFIED says
**UNVERIFIED** instead of a plausible guess.

| part | what it is | model needed for | status |
|---|---|---|---|
| `D6`–`D13` **1N4148W** | switching diode ×8, Dickson ladder | test #2 | **NO VENDOR MODEL NEEDED.** The 1N4148 Gummel-Poon/diode model is public-domain and identical across every SPICE distribution. Used in this study's deck |
| `D1`,`D2` **MMSZ5240B** | 10 V zener, the noise source | test #2 (bias), #4 | **NO MODEL EXISTS FOR WHAT MATTERS.** A generic `BV=10` diode gets the DC bias roughly right; the avalanche noise is not modelled by any SPICE diode model, vendor or generic. **And `V_Z` at the actual 8 µA bias is unspecified in the datasheet** — a bench measurement, not a model |
| `Q2`,`Q3` **MMBT2222A** | NPN, band-pass amp | test #4 | onsemi publish SPICE models for this family. **[UNVERIFIED — not downloaded]**. A generic 2N2222 Gummel-Poon is an adequate stand-in for a DC bias test and inadequate for anything about gain at MHz |
| `U2` **LM393** | comparator | test #4 | TI publish a PSpice model. **[UNVERIFIED — not downloaded; PSpice-to-ngspice compatibility not tested]**. Comparator macromodels are among the worst offenders for PSpice-only syntax |
| `C2`,`C24`,`C14`, `FB1` | filter passives | test #3 | **Not SPICE models — impedance curves.** Murata/TDK publish these; the bead curve is the one that matters. Cheap, manual, one-off |
| `Q5` **DMG9926UDM** | dual N-FET, cell protection | test #6 (not recommended) | Diodes Inc publish SPICE models for many discretes; **the portal is 403 from here**. **[UNVERIFIED]**. **Not needed for the recommended suite** — test #1 uses the datasheet's `R_DS(on)` numbers, which are already in `docs/datasheets/DMG9926UDM_Diodes.pdf` |
| `U9` **S-8240A** | cell protector IC | test #6 | **NO MODEL. ABLIC do not publish SPICE for battery protectors.** A behavioural stand-in would encode the thresholds we want to test — circular |
| `U12` **TPS259531** | eFuse | test #5 | **Probably unusable — see §2.1.** TI's model zips *do* fetch with `curl`, but the TI WEBENCH transient model actually downloaded and opened during this study is **`**$ENCRYPTED_LIB`**: the top-level `.SUBCKT` body is hex ciphertext only PSpice/OrCAD can decrypt. **[VERIFIED on `TPS63900`, NOT on `TPS2595` — §2.1 says exactly what was and was not established]** |
| `U3` **MCP73833** | charger | test #7 | **NO MODEL, and none wanted.** The testable content is arithmetic |
| `U4` **TLV75533P**, `U11` **LM2775** | LDO, charge pump | rail-level work | TI publish models; the §2.1 encryption caveat applies to these too. **[UNVERIFIED]**. Out of scope for the recommended suite |
| `U1` ESP32-C6-MINI-1, `U10` PCA9955B | module, LED driver | — | **No models and none meaningful** |

**The load-bearing observation: the recommended three-test suite (§5) needs
zero vendor models.** Test #1 is arithmetic. Test #2 needs a public-domain
1N4148 and a generic zener whose only job is to be a 10 V clamp. Test #3 needs
three impedance curves. **The model cost falls entirely on the tests being
recommended against.** That is not a coincidence — it is why they are ranked
where they are.

### 2.1 The one model fact that was actually established

`https://www.ti.com/lit/zip/slvmdc0` was fetched with `curl` — **HTTP 200,
106,202 bytes, a real zip** — and unpacked. It is TI's **PSpice transient model
for the TPS63900**, a buck-boost converter. It is not the eFuse; the URL was a
guess and it resolved to a different part, which is itself worth recording,
because a guessed URL that returns a plausible file is how the
*"AS7805ADTR-E1"* fabrication happened.

What it establishes, and the reason it is in this document at all:

```
**$ENCRYPTED_LIB
**$INTERFACE
*$
* TPS63900
...
.SUBCKT TPS63900_TRANS EN GND LX1 LX2 SEL VIN VOUT CFG1 CGF2 CFG3 TP PARAMS: ICL=10m
<1,300 lines of hex ciphertext>
```

**TI's WEBENCH transient models for power ICs are encrypted.** The top-level
subcircuit body is hex, decryptable only by PSpice/OrCAD. **This is not a
translation problem — ngspice cannot load it and no translator can.** Only the
generic digital helper blocks (`DFF_R`, `INV_BASIC_GEN`, `AND2_BASIC_GEN`) are
in plaintext, and they are the parts nobody needs.

**Scope of the claim, stated exactly:** this was verified on **`TPS63900`**,
**not** on `TPS2595`. It is strong evidence that the eFuse model — same vendor,
same product line, same WEBENCH generator, same model type — is also encrypted.
**It is evidence, not proof, and the eFuse's own model has not been
downloaded.** Thirty minutes with a browser would settle it, and that is the
first line item of any model-dependent work, not an assumption to build on.

**Budget if you *do* want the model-dependent tests: half a day of manual
browser downloads, and then a real possibility that the answer is "you cannot,
without buying OrCAD".** Vendor model licences also frequently prohibit
redistribution, which for a CERN-OHL-P repo means the model cannot be committed
— the test would have to fetch it, and **a test that fetches can no-op.** That
is a design problem, not a detail. It is also the strongest argument in this
document for the §5 ordering: **the recommended suite needs no vendor model, so
none of this can bite it.**

---

## 3. What the tests would assert

A simulation that prints a waveform is a study. A test has a pass condition
and a reason for the threshold.

### 3.1 `test_thresholds.py` — the safety-threshold chain **(no SPICE)**

Reads every value from `schematics/qreg.net` — which already carries them
(`R64` `"1.78k"`, `R53` `"470"`, `R52` `"1k"`, `R43` `"4.02k"`, `Q5`
`"DMG9926UDM"`) — and re-derives the operating point. Datasheet constants live
in one table at the top of the file with a citation and a SHA-256 for each,
pointing at `docs/datasheets/`.

| assertion | threshold | why that number | catches |
|---|---|---|---|
| `Q5` round-trip `R_DS(on)` | **17 mΩ ≤ R ≤ 64 mΩ** | EU-COMPLIANCE §4.7.6. Upper: trip must stay above the 276 mA worst-case charge current. Lower: below 17 mΩ the output leaves PS1 | **`DMG1024UV`** (900 mΩ → 56 mA trip, 4.5× false trip) and the "upgrade to a lower-R_DS(on) FET" substitution that looks like an improvement |
| protector trip current | `I_trip = 0.055 / R_pair(min) × (1 + R53/10 kΩ)`, and `V_oc(max) × I_trip ≤ 15 W` | §4.7.3, worst case 8.5 W | `R53` reduced; a `V_DIOV` 0.200 V `U9` variant (`ACS`/`ACT`/`AGJ`) |
| `R53` present and ≥ 470 Ω | value from netlist | §4.7.2 — the divider is the whole +4.7 % correction | `R53` "optimised out" |
| reverse-cell fault current through `R52` | `(4.2 − V_F(D14)) / R52 ≤ 5 mA`, **and `D14` present on `N_PROT_VDD`/`BATT_NEG`** | §4.3. 330 Ω gives 10.6 mA and no clamp | **`R52` = 330 Ω** — the exact defect §4.3 logs. The `D14` presence check is the half a value test would miss |
| eFuse `I_LIMIT(min)` | `> 695 mA` worst-case board draw | §4.7.9(a), summed from five verified datasheet figures | `R64` too large → brownout on a BLE burst |
| eFuse `I_LIMIT(max) × 5.7 V` | `≤ 15 W` (is 7.1 W) | §4.7.9(b) | `R64` too small → USB input leaves PS1 |
| charger `I_REG` | `1000/R43(kΩ) × 1.10 ≤ 300 mA` **and** `< I_trip(Q5)` | Microchip DS22005B Eq. 5-1 ±10 %. The second half is the coupling that made `Q5` a defect | any `R43` change; **and it is the assertion that ties the charger to the protector, which no document currently does mechanically** |
| JEITA window | `RT1` network → **0.0 °C / 45.0 °C ± 0.5 °C** | Microchip DS22005B `V_T1`/`V_T2` | a thermistor-network substitution |
| `V_CU`(min) − `V_REG`(max) | `> 20 mV` over the **declared 0–40 °C** | §4.3 — 24 mV today; 3.5 mV at −40…+85 | a widened declared range, or an `ADZ`/`AEA`/`AEH` `U9` |

**Runtime: milliseconds.** **Effort: ~1 day.**

Note the shape: **every assertion is stated outright against a number with a
citation.** None of them compares two repo artefacts to each other. That is
deliberate — §4.7.9's own note records `verify_fab_package.py` going green when
both halves reverted together.

### 3.2 `sim_pump.py` — the Dickson pump (ngspice)

Two runs, as in §0.1.

| assertion | threshold | why |
|---|---|---|
| loaded `+18V` | **18.0–21.0 V** | wide on purpose: the deck's diode model is generic and the honest uncertainty is ~±1 V. Narrow enough that a stage-count or flying-cap error (which move it by several volts per stage) fails |
| avalanche bias per chain | **6.5–9.5 µA** | the bench was validated at 7.96 µA; ±20 % is the band inside which the noise source's operating point is the one that was characterised. **This is the assertion that catches "changed the rail, left `R2` alone"** |
| the two chains match | **within 2 %** | channels A and B must be the same source; asymmetry is an XOR-defeating correlation |
| `+18V` ripple | **< 1 mV pp** | measured 11.8 µV; the threshold is ~85× loose because the deck's ESR is a guess. A shorted or missing `C1`/`C19` moves it by orders of magnitude |
| clock divider alias margin | 2nd harmonic of `f/27` vs the 100 kHz sampler **> 3.0 kHz** | pure arithmetic, but it belongs with the pump. Guards the "1.000 MHz and 250 kHz both alias to exactly DC" trap the generator comment names |

**Runtime: 1.6 s.** **Effort: ~2 days**, most of it in the harness and in
writing down the two-run technique so nobody re-derives it.

### 3.3 `sim_5va.py` — the analogue rail filter (ngspice AC)

| assertion | threshold | why |
|---|---|---|
| attenuation at **2 MHz** | **≥ 70 dB** | the repo's own 75.4 dB single-pole floor, less 5 dB. **Deliberately not the 122 dB the full network simulates** — above ~80 dB the number is set by layout, not by the network, and asserting a simulated 122 dB would be asserting a cartoon |
| attenuation at **648.15 kHz** | **≥ 60 dB** | simulated 84.8 dB. New; nothing has ever checked the pump clock's own frequency |
| no peaking anywhere 1 kHz–100 MHz | **gain ≤ 0 dB at every point** | a ferrite bead into a ceramic capacitor is an LC that *can* peak. Catches an `FB1` or `C2` substitution that turns a filter into a resonator — a real and silent failure |

**Runtime: 0.024 s.** **Effort: ~½ day**, plus acquiring three impedance
curves.

### 3.4 `sim_frontend.py` — a seeded **stimulus**, not a model of the source

Added 2026-08-29 after the owner asked: *"in spice, can we model an entropy
source just for the sake of testing the rest of the circuit?"*

**Yes — as a stimulus. The distinction is the whole test and it has to survive
contact with the next reader.** The thing injected is a seeded pseudo-random
waveform whose only job is to be a plausible signal. It is not a model of
avalanche multiplication, it is not calibrated against a measurement of the
real diode, and **any statement about entropy quality derived from it is a
fabrication.** §1.1 says why no such model can exist.

#### 3.4.1 ngspice reality check — what was measured, and one correction

The plan put to the owner was: seeded noise, PWL injection or ngspice's own
random source, determinism as a feature. **That is right, with one correction
and one trap.**

| claim | verdict |
|---|---|
| ngspice has a built-in random source | **True.** `trrandom(type TS TD PARAM1 PARAM2)` on a `V`/`I` source; type 1 uniform, 2 Gaussian, 3 exponential, 4 Poisson. It is a **sample-and-hold at interval `TS`**, not a bandlimited noise process |
| it is seeded and reproducible | **True — but ONLY with `setseed`.** Measured: identical deck, `setseed 12345`, two runs → **byte-identical output**. A different seed → different output. **The identical deck with the `setseed` line deleted, run twice → DIFFERENT.** ngspice's default seed is not fixed |
| reproducible **across ngspice versions** | **[UNVERIFIED — and unverifiable from one installed version.]** ngspice's generator is internal and has changed across releases. **Do not assume it.** This is why the recommendation below is PWL |
| a file-driven PWL is the more dependable route | **Right conclusion, wrong mechanism.** ngspice 47's `PWL file="..."` form **failed outright** here — *"parameter value out of range or the wrong type"* quoted, and a fatal parse error unquoted. What works, and works perfectly, is **inline PWL generated by Python into an `.include` fragment** |

> **The recommendation: generate the stimulus in Python with an explicit seed,
> write it as an inline `PWL` into an `.include` file, and commit the
> generator, not the fragment.** Measured: 10,000 points, `random.seed(20260829)`,
> **bit-identical across runs**, 65 kB of include, **0.03 s** of parse
> overhead. This puts the seed somewhere you control, versioned, in a language
> whose RNG is specified and stable — and it removes the cross-version question
> entirely. `trrandom` stays available for exploratory work; it should not be
> what a gate depends on.
>
> **`setseed` is exactly the shape of omission this repo keeps logging**: leave
> it out and the deck still runs, still prints numbers, and is silently
> non-deterministic. If `trrandom` is ever used in a gate, the harness must
> **assert that the `setseed` line is present**, not merely hope it is.

**One honest artefact for the generator's docstring.** PWL **linearly
interpolates between points**, so the injected signal is not white: its RMS is
`sqrt(2/3)` of the sample σ — measured **832 µV from a 1 mV σ**, against
`sqrt(2/3)` = 0.8165 — and its spectrum rolls off. For a stimulus that is
harmless. For anyone tempted to read a spectral density off it, it is one more
reason the answer is no.

#### 3.4.2 What the deck actually did — measured

A channel-A deck was built (generic NPN, behavioural comparator with input
offset as a swept parameter, seeded PWL injected at `N_AV`) and run in
**0.31 s**. It reproduces four independently hand-derived numbers:

| quantity | hand-derived | deck |
|---|---|---|
| emitter current (generator comment: *"350 µA collector"*) | 350 µA | **344 µA** |
| collector DC (`+5VA − 0.35 mA × R7`) | 3.21 V | **3.244 V** |
| `N_CMP` DC (`+5VA × R11/(R10+R11)`) | 2.500 V | **2.501 V** |
| `N_REF` tracking `N_CMP` | equal, by construction | **within 12 mV** |

**That agreement is the point.** It is the house rule — two independent
statements of one intent, so a typo in either is visible — applied to the one
part of the front end where it is legitimate.

**And it produces a number the repo does not have.** Sweeping the behavioural
comparator's input offset:

| `U2` input offset | `BIT_A` duty cycle |
|---|---|
| −5 mV | 45.0 % |
| −2 mV | 43.1 % |
| 0 | 41.9 % |
| +2 mV | 40.7 % |
| +5 mV | 38.9 % |

**≈0.61 % of raw-bit bias per mV of comparator offset.** `EU-COMPLIANCE.md`
§4.3 states this relationship in prose — *"`U2` is what digitises the avalanche
noise, so its input offset voltage **is** the decision threshold … offset drift
appears directly as raw-bit bias"* — and has never had a number against it.
Over the `LM393`'s ±5 mV offset spec that is **±3 % of raw-bit bias**, before
the XOR and Von Neumann stages.

⚠ **The absolute duty in that table is an artefact and must not be quoted.**
41.9 % at zero offset is not a finding about board bias: the measurement window
was 1 ms against `R12`/`C7`'s own 1 ms time constant. Re-run over an 8 ms
window, zero offset gives **48.94 %** — converging on 50, as it must.
**The trustworthy quantity is the slope, not the intercept**, and the long run
costs **4.7 s** where the short one costs 0.31 s. Assert the slope.

#### 3.4.3 Assertions

| assertion | threshold | why |
|---|---|---|
| DC bias holds under stimulus | `I_E` **300–400 µA**, `V_C` **2.8–3.6 V**, `N_CMP` **2.45–2.55 V** | the operating point the bench was validated at. Catches a rail change, an `R5`/`R61`/`R62`/`R63` divider substitution, an `R7`/`R8` change |
| `N_REF` tracks `N_CMP` | **within 25 mV** over the record | the threshold *is* the tracking loop. An `R12`/`C7` substitution breaks it silently |
| **nothing clips or saturates** at **10×** nominal stimulus | `V_C` stays **> 0.4 V** and **< +5VA − 0.2 V**; `Q2` never saturates | **the assertion that most needs a stimulus.** A clipping stage rectifies, and a rectifier turns a symmetric source into a DC offset — i.e. into bias. Arithmetic on the nominal amplitude cannot see this |
| **still transitions** at **1/10×** nominal stimulus | `BIT_A` duty **50 ± 15 %** and **≥ 100 transitions** in the record | catches a dead channel that a DC test calls healthy. A comparator whose input never crosses its reference emits a constant, and a constant is not a small bias — it is total failure |
| **offset sensitivity** | **≤ 1.5 % duty per mV**, as the slope over ±5 mV | the measured 0.61 %, with headroom. It rises if the gain falls or the stimulus band narrows — both real substitution outcomes |
| **DC offset drift** on the stimulus (±50 mV ramp across the record) | duty stays **50 ± 20 %** | the `R12`/`C7` loop exists to absorb exactly this. Asserting it proves the loop works instead of assuming it |
| channels **A and B** identical | every quantity above **within 5 %** between them | asymmetry between the XORed channels is a correlation, and correlation is the one defect the downstream conditioning cannot fix |
| **0 °C and +40 °C** corners | all of the above hold at `.temp 0` and `.temp 40` | the declared range. `U2` is rated **0…+70 °C** with *zero* headroom at the bottom (§4.3), so the cold corner is the one that matters — **but see §3.4.4** |

**Runtime: 0.31 s per corner; 4.7 s if a long-record absolute duty is wanted.
Effort: ~1 day**, and it shares its entire deck with the §1.1 bias test — **it
is an extension of test #4, not a fifth test.**

#### 3.4.4 The one thing it cannot rescue, stated so it cannot be forgotten

**A green stimulus test does not mean the front end is verified.** Its least
supported number is untouched by it:

> `MMSZ5240B` is biased at **~8 µA**. It is specified at `I_ZT` = **20 mA** —
> **2,500× higher**. Its `V_Z` at the actual operating point is **in no
> document we hold**, and the whole bias derivation — `R2` = 1.24 M, the
> 7.96 µA chain current, the 19.87 V rail target — rests on it.

**A stimulus test cannot fix this, because what is unsupported is the bias
point, not the signal.** The stimulus is injected *downstream* of the zener; it
takes the operating point as given and asks what a signal riding on it does. If
`V_Z` at 8 µA is really 8.5 V rather than 10 V, **every assertion in §3.4.3
still passes and every one of them is being evaluated about the wrong
circuit.**

**The fix is a bench measurement — a voltmeter across `D1` on the first
article — and it is outside this document's scope.** The test file must carry
this paragraph as a comment, and `sim_frontend.py` should **print it on every
successful run**, so that "the front-end test passed" can never appear in a log
without it.

---

## 4. What it would take to make it a gate

The bar this repo already sets: a `just` recipe, deterministic, failing loudly,
**fault-injectable**. §9 of `enclosure/SPEC.md` is a list of 39 corrections and
a large fraction of them are gates that passed by not looking — `#22`
("every base-side `fitcheck` PASS since then was vacuous"), `#9` (all three
gates checking geometry 10 mm from where it is), `#35` (`|| true` eating
blender's exit status). A simulation gate that cannot be shown to fail would be
number 40.

**Required shape:**

1. **`just design-tests`**, exit non-zero on any failure. **No `head`, no
   `tail`, no `grep` in the pipeline** — ngspice exits 0 on a
   non-convergent run and prints the failure to stdout, so the harness must
   parse `.meas` output and **treat a missing measurement as a failure, not as
   an absent value**. This is the `'?'` pattern `just pcb-verify` already uses
   for unparsed DRC descriptions.
2. **Pin the simulator version.** `ngspice-47` here. A model's convergence
   behaviour is version-dependent; an unpinned simulator is an unpinned result.
3. **`just design-tests-inject`** — a first-class recipe, not a comment. It
   runs each test against a *deliberately corrupted* copy of the netlist and
   **fails if the test passes**:

   | injection | must fail |
   |---|---|
   | `R52` 1k → 330 | §3.1 reverse-cell current |
   | `D14` deleted | §3.1 clamp presence |
   | `R53` 470 → 100 | §3.1 trip current |
   | `Q5` → `DMG1024UV` | §3.1 `R_DS(on)` bounds |
   | `R64` 1.78k → 4.7k | §3.1 `I_LIMIT(min)` |
   | `R64` 1.78k → 0.75k | §3.1 PS1 power |
   | `R43` 4.02k → 2.0k | §3.1 charge current |
   | `R2` 1.24M → 1M | §3.2 bias current |
   | one Dickson stage removed | §3.2 rail voltage |
   | `C2` 10 µF → 100 nF | §3.3 2 MHz attenuation |
   | `R7` 5.1k → 510R (gain collapses) | §3.4 offset sensitivity **and** the 1/10× transition count |
   | `R7` 5.1k → 51k (stage clips) | §3.4 no-clipping assertion at 10× |
   | `R12`/`C7` removed (threshold stops tracking) | §3.4 `N_REF` tracking **and** the DC-drift assertion |
   | channel B's `R17` ≠ channel A's `R7` | §3.4 A/B symmetry |
   | the `setseed` line deleted from a `trrandom` deck | **the harness's own `setseed`-present check** — the meta-injection, and the one this repo's history most demands |

   **This table is the deliverable, not the tests.** A test suite without it is
   a claim about itself.
4. **Every datasheet constant carries its citation and the SHA-256 of the PDF
   in `docs/datasheets/`**, in the test source. If the PDF is not on disk, the
   test fails rather than falling back to a remembered number. **Cite the
   document, not the number.**
5. **Deterministic.** Fixed timesteps, fixed `reltol`, no adaptive-tolerance
   surprises; assert on `.meas` values, never on plot files.

---

## 5. Minimum viable subset — if only three get built

1. **`test_thresholds.py`** (§3.1). **~1 day. Milliseconds to run. No SPICE, no
   models, no simulator dependency at all.** Catches `Q5`, `R52`, `R53`,
   `R64`, `R43`, the declared-range coupling, and the charger/protector
   interaction that currently exists only as prose in a 1,949-line compliance
   document. **If only one thing is built, build this.**
2. **`sim_pump.py`** (§3.2). **~2 days. 1.6 s to run.** The one circuit where
   simulation genuinely beats arithmetic, and the one with a documented
   near-miss of the exact class it would catch.
3. **`sim_5va.py`** (§3.3). **~0.5 day + curves. 0.024 s to run.** Verifies a
   number nothing has ever verified, adds the pump-clock figure, and the
   no-peaking assertion catches a real silent failure.

**Total: ~3.5 days of build, plus ~1 day for the `just` recipes and the
injection harness. Whole suite runs in under 2 seconds.**

### 5.1 The fourth, and why it sits just below the line

**`sim_frontend.py`** (§3.4) — the seeded-stimulus test — is **fourth, not
third, and the gap is narrow.** Costed after the fact it is **~1 day and
0.31 s to run**, needs **no vendor model**, reproduces four hand-derived
numbers, and puts the first number on the comparator-offset → bit-bias
sensitivity. On cost-per-value it arguably beats `sim_5va.py`.

**It is below the line for one reason, and it is a discipline reason rather
than a technical one.** It is the only test in this document that can be
*misread*. A green `test_thresholds` means the thresholds are right; a green
`sim_5va` means the filter is a filter. A green `sim_frontend` means the
circuit around the entropy source behaves — and the one sentence it does not
support is the one a reader most wants it to say. §3.4.4 exists to stop that
and **has to be written before the test is, not after.**

**Build it fourth, or build it third and drop `sim_5va` — either is defensible.
Do not build it first**, because the habit of stating what a test does *not*
cover is easier to establish on three tests where the question does not arise.

Everything else — eFuse transients, protector transients, anything claiming to
characterise the noise itself — is model-blocked, circular, or impossible, and
should be left out of the first cut.

---

## 6. The honest case against

**Where it is busywork.**

- §3.1 re-does arithmetic that is *already correct* in `docs/EU-COMPLIANCE.md`
  §4.3 and §4.7. Nobody learns anything new the day it is written. Its whole
  value is on the day someone changes a resistor in 2027 — and if this project
  never re-spins, that day never comes. **The counter-argument is that the
  board is on rev G and §4.3 alone logs three corrections in one day.**
- §3.2 partially duplicates a formula (`P_sw = N²V²/R_out`, `R_out = N/fC`)
  that the generator comment already states and that this study confirmed to
  the right order.

**Where it would produce false confidence — the serious objection.**

- **The 122 dB result in §1.3 is the whole argument against, in one number.**
  A lumped deck with invented parasitics returned a figure 47 dB better than
  the repo's own conservative claim, and it is meaningless. Had this study
  reported "verified: 122 dB", it would have been the tenth entry in the
  failure log. **Every threshold in §3 is set as a floor with a stated reason
  precisely to defuse this, and that discipline must survive the first person
  who wants a tighter number.**
- **A generic zener in the front-end deck is a cartoon of the one component
  the product exists for.** Any deck of that circuit must carry a header saying
  so, or it will be cited.
- **A green suite is a claim about circuits it does not cover.** The pump test
  passing says nothing about the charger, the eFuse, the LED driver, or the
  radio. This repo has been bitten by exactly that inference.

**Where the cost is understated.** §2's model wall is real and manual. If the
scope ever creeps to the eFuse or the comparator's AC behaviour, add a week and
a redistribution-licence question.

**The publication argument, weighed and not oversold.** Runnable design tests
are genuinely unusual in open hardware — the norm is gerbers, a BOM and a
README, and a reader who wants to know whether the protection threshold is
right has to redo the algebra. `just design-tests` plus the injection table
lets them *check* instead of *trust*, which is a real difference in kind and
sits well with a CERN-OHL-P project whose compliance file already publishes its
own corrections. **But do not build it for that reason.** A suite built to be
publishable optimises for looking thorough, and this repo's failure log is
almost entirely made of things that looked thorough. Build §3.1 because `Q5`
happened; the publication value is a genuine bonus that arrives free.

---

## 7. What it cannot do, stated once

- **It cannot validate the entropy source.** No SPICE model of any vendor
  models avalanche noise. `just validate`, the NIST battery and
  `docs/HEALTH-TESTS.md` are the only instruments for that and remain so.
- **It cannot see layout.** Coupling, ground impedance, return paths and the
  reason `AnalogCore` exists are all invisible to a lumped deck. `audit_plane.py`,
  `audit_gnd_continuity.py` and `audit_analog_core.py` remain the instruments there.
- **It cannot check a part is buyable, in the right package, or in stock.**
- **It cannot answer §4.7.0's three unknowns.** Those are a standards-text
  question. No amount of simulation reads EN IEC 62368-1.
- **It cannot tell you `V_Z` of an `MMSZ5240B` at 8 µA.** That is a bench
  measurement and it is currently the least-supported number in the front-end
  derivation. **A seeded-stimulus test does not change this** — the stimulus is
  injected downstream of the zener and takes the bias point as given, so
  §3.4.3 can pass in full while being evaluated about the wrong operating
  point. §3.4.4.
- **A seeded stimulus says nothing about entropy quality.** Its determinism is
  what makes it a test and is also exactly what makes it not evidence about
  randomness. It tests the circuit around the source, never the source.

---

## 8. Method note

`ngspice-47` was installed via Homebrew for this study; the decks are throwaway
and live only in the session scratchpad. Timings are wall-clock `time(1)` on
this laptop, single-threaded batch mode, and are reported as measured. The
Dickson deck uses a public-domain `1N4148` model and a **fabricated** 10 V
zener model; its 18.69 V and 9.75 V figures are **demonstrations that the deck
runs and are not design claims**. The `FB1` model in the filter deck is
likewise invented. Vendor model availability in §2 is **UNVERIFIED throughout**
and is flagged as such because the portals are bot-gated. Exactly two things
were established: the Diodes portal **403**, and that one downloaded TI WEBENCH
transient model — **`TPS63900`, not the eFuse** — is **encrypted** (§2.1).
