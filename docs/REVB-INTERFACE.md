# Kybos QREG-2000 rev B — board → enclosure interface

**Source of truth for the enclosure.** Every number here is measured from
`schematics/qreg.kicad_pcb` by `schematics/audit_floorplan.py`, not typed by
hand. If this file and `enclosure/SPEC.md`, `enclosure/FIT-TEST.md` or
`docs/REV-B-BRIEF.md` disagree, **this file is right and those are stale** —
see §9 for the specific contradictions.

Status: **re-floorplanned for the centred die (2026-08-28), routing
COMPLETE, verification bar GREEN** (`just pcb-verify`, exit 0, at
`0095a9b`). The board outline, antenna, and every §3 external feature except
the pips and the shield outline are unchanged from the previous freeze.

![rev B floorplan](img/revb-floorplan.svg)

Renders, both generated from the board file so they cannot drift:

| file | what it is |
|---|---|
| `docs/img/revb-floorplan.svg` | annotated zone map — outline, zones, module, radiator, keep-out, keycap, cell line (`schematics/render_floorplan.py`) |
| `docs/img/revb-placement.svg` | raw `kicad-cli` plot, Edge.Cuts + F.Fab + F.CrtYd — unretouched placement |

---

## 1. Board outline — FROZEN

Origin at the north-west corner, **+x east, +y south**, millimetres. This is
the coordinate frame every number in this document uses.

```
      x=0                                  x=70          x=96
 y=0   +------------------------------------+
       |                                     \            <- chamfer,
       |                                      \              36.77 mm
       |                                       \
 y=26  |                                        +
       |                                        |
       |                                        |
 y=68  +----------------------------------------+
```

| item | value | status |
|---|---|---|
| bounding box | **96.00 × 68.00** | FROZEN |
| NE chamfer legs | **26.00 × 26.00**, from (70.00, 0) to (96.00, 26.00) | FROZEN |
| chamfer edge length | 36.77 | FROZEN |
| copper area | 61.90 cm² (bbox 65.28 cm²) | FROZEN |
| thickness | 1.55 mm nominal, 4 layers (F.Cu / In1 GND / In2 PWR / B.Cu) | FROZEN |
| build-up | **Eurocircuits `04-1550-018-035-STD-FR4`** — prepreg 0.36 / core 0.71 / prepreg 0.36 mm, 18 µm outer base foil (plated to ~35 µm), 35 µm inner | FROZEN, read from source 2026-08-28 |
| outline vertices | (0,0) (70,0) (96,26) (96,68) (0,68) | FROZEN |

**Both chamfer vertices are convex** (135° interior). No inside-corner router
radius is required — the R1.00 mm rule applies to notches, not to this cut.
Non-rectangular keeps the board in Eurocircuits' pooled service and rules out
V-cut, which this board does not use.

---

## 2. The antenna — FROZEN, and the reason the outline is this shape

U1 (ESP32-C6-MINI-1) is rotated **315°** and seated in the chamfered corner so
its radiator points north-east over open air.

| item | value | status |
|---|---|---|
| U1 footprint origin | **(79.288, 16.712)**, rotation **315°** | FROZEN |
| module body (plan) | 17.25 mm diagonal square, x 70.66–87.92, y 8.09–25.34 | FROZEN |
| radiator quad | (78.58, 8.09) (87.91, 17.42) (91.84, 13.49) (82.51, 4.16) | FROZEN |
| radiator cantilever | **5.55 mm** of pure radiator over open air; zero board material under any part of it | FROZEN |
| board edge vs radiator root | board edge stops **0.35 mm** short of the root (tolerance is ±0.20) | FROZEN |
| **radiator retreat inside the bounding rectangle** | **4.16 mm east, 4.16 mm north** | FROZEN |

**The retreat is the whole point.** In rev A and in the orthogonal rev B
layout the module hung off the east edge, so the case had to be wider than the
board by the overhang plus an air gap. It no longer does: the board's bounding
rectangle now contains the antenna, and the case is board plus ordinary gaps.

### Radiator clearances as built

| to | distance | note |
|---|---|---|
| nearest board copper (GND pour) | **1.10 mm** | coplanar, behind the root plane — outside Espressif's keep-out |
| nearest foreign component copper | **6.46 mm** (C16), then R13 6.61 | both *beside the module body*, outside the keep-out polygon; this is the normal integration floor for this part |
| nearest M2 brass insert | **15.44 mm** (H3), then H5 15.99 | both deliberately placed on the 15 mm circle |
| collapse-key metal | **30.71 mm** | rev A was 15.30 |
| shield foil east limit (board x 39.5) | **≈39.6 mm** | rev A was 22.5; was 32.4 at the old x 48.5 limit |
| avalanche zeners D1 / D2 | 72.6 / 73.9 mm | |
| north inner wall (plastic) | **4.16 + north gap** → 4.46 mm at the port-pinned 0.30 gap | target ≥ 3.0 ✓ |
| east inner wall (plastic) | **4.16 + east gap** → **11.16 mm** at `x_off` 3.20 (was 8.66 with the board centred) | target ≥ 3.0 ✓ — A8 improved this |

The 6.46 mm figure is reported, not hidden. Espressif's keep-out is a copper
keep-out **forward and lateral of the radiator root** (footprint polygon
x ±21.60, y −26.00…−5.60, all copper layers). C16 and R13 sit *behind* that
plane, alongside the module body, where every MINI-1 reference design puts
host components. It is an input to the post-integration range test, not a
violation. Same disposition as the collapse key in `REV-B-BRIEF.md` §4.3.

---

## 3. External features — board coordinates

**THE BOARD-SIDE ASK LIST IS EMPTY AS OF 2026-08-28.** Every enclosure ask
that ever wanted a board change is now closed, and closed in a stated way:

| ask | what it wanted | state |
|---|---|---|
| **A1′** | `SW3` → (86.59, 60.00) | **LANDED in `qreg.kicad_pcb`**, owner-approved 2026-08-28 |
| **A2** | move `J4` | **WITHDRAWN** by the east-rocker ruling |
| **A3** | `BZ1` → 81.5 | **WITHDRAWN** by the east-rocker ruling |
| **A4** | `RT1` → (45, 37) | **LANDED in `qreg.kicad_pcb`**, owner-granted 2026-08-28 |
| **A7** | case 105 × 74 | not reachable, no longer chased (§4) |
| **A8** | `x_off` 5.70 → 3.20 | **GRANTED**, and `case.scad` derives it now (§3, pips row) |

The enclosure is no longer ahead of the board on any axis, and `case.scad`'s
standing "AHEAD OF THE BOARD" warning has gone quiet on its own, as designed.
**One consequence the board raised on its own and nobody has ruled on** is the
`RT1`-under-`U10` thermal coupling in the `RT1` row below; it is a finding,
not an ask, and it does not block anything.

