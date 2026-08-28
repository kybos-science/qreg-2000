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

| feature | ref | board position | wall | status |
|---|---|---|---|---|
| USB-C receptacle | J2 | centre **x 53.00**, mating face **1.00 mm proud of y = 0** | NORTH | FROZEN |
| collapse keyswitch | SW3 | centre **(82.50, 55.00)**, Kailh Choc v1 | through LID | FROZEN. ⚠ **MOVING SW3 INVALIDATES THE ROCKER SEAT.** The east rocker's terminals run under this part: its reaction post sets the seat's south limit (1.40 mm) and pad 2's solder fillet is 0.40 mm from the southern terminal's lead in plan, clearing it only in z. Any move re-derives `enclosure/SPEC.md` §6.3 — do not treat ask A1′ as free. **ASK A1′ — APPROVED BY THE OWNER 2026-08-28, IN ITS COMBINED FORM ONLY: SW3 → (86.59, 60.00). ESCALATED THE SAME DAY FROM "APPROVED" TO *REQUIRED BY THE SHIPPING ENCLOSURE*.** A pure 5 mm south move was declined; the invariant he ruled on is the keycap's proportion to the FACE's south-east corner (8.10 : 9.90 = 0.8182), so the key slides along that corner's diagonal — 5.000 south AND 4.091 east — and the ratio is held to four decimal places. **THE ROW STAYS OPEN: the board has not made the move.** The seat was re-derived for the combined position and survives — window 32.50–34.40, seat held at 34.0 with 1.40 mm to `H3`'s boss and 2.50 mm to the nearest pad fillet. **`SW3` LEAD PROTRUSION IS NOW A CONTROLLED DIMENSION: trim to ≤ 1.5 mm before soldering.** This is a REQUIREMENT, not a preference — at the IPC-A-610 class 2/3 maximum of 2.5 mm the worst-case stack against the rocker's wire is +0.025 mm, and with the trim it is +1.025. It must appear on the assembly drawing. See `enclosure/SPEC.md` §6.3a. **STATUS: STILL LOAD-BEARING, and now load-bearing IN THE GATE.** A1′ retires this requirement — at (86.59, 60.00) both pads' fillets top out at model y 24.90 against a terminal band starting at 27.40, so protrusion depth stops mattering — **but a granted ask is not a moved board.** `gen_occupants.py` models the SPECIFIED 1.8 mm (1.5 trim + 0.3 bead); at the unspecified IPC maximum of 2.8 the joints reach z 9.90, the east rocker's wire corridor tops out at 10.00, and `internal` reports the collision. **Retire this row only when `qreg.kicad_pcb` actually shows (86.59, 60.00)**<br><br>**⚠ A1′ IS NO LONGER OPTIONAL, AND THE BOARD SIDE NEEDS TO KNOW WHY.** The owner ruled on the keycap 2026-08-28 (*"loove the tight corner one with the cyan dot on it"*) and chose `cap_style = "tight"`, whose registration — the key square on the face's SE-corner diagonal, its south flank on the strapline baseline — **exists only at (86.59, 60.00)**. At the as-built (82.50, 55.00) the key's distances to the face's east and south edges differ by 0.80 mm and **no square cap can sit on that diagonal at all**; at A1′ they differ by 0.11 mm, inside XY process tolerance. See `enclosure/SPEC.md` §7.6.<br><br>**Consequences for this board, stated plainly:** the shipping enclosure defaults are now `sw3_prop = true`, `just gates` pins it true, and **every STL in `enclosure/stl/` is ahead of this file** — a cap printed from them sits 4.09 mm east and 5.00 mm south of a switch at (82.50, 55.00). `case.scad` echoes a warning on every run that reads `OCC_ANCHOR["SW3"]` out of the generated occupant model and compares it, and `just stl` prints the same in its banner; **both go quiet on their own once this move lands and `just occupants` is re-run.** The enclosure's gates are honest evidence for the moved board — `case.scad` [11] applies the same rigid translation to `SW3`'s occupant bodies and joints (`sw3_move`) — but **the pads-and-courtyard-against-the-board-edge check is yours, not the enclosure's**: 1.66 mm east and 0.25 mm south at the pre-existing 60.25 hard limit.<br><br>**IF THE BOARD DECLINES A1′**, say so explicitly rather than leaving it open, and the enclosure falls back to `cap_style = "baseline"` with `sw3_prop = false` — a 22.0 × 21.0 cap registered on the wordmark baseline with the horizon rule run through it, needing **no board change of any kind**. That fallback is designed, rendered and documented (`enclosure/img/keycap-2-baseline-*.png`, `enclosure/SPEC.md` §7.6); it is not a threat, it is the other branch. |
| collapse keycap | — | 17.5 × 16.5 mm, centred on SW3 → x 73.75–91.25, y 46.75–63.25 | through LID | PROVISIONAL (printed part; a 13 mm cap is available and moves nothing on the board) |
| cell connector | J3 | (34.00, 60.50), S2B-PH-SM4-TB, side entry | internal | FROZEN |
| rocker pigtail | J4 | (68.00, 60.50), S2B-PH-SM4-TB, side entry | internal → wall-mounted rocker on wires | **FROZEN** |
| power rocker | — | **RS601HL, panel-mounted in a wall, wired to J4** — not board-mounted | **EAST wall, model y 34.0** — owner ruling 2026-08-28, `enclosure/SPEC.md` §6.3 | **FROZEN — owner-ruled, treat as a fixed input like U1.** The wall is now settled too: **east**. **This WITHDRAWS enclosure asks A2 and A3** — J4 stays FROZEN at (68, 60.5) and BZ1 stays as built at (32, 60). ⚠ The seat's clearances are the tightest in the design and are measured against `SW3` and `H3` — see the notes on those rows |
| piezo | BZ1 | (32.00, 60.00), **BACK side**, vents south | SOUTH | PROVISIONAL — **ask A3 (→ 81.5) is WITHDRAWN, 2026-08-28.** The owner put the rocker on the east wall, so the vent and the rocker are on different walls and the piezo has no reason to move. BZ1 stays at (32, 60) |
| charger thermistor | RT1 | (50.00, 45.00) today → **(45.00, 37.00)**, **BACK side**, must press the cell face | internal | **ASK A4 — GRANTED BY THE OWNER 2026-08-28.** Owner ruling, not a designer conclusion. The 2026-08-28 bay re-layout moved the cell pocket 8 mm west and 3 north, which left the thermal gap pad's south margin inside the pocket at **1.00 mm** — the pad still wholly over the cell, but pressing near its edge rather than its face. (45, 37) takes that margin to **9.00 mm**, i.e. the pad presses the MIDDLE of the cell, which is what a charge-safety interlock should be reading. **Not yet in `qreg.kicad_pcb`;** until it is, the enclosure follows the board automatically — `case.scad` reads this position from `OCC_ANCHOR`, not from a literal, so the day the board moves the enclosure moves with it |
| RESET / BOOT buttons | SW1, SW2 | (78.00, 32.50) and (78.00, 40.00), 6 mm tact | **no aperture** — service only, reached by opening the case | FROZEN |
| M2 clearance holes | H1–H5 | (3,3) (3,65) (93,32) (93,65) (63,4.5), Ø2.2 | — | FROZEN. ⚠ **MOVING H3 (93,32) INVALIDATES THE ROCKER SEAT.** Its boss sets the east seat's north limit — the rocker body clears it by 1.40 mm nominal, 1.15 worst case. H4 (93,65) sets the south end of the same wall. Any move re-derives `enclosure/SPEC.md` §6.3 |
| fiducials | FID1–3 | (3,45) (46,3) (93,55) | — | FROZEN |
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
(15 errors, all on U1) and not merely its count, so a new fault that happens
to land on 15 pads elsewhere cannot hide inside the allowance. Since
2026-08-28 the custom rules in `qreg.kicad_dru` are **fault-injection
verified** (catch *and* miss recorded per rule in the file itself), and
`audit_analog_core.py` self-tests its own injections on all four copper
layers before it is allowed to look at the board.

| gate | result |
|---|---|
| ERC | **0 errors** |
| DRC (non-silk) | **15 errors, all U1 pad-to-edge** — the documented, fab-resolved exception, asserted by shape |
| custom rules (now live) | **0 violations** — the 21 hv-rail-clearance and 15 sanctuary-guard violations the corrected rules found on the old board were cleared by this re-floorplan and re-route |
| unconnected | **0 signal nets.** 3 GND zone-to-zone ratsnest lines remain — pad-fed slivers with no legal via seat (measured by `stitch_qreg.py`), connected through their pads, not floating |
| GND continuity | **PROVEN** — In1.Cu is ONE unbroken fill region |
| In1.Cu purity | **PASS** — zero foreign copper on the reference plane |
| netlist ↔ `qreg.net` | **matches**, 0 findings |
| AnalogCore / HVPump hostile nets | **CLEAN on all four copper layers**, both areas, *including* the new per-layer guard standoffs (+1.0 mm F.Cu, +2.0 mm In2.Cu) |
| courtyard collisions / off-outline | **0 / 0** |
| routing | 4 layers; 919+ segments; every via **THROUGH** |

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
