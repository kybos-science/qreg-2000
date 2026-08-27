# Kybos QREG-2000 rev B — order remarks

> **BLOCKING — DO NOT UPLOAD THIS PACKAGE YET.** `just fab-verify` is
> deliberately red on the stackup: `qreg-job.gbrjob` ships a
> `MaterialStackup` whose dielectric thicknesses are KiCad dividing the
> board thickness evenly — an invented build-up masquerading as data, which
> a board↔job consistency check cannot see because both derive from the
> same number. Before ordering, a human must read Eurocircuits' published
> 4-layer pooled build-up table, transcribe it into
> `schematics/verify_fab_package.py` (`EXPECTED_DIELECTRICS_MM`) and the
> board stackup, and re-run `just fab`. Error direction: the real outer
> prepreg is usually **thinner** than the even split (~0.2 mm vs 0.46), so
> every layer-separation argument computed from the even split is
> **optimistic**. The remarks below remain correct once that is resolved.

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

7. BUILD: 4 layers, 1.55 mm finished thickness, 35 um outer copper.
   Stack, top to bottom: F.Cu / In1.Cu = solid GND reference plane /
   In2.Cu = PWR / B.Cu.
   NOTE: qreg-job.gbrjob's MaterialStackup section lists dielectric
   thicknesses that are KiCad's even division of the board thickness, NOT
   a specified build-up. DISREGARD those dielectric figures and use your
   standard pooled 4-layer 1.55 mm build. No controlled impedance is
   specified anywhere on this board.

8. ASSEMBLY IS DOUBLE-SIDED, but only just: 2 of the 130 populated
   designators are on the bottom side (RT1, a charger thermistor that must
   press against the cell face, and BZ1, a piezo). All other parts are top
   side. Three fiducials are provided on F.Cu: FID1-3.

9. No panelisation, no rails, no tooling strip on the north or east edge.

10. TWO DESIGNATORS ARE MARKED "BLOCKED - DO NOT POPULATE" in the assembly
    BOM: Q5 and SW3. These are open items on our side, not errors in the
    data you have been sent. Please build and populate everything else,
    and leave those two positions empty.
    Q5 is a dual N-channel MOSFET whose part we have changed; the land
    pattern in the artwork is correct and unchanged, and the position will
    be populated on a later revision.
    SW3 is a hand-fit mechanical keyswitch we supply ourselves in any case
    - but its three NON-PLATED mounting holes in item 2 must still be
    drilled unplated, because we fit the switch afterwards.
    (FB1 and FB2 were on this list in an earlier draft. They are resolved
    and MUST be populated - they are Wurth 742792040 ferrite beads.)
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
| 10 | Blocked positions populated with parts we have not agreed, or SW3's holes plated because "the part is not fitted anyway" | Yes |