| feature | ref | board position | wall | status |
|---|---|---|---|---|
| USB-C receptacle | J2 | centre **x 53.00**, mating face **1.00 mm proud of y = 0** | NORTH | FROZEN |
| collapse keyswitch | SW3 | centre **(86.59, 60.00)**, Kailh Choc v1 | through LID | **FROZEN AT A1′ — LANDED IN `qreg.kicad_pcb` 2026-08-28, OWNER-APPROVED.** Was (82.50, 55.00). The owner approved A1′ in its combined form only (*"the button moved is fine if its also moved east, the proportion from the edge is what matters"*) and the same day the keycap ruling (`cap_style = "tight"`) escalated it from approved to **required by the shipping enclosure**: `tight` registers the cap square on the FACE's south-east corner diagonal, and that registration exists only here. The invariant is the keycap's proportion to the face's SE corner, **8.10 : 9.90 = 0.8182**, held to four decimal places by sliding the key along that corner's diagonal at **50.71°** — 5.000 south AND 4.091 east. **The coordinate is derived; it may not be rounded.** `enclosure/SPEC.md` §6.5, §7.6.<br><br>**THE LEAD-TRIM REQUIREMENT IS RETIRED BY THIS MOVE.** It read "trim `SW3`'s leads to ≤ 1.5 mm protrusion before soldering" and it existed because at (82.50, 55.00) pad 2's solder fillet lapped the east rocker's southern terminal wire in plan and cleared it only in z, on a +0.025 mm worst-case stack. **Verified by MEASURING the enclosure's own occupant bodies, not from the grant and not from prose.** Both `occ_rocker()` and `SW3`'s joint boxes were exported to STL and bounded. At the east seat the rocker's terminal blades occupy model **x 90.700–97.200, y 28.800–39.200**; `SW3`'s joints at A1′ occupy **x 88.690–95.890, y 20.200–24.500**. That is **4.30 mm of clear y** (3.90 with SPEC's 0.40 mm fillet) to the nearest blade, and **+2.50 mm** to the southern terminal's wire at 27.40 — against **1.40 mm / 1.00 mm** and **−0.40 mm** respectively at the as-built position. The method reproduces `enclosure/SPEC.md` §6.3a's own published as-built figure (*"clears the nearest terminal blade by 1.00 mm in plan"*) exactly, which is what licenses trusting it. **The joints are nowhere near the terminals in plan, so protrusion depth cannot matter at any value.** Remove the requirement from the assembly drawing.<br><br>⚠ **AND THE GATE IS NOT EVIDENCE FOR THIS, IN EITHER DIRECTION — `gen_occupants.py`'s THT_DROP note says it is, and that claim does not reproduce.** The note reads *"2.8 DOES NOT CLEAR … `internal` reports a 0.21 mm³ collision"*. Re-run at `THT_DROP` 2.8 **and** at an absurd 8.0 mm, at A1′ **and** at the as-built position as a control, `internal` reports `Volumes: 1` — no collision — in all four. Two independent model defects make it blind to this exact pair, and both are the enclosure's to rule on: **(1)** `gen_occupants.py` emits the bare pad box with **no solder fillet**, and the as-built pad 2 box tops out at model y 27.400 against a wire starting at 27.400 — a zero-overlap tangency, so the 0.40 mm the requirement exists to bound is exactly the part that is not modelled; **(2)** in `case.scad`'s `occ_rocker()`, the Ø3.2 heatshrink is drawn with `rotate([90,0,0])`, which extrudes it **back into the rocker body** (model x 97.2–103.7) instead of outward along the terminals (90.7–97.2) — measured, by intersecting `occ_rocker()` with the x ≤ 97.2 slab and finding only blades. The wire that §6.3a names as the controlling body is inside the body it should stand proud of. The trim spec's real support was always §6.3a's tolerance stack, which is arithmetic and is sound; it was never the gate.<br><br>**WHAT THE MOVE COST, ON THE BOARD SIDE. Two new DRC exceptions, both against `H4`, both accepted:** `courtyards_overlap` and `npth_inside_courtyard`, `SW3` ↔ `H4`. The Choc's 15.5 mm courtyard now covers `H4`'s Ø2.2 hole (6.41 mm east, 5.00 mm south of the switch centre — inside the 13.7 mm switch body). **This is legal only because nothing stands at `H4` above the board:** the south-east closure screw came off the board entirely (`enclosure/case.scad`, "FEASIBILITY FINDING"; `holes3 = H1,H2,H3`) and `H4` is a plain support boss in the BASE, under the board — directly under the switch, where finger load wants support anyway. **⚠ IF A SCREW, PILLAR OR INSERT IS EVER RESTORED AT `H4`, A1′ IS DEAD.** Both exceptions are asserted BY SHAPE (the pair, not the count) in `just pcb-verify` and in `audit_floorplan.py`'s `OVERLAP_EXC`, and both were fault-injection verified in the catch AND the miss direction on 2026-08-28.<br><br>**The 0.25 mm south margin — what it is and what it is not.** `SW3`'s courtyard reaches board y 67.75 against a 68.00 outline. **KiCad has no courtyard-to-board-edge rule at all**, so DRC is silent on it; the 0.30 mm floor it breaches is `audit_floorplan.py`'s own mechanical floor, and it is breached by 0.05 mm. What the fab and the assembler actually see, measured to the SOUTH edge (the tight one): nearest `SW3` copper or hole **6.28 mm** (the Ø3.45 centre boss hole), `F.SilkS` box **0.40 mm**, and the switch BODY (`F.Fab`, 15 × 15) **0.50 mm nominal / 0.30 mm at the ±0.20 outline tolerance** — so the body never overhangs the routed edge at any tolerance in the stack. East, for completeness: copper 2.96 mm, silk 1.81 mm, courtyard 1.66 mm. The one thing that does cross the outline is `Dwgs.User` (±8.5, the 1u keycap envelope) at 0.50 mm past the south edge — that layer is documentation, is not in the gerber set, and the cap itself lives in the lid. Recorded as `EDGE_EXC = {'SW3': 0.25}`, which asserts the value in BOTH directions: the audit fails if the margin degrades to 0.20 **and** if it improves to 0.35, because an exception that no longer describes the board is a stale claim. East is **1.66 mm** and is not tight.<br><br>⚠ **MOVING SW3 AGAIN INVALIDATES THE ROCKER SEAT.** The seat was re-derived for this position and holds: window **32.50–34.40**, seat at **34.0**, 1.40 mm to `H3`'s boss and 2.50 mm to the nearest pad fillet — and that 2.50 mm is what retires the trim spec, so the seat may not drift south. Note also that A1′ cost the `"se"` south-wall fallback seat (`enclosure/SPEC.md` §6.5) |
| collapse keycap | — | **22.0 × 20.0 mm** (`cap_style = "tight"`), registered on the FACE's south-east corner, **not** centred on `SW3` | through LID | PROVISIONAL (printed part). **The old entry here — "17.5 × 16.5 centred on SW3 → x 73.75–91.25, y 46.75–63.25" — was derived from `SW3` at (82.50, 55.00) and is withdrawn; it was stale in two ways at once, in the cap size and in the switch position.** The cap's size and registration are the enclosure's to own (`enclosure/SPEC.md` §7.6); what the board owes it is the switch centre in §3, and that is now A1′ |
| cell connector | J3 | (34.00, 60.50), S2B-PH-SM4-TB, side entry | internal | FROZEN |
| rocker pigtail | J4 | (68.00, 60.50), S2B-PH-SM4-TB, side entry | internal → wall-mounted rocker on wires | **FROZEN** |
| power rocker | — | **RS601HL, panel-mounted in a wall, wired to J4** — not board-mounted | **EAST wall, model y 34.0** — owner ruling 2026-08-28, `enclosure/SPEC.md` §6.3 | **FROZEN — owner-ruled, treat as a fixed input like U1.** The wall is now settled too: **east**. **This WITHDRAWS enclosure asks A2 and A3** — J4 stays FROZEN at (68, 60.5) and BZ1 stays as built at (32, 60). ⚠ The seat's clearances are the tightest in the design and are measured against `SW3` and `H3` — see the notes on those rows |
| piezo | BZ1 | (32.00, 60.00), **BACK side**, vents south | SOUTH | PROVISIONAL — **ask A3 (→ 81.5) is WITHDRAWN, 2026-08-28.** The owner put the rocker on the east wall, so the vent and the rocker are on different walls and the piezo has no reason to move. BZ1 stays at (32, 60) |
| charger thermistor | RT1 | **(45.00, 37.00)**, **BACK side**, must press the cell face | internal | **A4 — LANDED IN `qreg.kicad_pcb` 2026-08-28, GRANTED BY THE OWNER.** Was (50.00, 45.00). The 2026-08-28 bay re-layout moved the cell pocket 8 mm west and 3 north, which left the thermal gap pad's south margin inside the pocket at **1.00 mm** — the pad still wholly over the cell, but pressing near its edge. At (45, 37) the 10 × 10 pad spans board x 40–50, y 32–42 inside a pocket of board x 10–60, y 17–51, so the south margin is **9.00 mm** and the pad presses well inside the cell face, which is what a charge-safety interlock should be reading. (For the record, this is *not* the pocket's centre — that is (35, 34), and it is inside the analogue sanctuary, which is why the part sits east of it.) `N_THERM_T` was re-routed: `RT1` pad 1 is boxed in on B.Cu by `+3V3`'s continuous chain ((76.739, 88.445) → (87.040, 78.144) → (87.040, 74.240) → (88.699, 72.581) in file coordinates), so the escape is **north**, then one 45° run east to a via at the pre-existing (95.463, 65.1954) seat and up to the surviving F.Cu leg to `R59`. **One via, one layer change, 22.0 mm.**<br><br>⚠ **FINDING, RAISED BY THIS MOVE AND NOT YET RULED ON — see §3b.** (45, 37) is **directly under `U10`** (PCA9955B, board x 38.98–46.43, y 33.18–42.43) and, worse, under `U10`'s exposed-pad thermal via field: `RT1`'s GND pad sits **0.275 mm** from the GND via at file (83.2, 77.8), and its ground pad ties straight into the same pour those six vias dump `U10`'s junction heat into. §3b's rule is *"do not add material that couples a hot region to the `RT1` region"* and this is that coupling, arriving from the board side rather than the enclosure side. The old position had no hot part above it. Magnitude is **UNVERIFIED** — the repo's own F1 note has the pips as a ~100 mA load step, which at a ~2 V driver drop is ~0.2 W in an HTSSOP-28, but neither the PCA9955B's θ figures nor the per-channel current set by `R54` = 3.0 kΩ has been read from NXP's datasheet, and a plausible number invented here would be worse than a blank. **What it would cost to fix if it matters: nothing structural.** The pocket leaves real latitude in y — (45, 34) would give 12.00/12.00 north/south margins instead of 15.00/9.00 and clears `U10`'s south edge. The measurement to make is `RT1`'s indicated temperature with the pips at full current versus dark, at a known ambient |
| RESET / BOOT buttons | SW1, SW2 | (78.00, 32.50) and (78.00, 40.00), 6 mm tact | **no aperture** — service only, reached by opening the case | FROZEN |
| M2 clearance holes | H1–H5 | (3,3) (3,65) (93,32) (93,65) (63,4.5), Ø2.2 | — | FROZEN. ⚠ **MOVING H3 (93,32) INVALIDATES THE ROCKER SEAT.** Its boss sets the east seat's north limit — the rocker body clears it by 1.40 mm nominal, 1.15 worst case. H4 (93,65) sets the south end of the same wall. Any move re-derives `enclosure/SPEC.md` §6.3<br><br>⚠ **NEW FINDING 2026-08-29, FOUND WHILE RATIFYING FID3 AND NOT PART OF THAT ASK — `H4` AND `SW3` NOW COLLIDE.** After A1′ put `SW3` at (86.59, 60.00) its body spans board x 78.99–94.19, y 52.40–67.60, and **`H4` at (93, 65) is inside that rectangle.** `kicad-cli pcb drc --severity-error` on `schematics/qreg.kicad_pcb` reports **17 errors, not the 15 the verification bar allows**: the expected 15 `copper_edge_clearance` on `U1` against the NE chamfer, **plus `courtyards_overlap` (H4/SW3) and `npth_inside_courtyard` (H4's NPTH pad inside SW3's courtyard)**, and separately **3 unconnected `GND` zone islands**, so the island stitch has not been re-run since the move. This is exactly why the bar asserts the *shape* of the allowance and not the count — at 17 the two new faults are visible; had A1′ landed 15 errors elsewhere they would have hidden inside it. **None of this is caused by the fiducial move and none of it is fixed by it.** It is a mechanical conflict on a frozen row: `H4` carries an enclosure boss that sets the south end of the east rocker seat, and a keyswitch body now sits over it. **Route to whoever owns A1′; the fiducial ratification below stands independently of it.** |
| fiducials | FID1–3 | (3,45) (46,3) **(93,50.5)** | — | **FID3 MOVED 4.5 mm NORTH 2026-08-28, A CONSEQUENCE OF A1′ — NOT AN OWNER ASK, AND FLAGGED AS AN UNREQUESTED CHANGE TO A FROZEN ROW.** At (93,55) `FID3`'s 1 mm target sat **0.2515 mm** from `SW3`'s pad 2 against a 0.60 mm pad clearance, and the two shared a solder-mask aperture — DRC reported both, and a fiducial with a soldered THT pad inside its own 2 mm mask opening is not a fiducial. <br><br>**RATIFIED 2026-08-29 on independent measurement, not on the moving engineer's account.** Every figure below was measured out of `schematics/qreg.kicad_pcb` with `pcbnew`, at all three fiducials so the new one is judged against its own siblings rather than against an adjective. **① Conditioning.** Sides 60.11 / 66.82 / 90.17 mm; **smallest interior angle 41.8°**; area 2008 mm² = **30.7 % of the board**; minimum altitude (perpendicular offset of a fiducial from the line through the other two) **44.54 mm**. It was 46.49 mm at (93,55), so the move cost **1.95 mm of conditioning out of ~45**. This is a well-conditioned triangle, not a set that merely escapes collinearity. **② Edge distance.** Exactly **3.000 mm** centre-to-outline at all three, measured against the true Edge.Cuts segments rather than the bounding box (which reads 2.950 because the outline stroke is 0.1 mm wide). FID3's governing edge is the east side `(136,66)→(136,108)`, **not** the NE chamfer. The 3.00 mm claim is **confirmed**. **③ Clear annulus.** Nearest filled `F.Cu` pour copper is **1.100 mm** from the dot centre — identically at all three, i.e. the pour honours a 0.60 mm keepout on a 0.50 mm dot. The mask aperture is **Ø2.000 mm** (1 mm pad + 0.500 mm local mask margin, verified on the pad, board default expansion being 0.000). So pour copper begins **0.100 mm outside** the aperture and the whole opening is dot plus bare laminate. Nearest silkscreen **ink** is **1.420 mm** (⚠ **CORRECTED 2026-08-29 — this row said 1.840 mm**, which came from the `FID3` designator's text ANCHOR at 1.95 mm rather than from the plotted glyph; re-measured off `production/gerbers/qreg-F_Silkscreen.gbr`, ink edge = segment centreline minus half the aperture width), nearest other pad edge **4.772 mm** (`SW3.2`), nearest via **6.761 mm**, nearest `F.Cu` track **6.201 mm**. **④ Background.** FID3 is **not** covered by the `F.Cu` GND pour (`HitTestFilledArea` false); the `B.Cu` and `In1(GND)` pours do cover it, but those are invisible to a top-side camera. Its imaged background is the same bare-laminate ring inside a 2 mm aperture as FID1 and FID2 — **all three image alike**, which is the property that matters. **⑤ The original defect is solved with room.** FID3 to `SW3.2`: **5.872 mm** centre-to-centre, **4.772 mm** copper-to-copper against the 0.60 mm rule (**8×**), **3.772 mm** aperture-to-aperture. Not marginal. **⑥ Nothing mechanical reads it.** Confirmed rather than asserted: `enclosure/case.scad` contains no `FID` reference, and `gen_occupants.py` emits FID1–3 only into `ANCHORS`, never into `OCC_TOP` — so they carry no height and contribute no solid to the three CAD gates. `occupants.scad` already carries FID3 at (93.000, 50.500), so the generated half is in step with the board. <br><br>**Two things this check could NOT close, stated rather than assumed.** **(a) The fab/assembler fiducial keep-out radius is not in this repo.** No Eurocircuits assembly spec is checked in. FID3's **1.420 mm** silk clears a 2× keep-out (r = 1.00 mm, which is what the `Fiducial_1mm_Mask2mm` footprint itself implements) and does **not** clear a 3× (r = 1.50 mm) or a 4× (r = 2.00 mm). ⚠ **CORRECTED 2026-08-29, AND THE RANKING INVERTS.** Measured off the shipped silkscreen gerber rather than from bounding boxes: **FID1 1.000 mm, FID2 1.420 mm, FID3 1.420 mm** — so **FID1 is the tightest of the three, not FID3**, and it sits exactly ON the 2× boundary. FID1's own designator is not what limits it: the `SHIELD ZONE - FIT FOIL LID` legend runs to 0.534 mm of its centre and is clipped back to the edge of FID1's 2.00 mm mask opening by the `--subtract-soldermask` knockout, so the opening edge is the floor. The old figures (FID1 3.425, FID2 2.270, FID3 1.840) were anchor/bbox-derived and none of them survives measurement. `schematics/verify_fab_package.py` now re-measures all three from the gerber on every `just fab-verify` and fails if they move. **Ask Eurocircuits for the number in the order remarks rather than assuming one.** **(b) Pre-existing, unchanged by the move, and worth an ask at the same time:** the 0.100 mm between the pour edge and the mask aperture is inside typical mask-to-copper registration tolerance, so a worst-case mask shift could expose a sliver of pour copper at the aperture rim on *any* of the three. Widening the pour keepout from 0.60 to 0.75 mm would cost nothing and remove the question. **There are no local fiducials on this board at all** — the move disturbed none. Finest pitch is 0.50 mm (`U11` WSON-8, `U3` MSOP-10) with no BGA, so global fiducials are normally sufficient; but note **three footprints are on `B.Cu` (`BZ1`, `RT1`, `G1`) and there are no bottom-side fiducials**, which is a separate pre-existing gap for the assembler if those are machine-placed. |
| shield foil seating outline | — | silk rect (1.5, 1.5) – **(39.5, 41.5)** | LID inner face | RE-FROZEN 2026-08-28 — foil east = sanctuary east 38 + 1.5; it may reach no further, because the west pip apertures now sit at x 42 and an aperture may not open onto the foil |
| shield foam GND contacts | TP8, TP9 | (30, 3) and (4, 32) | LID | FROZEN |
| die pips (LED centres) | LED5/3/4/2/6 | quincunx centre **(50.5, 37.8)**, pitch **17** → (42,29.3) (59,29.3) (50.5,37.8) (42,46.3) (59,46.3) | LID | **RE-FROZEN 2026-08-28** — centred-die re-floorplan; required enclosure change **A8**: `x_off` 5.70 → **3.20** so board 50.5 = model 53.70. **A8 GRANTED and `case.scad` reconciled 2026-08-28** — it now carries `pip_p 17.00`, `pip_c (50.50, 37.80)`, `x_off = W/2 − pip_c[0] = 3.20`, and the plateau re-derived from the brand mark at the new pitch (`enclosure/SPEC.md` §7, §7.2) |
| non-metallic support post | — | **(70.00, 20.00)**, Ø4 keep-clear both sides | reserved | PROVISIONAL |

**The port and the antenna are one decision, and it is settled.** USB-C pins
the north wall to ~1 mm of skin. The radiator is 4.16 mm inside the north
edge, so it still gets 4.46 mm of air to that wall — over the 3 mm dielectric
target. The east, west and south walls are free of apertures except the rocker.

USB-C sits **5 mm east of the board centre**, and cannot move west: its pads
must stay clear of the analogue sanctuary (x ≤ 45) or VBUS lands inside
`AnalogCore`, and its courtyard must leave 3 mm around H5's insert boss. The
face composition solves around this, not the reverse.

---

## 3b. Declared operating range — 0 °C to +40 °C, and the enclosure inherits it

**The product's declared ambient operating range is 0 °C to +40 °C** (owner
decision, 2026-08-27). It is recorded here because **the enclosure inherits
it, and the enclosure is what turns ambient into internal**.

