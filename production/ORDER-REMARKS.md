# Kybos QREG-2000 rev B — order remarks for Eurocircuits

> **Not the order that was placed.** The boards came from PCBWay, whose note is
> [`pcbway/ASSEMBLY-NOTES.txt`](pcbway/ASSEMBLY-NOTES.txt). Use this file only to
> order from Eurocircuits.

Paste the block below into the **Remarks / Special requirements** field of the
Eurocircuits order, and repeat items 1, 2, 3, 6 and 11 in the covering email — a
remark that only exists in a free-text box is a remark that can be skipped.

Items marked **QUESTION** are not instructions. They are things Eurocircuits
does not publish and that must be answered *before* the order is placed. Each
one was checked against their published pages with `curl` on 2026-08-29 and is
listed because the page does **not** answer it — not because nobody looked.
The full list, with what was checked and where, is in
[`README.md` §7](README.md#7-questions-that-need-an-answer-before-ordering).

---

```
Kybos QREG-2000 rev B  —  order remarks
Board: 96.00 x 68.00 mm, chamfered, 4 layers, 1.55 mm, ENIG.
The boards are legended "Kybos QREG rev B" and qreg-job.gbrjob declares
revision "rev B". Those are the same article; there is no other revision.

1. COPPER UP TO BOARD EDGE — selected, and REQUIRED.
   15 GND pads of U1 (ESP32-C6-MINI-1): pads 36-48, 50 and 53 sit 0.05 mm
   over the routed outline. This is deliberate. Espressif's land pattern
   leaves 0.30 mm between the last pad row and the module's antenna
   keep-out, which cannot simultaneously hold a 0.30 mm copper-to-edge
   clearance and a +/-0.20 mm outline tolerance.
   *** THOSE 15 PADS ARE MARKED "UP TO THE BOARD EDGE" IN A SEPARATE
   MECHANICAL LAYER: qreg-EdgePads.gbr, in the zip. *** It carries the
   outline of each of the 15 pads and a note saying so. Please build the
   artwork as supplied: do not pull the pads back, and do not move the
   outline. We understand your rule is to clip pads inside the exclusion
   zone unless they are marked in a mechanical layer, and that a clip of
   more than 25% raises an exception - ours would be 37-43%, so we have
   supplied the marking rather than have you stop and ask.

2. NON-PLATED HOLES ARE A SEPARATE DRILL PROGRAMME — qreg-NPTH.drl.
   All 10 hits in that file must be drilled UNPLATED:
     3 x for SW3, a Kailh Choc v1 low-profile keyswitch:
         2 x 1.90 mm mounting pegs + 1 x 3.45 mm centre boss.
         *** If these come back plated the switch may not seat, and the
         centre boss can short to the internal GND and PWR planes. ***
     5 x 2.20 mm  M2 clearance holes (H1-H5)
     2 x 0.65 mm  USB-C receptacle mounting pegs (J2)
   qreg-PTH.drl is plated throughout: 164 x 0.30 mm vias, 2 x 1.20 mm
   (SW3 switch contacts), and 4 routed 0.60 mm plated slots (J2 shield
   legs). Drill diameters in both files are FINISHED hole sizes.

3. VIA FILLING WITH RESIN — REQUESTED, on a 16-hole subset.
   qreg-ViaFilling.drl (in the zip) contains ONLY the via holes to be
   filled. It adds no holes: every coordinate in it also appears in
   qreg-PTH.drl, character for character.
   Why: those 16 vias sit INSIDE SMD pads, including the thermal fields
   under U10 (HTSSOP-28), U11 and U12 (2 x 2 mm WSON, exposed pad). We
   understand you open the solder mask over every hole regardless of the
   tenting in our data, so unfilled they are open barrels under solder
   paste at reflow. Your via-filling guideline states the resin is
   suitable for via-in-pad, and our geometry is inside every published
   bound (0.30 mm finished / 0.40 mm tool, 1.55 mm material, 18 um outer
   start foil, all through vias with pads on both faces).
   QUESTION: what does this add, (a) for the 16-hole subset and (b) for
   all 164 vias? We could not find a price published anywhere. If filling
   all 164 is simpler or no dearer, DO THAT INSTEAD — it also restores the
   tenting our data asks for. Tell us which you did.

4. U1 IS PLACED AT 315 DEGREES — intentional, and the only non-cardinal
   rotation on the board. The module sits in the chamfered north-east
   corner so its radiator cantilevers over open air. A 45-degree rotation
   is a placement-file error class that a 0/90-degree board does not have,
   so please: (a) confirm how you will read it. OUR FILE CARRIES KiCad'S
   RAW FOOTPRINT ROTATIONS WITH NO DELTA APPLIED, AND THE X/Y IS THE
   FOOTPRINT ANCHOR, NOT THE COMPONENT CENTROID — the two coincide only on
   symmetric parts. We know you state IEC 61188-7 (pin 1 lower-left,
   90 degrees CCW); we have NOT established the equivalence and would
   rather you check than take our word for it. And (b) please send a
   first-article optical photograph of U1 for approval before releasing
   the rest of the run.

5. THE CHAMFERED OUTLINE IS INTENTIONAL. 96.00 x 68.00 mm bounding box
   with a 26 x 26 mm corner removed on the north-east, profile vertices
   (0,0) (70,0) (96,26) (96,68) (0,68). BOTH chamfer vertices are CONVEX
   (135 degrees interior). There is no inside corner anywhere on the
   profile, so the 1.00 mm minimum internal routing radius does not apply
   to any feature of this board. Break-routed. NO V-cut and no scoring on
   any edge — a score line on the north or east edge would run through the
   radio module.

6. POST-ASSEMBLY CLEAN — please WASH the assembled boards. Do NOT leave
   no-clean residue in place. The analogue front end has 1.24 MOhm bias
   resistors (R2, R14) feeding zener nodes at about 8 uA. An 8 V drop
   across a 100 MOhm flux residue film is 80 nA — about 1% of the bias
   current, and a 99 mV shift on a node whose absolute voltage sets the
   noise source's operating point. That does not show up as a functional
   failure; it shows up as drift in the product's output, which IS the
   product.
   QUESTION: is a post-assembly aqueous clean available on this service,
   and what does it cost? We could find no mention of cleaning anywhere on
   your published assembly pages, so we are asking rather than assuming.
   *** SEE ITEM 11: SW3 MUST BE FITTED AFTER THE WASH. ***

7. SURFACE FINISH: ENIG, not (lead-free) HAL. Two independent reasons:
   (a) Coplanarity. U10 is HTSSOP-28 at 0.65 mm pitch and U11/U12 are
       WSON-8 2 x 2 mm with exposed thermal pads. HAL's uneven solder
       crown is a real yield risk on all three; ENIG is flat.
   (b) Cleanliness. The 1.24 MOhm bias nodes in item 6 sit on an ENIG
       surface in every leakage number we have measured.
   Your PCB proto page lists the finish as "Any Lead-free (our choice of
   ENIG or HAL)". ENIG IS NOT OPTIONAL FOR US. Please make it an ordered
   line item, not a remark; QUESTION: at what cost?

8. BUILD: your STANDARD POOL build-up 04-1550-018-035-STD-FR4.
   4 layers, 1.55 mm label, FR4, 18 um outer base foil (plated to the
   usual ~35 um finished), 35 um inner foil.
   Stack, top to bottom: F.Cu / In1.Cu = solid GND reference plane /
   In2.Cu = PWR / B.Cu.
   qreg-job.gbrjob's MaterialStackup carries that build-up as
   0.360 prepreg / 0.710 core / 0.360 prepreg mm, which is what your
   BuildUp Editor gives for this name - it is not a request for a special
   build, it is us stating the pooled one so a mismatch is visible. If
   your current 04-1550 standard differs, BUILD YOUR STANDARD and tell us;
   nothing electrical on this board depends on the figures.
   No controlled impedance is specified anywhere on this board, and the
   Er/loss-tangent values in the gbrjob are KiCad placeholders, not a
   specification.

9. ASSEMBLY IS DOUBLE-SIDED, but only just: 2 of the 137 populated
   designators are on the bottom side (RT1, a charger thermistor that must
   press against the cell face, and BZ1, a piezo). All other parts are top
   side. Three fiducials are provided on F.Cu: FID1-3.
   QUESTION: what fiducial keep-out radius does your placement process
   need? WE MAY BE TIGHT, so this is a real question and not a formality.
   Measured off qreg-F_Silkscreen.gbr itself (dark-polarity geometry, ink
   edge = segment centreline minus half the aperture width), the nearest
   printed silkscreen ink to each fiducial centre is:

     FID1   1.000 mm   its own 2.00 mm mask opening is the limit. The
                       "SHIELD ZONE - FIT FOIL LID" legend runs to 0.534 mm
                       of the centre and is clipped back to the opening's
                       edge by the mask subtraction. FID1 IS THE TIGHTEST
                       OF THE THREE.
     FID2   1.420 mm   its own "FID2" designator, 1.0 mm text, 0.15 stroke
     FID3   1.420 mm   its own "FID3" designator, same

   The fiducial is a 1.0 mm pad in a 2.0 mm opening, so on the usual
   convention (keep-out radius = N x the fiducial radius) 2x is r = 1.0 mm,
   3x is r = 1.5 mm and 4x is r = 2.0 mm. On those numbers NONE OF THE THREE
   CLEARS A 3x KEEP-OUT, and FID1 sits exactly ON the 2x boundary with no
   margin at all. If your process needs 3x or more, tell us and we will move
   the designators - they are legend, they cost nothing to move, and we would
   rather change them now than have the order stop.

   *(This remark said "FID3's nearest silkscreen ink is 1.840 mm ... clears a
   2x and 3x keep-out but not a 4x" until 2026-08-29. 1.840 was derived from
   the text ANCHOR at 1.95 mm rather than from the plotted glyph, it named
   FID3 when FID1 is the limiting one, and its conclusion was the opposite of
   what the gerber says. The numbers above are measured from the file that
   ships.)*

   FID3's courtyard is also 0.4 mm from SW3's. Note SW3 is
   through-hole and is not on the board during the SMT run (item 11).
   There are NO bottom-side fiducials; if your process needs them for the
   two bottom parts, tell us and we will add them.

10. NO PANELISATION, no rails, no tooling strip on the north or east edge.

11. SW3 — DO NOT POPULATE ON THE LINE. FIT IT AFTER THE WASH.
    SW3 is the only designator marked "DO NOT POPULATE" in the assembly
    BOM (qreg_bom_assembly.csv), and it is deliberately ABSENT from the
    placement file qreg_cpl.csv, so the two files agree.
    THE REASON IS PROCESS ORDER, NOT SOURCING. Kailh's datasheet for the
    CPG135001 Choc v1, section 4 precaution 1, says: "After switches were
    soldered, please be careful not to clean switches with solvent." Item
    6 asks you to wash the boards. Both cannot happen to one board in the
    usual sequence, and a switch that has been through a wash fails as a
    FEEL problem that no electrical test detects.
    So: assemble and wash WITHOUT SW3, then fit and solder SW3 as the last
    operation - or leave the position empty and we will fit it ourselves.
    QUESTION: can you sequence a single consigned through-hole part after
    the clean, and at what cost? Either answer is fine; we need to know
    which.
    Its three NON-PLATED mounting holes in item 2 must still be drilled
    unplated regardless - we fit the switch afterwards.
    (Q5 was on this list in an earlier draft. It is resolved and MUST be
    populated - it is a Diodes DMG9926UDM-7 dual N-channel MOSFET, and its
    SOT-23-6 land pattern is unchanged from the data you may have seen.
    FB1 and FB2 are likewise resolved and MUST be populated - Wurth
    742792040 ferrite beads.)

12. A NOTE ON WHAT WE EXPECT YOU TO CHANGE, so it is not a surprise:
    our vias are 0.600 mm pads on 0.300 mm finished holes, and your rule
    is pad = finished hole + 0.350 mm. We expect your default "via holes
    <= 0.45 mm may be reduced by up to 0.30 mm" to shrink them to 0.250 mm
    finished, at which point 0.600 = 0.250 + 0.350 exactly. That is
    electrically fine and the aspect ratio only improves.
    QUESTION: please confirm that IS what will happen, and in particular
    whether it is applied to the 9 vias that form the thermal fields under
    U10, U11 and U12's exposed pads, where the barrel is doing a thermal
    job. We would rather know than discover it.

13. QUESTION — J2's four plated slots are 0.60 mm finished width. Your
    published minimum is "0.50mm finished size (ENDSIZE)" and your proto
    slot tool list is 0.5, 1.2 and 2.0 mm; plated TOOLSIZE = ENDSIZE +
    0.100 mm implies a 0.70 mm tool. Can you produce a 0.60 mm finished
    plated slot on this service? If not, what is the nearest width you
    can? These four slots are the USB-C receptacle's only through-hole
    retention.

14. QUESTION — minimum solder-mask opening. Your soldermask guideline
    gives a minimum SM opening of 0.40 mm. U11 and U12 are WSON-8 with
    0.25 mm-wide pads on a 0.5 mm pitch. We read that minimum as applying
    to isolated openings rather than to fine-pitch pad rows, but we have
    not confirmed it - please tell us what your CAM will do to those
    openings.
```

---

## Why each remark is here, and what happens if it is dropped

| # | If this remark is missed | Detectable at incoming inspection? |
|---|---|---|
| 1 | CAM clips 15 of U1's GND pads by 37-43 %, or — more likely, since the clip is over their 25 % threshold — the order stops and somebody emails you. Days, not damage | Only by measuring pad geometry against the gerbers |
| 2 | The three Choc holes come back plated. The switch may not seat; the 3.45 mm boss barrel can short GND to PWR | **Yes** — visually, plated barrels are obvious. Check every board |
| 3 | 16 vias stay open barrels inside SMD pads, including three exposed-pad ICs. Paste drains down them at reflow: voids under `U10`/`U11`/`U12`, and a starved joint on `U7` pin 2 — the ESD array's only ground | **Partly.** Open joints show in test; a voided thermal pad needs X-ray |
| 4 | U1 lands at 0/90/180/270. The radio still enumerates; the radiator sits over copper and the RED assessment we inherit no longer applies | **Yes** — but only if someone looks. Hence the first-article photo |
| 5 | CAM asks for a 1.00 mm radius that does not apply, or applies a V-score through the module | Yes, from the profile |
| 6 | Residue across the 1.24 MOhm bias nodes. ~1 % bias error, presenting as output drift | **No.** This is the one that gets through everything |
| 7 | HAL crown under U10/U11/U12 | Partly — open joints show up in test, marginal ones do not |
| 8 | 1.6 mm board in a 1.55 mm enclosure bay | Yes, with a caliper |
| 9 | RT1/BZ1 unpopulated or placed top-side; or a fiducial the placement machine cannot lock onto | Yes for the parts; the fiducial shows as a placement offset |
| 10 | A rail or score on the north/east edge crosses the antenna | Yes |
| 11 | **SW3 goes through the wash.** The switch still works electrically and *feels* wrong — the one property the whole enclosure was rebuilt around. Or its holes come back plated "because the part is not fitted anyway" | **No** for the feel. Yes for the plating |
| 12 | Vias silently reduced from 0.30 to 0.25 mm finished, including nine thermal-field barrels. Not a defect — but a change to the board that nobody recorded | No |
| 13 | J2's shield legs cannot be made at 0.60 mm and the receptacle loses its through-hole retention | Yes, from the slot width |
| 14 | Mask webs on the WSON pad rows behave differently from the 0.090 mm we calculated | Only under a microscope |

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
