# Kybos QREG-2000 **rev B** — Eurocircuits fabrication package

**This is the current package.** Everything in this directory is generated from
`schematics/qreg.kicad_pcb`, which is the source of truth. Rev A's JLCPCB
package is gone; its one piece of durable history — the antenna defect that
caused rev B — is preserved in [§9](#9-history-rev-a-and-why-rev-b-exists) and
nowhere else.

| | |
|---|---|
| Board | **96.00 × 68.00 mm**, chamfered north-east corner, 61.90 cm² copper |
| Stack | **4 layers**, 1.55 mm: F.Cu / In1.Cu (solid GND plane) / In2.Cu (PWR) / B.Cu |
| Finish | **ENIG** |
| Populated | **130 designators**, 51 distinct part numbers, 430 solder joints (6 through-hole + 4 plated slots) |
| Fab house | **Eurocircuits**, PCB proto service |
| Quantity | **5** — see [§2](#2-which-service-and-how-many) before changing this |
| Source commit | `cb40718`, `just pcb-verify` green |
| **Status** | bare board **ready to order**; **assembly BLOCKED on 4 designators** — see [§5.1](#51-four-designators-are-blocked) |

Rebuild the whole package, verified, with:

```
just fab          # bom + gerbers + fab-verify
```

`just fab` has three outcomes and they mean different things:

| exit | meaning |
|---|---|
| 0 | complete |
| **2** | built and self-consistent, but one or more designators are **BLOCKED** with a recorded reason — not orderable for assembly. The bare-board half of the order is unaffected. **This is the current state** |
| 1 | something is wrong that nobody wrote down |

---

## 1. What to upload, and what to say

| File | Where |
|---|---|
| `qreg_gerbers.zip` | PCB Configurator → upload. 11 gerbers + 2 Excellon drill programmes + `.gbrjob` |
| `qreg_bom_assembly.csv` | Assembly → Upload BOM |
| `qreg_cpl.csv` | Assembly → Upload CPL / pick-and-place |
| [`ORDER-REMARKS.md`](ORDER-REMARKS.md) | paste the fenced block into the order remarks field, **and** repeat items 1, 2 and 5 in the covering email |

Not uploaded, but part of the package:

| File | What it is |
|---|---|
| `qreg_bom_distributor.csv` | the **technical-file BOM** — MPN / Manufacturer / Distributor / DistributorPN. Not for the fab. See [§5](#5-two-boms-and-why) |
| `placement_check.csv` | the first-article optical checklist. See [§4](#4-the-315-problem) |

---

## 2. Which service, and how many

**Target: Eurocircuits PCB proto, quantity 5, bare + assembled.**

This is a decision with a cliff in it, not a preference:

| | PCB proto | STANDARD pool |
|---|---|---|
| Quantity | **1–5 only** | from 1, no stated cap |
| Lead time, bare | 3 working days | 5 working days |
| Lead time, assembled | 6 working days | 10 working days |
| Layers | 2 or 4 | 2, 4, 6, 8 pooled |
| Thickness | **fixed at 1.55 mm** | pooled multilayer: 1.00 mm for 4 layers; 1.55 mm for 6, 8 |

Two consequences:

- **Ten or twenty boards is a different service, not a bigger order.** PCB proto
  tops out at five. A quantity of 10 goes through STANDARD pool at a different
  lead time and a different price model.
- **On STANDARD pool, our exact build may not be pooled.** Their STANDARD pool
  page lists pooled multilayer as 1.00 mm for 4 layers and 1.55 mm for 6/8/10 —
  which reads as though 4-layer 1.55 mm, this board, falls to non-pooling and
  therefore whole-panel pricing. That is almost certainly a website error,
  because PCB proto's *only* 4-layer offering is 1.55 mm and the Buildup Editor
  contradicts it — but "almost certainly" is not a basis for a price
  expectation. It is question 2 in [§7](#7-questions-that-need-an-answer-before-ordering).

At quantity 5 the question is moot: PCB proto's 4-layer build is 1.55 mm by
definition. **This is the reason to hold the first order at 5**, beyond the
usual prototype caution. Scaling to 10 or 20 needs the pooling question
answered first.

---

## 3. The three non-plated holes

`qreg-NPTH.drl` is a **separate drill programme** and every hit in it must come
back unplated. Eurocircuits' own drilled-holes guideline asks for exactly this
("please provide separate drill files for plated (PTH) and non-plated (NPTH)
holes if possible"), and states that on a 2+ layer board **anything not
declared is treated as plated**. Silence would plate them.

| Ø | Count | What |
|---|---|---|
| **1.90 mm** | 2 | SW3 Kailh Choc v1 mounting pegs |
| **3.45 mm** | 1 | SW3 Kailh Choc v1 **centre boss** |
| 2.20 mm | 5 | M2 clearance holes, H1–H5 |
| 0.65 mm | 2 | USB-C receptacle mounting pegs, J2 |

The Choc holes are the ones that matter. Plated, two things go wrong at once:
the barrel narrows the hole so the switch may not seat, and the 3.45 mm centre
boss becomes a plated barrel passing straight through **In1.Cu (GND) and
In2.Cu (PWR)** — a short between the reference plane and the power plane, on a
hole that carries no net and therefore appears in no netlist check.

`schematics/verify_fab_package.py` asserts this against the board, both ways:
the three holes are present in the NPTH programme at SW3's coordinates, **and**
those diameters do not appear in the plated programme near SW3. Run by
`just fab-verify`.

`qreg-PTH.drl` is plated throughout: 144 × 0.30 mm vias, 2 × 1.20 mm (SW3's
switch contacts, which *are* plated), and 4 routed 0.60 mm plated slots (J2's
shield legs). **Drill diameters in both files are finished hole sizes.**

---

## 4. The 315° problem

**U1 (ESP32-C6-MINI-1) is placed at 315°.** It is the only non-cardinal
rotation on the board, and it is the reason the outline is chamfered: the
module sits in the corner so its radiator cantilevers 5.55 mm over open air
with no board material under any part of it.

A 45° rotation is a placement-file error class that a 0/90/180/270 board does
not have. On a cardinal board a rotation error is a quarter turn and usually
visible in a render; at 45° a sign error or a convention mismatch produces a
part that is *nearly* right and passes a glance.

Three things guard it:

1. **No rotation delta is applied.** Rev A's generator carried a table of
   per-footprint rotation corrections because JLCPCB's zero-degree datum is
   defined per LCSC part number — the part's orientation on its own tape.
   Eurocircuits states it follows **IEC 61188-7**, which is the convention
   KiCad writes. `gen_production.py` therefore emits the raw board rotation and
   the delta table is **deleted, not disabled**, so it cannot come back by
   accident. `verify_fab_package.py` fails if any CPL rotation differs from the
   board by more than 0.001°.
2. **The order remarks name it**, ask Eurocircuits to confirm the convention
   they read, and ask for a **first-article optical photograph of U1** before
   the rest of the run is released.
3. **`placement_check.csv`** carries U1 plus every polarised part, with what to
   look at on each.

Put the first-article photo on the bring-up list. It is the last point at which
a wrong module orientation costs a photo instead of a build.

---

## 5. Two BOMs, and why

`docs/EU-COMPLIANCE.md` §3.3–3.4 is the reason there are two files here and not
one. RoHS needs an EN IEC 63000 documentation file built on supplier
declarations; REACH Art. 33 needs SVHC information **per component article**,
with no de minimis and no SME exemption. Rev A's BOM was entirely LCSC part
numbers, and LCSC generics mostly do not carry those declarations. A BOM that
can be assembled is not the same artefact as a BOM that can be defended.

So, from one walk of one component table:

### `qreg_bom_assembly.csv` — what to populate

Passives are **Eurocircuits GPR/GPC generics**, specified by characteristic
rather than by brand, because Eurocircuits stocks them and gives most of them
away free. The number encodes the specification:

- `GPR0603100K` — generic resistor, 0603, 100 kΩ. Tolerance is fixed at ±1%
  across the whole GPR range; power is implied by the package (0603 = 100 mW).
- `GPC0603104-50-X7R` — generic capacitor, 0603, `104` = 10 × 10⁴ pF = 100 nF,
  50 V, X7R.

The multiplier letter sits where the decimal point would: `2K2` is 2.2 kΩ,
`4K02` is 4.02 kΩ, `1M24` is 1.24 MΩ.

These encoders are the quietest thing in the package — a wrong GPR number is a
*valid* part number for a *different* component, so it survives every
downstream check and arrives as the wrong part. They are therefore unit-tested
against hand-worked values and against inputs they must refuse:
`schematics/test_gen_production.py`, run by `just bom` before anything is
generated.

### `qreg_bom_distributor.csv` — for the technical file

Every line resolved to something a distributor can quote and issue a REACH/RoHS
declaration against: MPN, Manufacturer, Distributor, DistributorPN. Mouser,
Digi-Key and Farnell, not LCSC, for the reason above.

### The parts that are not allowed to be generic

Sixteen designators are pulled back out of the generic range by the `CRITICAL`
table in `gen_production.py`, each with the electrical reason written next to
it. If one of these loses its MPN entry, the generator **refuses to write the
package** rather than falling back to a generic — that fallback is precisely
the failure this project keeps having.

| Parts | Why not generic |
|---|---|
| **C1, C19, C23** | HV-rail decoupling at ~17.7 V bias. A 25 V X5R loses roughly half its capacitance at that bias; the voltage rating and the dielectric *are* the part |
| **R2, R14** | Avalanche bias resistors, ~1.8 µA. They set the noise source's operating point — tolerance and long-term stability are error terms in the entropy, not margins in a datasheet |
| **FB1, FB2** | The impedance-versus-frequency curve is the component. "600 Ω 0805" does not specify it |
| **C40–C46** | Charge-pump flying capacitors. C0G/NP0 required |
| **C5, C11** | C0G, same argument |

### 5.1 Four designators are BLOCKED

Sourcing the distributor BOM surfaced three problems that are **not** BOM
choices. Nothing has been changed to work around them — the board is verified
green on `cb40718` and a quiet edit would invalidate that. They are recorded in
`_BLOCKED` in `schematics/qreg_components.json`, appear in both BOMs marked
`BLOCKED — DO NOT POPULATE`, and make `just fab` exit 2.

| Ref | Problem | Whose decision |
|---|---|---|
| **FB1, FB2** | The symbol value says `FB_600R@100MHz`. The MPN property says Würth **742792022**, which Würth's own datasheet (rev 003.010, 2020-09-30) gives as **220 Ω @ 100 MHz**, DCR 0.05 Ω. The 600 Ω part in the same WE-CBF 0805 family, **identical land pattern**, is **742792040** — 600 Ω @ 100 MHz, DCR **0.15 Ω**, three times the DC drop | **BOM only, board unaffected.** But it is a 2.7× impedance difference on a supply bead, so it is an owner call: is the *value* right or is the *MPN* right? Note the DCR triples if you take the 600 Ω part |
| **Q5** | The board places Q5 on `Package_TO_SOT_SMD:SOT-23-6` (2.9 × 1.6 mm, 0.95 mm pitch). Diodes **DMG1024UV is supplied only in SOT-563 / SC75-6** (1.6 × 1.2 mm, 0.5 mm pitch) — confirmed across the `-7`, `-TP` and `-VB` orderable variants. The named part cannot be placed on the drawn land | **Board or BOM.** Either find a dual N-channel MOSFET actually made in SOT-23-6, or change the footprint — which means a re-place, a re-route and a full re-verify. This one is not a BOM edit |
| **SW3** | Kailh **CPG135001** (Choc v1) is carried by no mainstream distributor — nothing on Digi-Key, Mouser, Farnell or LCSC | **Procurement.** Hand-fit part, bought through Kailh direct or a keyboard-parts vendor, with its own purchase record for the technical file. Leave unpopulated at assembly unless quoted separately |

Both technical claims were verified against primary sources, not taken from a
distributor summary: the two Würth datasheets were read directly, and the
DMG1024UV package was cross-checked across three orderable variants.

### 5.2 Sourcing notes that are decisions, not defects

- **Everything is Digi-Key.** Mouser and Farnell block automated queries, so
  every line was sourced and verified on Digi-Key, which publishes per-part
  REACH and RoHS declarations. `docs/EU-COMPLIANCE.md` §3.4's requirement is
  met; the ESP32 module is quoted from Digi-Key rather than Mouser.
- **Four parts are out of stock at Digi-Key**, all lifecycle Active, none NRND.
  Two are severe: **Q4 DMP2035U-7 restocks ~March 2027** (effectively
  unbuildable — needs an alternative P-channel SOT-23), and **Q1
  SI2301CDS-T1-GE3** is on indefinite backorder. **USBLC6-2SC6** (U7, U8) is
  due 2026-09-25; **PMEG2010AEH** is fine.
- **U10 is automotive grade or nothing.** Digi-Key carries only
  `PCA9955BTW/Q900J` (AEC-Q100); no non-automotive `PCA9955BTW,518` listing
  exists. Accepted.
- **RT1 substituted.** `NCP18XH103F03RB` is Not For New Designs; replaced with
  its successor `NCU18XH103F60RB` — 10 kΩ, B = 3380 K, 0603, ±1%.
- **C23 and C28 are 100 V, not 50 V.** The literal 50 V Murata parts are
  obsolete; the 100 V siblings in the same 0603 X7R family are over-specified
  on voltage, which helps. Recorded as a deviation.
- **DC-bias derating is reasoned, not measured.** The 50 V X7R choice for
  C1/C19 follows from the ~17.7 V rail, but nobody has pulled the Samsung
  `CL31B475KBHNFNE` bias curve. If the HV-rail capacitance turns out to be
  load-bearing rather than generous, check the curve rather than the rating.
- **White pip LEDs are a different family** from the red/green/blue. Würth
  WL-SMCW has no white 1206; LED5/LED6 are QT Brightek `QBLP650-IW`, which has
  a diffused yellow lens (normal for phosphor white) — relevant to the pip
  optics, not to the electronics.

---

## 6. Fabrication conditions

Reasoned in full in [`ORDER-REMARKS.md`](ORDER-REMARKS.md). In short:

**Copper up to board edge.** 15 GND pads of U1 (pads 36–48, 50, 53) sit
**0.0500 mm** over the routed outline — measured against the Edge.Cuts polygon,
not quoted. It is deliberate: Espressif's land pattern leaves 0.30 mm between
the last pad row and the antenna keep-out, which cannot hold both a 0.30 mm
copper-to-edge clearance and a ±0.20 mm outline tolerance. Reasoned in
`schematics/qreg.kicad_dru` rule 2b. It is the only DRC error class on the
board, and `just pcb-verify` asserts its *shape* — 15 errors, all on U1 — so a
new fault landing on 15 pads elsewhere cannot hide inside the allowance.
Eurocircuits sells this as an Extra Copper Features tick-box. **Whether it
carries a surcharge or costs us the pool is not published** — question 3 in §7.

**The chamfer is intentional and has no inside corner.** Profile vertices
(0,0) (70,0) (96,26) (96,68) (0,68); both chamfer vertices are convex, 135°
interior. Eurocircuits mills the contour with a Ø2.00 mm tool giving a 1.00 mm
minimum *internal* radius — which applies to notches and cut-outs, and to
nothing on this board. No V-cut: a score line on the north or east edge would
run through the module.

**Post-assembly clean, not no-clean-and-leave.** The front end has 1 MΩ-class
bias nodes at ~1.8 µA. `docs/rework-bias-resistor.md` §6 does the arithmetic:
an 8 V drop across a 100 MΩ residue film is **80 nA, about 4% of the bias**.
That is not a functional failure — the board works, enumerates and streams; the
output is just wrong, in the one way this product exists to get right. It is
the only remark on the list that nothing at incoming inspection would catch.

**ENIG, not HAL.** Coplanarity for U10 (HTSSOP-28, 0.65 mm pitch) and U11
(WSON-8 2×2 mm, exposed pad); and the leakage argument above assumes a gold
surface. Lead-free HAL is the cheaper pooled default — this is a deliberate
upgrade, not an oversight.

---

## 7. Questions that need an answer before ordering

Send to **euro@eurocircuits.com**. None of these is answerable from their
public documentation — each was looked for and is genuinely absent or
self-contradictory, not merely unfound.

| # | Question | Why it cannot be assumed |
|---|---|---|
| 1 | **Is 4-layer / 1.55 mm genuinely pooled?** On PCB proto (qty ≤5) it appears to be the only 4-layer build offered. On STANDARD pool the page lists pooled multilayer as *"1.00 mm (4 layers only)"* and *"1.55 mm (6, 8, 10…)"*, which reads as excluding our build | It is the difference between pooled and whole-panel pricing. The PCB proto page and the Buildup Editor contradict the STANDARD pool page; a contradiction is not a permission |
| 2 | **Does "copper up to board edge" carry a surcharge, and does it force non-pooling?** | Listed as an orderable extra; the price and the pooling consequence are inside the JS configurator and published nowhere. Without it, our 15 U1 pads are DRC failures rather than a tick-box — we are buying it either way, we just do not know what it costs |
| 3 | **Does your CAM read a KiCad 10 `.kicad_pcb` natively, and does native upload auto-extract the CPL?** | They name KiCad as a supported native CAD format but publish **no supported-version statement at all** — KiCad 10 appears nowhere. Native upload is what auto-extracts placement; if it does not read our file we are on gerbers + our own CPL, which changes what has to be right in this package |
| 4 | **Is post-assembly aqueous cleaning available, and at what cost?** | Not one of their 19 assembly guideline pages mentions cleaning. This is a documentation gap, not an unfound page |
| 5 | **Is a 315° component rotation supported by your assembly line and CPL import?** | Their pin-1/zero-point guideline cites IEC 61188-7 and gives only cardinal examples ("90° rotation is CCW"). Nothing confirms *or* rules out arbitrary angles |
| 6 | **Do the GPR/GPC generic ranges stock the E96 values we need** — 249 Ω, 4.02 kΩ, and 1.24 MΩ if it were not MPN'd — **and do they cover C0G/NP0 dielectric?** | The generic-part guideline documents X5R and X7R suffixes and gives no E96 or C0G examples. If they do not, those lines need MPNs |
| 7 | **Does a chamfered (convex) outline pool without surcharge?** | Their mechanical-layer guideline does not mention chamfered outlines at all. The only chamfer-adjacent pooled item is edge-connector bevelling, which is a different thing |
| 8 | **Confirm 1.55 mm, and ignore the 1.6 mm in the gerber job file** | See §8 — a real inconsistency in our own data, flagged and not silently patched |

---

## 8. One inconsistency found while generating this package — **not** fixed

`schematics/qreg.kicad_pcb` declares `(thickness 1.6)` and has **no explicitly
defined stackup block**, so `qreg-job.gbrjob` reports `BoardThickness: 1.6`.
`docs/REVB-INTERFACE.md` §1 states **1.55 mm nominal, FROZEN**, and the
enclosure is dimensioned to it.

1.6 mm is KiCad's default for a board with no stackup defined; nothing
electrical on this board depends on it (no controlled impedance is specified)
and Eurocircuits' PCB proto 4-layer build is 1.55 mm regardless. So it is a
data inconsistency, not a design fault.

**It has not been touched.** The board is verified green on `main` at
`cb40718`, an independent run confirmed it, and editing the board to tidy a
number would invalidate that verification for a cosmetic gain. The order
remarks state 1.55 mm explicitly and tell Eurocircuits to disregard the
gbrjob figure. Fixing it properly means defining a stackup in the board file
and re-running the whole verification bar — a separate, deliberate change.

---

## 9. History: rev A, and why rev B exists

Rev A was a **70 × 50 mm 2-layer board built at JLCPCB**. Nothing in this
directory describes it any more. It is recorded here because the defect that
ended it is the reason rev B's outline is the shape it is.

> **Rev A antenna defect (found 2026-08-25).** U1 was placed so its body
> overhung the east board edge by 3.5 mm, on the stated reasoning that the
> antenna would then radiate into free air instead of over the ground pour.
> The overhang was real; the second half was false. The GND pour filled to
> X = 119.4995 on **both** F.Cu and B.Cu — **1.40 mm inside** the module's
> antenna keep-out boundary at X = 118.1, roughly 60 mm² of pour per layer
> under the antenna's feed end. Verified three ways: the fabricated gerbers
> had it, a headless `ZONE_FILLER` refill reproduced it, and `kicad-cli pcb
> drc` reported **zero** copper violations because KiCad 10.0.5 silently
> ignores the keep-out rule area embedded in Espressif's own footprint.
>
> Rev A boards as built are non-conforming to Espressif's documented
> integration conditions, and **any CE claim resting on inheriting the
> module's RED assessment does not hold for rev A.**

That last line is why the rev A package is not kept alongside this one: an
orderable package for a non-conforming board is a trap, not an archive.

What rev B does differently:

- The module is rotated **315°** into a **chamfered corner**, so the radiator
  cantilevers over open air and the whole bounding rectangle contains it. There
  is no overhang for the enclosure to clear.
- The antenna keep-out is a **board-level rule area** plus a custom rule in
  `schematics/qreg.kicad_dru`, so DRC actually fails on a violation instead of
  silently ignoring the footprint's own keep-out.
- Nearest board copper to the radiator is **1.10 mm**, coplanar and behind the
  root plane — outside Espressif's keep-out, not 1.40 mm inside it.

Rev A's other durable finding, the zener bias resistor rework, lives in
`docs/rework-bias-resistor.md`.