A sealed case containing a charging lithium cell has a self-heating term the
declaration does not. The relevant numbers, from the electrical side:

| | |
|---|---|
| Charge current | 249 mA (`R43` = 4.02 kΩ) |
| Hottest part | `U3` MCP73833, **MSOP-10 with no exposed pad**, θ_JA ≈ 113 °C/W |
| Worst-case `U3` dissipation | ~0.56 W at the precondition→CC transition |
| `U3` junction rise | **≈ 63 °C above ambient** |
| So at the declared +40 °C ambient | T_j ≈ **103 °C** inside a still-air case |

That is below the part's limit but it is the thermal design driver, and it is
**not** where the constraint bites hardest. The constraint bites at `RT1`.

**`RT1` is the charge-safety interlock, and the enclosure decides what it
reads.** §3 freezes it on the B side, pressed against the cell face, because
the `R58`/`R59` network is derived to inhibit charging outside **0.0 °C to
45.0 °C** — the JEITA window. Its ground pad ties into the pour, so it reads a
*blend* of cell and board temperature. **Anything the enclosure does that puts
`U3`'s heat into `RT1`'s pour — a tight bay, a blocked convection path, a
thermal bridge from the charger side to the cell side — biases the interlock
warm and can inhibit charging at a legitimate ambient.** The failure presents
as "it stops charging on hot days", which is very hard to diagnose from the
outside.

