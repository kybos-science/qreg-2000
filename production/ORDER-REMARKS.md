# Kybos QREG-2000 rev B — order remarks

Paste the block below into the **Remarks / Special requirements** field of the
Eurocircuits order, and repeat items 1, 2 and 5 in the covering email — a
remark that only exists in a free-text box is a remark that can be skipped.

Items marked **QUESTION** are not instructions. They are things Eurocircuits
does not publish and that must be answered *before* the order is placed. The
full list, with what was checked and where, is in
[`README.md` §7](README.md#7-questions-that-need-an-answer-before-ordering).

---

```
Kybos QREG-2000 rev B  —  order remarks
Board: 96.00 x 68.00 mm, chamfered, 4 layers, 1.55 mm, ENIG.

1. COPPER UP TO BOARD EDGE — selected, and REQUIRED.
   15 GND pads of U1 (ESP32-C6-MINI-1): pads 36-48, 50 and 53 sit 0.05 mm
   over the routed outline. This is deliberate. Espressif's land pattern
   leaves 0.30 mm between the last pad row and the module's antenna
   keep-out, which cannot simultaneously hold a 0.30 mm copper-to-edge
   clearance and a +/-0.20 mm outline tolerance. Please build the artwork
   as supplied: do not pull the pads back, and do not move the outline.
   With this option ticked the condition is a tick-box, not a defect.

2. NON-PLATED HOLES ARE A SEPARATE DRILL PROGRAMME — qreg-NPTH.drl.
   All 10 hits in that file must be drilled UNPLATED:
     3 x for SW3, a Kailh Choc v1 low-profile keyswitch:
         2 x 1.90 mm mounting pegs + 1 x 3.45 mm centre boss.
         *** If these come back plated the switch may not seat, and the
         centre boss can short to the internal GND and PWR planes. ***
     5 x 2.20 mm  M2 clearance holes (H1-H5)
     2 x 0.65 mm  USB-C receptacle mounting pegs (J2)
   qreg-PTH.drl is plated throughout: 144 x 0.30 mm vias, 2 x 1.20 mm
   (SW3 switch contacts), and 4 routed 0.60 mm plated slots (J2 shield
   legs). Drill diameters in both files are FINISHED hole sizes.

3. U1 IS PLACED AT 315 DEGREES — intentional, and the only non-cardinal
   rotation on the board. The module sits in the chamfered north-east
   corner so its radiator cantilevers 5.55 mm over open air. A 45-degree
   rotation is a placement-file error class that a 0/90-degree board does
   not have, so please: (a) confirm the CPL rotation convention you read
   — ours is written per IEC 61188-7, positive counter-clockwise, zero
   point at the component centroid; and (b) send a first-article optical
   photograph of U1 for approval before releasing the rest of the run.

4. THE CHAMFERED OUTLINE IS INTENTIONAL. 96.00 x 68.00 mm bounding box
   with a 26 x 26 mm corner removed on the north-east, profile vertices
   (0,0) (70,0) (96,26) (96,68) (0,68). BOTH chamfer vertices are CONVEX
   (135 degrees interior). There is no inside corner anywhere on the
   profile, so the 1.00 mm minimum internal routing radius does not apply
   to any feature of this board. Break-routed. NO V-cut and no scoring on
   any edge — a score line on the north or east edge would run through the
   radio module.

5. POST-ASSEMBLY CLEAN — please WASH the assembled boards. Do NOT leave
   no-clean residue in place. The analogue front end has 1 MOhm-class
   bias nodes running at about 1.8 uA. An 8 V drop across a 100 MOhm flux
   residue film is 80 nA, roughly 4% of the bias current. That does not
   show up as a functional failure; it shows up as drift in the product's
   output, which is the product. QUESTION: is a post-assembly aqueous
   clean available on this service, and what does it cost?

6. SURFACE FINISH: ENIG, not (lead-free) HAL. Two independent reasons:
   (a) Coplanarity. U10 is HTSSOP-28 at 0.65 mm pitch and U11 is a WSON-8
       2 x 2 mm with an exposed thermal pad. HAL's uneven solder crown is
       a real yield risk on both; ENIG is flat.
   (b) Cleanliness. The 1 MOhm bias nodes in item 5 sit on an ENIG
       surface in every leakage number we have measured.

7. BUILD: your STANDARD POOL build-up 04-1550-018-035-STD-FR4.
   4 layers, 1.55 mm label, FR4, 18 um outer base foil (plated to the
   usual ~35 um finished), 35 um inner foil.
   Stack, top to bottom: F.Cu / In1.Cu = solid GND reference plane /
   In2.Cu = PWR / B.Cu.
   qreg-job.gbrjob's MaterialStackup now carries that build-up as
   0.360 prepreg / 0.710 core / 0.360 prepreg mm, which is what your
   BuildUp Editor gives for this name - it is not a request for a special
   build, it is us stating the pooled one so a mismatch is visible. If
   your current 04-1550 standard differs, BUILD YOUR STANDARD and tell us;
   nothing electrical on this board depends on the figures.
   No controlled impedance is specified anywhere on this board, and the
   Er/loss-tangent values in the gbrjob are KiCad placeholders, not a
   specification.

8. ASSEMBLY IS DOUBLE-SIDED, but only just: 2 of the 130 populated
   designators are on the bottom side (RT1, a charger thermistor that must
   press against the cell face, and BZ1, a piezo). All other parts are top
   side. Three fiducials are provided on F.Cu: FID1-3.

9. No panelisation, no rails, no tooling strip on the north or east edge.

10. ONE DESIGNATOR IS MARKED "BLOCKED - DO NOT POPULATE" in the assembly
    BOM: SW3. It is an open item on our side, not an error in the data you
    have been sent. Please build and populate everything else, and leave
    that position empty.
    SW3 is a hand-fit mechanical keyswitch we supply ourselves in any case
    - but its three NON-PLATED mounting holes in item 2 must still be
    drilled unplated, because we fit the switch afterwards.
    (Q5 was on this list in an earlier draft. It is resolved and MUST be
    populated - it is a Diodes DMG9926UDM-7 dual N-channel MOSFET, and its
    SOT-23-6 land pattern is unchanged from the data you may have seen.
    FB1 and FB2 are likewise resolved and MUST be populated - Wurth
    742792040 ferrite beads.)
```

---

## Why each remark is here, and what happens if it is dropped

| # | If this remark is missed | Detectable at incoming inspection? |
|---|---|---|
| 1 | CAM flags 15 clearance violations and either holds the order or "repairs" the pads — silently shrinking U1's ground return | Only by measuring pad geometry against the gerbers |
| 2 | The three Choc holes come back plated. The switch may not seat; the 3.45 mm boss barrel can short GND to PWR | **Yes** — visually, plated barrels are obvious. Check every board |
| 3 | U1 lands at 0/90/180/270. The radio still enumerates; the radiator sits over copper and the RED assessment we inherit no longer applies | **Yes** — but only if someone looks. Hence the first-article photo |
| 4 | CAM asks for a 1.00 mm radius that does not apply, or applies a V-score through the module | Yes, from the profile |
| 5 | Residue across the 1 MOhm bias nodes. ~4% bias error, presenting as output drift | **No.** This is the one that gets through everything |
| 6 | HAL crown under U10/U11 | Partly — open joints show up in test, marginal ones do not |
| 7 | 1.6 mm board in a 1.55 mm enclosure bay | Yes, with a caliper |
| 8 | RT1/BZ1 unpopulated or placed top-side | Yes |
| 9 | A rail or score on the north/east edge crosses the antenna | Yes |
| 10 | The blocked position populated with a part we have not agreed, or SW3's holes plated because "the part is not fitted anyway" | Yes |

---

## Where the build-up came from

Read **2026-08-28** from Eurocircuits' own PCB Configurator / BuildUp Editor,
not from a summary of one. Every
`https://www.eurocircuits.com/technical-guidelines/...build-up...` URL is a
404; the table is not on a static page, it is compiled into the client the
configurator loads:

| | |
|---|---|
| entry point | <https://be.eurocircuits.com/shop/orders/configurator.aspx?loadfrom=web&service=standardpool> (no login) |
| GWT bootstrap | `.../shop/webclient/webclient.nocache.js` |
| permutation read | `.../shop/webclient/06D5A59C41DCD10744DE4DD651F5D543.cache.js` |
| server copy | `last-modified: Thu, 20 Aug 2026 14:57:41 GMT`, 13 756 593 bytes |
| sha256 of what was read | `c2ca31fb…5d8a5055` |
| symbol | `$clinit_BuildupNames()` → `buildupNames` (899 entries) + `buildupNameCoreThicknessMap` / `buildupNamePrepregThicknessMap` |

The line, verbatim in that file:

```
$add_31(buildupNames, '04-1550-018-035-STD-FR4');
$putStringValue(buildupNameCoreThicknessMap,    '04-1550-018-035-STD-FR4', '0.710');
$putStringValue(buildupNamePrepregThicknessMap, '04-1550-018-035-STD-FR4', '0.360');
```

Name = LAYERS-THICKNESS(µm)-OUTER **START** Cu(µm)-INNER Cu(µm)-TYPE-MATERIAL.

**`prepreg` is per outer side, not for the whole board.** That reading is not
assumed, it is checked against sibling entries: `04-0800-018-018-STD-FR4`
(core 0.360, prepreg 0.190) gives 0.360 + 2×0.190 + 2×0.018 + 2×0.018 =
**0.812** against its 0.80 label, where counting the prepreg once gives 0.392
and is nowhere near. Ours: 0.710 + 2×0.360 + 2×0.018 + 2×0.035 = **1.536**,
which is Eurocircuits' *total material thickness* for a 1.55 label.

**The dielectrics do not depend on the copper we order.** Every
`04-1550-*-STD-FR4` entry — 012/018/035/070 outer, 012/018/035/070 inner —
carries core 0.710 / prepreg 0.360.

Second source, for the material palette and the tolerance rule: *Review –
Standard and Predefined Build-ups*, Dirk Stans, 10 May 2017,
<https://www.eurocircuits.com/electronic-manufacturing-technology/review-standard-and-predefined-build-ups-2/>
— "**Core: 100, 200, 360, 710 µm** (with Cu foil: 12/12, 18/18, 35/35 or
70/70 µm)"; "**Prepreg: PR1080 (70 µm), PR2116 (120 µm) and PR7628
(180 µm)**"; "*This is not the final thickness of the board but a part of the
name of a certain build-up. We try to keep the thickness of the actual
build-up situated in a range of **+/- 10 percent** of the label value*"; and
the definition that the label's *total material thickness* excludes the
galvanic deposit, while the *final* thickness adds it plus soldermask and
legend. That is why the 18 µm outer figure and the ~35 µm finished outer
copper are both true and are not in conflict.

