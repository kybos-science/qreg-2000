# Kybos QREG-2000 **rev B** — fabrication packages

> **The boards were ordered from PCBWay, with [`pcbway/`](pcbway/).** Send that
> folder to reorder; [`pcbway/ASSEMBLY-NOTES.txt`](pcbway/ASSEMBLY-NOTES.txt) is
> the note to the assembler and it wins over anything below.
>
> [`jlcpcb/`](jlcpcb/) is an alternative that arrives three parts short. The rest
> of this file describes the **Eurocircuits** route, which was not used. It still
> explains the gerbers, drill files and parts that every route shares. Where it
> asks for a 1.55 mm board, a wash or a consigned `SW3`, the PCBWay order does not.

---

Everything in this directory is generated from
`schematics/qreg.kicad_pcb`, which is the source of truth. Rev A's JLCPCB
package is gone; its one piece of durable history — the antenna defect that
caused rev B — is preserved in [§9](#9-history-rev-a-and-why-rev-b-exists) and
nowhere else.

| | |
|---|---|
| Board | **96.00 × 68.00 mm**, chamfered north-east corner, **61.90 cm² outline area** (that is the profile, not the copper — filled copper is ≈157 cm² across four layers) |
| Stack | **4 layers**, 1.55 mm: F.Cu / In1.Cu (solid GND plane) / In2.Cu (PWR) / B.Cu |
| Finish | **ENIG** |
| Populated | **137 designators**, 53 distinct part numbers, **470 solderable pads** excluding the 10 NPTH (6 through-hole + 4 plated slots) |
| Vias | **164**, all 0.30 mm finished, all through F.Cu→B.Cu. **16 of them sit inside SMD pads and are ordered resin-filled** — `qreg-ViaFilling.drl`, [ORDER-REMARKS item 3](ORDER-REMARKS.md) |
| Fab house | **Eurocircuits**, PCB proto service |
| Quantity | **5** — see [§2](#2-which-service-and-how-many) before changing this |
| Verification | `just pcb-verify` **green**: 0 ERC; DRC at error severity **17** — 15 `copper_edge_clearance` all on `U1` **plus** one `courtyards_overlap` and one `npth_inside_courtyard`, both naming exactly {`SW3`,`H4`}; **DRC at *all* severities now checked too** (0 hole-to-hole, 0 dangling vias, 0 dangling tracks, the rest silkscreen); netlist matched; AnalogCore and GND audits clean |
| **Status** | bare board **ready to order**; assembly **complete except `SW3`**, which is **consigned and must be fitted after the wash** — see [§5.1](#51-sw3-is-the-one-blocked-designator) and [ORDER-REMARKS item 11](ORDER-REMARKS.md). **No distributor part number is unresolved.** `just fab` exits **2** |

Rebuild the whole package, verified, with:

```
just fab          # bom + gerbers + fab-verify
```

**`SW3` in one line, because it is the thing most likely to be got wrong:**
it is in the **BOM** marked DO NOT POPULATE, it is **deliberately absent from
the CPL**, and the reason is **process order, not sourcing** — Kailh's
datasheet forbids solvent cleaning and [ORDER-REMARKS item 6](ORDER-REMARKS.md)
asks for a wash, so **`SW3` is fitted and soldered after the wash**, by the
assembler as a final operation or by us.

`just fab` has three outcomes and they mean different things:

| exit | meaning |
|---|---|
| 0 | complete |
| **2** | built and self-consistent, but one or more designators are **BLOCKED** with a recorded reason — not orderable for assembly *by the assembler's own sourcing*. The bare-board half of the order is unaffected. **This is the current state**, and the one BLOCKED line is `SW3` — see [§5.1](#51-sw3-is-the-one-blocked-designator) |
| **1** | a gap that nobody wrote down. A `TBD` distributor part number counts: nobody has recorded *which* part it is, so it is undeclared by definition and cannot enter the technical file. **Not the current state** — there are no `TBD` lines left |

**Why exit 2 and not exit 1 right now.** Exit 1 is for an *undeclared* gap.
There is no longer one: `qreg_bom_distributor.csv` carries a verified
distributor part number on **every** populated line, with **zero `TBD`s**. The
four that used to be open — `FB1`, `FB2`, `Q1`, `Q4` — were closed on
2026-08-27 and after, and `Q5`'s replacement (`DMG9926UDM-7`) has a Digi-Key
order code on the BOM. What remains is one **declared** blocker, `SW3`, with a
written reason, which is exactly what exit 2 means.

---

## 1. What to upload, and what to say

| File | Where |
|---|---|
| `qreg_gerbers.zip` | PCB Configurator → upload. **18 files**: 14 `.gbr` (12 layers incl. the `EdgePads` mechanical layer, + 2 drill maps), 3 `.drl` (PTH, NPTH and the via-filling subset) and the `.gbrjob` |
| `qreg_bom_assembly.csv` | Assembly → Upload BOM |
| `qreg_cpl.csv` | Assembly → Upload CPL / pick-and-place |
| [`ORDER-REMARKS.md`](ORDER-REMARKS.md) | paste the fenced block into the order remarks field, **and** repeat items 1, 2, 3, 6 and 11 in the covering email |
| **Tick "via filling with resin"** | it is a paid extra option on the configurator, not a remark. The remark tells them *which* vias; the option tells them to do it at all |
| **Tick "copper to board edge"** | free, and required — see ORDER-REMARKS item 1 |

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
  expectation. It is question 1 in [§7](#7-questions-that-need-an-answer-before-ordering).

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

`qreg-PTH.drl` is plated throughout: 164 × 0.30 mm vias, 2 × 1.20 mm (SW3's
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

Nineteen designators are pulled back out of the generic range by the `CRITICAL`
table in `gen_production.py`, each with the electrical reason written next to
it. If one of these loses its MPN entry, the generator **refuses to write the
package** rather than falling back to a generic — that fallback is precisely
the failure this project keeps having.

| Parts | Why not generic |
|---|---|
| **C1, C19, C23** | HV-rail decoupling at ~19.87 V bias. A 25 V X5R loses roughly half its capacitance at that bias; the voltage rating and the dielectric *are* the part. (This table said 17.7 V until 2026-08-29 — rev A's TPS61040 boost rail, deleted on 2026-08-27. The rev B Dickson pump settles at 19.87 V, so the derating argument was understating its own bias by 2.2 V. The 50 V part choice is unchanged and is now better justified, not worse.) |
| **R2, R14** | Avalanche bias resistors, ~1.8 µA. They set the noise source's operating point — tolerance and long-term stability are error terms in the entropy, not margins in a datasheet |
| **C40–C46** | Charge-pump flying capacitors. C0G/NP0 required |
| **C5, C11** | C0G, same argument |

### 5.1 `SW3` is the one blocked designator

Sourcing the distributor BOM surfaced three problems that were **not** BOM
choices. **Two are now resolved and one remains.** The remaining one is
recorded in `_BLOCKED` in `schematics/qreg_components.json`, appears in both
BOMs marked `BLOCKED — DO NOT POPULATE`, and is what `just fab`'s exit 2
exists for.

`verify_fab_package.py` requires the BLOCKED lines in the BOM to match the
`_BLOCKED` table exactly, in both directions, so a blocker cannot be quietly
added or quietly dropped.

> ### RESOLVED 2026-08-29. `SW3` is blocked for a PROCESS reason, not a sourcing one.
>
> **The switch is available.** LCSC catalogues Choc v1 as `C400229/30/31`
> (listed, stock 0) and **splitkb.com (NL) has EU stock at €0.82**. Kailh
> publish a wave-solder profile for the part, so machine soldering is
> sanctioned. The old `_BLOCKED` string said "NO DISTRIBUTOR PATH … returns
> nothing on LCSC"; that was wrong on two counts and has been rewritten.
>
> **What actually blocks it is the wash.** Kailh's datasheet, §4 precaution 1:
> *"After switches were soldered, please be careful **not to clean switches
> with solvent**."* [ORDER-REMARKS item 6](ORDER-REMARKS.md) requires an
> aqueous post-assembly clean, because the front end has 1.24 MΩ bias nodes at
> ~8 µA. Both cannot happen to one board in the usual order, and a switch that
> has been washed fails as a *feel* problem that no electrical test detects.
>
> **THE INSTRUCTION, and it now appears in three places because an assembler
> will only read one of them:** `SW3` is **fitted and soldered after the
> wash**, as the final operation — by the assembler if they can sequence it,
> otherwise by us. It is in [ORDER-REMARKS item 11](ORDER-REMARKS.md), in the
> `Notes` column of the `SW3` row in `qreg_bom_assembly.csv`, and here.
>
> **The package no longer contradicts itself.** `SW3` used to be in
> `qreg_cpl.csv` *and* marked DO NOT POPULATE in the BOM — two uploaded files,
> one instruction each. `gen_production.py` now excludes every `_BLOCKED`
> designator from the CPL and keeps it in the BOM, and
> `verify_fab_package.py` asserts that split in both directions: a blocked
> part appearing in the CPL fails, and a blocked part missing from the BOM
> fails.
>
> **Why it is still `_BLOCKED` and `just fab` still exits 2.** Exit 2 means
> "built and self-consistent, but not orderable as a complete turnkey
> assembly", and that is exactly true — the assembler cannot fit this part in
> the normal flow. The bare-board half of the order, which is what is being
> placed, is unaffected. The two-way `_BLOCKED` ↔ BOM check was **not**
> weakened to make the bar green; a green bar bought that way is the failure
> this repository keeps finding.
>
> Background and the price/lead-time work: [`../docs/SW3-SOURCING.md`](../docs/SW3-SOURCING.md).

| Ref | Problem | Whose decision |
|---|---|---|
| ~~**Q5**~~ **RESOLVED on the BOM** — `DMG9926UDM-7`, Digi-Key `DMG9926UDMDICT-ND`, no longer `_BLOCKED`. The *board* change (pin order) is still queued as §5.1a item 3. Kept here for the diagnosis: | **The named part was electrically wrong, not just the wrong package.** Diodes `DMG1024UV` is a *signal-level* dual — **450 mΩ @ V_GS = 4.5 V**, 1.38 A, 530 mW — sitting in the cell’s negative leg as the S-8240A’s protection FET pair. That is ~0.9 Ω round-trip, and because the protector senses over-current as the voltage across the pair, the trip lands at **56 mA against this board’s own 249 mA charge current** — a **4.5× false trip**, not a marginal one: it would have refused to charge at all. (V_DIOV / V_CIOV = ±0.050 V for the ordered `S-8240ADQ-M6T1U`, ABLIC Rev.3.3_00 Table 2. An earlier draft of this row said 0.2 A, which came from the 0.200 V *series maximum* on the datasheet front page rather than the ordered variant's row — right diagnosis, wrong arithmetic, and exactly the class of error this entry documents.) Separately, `DMG1024UV` is supplied only in SOT-563 / SC75-6 and the board draws SOT-23-6, so it could not be placed either | **Board, and approved.** Replacement is Diodes **DMG9926UDM-7** (SOT-26, 20 V, ±8 V V_GS, **32 mΩ max @ V_GS = 2.5 V**, 4.2 A, AEC-Q101). The **SOT-23-6 land is unchanged** — what changes is the symbol pin order and five local traces, because every real SOT-26 common-drain dual puts its drains on pins 2 and 5. Held for the batched re-spin |
| **SW3** | Kailh **CPG135001** (Choc v1) has no *distributor* path a fab house can quote from: Digi-Key, Mouser and Farnell do not carry it, and LCSC lists three variants at **stock 0**. It is stocked in the EU by specialist vendors | **Procurement — settled 2026-08-29, see [`../docs/SW3-SOURCING.md`](../docs/SW3-SOURCING.md).** Buy from **splitkb.com (NL)** and **consign it to Eurocircuits**, asking for **selective soldering** (Kailh publish a wave profile; nearest bottom-side part is 37.97 mm away). It keeps its own purchase record for the technical file. ⚠ The `_BLOCKED` note in `qreg_components.json` — and therefore both generated BOMs — still reads *"leave unpopulated"* and still says *"returns nothing on LCSC"*. **Do not follow that; it predates this decision.** Correcting it is a BOM edit for the owner |

**FB1/FB2 — resolved 2026-08-27, and the trade on offer did not exist.**
The value was right and the MPN was the typo. Both WE-CBF datasheets were read
directly and their **impedance curves digitised** (calibrated on the
datasheets' own gridlines; the readout reproduces each part's stated `Zmax` to
within 4%). At 2 MHz the beads are purely inductive: **742792022 = 6.4 Ω
(0.51 µH)**, **742792040 = 16.1 Ω (1.28 µH)**.

The `75.8 dB` figure in `docs/VALIDATION.md` that justified this filter over an
LDO turns out to assume **no ferrite at all** — it reproduces exactly as a
single RC, 47 Ω into 10 µF at 2 MHz = 75.4 dB. The real ladder gives
**113.9 dB** with the 220 Ω part and **122.0 dB** with the 600 Ω part.

And the DCR objection is a rounding error. `+5VA` draws **~1 mA typical,
3.2 mA worst case**, so the extra 0.10 Ω is worth **0.1–0.3 mV**, against the
**47–150 mV** that R66 drops in the same path. Both parts share an identical
land pattern, body, current rating (1500 mA at ΔT = 20 K) and derating curve,
so at 0.2% of rated current there is no bias correction to apply to either.
**`742792040` it is — a BOM edit, board unaffected.**

### 5.1-pre Board changes made on 2026-08-29, before this order

This board was going to fab and **there is no rev C**, so a short list of
things that are free now and impossible later was taken. All of it is in
`schematics/add_prefab_pads.py`, which matches every target exactly and exits
2 leaving the board byte-identical if any one of them does not — fault-injected
five ways before it was run.

| change | what and why |
|---|---|
| **Revision** | The board was legended **rev G**, every document said rev B, and `qreg-job.gbrjob` said `rev?` because the board file had no title block. All three now say **rev B**. `verify_fab_package.py` asserts all three |
| **`NO SCREW` at `H4`** | Four identical corner M2 clearance holes and one of them can never take a screw — `SW3`'s 15 mm Choc body sits over it and `H4` is a plain support boss in the base. That invariant lived only in prose. It is now ink, on **both** faces: `F.SilkS` up the east margin (the only strip near `H4` not under the switch body, so it stays readable once `SW3` is fitted) and `B.SilkS` beside the hole itself |
| **`TP10`/`TP11`/`TP12`** | Exposed pads on channel B's `N_AV2`, `N_CMP2`, `N_REF2`. **This is a symmetry repair, not an addition** — channel A had a pad on all three of its sensitive nodes and channel B had none, on an instrument whose two channels are supposed to be statistically equivalent. Full reasoning, including the residual that could *not* be removed: [`../docs/CHANNEL-SYMMETRY.md`](../docs/CHANNEL-SYMMETRY.md) |
| **`TP14`/`TP15`** | UART0 out of the module. Pads 30/31 (`RXD0`/`TXD0`) were **entirely unrouted** and USB-CDC was the only console on the board — precisely the bring-up failure where you need a UART and cannot have one |
| **Dead copper removed** | 8 dangling vias and 2 dangling tracks, all warning-severity and all invisible to the old `just pcb-verify`. Removed by UUID taken from the DRC report itself |
| **`EdgePads` mechanical layer** | `User.1`, plotted as `qreg-EdgePads.gbr`: the true polygon of each of `U1`'s 15 overhanging GND pads plus a legend. See [ORDER-REMARKS item 1](ORDER-REMARKS.md) |
| **`qreg-ViaFilling.drl`** | The 16 vias that sit inside SMD pads, as a subset file. See [ORDER-REMARKS item 3](ORDER-REMARKS.md) |
| **`R27` 10 kΩ → 1 kΩ** | BOM-only, no layout impact. On USB unplug with a cell at or below ~4.05 V the eFuse's UVLO opens before `Q1`'s body diode picks up, and `+3V3` dips to ≈2.85 V — below the ESP32-C6's 3.0 V minimum recommended supply — for ≈3 ms. At 1 kΩ that is ≈0.3 ms. Costs 5.7 mA, and only while USB is plugged in. Derivation in `gen_qreg_sch.py` beside the value |

**Two things were asked for and are NOT here.** Both are recorded as
measurements rather than as opinions:

* **`U12`'s `/FLT` to a spare GPIO.** `GPIO3` (module pad 6) is the correct
  destination — Espressif's own datasheet lists the straps as MTMS, MTDI,
  `GPIO8`, `GPIO9`, `GPIO15`, and pads 9/10 are `IO4`=MTMS and `IO5`=MTDI, so
  an open-drain fault line held low at reset on either would change the boot
  configuration. What stopped it was the corridor, swept every 0.1 mm with
  `schematics/audit_route_corridor.py`: across x 49–70 mm, `In2.Cu` has **no**
  clear horizontal lane at any y from 10 to 40 mm and `B.Cu` has exactly one
  (y 37.4–38.7), which sits 21 mm south of `U12` and cannot be reached —
  0 of 81 clear vertical lanes at either end on either layer. What remains is
  a weaving multi-via hand route through the densest part of the board, on a
  board whose router must not be re-run.
* **A test pad on `N_EFUSE_ILM`.** It provably orphans `C49`'s ground return:
  with the stub in, `audit_gnd_continuity.py` reports a 4.25 mm² island
  *"holding C49.2, connected to none"*, and removing only that stub restores
  `GND continuity PROVEN`. Neither doctrinal repair applies — no stitching via
  seat in the island beats 0.169 mm against a 0.15 mm minimum, and via-in-pad
  on `C49.2` lands on `In2.Cu`'s `BIT_B` at 0.000 mm, i.e. it would short a
  data bit to ground. **The measurement is still available:** `R64` pad 1 *is*
  the ILM node and is a bare 0603 land with a full mask opening — put a
  multimeter probe on it.

### 5.1a Board changes that were queued for the rev B re-spin — status

**Corrected 2026-08-29. This section used to open "Nothing below is in the
artwork yet", and by then that was false for five of the seven rows.** A queue
that says everything is outstanding when most of it has landed is worse than
no queue: it stops being read.

Current state, re-derived from `schematics/gen_qreg_sch.py` and the board:

| # | state |
|---|---|
| 1 `R52` 330 Ω → 1 kΩ | **LANDED.** `R52` is `1k` |
| 1a range annotations | **NOT DONE.** Documentation-only; carried |
| 2 clamp `BATT_NEG` → `N_PROT_VDD` | **LANDED** as `D14` (PMEG2010AEH) |
| 3 `Q5` pin order | **LANDED.** `Q5` is `DMG9926UDM`, pin mapping verified pin-by-pin against the Diodes datasheet |
| 4 stackup | **LANDED 2026-08-28** |
| 5 symbol values for `Q1`, `Q4`, `Q5` | **LANDED.** `Q1`/`Q4` are `DMP2045U`, `Q5` is `DMG9926UDM`. The old "Value `SI2301/DMP2035U` vs Part `DMP2045U-7`" note below is stale and has been struck |
| 6 `VBUS` limiter | **LANDED 2026-08-29** |
| 7 `U10.24` / `U1.51` GND escapes | **NOT DONE — and there is no rev C.** See §5.1d |

The rows below are kept for their reasoning, which is still the record of why
each change was made.

| # | change | why it is not optional |
|---|---|---|
| 1 | **`R52` 330 Ω → 1 kΩ** | Limits reverse-cell fault current into `U9` from ~9 mA to ~3.5 mA. `docs/EU-COMPLIANCE.md` §4.3 |
| 1a | **Annotate `U9`, the clamp and `U2` in the schematic: "range-limited: see declared operating range"** | All three are only correct while the declared **0 °C…+40 °C** holds — `U2`'s `LM393DR` is rated **0…+70 °C**, so its minimum *is* the declared minimum. The dependency must be visible at the component, not only in a document nobody opens while substituting a part |
| 2 | **Clamp diode `BATT_NEG` → `N_PROT_VDD`, cathode on VDD** | The actual fix. R52 only limits current; without the clamp the protector still sits 3.4–3.9 V past absolute maximum, continuously, on a reversed cell. Use `PMEG2010AEH` — **already on this BOM as `D3`**, so it adds a designator, not a line. **Range-limited:** its V_F rises ~1.5 mV/°C as temperature falls, so it is correct only while the declared 0 °C…+40 °C holds — ~260 mV at 0 °C against a −0.3 V limit, marginal below −15 °C |
| 3 | **`Q5` symbol pin order → `S1 D S2 G2 D G1`**, five local traces | Every real SOT-26 common-drain dual puts drains on pins 2 and 5. **The SOT-23-6 land is unchanged.** Without this the board has no channel between `BATT_NEG` and `GND` and will not run from the battery at all |
| 4 | ~~**Stackup defined in `qreg.kicad_pcb`, summing to 1.55 mm**~~ **DONE 2026-08-28** | Real Eurocircuits build-up `04-1550-018-035-STD-FR4` (0.36 / 0.71 / 0.36 mm, 18 µm outer base foil, 35 µm inner) written into the board and asserted in `fab-verify` — see §8 |
| 5 | **Symbol *values* for `Q1`, `Q4`, `Q5`** | They still name the superseded parts, so the BOM shows Value/Part contradictions. Cosmetic, but it is the kind of contradiction an assembler stops the line over |
| 6 | ~~**`VBUS` current/over-voltage limiter: `TPS259531DSGR` + `R_ILM` 1.78 kΩ**~~ **LANDED 2026-08-29** as `U12` + `C48 C49 R64 R65 R67` at board (45.2, 17.0); `Q1`'s gate moved to `VBUS_SW` with it | Two separate reasons, and only one of them is about a standard. **Compliance:** `J2` is an Rd-only sink with no PD controller, so an attached source may offer 5 V / 3 A = **15.0 W — exactly on the assumed PS1 line with zero margin**; the limiter bounds it at **7.1 W**. **Engineering:** the board has **no over-voltage protection on `VBUS` at all** today, and `U4` (TLV75533P) and `U11` (LM2775) are both 6 V-absolute-maximum parts one diode drop below it — the `x3` option clamps the downstream rail at ≤ 5.7 V in 5 µs up to a 20 V input. `VBUS` is also 0.35 mm copper with a 0.21 mm neck, which IPC-2221 puts at ~1.1 A for a 10 °C rise on this build-up, so 3 A is outside the board's own trace rating. WSON-8 2×2 — the **same `Texas_DSG0008A` footprint as `U11`**, ~€0.70, LCSC `C2155674`. ⚠ **`Q1`'s gate must move to the switched node**: left on raw `VBUS`, an eFuse trip kills the product instead of handing over to the cell. Full derivation and the load budget: `docs/EU-COMPLIANCE.md` §4.7.9 |
| 7 | **`U10.24` and `U1.51` GND escapes** | Both are a redundant ground pad stranded in a pour island with no legal via seat (0.412 mm and 0.493 mm against the 0.450 mm a 0.6/0.3 via needs). Neither is a fault today and both are declared in `audit_gnd_continuity.py`. `U10.24`'s remedy is a **pin** change — move the `LED_NW` channel off `U10` pin 23 to a west-row output and the channel between the exposed pad and the east pad column empties. `U1.51`'s is a 0.15 mm shift of the `I2C_SDA` run at y 25.223. `docs/REVB-INTERFACE.md` §10.1 |

**Declared operating range: 0 °C to +40 °C** (owner decision, 2026-08-27). `U9` and the clamp are the two parts that depend on it — see `docs/EU-COMPLIANCE.md` §1.1 and §4.3 for what breaks first, and at what temperature, if it is ever widened.

Items 1 and 2 are the only *safety* items in the list, and they are the reason
the batch should not drift: `U9` is the one component the reverse-polarity FET
does not protect.

### 5.1b Thermal sweep against the declared 0 °C…+40 °C range

Run 2026-08-27 when the range was declared. **No part undercuts it.** One sits
exactly on the bottom boundary, and three could not be verified at all.

**At the boundary — `U2` `LM393DR`, rated 0 … +70 °C.** The minimum *is* the
declared minimum, with zero headroom. Confirmed in two independent places in
TI `SLCS005AH` (rev. April 2025): §5.2 Recommended Operating Conditions gives
*"LM393, LM393A — 0 … 70 °C"*, and the orderable addendum row for `LM393DR`
reads `0 to 70`. This matters because `U2` digitises the avalanche noise, so
its input offset *is* the comparator's threshold — see
`docs/EU-COMPLIANCE.md` §4.3. **No change is needed at 0–40 °C.** The
pin-compatible wider grades in the same SOIC-8 `D` package are `LM2903DR`
(−40…+125 °C) and `LM393BIDR` (−40…+85 °C), both Active, but their different
offset and propagation-delay specs make either a **re-characterisation of the
entropy source, not a paperwork swap**.

Also near a limit, at the *top*: the user-fitted cell's typical **charge**
ceiling is +45 °C against a declared +40 °C — 5 °C of headroom — while its
discharge ceiling is +60 °C. As at the bottom, charging is the tighter
constraint at both ends of the range.

**Verified comfortable** (each read from the named manufacturer document):
`U1` −40…+85 · `U3` −40…+125 · `U4` −40…+125 · `U9` −40…+85 · **`U10` −40…+105** (Tamb; Tj −40…+125) · `U11` −40…+85 ·
`Q1`/`Q4`/`Q5` −55…+150 · `D3` −65…+150 · `D5` −55…+150 · `D6`–`D13`
−55…+150 · `RT1` −55…+125 · `FB1`/`FB2` −55…+125 · all MLCCs −55…+125 (X7R,
C0G) or −55…+85 (X5R) · `J2` −40…+85 · `J3`/`J4` −40…+105 · `LED2`–`LED4`
−40…+85 · `LED5`/`LED6` −40…+80 · `SW1`/`SW2` −40…+85 · `SW3` −20…+70 ·
`BZ1` −30…+70.

`U10` is worth a line of its own, because the question was whether the
automotive `/Q900J` grade differs. It does not: NXP's limiting-values table
reads *"Tamb ambient temperature — **operating for non AEC-Q100 or
AEC-Q100** — −40 … +105 °C"*, and the ordering table lists the exact
orderable `PCA9955BTW/Q900J` at `Tamb = -40 °C to +105 °C`. `PCA9955B`
**Rev. 2.3, 27 September 2024**.

> **⚠ Three parts are UNVERIFIED and this sweep cannot be cited for them:**
> `U7`/`U8` `USBLC6-2SC6` (ST), `Q2`/`Q3` `MMBT2222ALT1G` and `D1`/`D2`
> `MMSZ5240BT1G` (onsemi). `www.st.com` resolves through Akamai and returns
> **zero bytes** on every request; `www.onsemi.com` returns a hard **403** to
> every path and every user agent, `onsemi.cn` serves a JavaScript shell with
> no PDF links, and `cache.onsemi.com` does not resolve. None is a plausible
> thermal constraint — an ESD array, a small-signal BJT and a zener — but
> "implausible" is not a datasheet figure, and this is a file whose numbers
> get cited for RED Art. 3(1)(a). **Someone must download those three PDFs by
> hand, from a machine with working access, and drop them in
> `docs/datasheets/`.** The canonical ST path is confirmed correct via ST's
> own store: `https://www.st.com/resource/en/datasheet/usblc6-2.pdf` — the
> host is unreachable, not the path.
>
> **Route that does work, recorded so nobody re-derives it:** NXP documents
> fetch from **`cache.nxp.com`** where `www.nxp.com` returns 404 —
> `https://cache.nxp.com/docs/en/data-sheet/PCA9955B.pdf` is how `U10` above
> was read.
>
> **Why this block exists at all.** Four of these parts were briefly reported
> as verified, **with document numbers and revision dates**, by a research
> agent that had not read them; it retracted them unprompted and then
> genuinely verified one. That is recorded rather than quietly fixed, because
> a fabricated citation is worse than a blank: the revision date is exactly
> what makes a line look citable. Same failure mode as the Digi-Key
> `WebFetch` fabrication in §5.2 — **a tool returning something shaped like
> success.**
>
> And the sharpest part of it, in the agent's own words: the figure it
> invented for `U10` **happened to be right**. *"That is luck, not method,
> and it makes the fabrication more dangerous rather than less — a wrong
> invented number gets caught, a right one gets trusted and propagates."*
> Which is the whole argument for citing the document rather than the
> number.

### 5.1d `U12`'s order code was closed by a human, not by an agent

`U12` (`TPS259531DSGR`) now carries Digi-Key **`296-51894-1-ND`** (cut tape),
matching the house style used for every other TI part here — `U4` is
`296-50411-1-ND`, `U11` is `296-42149-1-ND`. Tape-and-reel is
`296-51894-2-ND` and Digi-Reel is `296-51894-6-ND`.

**How it got here is the point worth keeping.** For a while this was the one
line on the BOM sourced from LCSC, because `C2155674` was the number that
could be *verified* — the LCSC record returns MPN `TPS259531DSGR` in
`WSON-8-EP(2x2)` with "2.7V~18V" and "34mOhm", all matching TI SLVSE57C.
Digi-Key's own catalogue number could not be confirmed from any primary
source: their product pages return a bot page to `curl`, and this project has
already had one tool invent a complete part report from exactly that failure.
**An invented order code is a BOM line that looks orderable and is not.** So
the gap was declared and left open rather than guessed, and the owner read
the number off the page on 2026-08-29 and supplied it.

LCSC `C2155674` is retained in `gen_qreg_sch.py`'s comment as the verified
cross-check, and remains the second source.

`R64`, `R65` and `R67` carry **Eurocircuits generics** (`GPR06031K78`,
`GPR0603100K`, `GPR060343K2`) *and* appear in the CRITICAL table. That looks
like a contradiction and is not: a 1 % thick-film 0603 is exactly the right
part for all three, so there is nothing to upgrade to — but their **values**
are the current limit and the enable threshold, and a value substitution is
the one change no check on this board can see. The CRITICAL entry is there to
put that reason on the BOM line.

### 5.2 Sourcing notes that are decisions, not defects

> ### ⚠ Every stock and price figure below is UNVERIFIED. Hand-check before ordering.
>
> On 2026-08-27, `WebFetch` against a Digi-Key product page returned a
> **confidently formatted, entirely fabricated part report** — a
> `DMG2301L-7` URL came back as *"AS7805ADTR-E1, 1,523 in stock, $0.96"*.
> Digi-Key serves a 403 bot page and the fetch summariser invented plausible
> content from it. Plain `curl` also returns **HTTP 403**; Mouser, Farnell and
> Octopart likewise block or time out.
>
> This matters more than a stale number, because it is the project's own
> failure mode arriving through a new door: a tool that returns something
> that reads like success. **No stock figure, price, lifecycle status or
> distributor part number in this file has been confirmed against a source
> that could be read.** Treat them as leads, not data. The *electrical*
> specifications are a different matter — those come from manufacturer
> datasheet PDFs fetched with `curl` and read directly, and are cited as such.
>
> Related, and worth knowing before anyone substitutes from LCSC: LCSC's
> listings for `NTGD3148NT1G` and `FDC6305N` both resolve to **"TECH PUBLIC"
> clone datasheets**, not onsemi documents, and quote specs the genuine parts
> do not have. The real onsemi `FDC6305N` (Rev. 3, Feb 2022) is SUPERSOT-6,
> **0.12 Ω @ V_GS = 2.5 V**, 2.7 A, pinout `G1 S2 G2 D2 S1 D1` — an
> independent dual, unusable as a protector pair. Do not source either part
> from LCSC believing it is an onsemi part.

- **Everything is Digi-Key.** Mouser and Farnell block automated queries, so
  every line was sourced on Digi-Key, which publishes per-part REACH and RoHS
  declarations. `docs/EU-COMPLIANCE.md` §3.4's requirement is met in
  principle; see the warning above for what could and could not actually be
  read. The ESP32 module is quoted from Digi-Key rather than Mouser.
- **Q4 and Q1 were re-sourced 2026-08-27 — both were effectively unbuildable.**
  `Q4 DMP2035U-7` restocked ~March 2027 and `Q1 SI2301CDS-T1-GE3` was on
  indefinite backorder. Q4 is the reverse-polarity P-FET that
  `docs/EU-COMPLIANCE.md` §4.3 names as the primary hardware mitigation for a
  reversed cell, so an unbuyable part there is a blocker in everything but
  name.

  | | replaced by | V_DS | V_GS max | R_DS(on) @ −2.5 V | @ −4.5 V | I_D |
  |---|---|---|---|---|---|---|
  | **Q4** | **DMP2045U-7** | −20 V | ±8 V | **58 mΩ** | 45 mΩ | −4.3 A |
  | **Q1** | **DMP2045U-7** | −20 V | ±8 V | **58 mΩ** | 45 mΩ | −4.3 A |

  **One part serves both**, which halves the line and doubles the order
  quantity. An earlier draft split them, putting `DMP2100U-7` on Q4 for its
  ±10 V V_GS headroom. That was wrong twice over and both errors are worth
  recording. **`DMP2100U` is NRND** — `DS35718 Rev. 9-3` carries
  *"NOT RECOMMENDED FOR NEW DESIGN — USE DMP2045U"* on every page, so it
  would have walked the safety-critical position straight back into the
  obsolescence trap that made `DMP2035U-7` unbuildable. And the ±10 V
  argument does not apply to Q4 at all: **Q4's gate is on `VBAT_GATE`
  (R50 100 kΩ to GND), not VBUS**, so its \|V_GS\| never exceeds the cell
  voltage — 4.28 V at the protector's overcharge threshold. The +5 V
  USB-insertion case belongs to **Q1**, whose gate *is* on VBUS, and even
  there the worst case (~5.5 V) sits inside ±8 V. The distinction was not
  load-bearing at either position.

  Diodes Incorporated, **SOT-23 pin 1 = G, 2 = S, 3 = D** — drop-in on
  `Package_TO_SOT_SMD:SOT-23`, **no board change**. Specifications read from
  the Diodes datasheets directly, not from a distributor summary. The
  governing spec is R_DS(on) at **−2.5 V**, because the gate drive is a single
  Li-ion cell that can sit at 3.0 V. DMP2045U beats the SI2301CDS it replaces
  on every parameter (58 mΩ against 142 mΩ at the real operating point) and is
  Diodes' own named successor to the DMP2100U.

  Conduction is a non-issue at either position: at an assumed 500 mA peak,
  58 mΩ is 29 mV and 14.5 mW, against a 0.8 W package — about 2% of rating,
  ΔT_j ≈ 2 °C.

  **~~One loose end, visible on the BOM.~~ CLOSED 2026-08-29.** This used to
  say the assembly BOM's Q1/Q4 line read Value `SI2301/DMP2035U` against Part
  `DMP2045U-7`. It does not, and had not for some time: the symbol values are
  `DMP2045U` and there is no contradiction for the assembler to query. The
  paragraph is kept struck rather than deleted because "expect the assembler
  to query it" is exactly the kind of instruction that outlives its cause.
  ~~The same will apply
  to Q5 (`DMG1024UV` → `DMG9926UDM-7`) when it is unblocked.~~ Also closed:
  `Q5` is on the board as `DMG9926UDM`. FB1/FB2 do not
  have this problem: their value was always `FB_600R@100MHz` and the new MPN
  is the part that matches it — which was the whole point.

  Worth knowing before committing: LCSC (cross-reference only, not an approved
  distributor here) shows **both original parts in deep stock** — 200k of
  `DMP2035U-7`, 299k of `SI2301CDS-T1-GE3`. Neither die is scarce; the
  shortage is specific to the Digi-Key channel. Asking Mouser or Farnell to
  quote the originals with a REACH declaration may be cheaper than
  substituting at all.
- **USBLC6-2SC6** (U7, U8) was due 2026-09-25; **PMEG2010AEH** was fine.
  Both unverified — see the warning above.
- **U10 is automotive grade or nothing.** Digi-Key carries only
  `PCA9955BTW/Q900J` (AEC-Q100); no non-automotive `PCA9955BTW,518` listing
  exists. Accepted.
- **RT1 substituted.** `NCP18XH103F03RB` is Not For New Designs; replaced with
  its successor `NCU18XH103F60RB` — 10 kΩ, B = 3380 K, 0603, ±1%.
- **C23 and C28 are 100 V, not 50 V.** The literal 50 V Murata parts are
  obsolete; the 100 V siblings in the same 0603 X7R family are over-specified
  on voltage, which helps. Recorded as a deviation.
- **DC-bias derating is reasoned, not measured.** The 50 V X7R choice for
  C1/C19 follows from the ~19.87 V rail, but nobody has pulled the Samsung
  `CL31B475KBHNFNE` bias curve. If the HV-rail capacitance turns out to be
  load-bearing rather than generous, check the curve rather than the rating.
- **White pip LEDs are a different family** from the red/green/blue. Würth
  WL-SMCW has no white 1206; LED5/LED6 are QT Brightek `QBLP650-IW`, which has
  a diffused yellow lens (normal for phosphor white) — relevant to the pip
  optics, not to the electronics.

---

### 5.1c One via-in-pad, added 2026-08-29 — worth a question to the assembler

`U7` pad 2 (`USBLC6-2SC6`, `GND`) now carries a **0.6 / 0.3 mm through via in
the pad**, at board (56.362, 10.500). It is not a convenience: pin 2 is the
**only** ground on the USB ESD array, its pour fragment had no via, no track
and no other pad, and the protection was therefore electrically absent. There
is no legal seat for the via anywhere else in that island — the whole island
was scanned on a 25 µm grid against all four layers — and via-in-pad is in any
case the correct layout for an ESD protector's ground pin.

**The via is not filled or plugged.** On a 1.32 × 0.60 mm pad a 0.30 mm drill
will take some paste. **Ask Eurocircuits whether they want it via-plugged**
(and at what cost) rather than assuming either way; the joint is mechanically
carried by the other five pins, so the answer is likely "leave it", but that
should be their answer and not ours.

## 6. Fabrication conditions

Reasoned in full in [`ORDER-REMARKS.md`](ORDER-REMARKS.md). In short:

**Copper up to board edge.** 15 GND pads of U1 (pads 36–48, 50, 53) sit
**0.0500 mm** over the routed outline — measured against the Edge.Cuts polygon,
not quoted. It is deliberate: Espressif's land pattern leaves 0.30 mm between
the last pad row and the antenna keep-out, which cannot hold both a 0.30 mm
copper-to-edge clearance and a ±0.20 mm outline tolerance. Reasoned in
`schematics/qreg.kicad_dru` rule 2b. It is **not** the only DRC error class on the
board, and `just pcb-verify` asserts its *shape* — 15 errors, all on U1 — so a
new fault landing on 15 pads elsewhere cannot hide inside the allowance.
Eurocircuits sells this as an Extra Copper Features tick-box. **Whether it
carries a surcharge or costs us the pool is not published** — question 2 in §7.
Eurocircuits' own page says of "Copper to board edge": *"There is no extra
charge for this but it alerts our engineers to set up a different cutter
speed."* Re-fetched 2026-08-29.

**The chamfer is intentional and has no inside corner.** Profile vertices
(0,0) (70,0) (96,26) (96,68) (0,68); both chamfer vertices are convex, 135°
interior. Eurocircuits mills the contour with a Ø2.00 mm tool giving a 1.00 mm
minimum *internal* radius — which applies to notches and cut-outs, and to
nothing on this board. No V-cut: a score line on the north or east edge would
run through the module.

**Post-assembly clean, not no-clean-and-leave.** The front end has 1 MΩ-class
bias nodes at ~1.8 µA. `archive/docs/rework-bias-resistor.md` §6 does the arithmetic:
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
| 1 | **Is 4-layer / 1.55 mm genuinely pooled?** On PCB proto (qty ≤5) it appears to be the only 4-layer build offered. On STANDARD pool the page lists pooled multilayer as *"1.00 mm (4 layers only)"* and *"1.55 mm (6, 8, 10…)"*, which reads as excluding our build | It is the difference between pooled and whole-panel pricing. The PCB proto page and the Buildup Editor contradict the STANDARD pool page; a contradiction is not a permission. **Update 2026-08-28, narrowing but not closing this:** the build-up catalogue read out of Eurocircuits' own BuildUp Editor client contains `04-1550-018-035-STD-FR4` among 51 `04-1550-*` entries, and the client's own `isPoolableBuildup()` routes FR4IMP/IS400 materials to `STANDARDpool`. So the *build-up* exists under STANDARD pool. Whether it **pools** is still open and could not be read: `isPoolableBuildup()` decides from `poolableBoardThicknessNumLayers` and friends, which are **not** in the client — they are filled from the server (`ServerSetupServlet`) against a live basket. Explicitly UNVERIFIED, and still a question for Eurocircuits. |
| 2 | **Does "copper up to board edge" carry a surcharge, and does it force non-pooling?** | Listed as an orderable extra; the price and the pooling consequence are inside the JS configurator and published nowhere. Without it, our 15 U1 pads are DRC failures rather than a tick-box — we are buying it either way, we just do not know what it costs |
| 3 | **Does your CAM read a KiCad 10 `.kicad_pcb` natively, and does native upload auto-extract the CPL?** | They name KiCad as a supported native CAD format but publish **no supported-version statement at all** — KiCad 10 appears nowhere. Native upload is what auto-extracts placement; if it does not read our file we are on gerbers + our own CPL, which changes what has to be right in this package |
| 4 | **Is post-assembly aqueous cleaning available, and at what cost?** | Not one of their 19 assembly guideline pages mentions cleaning. This is a documentation gap, not an unfound page |
| 5 | **Is a 315° component rotation supported by your assembly line and CPL import?** | Their pin-1/zero-point guideline cites IEC 61188-7 and gives only cardinal examples ("90° rotation is CCW"). Nothing confirms *or* rules out arbitrary angles |
| 6 | **Do the GPR/GPC generic ranges stock the E96 values we need** — **`R58` 249 Ω** (`GPR0603249R`), **`R43` 4.02 kΩ** (`GPR06034K02`), **`R64` 1.78 kΩ** (`GPR06031K78`) and **`R67` 43.2 kΩ** (`GPR060343K2`), plus 1.24 MΩ if it were not MPN'd — **and do they cover C0G/NP0 dielectric?** | The generic-part guideline documents X5R and X7R suffixes and gives no E96 or C0G examples. If they do not, those lines need MPNs. **`R64` and `R67` are the two that matter**: both are flagged CIRCUIT-CRITICAL in the BOM — `R64` sets the eFuse current limit (1.09/1.17/1.24 A) and `R67` is the UVLO divider's low leg, which also clamps `VEN` inside its 7 V absolute maximum. If the answer to this question is "no", those are the two lines that break, and this question listed only 249 Ω and 4.02 kΩ until 2026-08-29 — i.e. it omitted both of them |
| 7 | **Does a chamfered (convex) outline pool without surcharge?** | Their mechanical-layer guideline does not mention chamfered outlines at all. The only chamfer-adjacent pooled item is edge-connector bevelling, which is a different thing |
| 8 | ~~**Confirm 1.55 mm, and ignore the 1.6 mm in the gerber job file**~~ **RESOLVED 2026-08-28** | The board now carries a real stackup summing to exactly 1.55 mm; the gbrjob agrees. See §8 |
| 9 | **What does "via filling with resin" cost, for a 16-hole subset and for all 164 vias?** | The option is on the PCB proto parameter table (*"Via Fill with resin (optional)"*, *"Extra options: Via Filling with resin"*) and the technical guideline gives the full envelope and names the material (TAIYO THP-100 DX1) — but **no price appears on any static page**, including the downloads index, which carries no price list at all. Only the configurator quotes it. This is the single biggest yield decision on the assembled boards: see [ORDER-REMARKS item 3](ORDER-REMARKS.md) |
| 10 | **What exactly do you want in the "up to the board edge" mechanical layer?** | Their copper-and-the-board-edge page states the exemption in one sentence and specifies **nothing** about the artefact — no required graphic, no layer name, no marking style. The only named layers anywhere in their documentation are "panel plan" and "Via Filling". We have supplied `qreg-EdgePads.gbr` with each pad's true outline and a note; if they want something else, it is a five-minute change |
| 11 | **What fiducial keep-out radius does your placement process need?** | The fiducials page gives fiducial *geometry* (1.5 mm dot, 2.75 mm cross) and no clearance figure at all. **Measured off the shipped silkscreen: `FID1` 1.000 mm, `FID2` and `FID3` 1.420 mm — so none of the three clears a 3× keep-out (r = 1.5 mm) and `FID1` sits exactly on the 2×.** (This row said "`FID3` clears a 3× keep-out and not a 4×" until 2026-08-29, from the same bad 1.840 mm figure item 9 carried; `verify_fab_package.py` now re-measures all three from the gerber on every run.) See [ORDER-REMARKS item 9](ORDER-REMARKS.md) |
| 12 | **Can you produce a 0.60 mm finished plated slot on PCB proto?** | The published minimum is *"0.50mm finished size (ENDSIZE)"* and the proto tool list is *"0.5mm, 1.2mm and 2.0mm"*; plated TOOLSIZE = ENDSIZE + 0.100 mm implies a 0.70 mm tool that is not on the list. Nothing published says 0.60 mm is or is not producible. These four slots are `J2`'s only through-hole retention |
| 13 | **Can you fit and solder one consigned through-hole part AFTER the wash?** | `SW3`. See §5.1. Either answer is usable; we need to know which |

**A note on how these were checked, because "not published" is a claim too.**
Every page named above was fetched with `curl` on 2026-08-29 and the quotes are
verbatim from the fetched HTML, saved off-tree. `WebFetch` was **not** used:
on 2026-08-28 it returned a completely invented part report for a Digi-Key URL
that was really a 403 bot page, and this repository does not spend that
mistake twice. Where a figure could not be found, the entry says so rather
than offering a plausible number.

---

## 8. Thickness and build-up — resolved 2026-08-28

`schematics/qreg.kicad_pcb` now carries an explicit `(stackup …)` block, and
`qreg-job.gbrjob` reports `BoardThickness: 1.55` matching
`docs/REVB-INTERFACE.md` §1 (FROZEN), with `Finish: ENIG` matching order
remark **7** (this said remark 6 until 2026-08-29; 6 is the post-assembly
wash, 7 is the surface finish). It sums to **exactly** 1.550 mm:

| layer | mm | source |
|---|---|---|
| solder mask ×2 | 0.007 each | Eurocircuits' stated 7 µm minimum objective |
| F.Cu / B.Cu | 0.018 each | `04-1550-018-035-STD-FR4` — outer **base foil**; the galvanic deposit takes the finished outer copper to ~35 µm, which is what remark 7 orders |
| prepreg ×2 | 0.360 each | `04-1550-018-035-STD-FR4` |
| In1.Cu / In2.Cu | 0.035 each | `04-1550-018-035-STD-FR4` — inner foil, never plated |
| core | 0.710 | `04-1550-018-035-STD-FR4` |

This replaced a worse failure than a wrong thickness. Before the stackup
existed, KiCad emitted a `MaterialStackup` whose three dielectrics were the
board thickness **divided evenly** — 0.4633 mm each — an invented build-up
sitting in a fab data file in the shape of a measurement. A board↔job
consistency check could never see it, because both halves derived from the
same number. `verify_fab_package.py` refused it by asserting the expected
build-up outright, and that refusal is what held the package until a human
read the real figures.

Provenance, the READ-vs-INFERRED split, and the fault injection proving the
assertion still fires are in
[`ORDER-REMARKS.md` §"Where the build-up came from"](ORDER-REMARKS.md#where-the-build-up-came-from).

**One correction this forced.** The repo recorded the error direction as one
statement — "real outer prepreg is thinner, so separation arguments are
optimistic". Half right, and the wrong half mattered: the outer prepreg is
indeed thinner (0.36 vs 0.4633, so F.Cu sits *closer* to the In1 plane and
F.Cu crosstalk is **better** than modelled), but the **inner core is 53%
larger** (0.71 vs 0.4633), so In2.Cu sits much *further* from its reference
and In2-to-In2 coupling is **worse** than modelled. In2.Cu is where the front
end routes `N_CMP`/`N_REF` and where the pump clock used to run at 0.179 mm —
so the real build-up strengthens the decision to move that clock off In2.Cu
and to hold the 2.0 mm In2 guard band against F.Cu's 1.0 mm.

**Also corrected:** `docs/REVB-INTERFACE.md` §7 carried a board-thickness
tolerance of ±0.13 mm. Eurocircuits' own rule is **±10% of the build-up
label** (±0.16 mm at 1.55), so the doc was quoting a tolerance tighter than
the fab guarantees. The case absorbs this term — the board sits on standoffs,
it is not clamped in a slot — but the number now says what the fab says.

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
`archive/docs/rework-bias-resistor.md`.