**For the designer, concretely:** do not add material that couples the `U3`
region to the `RT1` region, and do not seal the cell bay so completely that a
40 °C ambient plus 0.56 W has nowhere to go. If the enclosure is aluminium,
this gets easier, not harder — but the coupling question stays.

## 4. Case envelope

Two constraints, and the larger wins. `REV-B-BRIEF.md` §4 established that
**the mouth, not the wall-and-gap sum, sets the outer dimension** once the
bevel stack is large — this is the constraint that caused rev A's F4.

```
wall-and-gap:  W = 1.2 + gap + 96 + gap + 1.2      = 101.4 at gap 1.5
mouth:         W = board + 3.0 insertion + 2 x (ins_land 3.0 + rim_t 1.2)
                 = 96 + 3.0 + 8.4                  = 107.4     <- binds
```

| item | value | status |
|---|---|---|
| W (case, outer) | **107.4** | PROVISIONAL — moves 1:1 with `ins_land`, which the designer owns |
| D (case, outer) | **79.4** | PROVISIONAL, same reason |
| board lateral play in the cavity | 9.0 mm each axis | derived |
| north gap (port-pinned) | **0.30** | FROZEN — set by the receptacle |
| south gap | 8.70 if north is 0.30 | derived |
| east / west gap | 4.50 each if centred | PROVISIONAL |

Note what changed: at board 96 the case lands at 107.4, where the old formula
(`board + 16.95`, which had to pay for the module overhang and 4 mm of
east air) gave 104.95 for an **88 mm** board. **The antenna no longer buys
case width**, so a 96 mm board now costs about what an 88 mm board did.
A7 (105 × 74) is not reachable and is no longer being chased.

### The rocker's depth — RESOLVED, and it costs nothing

**An earlier version of this section claimed the rocker was 3.3 mm short and
proposed growing D to ~83. That comparison was wrong and is withdrawn.**

It measured the rocker's ~12 mm inward projection against the **horizontal**
gap between the board's south edge and the south wall (8.70 mm). That budget
does not apply to this part. `enclosure/SPEC.md` §6.2 says so directly:

> "Body + terminals occupy model y 0–14.0 **under the board**; the battery
> pocket's south rib starts at y 15.1 → **1.1 mm clear**."

The rocker never sat at board level. Its cut-out is in the **bay band**, at
z 3.2–12.4, and its depth runs *beneath* the board, where the only thing it
must clear is the **cell pocket** — not the board edge.

**So D stays 79.4.** The one real requirement transfers to the cell: over the
rocker's 13.2 mm width, the cell must stop ~3.3 mm short of the board's south
edge — which is exactly the 1.1 mm-clear rib rev A already had.

**And the bay is a capacity dividend, not a cost.** `bay_h` is 10.8 mm
*because of the rocker's 9.00 mm body*, not because of the cell (SPEC §11:
"It is the KCD11's 8.8 mm body plus the 3.16 mm bevel shoulder" — note that
part name is itself stale; see §9). A 6 mm cell would need 6.4. So **any cell
up to ~10 mm rides free**, and any proposal to grow H "for a larger cell" is
buying something the rocker already paid for.

**The only genuinely soft term in the height stack is headroom** (7.25 mm —
mated JST plug 5.75 + 1.50 wire dressing). A lower-profile connector, or
dressing the wires laterally into the raceway instead of vertically, is where
2–3 mm lives. Floor and lid give another 0.8 mm at some stiffness cost.

### Height stack, term by term

| term | mm | status |
|---|---|---|
| floor | 1.60 | FROZEN (3 perimeters at 0.4 + skin) |
| cell bay | **max(cell thickness + 0.50, rocker body reach)** | PROVISIONAL — cell not chosen; **the RS601HL is 8.8 mm tall and intrudes ~12 mm behind its wall**, so it may well set this term rather than the cell |
| board | 1.55 | FROZEN |
| top-side headroom | **7.25** | PROVISIONAL — driven by the mated JST plug (5.75) + 1.50 wire dressing at J3/J4, not by the Choc body (5.00) or USB-C (3.16) |
| lid | 1.20 | FROZEN |
| **H** | **11.60 + cell bay** (= 18.10 at a 6.0 mm cell) | PROVISIONAL |

The keycap passes **through** the lid and does not enter the headroom term.
Rev A's failure was 0.10 mm over the mated JST plugs; 1.50 mm of dressing is
the correction and it is the term to attack if H must come down.

### Collapse key as the eye reads it

Scored **cap edge to case wall**, not centre inset — a 17.5 mm cap on a
~4.5 mm bevel puts the centre no closer than ~14.75 mm, which is arithmetic,
not a layout failure.

| board-to-wall gap | cap edge → east inner wall | cap edge → south inner wall |
|---|---|---|
| 1.0 | 5.75 | 5.75 |
| **1.5** | **6.25** | **6.25** |
| 2.0 | 6.75 | 6.75 |

Rev A read as ~13 mm. A 13 × 13 printed cap would move these to ~8.5 and is
**not** recommended — it undoes the corner the face wants.

---

## 5. Zone map

| zone | extent (board mm) | contents |
|---|---|---|
| A — analogue sanctuary | (2, 2) – **(38, 42)**, **14.40 cm²** | zeners on the north edge, both avalanche chains in four N–S columns (the 36 parts moved as one rigid 90° CW rotation), LM393 at the south, rail entry through the SE wall (R66 outside → C24 → FB1 inside) |
| B — power entry | x 46–72, y 0–26 | USB-C, ESD pair, MCP73833 charger, power-path FET, 3V3 LDO in the NE wedge |
| C — MCU support | x 72–95, y 23–46 | module decoupling, RESET/BOOT, straps, test points |
| D — radio | chamfered NE corner | U1 at 315° |
| E — die pips | quincunx **(50.5, 37.8) ± 8.5** | five 1206 LEDs **under the pips**; PCA9955B vertical at (42.7, 37.8) in the strip the sanctuary vacated, all connected channels on its east column; LM2775 row at y 42 |
| F — collapse key | (74.7, 47.2) – (90.3, 62.8) | Kailh Choc v1 |
| G — HV generator | (2, 48) – (26, 66), **4.32 cm²** — see note | TPS61040 boost, ground-fenced, output RC inside the fence |
| H — battery / switch | x 28–74, y 48–66 | cell connector, protector, reverse-polarity FET, J4 |