### What is READ and what is INFERRED

- **READ**: 0.360 / 0.710 / 0.360 mm; 18 µm outer start foil; 35 µm inner
  foil; ±10% on the label; core and prepreg stock thicknesses.
- **INFERRED**: that 0.360 mm is **2 × PR7628**. The per-sheet composition is
  drawn server-side in the buildup image and was not read; 180 µm is the only
  stocked Standard Pool prepreg that divides 0.360. Nothing in this repo
  depends on the sheet count, only on the 0.360.
- **NOT CLAIMED**: εr and loss tangent. The values in `qreg-job.gbrjob` are
  KiCad defaults. No controlled impedance is ordered, so no εr was read and
  none should be quoted from this package.

### The error direction, restated — the old wording was half wrong

The banner that used to sit at the top of this file said the real outer
prepreg is thinner than KiCad's 0.4633 even split, "so every
layer-separation argument is optimistic". Half right, and the wrong half was
the one that mattered. There are two directions and they point opposite ways:

- **Outer prepreg 0.360 vs 0.4633** — thinner. F.Cu sits *closer* to the In1
  ground plane than modelled, so same-layer F.Cu crosstalk is **better** than
  modelled.
- **Inner core 0.710 vs 0.4633** — **53% larger**. In2.Cu sits much *further*
  from its reference plane than modelled, so In2-to-In2 same-layer coupling
  is **worse** than modelled: coplanar crosstalk grows as the pair sits
  further from its reference.

`In2.Cu` is the layer the front end routes `N_CMP`/`N_REF` on, and the layer
the pump clock used to hug at 0.179 mm. The real build-up makes that old
geometry **worse** than anyone knew, and correspondingly strengthens both the
decision to move the pump clock off In2.Cu and the **2.0 mm In2 guard band**
against F.Cu's 1.0 mm.

### The check that guards this

`schematics/verify_fab_package.py` asserts the dielectrics, the copper
weights and the sum-to-1.55 **by name and value**, not by comparing the board
file and the job file to each other — that is how the even split passed green
for as long as it did. Fault injection on 2026-08-28, each reverted after:

| injected into `qreg-job.gbrjob` | caught |
|---|---|
| dielectrics back to the 0.4633 even split | yes — dielectrics **and** the sum |
| core and prepreg **swapped** (0.71/0.36/0.71) | yes — the per-name compare; a totals-only check would have missed the asymmetry |
| outer copper 35 µm instead of the 18 µm base foil | yes — copper **and** the sum |
| soldermask inflated to 50 µm | yes — the sum |

The clean file reports none of the four.