Separations the design turns on: zeners → HV pump **53.0 / 53.3 mm** (brief
asks ≥ 25 — the CW rotation was chosen over CCW precisely to keep this).
LM393 → HV pump is now **17.2 mm** (was 36.7): U2 moved to the sanctuary's
south to sit beside its own input nodes. Accepted deliberately — the
separation requirement protects the **zener bias nodes** (1 MΩ, µA); the
comparator is post-gain and its inputs are driven at kΩ impedances, and
the pump remains inside its own ground fence with the .dru deny rule
keeping every front-end net out of its compartment.

### Zone G is sized for the circuit that exists, not the one that is proposed

**The boost is real and netlisted**, not a placeholder: `qreg.net` carries
U5 (TPS61040) with L1 / D4 on `N_SW`, R28 / R29 on `N_FB`, C18 / C19, the
R1 / C1 output RC, R30 on `HV_EN`, and U6 (78L05) hanging off `+HV_RAW`.
Eleven parts, **108.5 mm² of courtyard — 25 % of the compartment, 323.5 mm²
free.** The part labelled BOOST in the render is that converter.

**The five-stage Dickson pump of `REV-B-BRIEF.md` §3 has no schematic.** If
it ever lands (net +10 parts) this allocation must be re-measured, not
assumed: the free area is ample but a charge pump's routing density is not a
boost's. Until that circuit is drawn, treat the **4.32 cm² figure as
PROVISIONAL against the pump and FROZEN against the boost**. It is the one
number in the floorplan that rests on a circuit nobody has drawn — and the
board would grow, not the compartment, if it did not fit.

`AnalogCore` and `HVPump` are named rule areas with **all disallow flags off**
on purpose — the flags are net-blind and would ban each section's own tracks.
`schematics/qreg.kicad_dru` does the net-aware policing. `AntennaKeepout` is
the one area with all flags **on**.

---

## 6. What the designer must NOT do

1. **No metal within 15 mm of the radiator, in any direction** — no brass
   insert, screw, foil, cell, light pipe, spring contact, or fastener. The
   radiator quad is given in §2; measure to it, not to the module centre.
2. **No brass insert anywhere in the chamfered quadrant.** The board perimeter
   from **(65.95, 0)** — around the chamfer — to **(96.00, 30.05)** carries no
   fastener and can carry none: **44.88 mm of perimeter** (4.05 north edge +
   36.77 chamfer + 4.05 east edge). Those two endpoints are where the 15 mm
   radiator circle crosses the board outline, computed, not estimated. The lid must bridge that span with a **non-metallic**
   rib or snap. H5 (63, 4.5) and H3 (93, 32) are the flanking inserts and are
   already on the 15 mm circle (15.99 and 15.44 mm) — **they may not move
   toward the corner.** The reserved non-metallic post at (70, 20) is the only
   support permitted inside the span; it is 14.49 mm from the radiator and
   must not be a metal insert.
3. **≥ 3 mm of air between the radiator and any plastic**, and no local wall
   thickening there. Currently 4.46 mm (north) and 8.66 mm (east). Do not spend
   it. Rev A left 0.4 mm of air then 1.2 mm of PLA and that is a documented
   deviation from the module's integration conditions.
4. **Keep the cell outside a 15 mm RADIUS of the radiator quad.** Owner
   ruling, 2026-08-28. Three things about this rule were wrong before and are
   corrected together, because the wrong forms were still circulating:

   * **17.6 mm was never a requirement.** It is the distance rev A happened
     to achieve, written down once in `REV-B-BRIEF.md` §5 and quoted as a
     rule ever after. Nothing derives it. **Retired by name** — it is the
     same "placeholder that hardened into a constraint" failure
     `enclosure/SPEC.md` §7.2 diagnosed for the 20 mm pip pitch, and it
     should not be reinstated.
   * **15 mm is the real rule** — Espressif's module integration keep-out
     for the ESP32-C6-WROOM, which is sourced and citable.
   * **The latitude form was unsound.** "No cell material north of board
     y = 34" was only ever checked at the corner (96, 34); at x ≈ 88 that
     same latitude is **16.58 mm** from radiator vertex (87.91, 17.42)
     (`enclosure/SPEC.md` §9 #3, raised and never actioned). A latitude is
     not a distance. **The correct form is a radius from the radiator quad**,
     and that is what is written above.

   **Achieved: 20.61 mm** after the 2026-08-28 bay re-layout moved the cell
   pocket 8 mm west (was 15.90). The rider on the ruling is that the layout
   takes whatever additional distance is free and spends no pocket depth,
   rib engagement or cell capacity to buy more — it spent none. The cell is a
   substantial metal mass rather than a trace, so **15 mm is DECLARED and
   PENDING CONFIRMATION BY RADIATED MEASUREMENT** (`EU-COMPLIANCE.md`); that
   measurement is required for RED regardless. If it shows detuning the cell
   moves on evidence, not on a folk number.
5. **The rocker cut-out cannot be printed to nominal, and the part is now
   fixed.** RS601HL datasheet cut-out is 13.60–13.70 × **9.00–9.10** — a
   **0.10 mm window** on the short axis against a ±0.2 mm process. The
   `rocker_fit = 0.2` compensation in `enclosure/README.md` lands at 9.2,
   **over maximum**. The owner has ruled the rocker stays, so **changing the
   part is no longer an available answer**: the cut-out must be machined,
   reamed or printed-and-finished to size, and the panel thickness kept
   inside the datasheet's 0.70–2.00 mm range (`wall_s = 2.0` sits exactly at
   the top of it, so retention may be marginal — verify on a print).
   Wires from the wall to J4 are explicitly acceptable.
6. **Reserve ≥ 45 × 30 mm on the underside** for regulatory marking: CE ≥ 5 mm
   (the reduced-size option is denied where RoHS also applies), the WEEE bin,
   manufacturer name and **full postal address**, model identifier, serial.
   Deboss the fixed content; only the serial goes on an applied plate.
7. **Do not put anything through the top face over the pips** other than the
   pip apertures themselves — the LEDs are now *under* the pips, which is what
   deletes the light-guide subsystem. Optical isolation comes from the black
   die body between translucent pips, not from sleeves.
8. **Do not press on the module's cantilever.** No boss, rib or foam anywhere
   over the radiator or over the module body. The reserved support post is at
   (70, 20): 2.83 mm to the nearest courtyard, 3.04 mm to the module body.
9. **Nothing taller than 1.8 mm under the shield foil** other than the parts
   already there, and the foil stays west of board x 48.5.
10. **No fastener aimed at the cell**, no compression on the cell, protected
    cell only. Unchanged from rev A and not negotiable.

---

## 6b. Firmware requirements discovered during hardware design

These are **requirements with measured reasons**, not preferences. They exist
because the hardware relies on them, and they are recorded here because
firmware requirements found during board design are the ones that get lost.

| # | requirement | why, measured |
|---|---|---|
| **F1** | **Ramp the PCA9955B per-channel current DAC over ≥ 10 ms on every pip state change.** No instantaneous steps. | +5VA now shares the LM2775's 5 V rail with the pips. A 100 mA pip step moves the rail ~50 mV, which moves `N_CMP` by **25 mV** (it is a 0.5 divider off the rail). `N_REF` tracks that out through R12·C7 = **1.00 ms**, so the comparator sits off-centre for a few milliseconds — a few hundred correlated samples at 100 kHz. That is the KYB-28 shape. Ramping slower than N_REF's tracking removes it. It also looks better. |
| **F2** | **Set IO7 and IO14 (the pump clock pair) to the WEAKEST GPIO drive strength (5 mA).** | 5 mA into the 272 pF a phase presents is a ~180 ns edge, 12 % of the 1.54 µs period. This replaces two series damping resistors that were in the schematic and were deleted. Leaving the GPIOs at default drive puts fast edges on a 118 mm clock line. |
| **F3** | **Clock the pump from MCPWM at `RC_FAST_CLK ÷ 27` = 648.15 kHz**, complementary pair, and never from a crystal-derived clock. | The RC's drift is the mechanism, not a defect: no divider keeps all 20 harmonics above 3 kHz against the 100 kHz sampler across ±5 % drift, so the goal is that no harmonic *parks*. A crystal-locked pump would park one. 1.000 MHz and 250 kHz alias to exactly DC. |
| **F4** | **Stopping the MCPWM output is the pump's only OFF.** There is no enable pin; `HV_EN` and R30 are deleted with the boost. | The rail decays through R2/R14 (1.24 MΩ) into C1. Firmware must not assume a hardware disable exists. |
| **F5** | **The pips must be silent-capable during acquisition**, i.e. it must be possible to hold all channels static. | Unchanged in intent from rev A, but now load-bearing for the analogue rail rather than only for the piezo. |
| **F7** | **The piezo must be silent during acquisition.** Do not sound `BZ1` while a capture is running. | `BZ1` sits at board (32, 60), ~30 mm from the avalanche chains, and it stays there — enclosure ask **A3** was withdrawn by the east rocker ruling and its EMI half went with it (`enclosure/SPEC.md` §11.2). The part contributes no magnetic near-field (passive piezoelectric, no coil, no magnet — that is why it is 12 mm and not Ø9), so what remains is its **drive current spike**, and the element is externally driven, which makes that a scheduling question. **Nobody has measured a 4 kHz acoustic source at 30 mm against this front end.** Until someone does, this requirement is the mitigation. Same shape as F5. |
| **F6** | **Discard the first battery-voltage ADC reading after any rail change or pin reconfiguration, or wait ≥ 250 ms.** Sample `IO6` (ADC1_CH6) slowly — do not free-run it at 100 kSPS. | The `R48`/`R49` divider is 1 MΩ/1 MΩ, so the node's Thévenin impedance is **500 kΩ**, and `C27` = 100 nF gives **τ = 50 ms**. 5τ is 250 ms. The 100 nF is not incidental — ESP32-C6 datasheet §5.5 states the ADC characterisation was taken *"with an external 100 nF capacitor connected to the ADC"*, so C27 is what makes a 500 kΩ source legal at all: the SAR sampling capacitor draws its charge from C27, not through the divider. But sampling faster than the node can recharge droops it. Residual error from ADC pin leakage across 500 kΩ is roughly 50 mV referred to the cell (~1 %) — fine for a fuel gauge, **not** for anything that gates safety. |

## 6c. The front end rejects rail movement by −32.7 dB, by construction

Worth writing down because **nobody designed it on purpose and the next person
to touch R5 / R61 / R62 / R63 is holding it.**

With the base divider ratio `k = (R61+R62+R63)/(R5+R61+R62+R63) = 0.2006`, an
emitter resistor `R_E = 1k` and a collector load `R_C = 5.1k`:

```
dV_C/dV_rail = 1 - k * R_C / R_E = 1 - 0.2006 * 5.1 = -0.0233     (-32.7 dB)
```

A 50 mV step on +5VA moves Q2's collector by **1.2 mV, in the opposite
direction**. The rail feeds both the bias chain and the collector load, and
the two effects very nearly cancel. Change any of those four resistors and
this cancellation goes with them — it is a property of the ratio, not of any
one value.

Note this does **not** protect `N_CMP`, which is a 0.5 divider straight off
the rail and therefore moves with it. That is what requirement **F1** is for.

## 7. Tolerances — who absorbs each error

| interface | tolerance | absorbed by |
|---|---|---|
| board outline (routed) | ±0.20 mm | **the board**: the 0.35 mm radiator-root margin and the 0.50 mm pour inset both exceed it |
| board thickness | 1.55 **±10% (±0.16)** | **the case**: bay height, not a fit dimension |
| USB-C receptacle to board edge | ±0.10 placement | **the case**: size the aperture, not the board |
| USB-C aperture to outer skin | 1.0–1.5 mm | **the case** — this is the pinned dimension; the board cannot help |
| M2 hole ↔ insert boss | ±0.20 print, Ø2.2 clearance on Ø2.0 | **the board's clearance holes** (0.2 mm of radial slop) |
| keycap ↔ lid aperture | ±0.2 print | **the case**: 0.35 mm radial gap minimum around the cap skirt |
| cell thickness | vendor ±0.3 | **the case bay** |
| mated JST plug height | 5.75 + dressing | **the case headroom** — rev A absorbed it at 0.10 mm and the lid would not close |
| radiator ↔ plastic | ±0.2 print, ±0.2 board | **the case**: 4.46 mm nominal against a 3.0 mm target leaves 1.46 mm, ≫ the 0.4 mm combined |
| FDM general | ±0.2 | **nothing below 0.5 mm without a written reason** (`REV-B-BRIEF.md` §2) |

---

## 8. Fabrication conditions that must appear on the order

1. **"Copper up to board edge"** — tick the Extra Copper Features option in the
   Eurocircuits PCB Configurator and repeat it in the order remarks. 15 of U1's
   GND pads (36–48, 50, 53) overhang the routed outline by 0.05 mm. This is
   deliberate and reasoned in `schematics/qreg.kicad_dru` rule 2b; it is the
   only DRC error class on the board. It rules out V-cut, which costs nothing.
2. **315° component rotation on U1.** A non-cardinal rotation is a CPL
   rotation-error class a 0/90 board does not have. Confirm the assembler's
   CPL convention and check the first-article optically at the module before
   releasing the run.
3. Break-routed outline, non-rectangular, pooled service. No inside corners.

---

## 9. Documents this file supersedes

Flagged, **not edited** — `enclosure/SPEC.md`, `enclosure/FIT-TEST.md` and
`docs/REV-B-BRIEF.md` are the enclosure's own documents and their owner
reconciles them.

| document | stale claim | now |
|---|---|---|
| `REV-B-BRIEF.md` §3, §4.1 | board 88 × 60 or 90 × 60 | **96 × 68 chamfered** |
| `REV-B-BRIEF.md` §3 | "overhang 3.65 → 5.55 mm" off the **east** edge | 5.55 mm cantilever off a **45° chamfer**, radiator inside the bbox |
| `REV-B-BRIEF.md` §4.1 | `W_min = board + 16.95`; case 105 × 74 = A7 | `W = board + 11.4` = 107.4 × 79.4; A7 unreachable and no longer chased |
| `REV-B-BRIEF.md` §4.1b | `east_air 4.0` to clear the antenna | not needed — the retreat provides it |
| `REV-B-BRIEF.md` §4.3 | button-to-antenna 16.5 mm (SE), rev A 15.30 | **30.71 mm** |
| `enclosure/SPEC.md` §6.3 | 8 mm antenna keep-out | 15 mm metal, ≥3 mm plastic |
| `enclosure/SPEC.md` L88–96 | board centred in a 76.6 mm shell, 1.8 mm west of centre for antenna clearance | obsolete — no overhang to clear |
| `enclosure/SPEC.md` §6.3 L285 | insert 18.8 mm, foil 22.5 mm from the antenna | **15.44 mm** and **32.4 mm** |
| **`REV-B-BRIEF.md` §3, §5** | **"Replace the RS601HL mains rocker" / board-mounted switch through a side-wall slot / "deletes J4"** | **STALE — owner ruled the rocker STAYS.** RS601HL, panel-mounted, on wires, J4 retained. Treat as a fixed input. Do not re-open from the brief |
| `REV-B-BRIEF.md` §4 | height budget assumes the rocker is gone | the rocker is back and may set the bay height |
| `enclosure/README.md` | `rocker_fit = 0.2` → 9.2 mm cut-out | over the 9.10 maximum; see §6.5 |
| `enclosure/SPEC.md` §13.1 mechanism | cap bore, retention flange, plunger, reaction post | deleted — Kailh Choc v1 replaces the whole mechanism |
| `enclosure/SPEC.md` §5 | light-guide grooves, drop bores, sleeves, arches | deleted — LEDs are under the pips |
| `case.scad` before 2026-08-28 | `pip_p = 15.40`, `pip_c = (48.00, 37.80)`, `x_off = 5.70` | **RESOLVED 2026-08-28** — the enclosure took the board's numbers (pitch **17**, centre **(50.5, 37.8)**, foil east **39.5**) and granted A8, so `x_off` is now *derived* as `W/2 − pip_c[0]` = 3.20 and the die cannot come off the face centre by editing one number. `enclosure/SPEC.md` §7.2 records the reconciliation; §9 #18–#20 record what re-deriving the plateau caught |

---

## 10. Verification state

Reproduce all of it with **`just pcb-verify`** — non-zero exit on any
failure. The DRC gate asserts the *shape* of the documented exception
> **`audit_floorplan.py` was not a gate until 2026-08-28, and nothing said so.**
> It returned 0 unconditionally, and the recipe consumed it as
> `… | grep -E "faults:|overlaps:|retreat|VIOLATION" || fail=1`, which fails
> only when the grep matches **nothing** — so `faults: 3` printed the word
> `faults:`, the grep succeeded, and the bar went **GREEN**. Both halves were
> blind at once, which is why neither half showed it. A board with a courtyard
> overlap, a part off the outline, or an M2 insert inside the antenna's 15 mm
> metal circle would have passed. It was found by fault-injecting the *new*
> SW3 exceptions and noticing the bar stayed green while the audit printed a
> fault — the check, not the board, was the thing under test. The script now
> returns a real status (courtyard faults, overlaps and radiator-metal
> violations all counted) and the recipe gates on the exit code, with the
> grep demoted to display.
(15 errors, all on U1) and not merely its count, so a new fault that happens
to land on 15 pads elsewhere cannot hide inside the allowance. Since
2026-08-28 the custom rules in `qreg.kicad_dru` are **fault-injection
verified** (catch *and* miss recorded per rule in the file itself), and
`audit_analog_core.py` self-tests its own injections on all four copper
layers before it is allowed to look at the board.

| gate | result |
|---|---|
| ERC | **0 errors** |
| DRC (non-silk) | **17 errors: 15 U1 pad-to-edge + `SW3`↔`H4` `courtyards_overlap` + `npth_inside_courtyard`** — two documented exception classes, both asserted by SHAPE (every edge violation must be a U1 pad against the outline; each courtyard violation must name exactly the pair {SW3, H4}), so a new fault landing on the same counts cannot hide inside the allowance. See the `SW3` row in §3 |
| custom rules (now live) | **0 violations** — the 21 hv-rail-clearance and 15 sanctuary-guard violations the corrected rules found on the old board were cleared by this re-floorplan and re-route |
| unconnected | **0 signal nets. 2** GND zone-to-zone ratsnest lines remain, `U10.24` and `U1.51`, and they ARE floating — see §10.1. Was 3; the third was `U7.2` and it was a real defect |
| GND continuity | **PROVEN** — In1.Cu is ONE unbroken fill region, and every other GND fill region either holds a through-hole feature or holds a pad **whose route out is verified through the board's connectivity engine**. The two that hold neither are named in `audit_gnd_continuity.py` `DECLARED_ORPHANS` and asserted in both directions |
| In1.Cu purity | **PASS** — zero foreign copper on the reference plane |
| netlist ↔ `qreg.net` | **matches**, 0 findings |
| AnalogCore / HVPump hostile nets | **CLEAN on all four copper layers**, both areas, *including* the new per-layer guard standoffs (+1.0 mm F.Cu, +2.0 mm In2.Cu) |
| courtyard collisions / off-outline | 0 / 0 **after the two declared, value-asserted exceptions** (`audit_floorplan.py` `EDGE_EXC {'SW3': 0.25}`, `OVERLAP_EXC {SW3,H4}`) — each fails if the geometry moves off the declared value in EITHER direction, and each fails if the condition it describes stops occurring |
| routing | 4 layers; 919+ segments; every via **THROUGH** |

### 10.1 Board audit, 2026-08-29 — what it found

Run against `qreg.kicad_pcb` at `28a7e65` after A1′, A4 and the FID3 move,
because "several previous reports agree" is not a measurement.

**① `U7.2` — the USB ESD array had no ground, and three checks said it did.**
`U7` is the `USBLC6-2SC6` on the connector side of `J2`, and **pin 2 is its
only ground pin.** It sat in a 7.8 mm² `F.Cu` pour fragment with no via, no
track and no other pad — the board's own connectivity engine reports
`GetConnectedTracks` = 0 and `GetConnectedPads` = 0. **The USB port's ESD
protection was electrically absent**, and so was `VBUS`'s transient clamp,
which is the thing that answers a hot-plug inductive kick.

Three separate places called this fine:

- `audit_gnd_continuity.py` printed *"on a GND pad … weaker return, **not
  floating**"* and passed. It never checked that the pad had a route out;
  the comment asserting that it did was the whole of the evidence.
- `just pcb-verify` classified all three as *"GND zone-to-zone ratsnest"* and
  excluded them from the failure count, on the reasoning — correct in
  general — that KiCad draws such lines between regions joined through the
  plane.
- `stitch_qreg.py` reported *"no via seat, no pad fallback"* and left them.
  **Both of its reasons were artefacts of its own model**: it modelled every
  pad as its **circumscribed circle**, which turns `U7`'s 1.32 × 0.60 mm pad
  into an r = 0.66 disc and reads the 0.95 mm pad pitch as 0.29 mm of
  clearance where the true figure is **0.650 mm**; and it refused via-in-pad
  on any pad narrower than **0.7 mm**, a number with no derivation, against a
  0.60 mm pad and a 0.60 mm via.

**Fixed.** `stitch_qreg.py` now models pads as rotated rectangles and takes
its via-in-pad threshold from `VIA_D` itself. One 0.6/0.3 through via now
sits at `U7.2`'s centre, board **(56.362, 10.500)**, with **0.650 mm** to the
nearest foreign copper against the 0.450 mm a 0.6 mm via needs — **0.200 mm
of slack**. Fault-injected in both directions: at a required clearance of
0.64 mm it still places the via, at 0.66 mm it refuses, which brackets the
measured 0.650 from both sides. Via-in-pad on a GND pad is this project's
documented fallback, and for an ESD protector's ground pin it is also simply
the right layout — the shortest possible path to the reference plane.

⚠ **For the assembler:** `U7.2` is now a **via-in-pad, unfilled**, 0.30 mm
drill in a 1.32 × 0.60 mm pad. Ask Eurocircuits whether they want it plugged;
`production/README.md` carries the note.

**② `U10.24` and `U1.51` — declared, with the proof and the remedy.**
Both are a **redundant** ground pad on a part grounded several other ways:
`U10` (PCA9955B) has `VSS` 10, 19, 24 and exposed pad 29 with a 12-subpad
via field; `U1` has twenty module ground pads and the other nineteen are
connected. Neither island has a legal seat for a 0.6/0.3 via, and that is
measured, not assumed — every point of each island scanned on a **25 µm
grid** against every copper feature on all four layers, pads as rotated
rectangles:

| | best clearance in the island | needed | verdict |
|---|---|---|---|
| `U10.24`, 2.7 mm² | **0.412 mm**, limited by the `LED_NW` track | 0.450 mm | no seat |
| `U1.51`, 1.8 mm² | **0.493 mm**, limited by the `I2C_SDA` track | 0.450 mm | legal by **43 µm** — refused, that is inside drill-to-copper registration |

`U10.24` has no track escape either, and the reason is structural rather
than tight: `LED_NW` enters `U10` pad 23 from the west and must cross the
1.275 mm channel between the exposed pad and the east pad column somewhere
between y 35.7 and 36.8, which is exactly where pad 24 sits. **The remedy is
a pin question, not a copper one** — move the `LED_NW` channel off pin 23 to
a west-row output and the channel empties. That is the third time on this
board that a routing problem was really a pin assignment (see
`hand_routes.py`). `U1.51`'s remedy is a 0.15 mm shift of the `I2C_SDA` run
at y 25.223. **Both are next-revision items; neither is a fault today.**

They are now recorded in `audit_gnd_continuity.py` `DECLARED_ORPHANS` with
the measured numbers, and asserted in **both** directions: an undeclared
orphan fails, and a declaration that stops describing the board fails as a
stale claim. Both directions fault-injected, plus a third injection that
restores the old *"the pad carries its own route out"* assumption and
confirms it reproduces the original false pass — the flag is load-bearing.

**③ `SW3` ↔ `H4` — the two DRC exceptions are sound, and here is what
invalidates them.** The previous engineer's argument was *"nothing stands at
`H4` above the board"*. That is true but it is only half the question,
because `H4`'s boss and `SW3`'s through-hole joints are **both below the
board**. Measured out of `case.scad` and `qreg.kicad_pcb` rather than from
the argument:

- `bay_furniture()` runs the `holes4` bosses from `bay_z0 = floor_t − eps`
  for `bay_h + eps`, i.e. to model z **12.70**, and `z_board_bot = floor_t +
  bay_h = 12.70`. **The boss top is exactly the board's underside.** It does
  not enter the Ø2.2 hole and cannot reach the Choc, whose housing starts at
  the board's top face.
- Below the board, the nearest `SW3` feature to `H4` is the **east locating
  hole at board (92.090, 60.000)**, 5.082 mm away. Boss Ø6.6 (r 3.30) against
  hole Ø1.9 (r 0.95) leaves **0.832 mm**. The nearest soldered joint,
  `SW3` pad 2 at (91.590, 56.200), is **8.912 mm** away — 4.51 mm of clear.
  Both electrical pads are *north* of the switch centre; `H4` is south-east.

**ACCEPTED.** Four things invalidate it, and any one of them is enough:
**(a)** a screw, pillar or heat-set insert restored at `H4`; **(b)** the
`holes4` boss top rising above `z_board_bot` (today it is exactly on it —
change `bay_h`, `floor_t` or `board_t` and re-derive); **(c)** `boss_od`
growing beyond **8.26 mm**, which closes the 0.832 mm to the locating hole;
**(d)** `SW3` moving, or the Choc footprint gaining an underside feature
within 3.30 mm + its own radius of `H4`. The DRC pair itself is already
asserted by shape in `just pcb-verify` and `audit_floorplan.py`.

**④ The generator's placement tables — the doctrine was true and useless.**
"`gen_qreg_pcb.py`'s PLACE table is stale, treat it as non-authoritative" is
a standing rule, and *"assume it is all wrong"* is not a rule anybody can
act on. Measured: it was stale in **three entries out of 140** — `SW3` at the
pre-A1′ (82.5, 55.0), `RT1` at the pre-A4 (50, 45), and `FIDUCIALS` still
carrying FID3 at (93, 55), the exact position whose 0.2515 mm to `SW3` pad 2
and shared mask aperture is why it moved. The other 137 matched the board
exactly. A generator nobody runs is precisely where a stale coordinate is
dangerous: it still reads as authoritative, and regenerating restores the
defect silently.

All four corrected, and **`schematics/test_place_matches_board.py`** now
asserts `PLACE ∪ MOUNTING_HOLES ∪ FIDUCIALS` against the board — 148 refs,
0.005 mm tolerance — in `just pcb-verify`. `J2` is the one exception and it
is declared by name with its reason (the generator anchors its north face to
`Edge.Cuts` after placement, so its entry is a seed) and still bounded at
2.0 mm. Fault-injected on all four. The loader `exec`s the source text
rather than importing it, because the importlib version was caught reading a
stale `__pycache__` during its own injection run.

**⑤ Handed to the enclosure owner, not fixed here:
`gen_occupants.py` `HEIGHTS["SW3"] = 3.5`.** That is rev A's `PTS645SM43`
tact switch; the Kailh Choc v1 housing stands **5.00 mm** above the PCB, so
**every enclosure clearance measured over `SW3` is 1.50 mm optimistic — the
false-pass direction.** `enclosure/SPEC.md` §9 #29 already records it as NOT
FIXED. It is a one-line change in a generator whose output re-opens every
`SW3` number in `SPEC.md` §6.5, §7.6.2(c) and §11.1, and `enclosure/` has an
active owner, so **it is theirs and it is declared here so it cannot fall
between us.** Nothing on the board side depends on it: the board owes the
enclosure `SW3`'s centre and that is A1′, unchanged.

**⑦ The `VBUS` eFuse landed the same day, owner-approved.** `U12`
(`TPS259531DSGR`) plus `C48 C49 R64 R65 R67` at board **(45.2, 17.0)**, and
`VBUS` is now two nets: the connector node (`J2`, `C15`, and both USBLC6
clamps, which must stay on the connector side) and **`VBUS_SW`** behind the
limiter (`U3`, `D3`, `R27` and **`Q1`'s gate**). The gate is the load-bearing
detail: on the raw node an eFuse trip would collapse `VSYS` while `VBUS` still
held the p-FET off, so the cell could not take over and the product would die
on the protection event it exists to survive. `R27` moved with it, because it
is that gate's pull-down and on the raw node it would no longer be one.

Two things about the placement belong here rather than in the compliance file.
**The obvious site was wrong**: a courtyard-based free-space scan showed
5.7 × 10.1 mm clear east of `U8`, and courtyards are not what a via clears —
that pocket is crossed by the `+3V3` F.Cu diagonal with its via stub and by
the `VSYS` F.Cu diagonal, and `U12` has no via escape through either in any of
the four rotations. **The cost of moving is 16 mm of unprotected `VBUS`
copper** between `J2` and the eFuse instead of 3; it is internal and
inaccessible, and it is written down in `docs/EU-COMPLIANCE.md` §4.7.9(d)
rather than glossed.

`schematics/add_vbus_efuse.py` places every new track and via with a
breadth-first search over a 0.05 mm grid whose free-space test is exact
geometry and layer-aware, and refuses to save anything it cannot prove. Four
fault injections, all failing as they should: a 1.2 mm via (no seat), a 0.9 mm
track (no route), a `DELETE` coordinate that matches nothing ("the board is
not what this script was written against"), and a broken netlist parse
("parsed 0 nodes"). The control run routes all 11 links. Two of those checks
were written **because they caught me**: the exposed-pad GND vias were first
placed by eye "inside the part's own pad" and DRC returned two
`shorting_items` — one landed on `BIT_A` on In2.Cu, the other on a `VBUS`
track on B.Cu.

**⑥ Everything else re-run and green.** ERC 0. DRC 17, all shape-asserted.
Netlist matches `qreg.net`, 0 findings. AnalogCore and HVPump hostile-net
audits clean on all four copper layers. `In1.Cu` still a solid GND reference
with zero foreign copper. Floorplan: 0 courtyard faults, 0 overlaps outside
the declared pair, every M2 insert outside the antenna's 15 mm metal circle
(`H3` 15.44 mm and `H5` 15.99 mm are the two that matter), and
`audit_floorplan.py` re-fault-injected in three directions — a wrong
`EDGE_EXC` value, an emptied `OVERLAP_EXC`, and a fastener inside the
keep-out — all three fail as they should. `just fab` rebuilds and
`verify_fab_package.py` re-derives every claim from the board: **exit 2, the
documented "built and verified, not orderable for assembly" state** (`SW3`
remains the blocked designator). The board now carries **179 plated drill
hits**, up from 165: one is the `U7.2` via, two are `U12`'s exposed-pad
stitches, two are re-stitches of pours the new copper fragmented, and the rest
are the eFuse's own layer changes.

**Critical-net quality:**

| net | length | vias | layers |
|---|---|---|---|
| `N_AV` | **15.9 mm** | **0** | F.Cu only, over unbroken In1 — hand-routed, every corridor gate-verified |
| `N_AV2` | **8.7 mm** | **0** | F.Cu only |
| `N_CMP` | 28.4 mm | 0 | F.Cu only |
| `N_CMP2` | 34.8 mm | 0 | F.Cu only |
| `N_REF` | 26.0 mm | 3 | F.Cu + In2 (the U2 leg has no F.Cu corridor — measured) |
| `N_REF2` | 15.3 mm | 0 | F.Cu only |

**Pump clock**, the one hard aggressor: minimum copper distance to the
sanctuary wall is **3.15 mm (`PUMP_A`, In2.Cu)** and **9.86 mm (`PUMP_B`,
F.Cu)** — the previous route ran **0.179 mm** from the wall for 38 mm. Both
clear the 2.0 mm In2 guard band that DRC now actually enforces.

The 15 `copper_edge_clearance` on U1 pads 36–48/50/53 remain the documented
fab-resolved exception (`qreg.kicad_dru` rule 2b; Eurocircuits "copper up to
board edge" option).

`just fab` is deliberately red on exactly one declared-UNVERIFIED state:
5 Digi-Key order codes not yet captured (FB1, FB2, Q1, Q4, Q5 — the MPNs are
real and sourced; the order codes are declared TBD rather than invented).

The dielectric build-up was the other one, and it is now resolved. It was
read on **2026-08-28** out of Eurocircuits' own PCB Configurator / BuildUp
Editor client (`04-1550-018-035-STD-FR4`: core 0.710, prepreg 0.360 per
outer side), written into `schematics/qreg.kicad_pcb`'s `(stackup …)` and
asserted outright in `verify_fab_package.py`. Provenance and the fault
injection that proves the assertion fires are in
`production/ORDER-REMARKS.md` §"Where the build-up came from".

**The error direction the repo used to record was half wrong, and the wrong
half was the load-bearing one.** It said only "real outer prepreg is thinner,
so separation arguments are optimistic". There are two directions:

- **Outer prepreg 0.36 vs the assumed 0.4633** — thinner. F.Cu sits *closer*
  to the In1 ground plane than modelled, so same-layer F.Cu crosstalk is
  **better** than modelled.
- **Inner core 0.71 vs 0.4633** — **53% larger**. In2.Cu sits much *further*
  from its reference plane than modelled, so In2-to-In2 same-layer coupling
  is **worse** than modelled: coplanar crosstalk grows as the pair sits
  further from its reference.

In2.Cu is the layer the front end routes `N_CMP`/`N_REF` on, and the layer
the pump clock used to hug at 0.179 mm. So the real build-up makes that old
geometry **worse** than anyone knew, and correspondingly strengthens both the
decision to move the pump clock off In2.Cu and the **2.0 mm In2 guard band
against F.Cu's 1.0 mm** recorded in §"AnalogCore / HVPump hostile nets".
