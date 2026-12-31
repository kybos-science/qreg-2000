# Kybos QREG-2000 — Enclosure rev A (printed)

Engineering document for the rev A two-shell printed case. This is the
**port of CONCEPT A "SLATE" ROUND 8** (`concepts/CONCEPTS.md`,
`concepts/concept-a-r8.scad`) to print-ready geometry. Companion files:
`case.scad` (parametric OpenSCAD, every dimension a top-of-file variable;
**render-verified**, STLs in `stl/`, `fitcheck` gate passes at zero
enclosed volume — §13) and `README.md` (print/assembly).

Design mandate: **balance aesthetics, cost and function (shielding)**.
Every decision below is argued against those three axes.

> **Two concept locks did not survive contact with the routed board**:
> external height (§3 — 20.7, not 18.0) and the four face screws (§5 —
> they moved to the underside). A third, the J3/J4 mating direction, was
> a board defect this port surfaced and board commit d53fc70 fixed (§8).
> Nothing else in the r6/r8 lock moved — the face composition, die
> plateau, cyan policy, bevel stack and button are carried
> number-for-number.

---

## 1. Overview

Four printed parts:

- **Base ("tub")** — floor, four walls, battery bay, M2 bosses, USB-C and
  rocker cutouts, reaction post, wall-carrier pocket, Birth Byte seat.
  Prints flat on its bottom face, no supports.
- **Lid** — the A-surface: the face graphics, the light-guide slots, the
  collapse-button bore, clamp pillars, shield pillars and foil outline.
  Prints **face down, flat on the bed**, no supports.
- **Die** — the 19 × 19 × 0.9 plateau with the five pip dishes, as a
  separate insert bonded onto the face (KYB-26 — see below). Prints
  dish-face down, no supports.
- **Cap** — the collapse button (§6.6). Prints plateau-face down, no
  supports — the retention flange carries a 45° back-taper for it.

**Why the die is a separate part (KYB-26).** The plateau is 0.9 mm proud
of the face, so a one-piece lid flipped for printing rested on the
plateau's 17 mm square while 79 % of the part — the entire A-surface —
floated 0.9 mm above the bed (measured from the STL: 246 mm² of bed
contact against 3,073 mm² of unsupported face). That cannot bridge, and
support under the face lands on the fine recessed type. Splitting the
plateau off lets **both visible faces print directly on the bed** — and
the type improves for free: the deboss floors become short bridges over
1–1.5 mm strokes, anchored both sides by face skin, which FDM renders
cleanly. The joint is designed, not hidden: the insert sits inside a
0.1 mm reveal (the same hairline the button cap already puts on the
face) over a 0.6 × 0.2 mm shadow-gap moat that locates it by eye and
swallows adhesive squeeze-out. On the aesthetics/cost/function triangle
this buys printability and type quality for one glue step and one
deliberate hairline; the alternatives priced worse — printing face-up
breaks the one-swap colour scheme (§9), a sacrificial rim cannot anchor
the 71 × 52 mm interior, and support tuning is not available at a
bureau. Face-on-bed also moves the colour swap from 1.50 to 0.60 mm of
print height (§9); the depth-selects-colour mechanism itself survives
unchanged.

**The lid/tub parting line is at the bevel step, z = 20.09** — the
bottom edge of the 0.26 mm step land. This is a **hard constraint**, not
a preference: the whole one-swap colour scheme (§9) depends on the lid's
*visible* exterior ending exactly there, so the filament swap that
colours the deboss floors can run to the end of the print without a
swap-back. Move the seam and the lid needs two swaps.

Material intent: opaque body filament (matte black PLA/PETG) with a
**Quantum Cyan** swap for the deboss floors — the r6 "policy" scheme.
Translucency is *not* used in rev A: the die plateau's five pips are fed
by clear-filament light guides instead (§6.5).

## 2. Coordinate conventions (read before touching a number)

- **Model frame** (`case.scad`, and the r8 face composition): x = 0 at
  the **west** exterior face, +x east; y = 0 at the **south** exterior
  face, +y north; z = 0 at the bottom exterior face.
- **Board frame** (KiCad, `schematics/qreg.kicad_pcb`): origin at the
  board's NW corner, +x east (0–70), +y **south** (0–50).
- Conversion, implemented as `bx()` / `by()`:

  ```
  model x = board x + 1.5        board x = model x - 1.5
  model y = 55.0  - board y      board y = 55  - model y
  ```

**The y half matches the hardware-calibrated r8 map exactly. The x half
does not.** The r8 map assumed `board x = model x − 3.3`, i.e. a board
centred in the 76.6 mm shell. The routed ESP32-C6-MINI-1 overhangs the
board's east edge by **3.5 mm** (F.Fab outline spans board x 56.90–73.50),
so the board must sit **1.8 mm west of centre** for the antenna to clear
the east wall at all (§6.3). Consequences, both handled:

1. the button cap's nub offset grows from the map's (0.8 W, 1.1 S) to
   **(2.6 W, 1.1 S)** — §6.6;
2. every board-relative position quoted in CONCEPTS.md ROUND 8's model
   frame is 1.8 mm east of where it really lands. The face composition
   itself is unaffected (it is defined in the model frame).

## 3. Z stack-up — and why the case is 20.7 mm, not 18.0

**The r8 18.0 mm envelope is unreachable with a panel-mount rocker.**
The arithmetic, in full, because this is the single biggest deviation in
the port:

- The KCD11 body is **8.8 mm tall** and intrudes ~12 mm behind the wall.
  The only volume of that depth inside the case is the **under-board
  bay** — behind the south wall there are just 3.0 mm of raceway before
  the board edge, and above the board there is no 8.8 mm band anywhere.
- So the switch body must pass *under* the board: `board_bottom ≥
  rocker_body_top`.
- The cutout must start at the top of the bottom bevel (z 3.16) or the
  switch's bezel lands on a 45° face and cannot seal or snap. That pins
  the cutout at z 3.2–12.4 and the body at 3.4–12.2, so
  **board_bottom ≥ 12.4**.
- Above the board, the tallest routed top-side part is the **J3/J4
  side-entry JST-PH at 4.8 mm** (JST catalogue: the header body governs
  at 4.8 above the PCB, the PHR-2 seats inside the shroud) → `head_h`
  **5.1** = 4.8 + 0.3 clearance. With a 1.6 floor and a 1.6 lid plate:
  12.4 + 1.6 + 5.1 + 1.6 = **20.7 mm**. *(The first port budgeted 4.8 as
  "4.5 + 0.3"; at the real 4.8 that is exactly zero clearance to the lid
  inner face — the connectors would have touched it. The 0.3 is bought
  back here rather than accepted as a touch: the lid is what carries the
  shield foam's reaction and it bows slightly inward under it.)*

At 18.0 mm the same chain leaves 2.84 mm of headroom — 2.3 mm short. The
alternatives, for the record: keep the rocker **centred** on the straight
band as r6 phrased it → 22.4 mm (the old case); keep 18.0 → the wall
rocker must become a printed paddle over a carrier-mounted slide switch
(new mechanism, first-print risk, ~€0.2). **Decision: 20.7 mm.** Function
and cost beat 2.4 mm of aesthetics, the 8-round height win survives
(22.0 → 20.7), and the bay the rocker forces is a **capacity dividend** —
it accepts a 6.0–10.4 mm cell, i.e. the 602540's 600 mAh or ~1200 mAh
for the same case. `H` is one parameter; every derived level follows.

| Layer | z (mm) | Height | Rationale |
|---|---|---|---|
| Floor | 0 – 1.6 | 1.6 | carries the M2 countersinks (§5) |
| Battery bay / rocker volume | 1.6 – 12.4 | 10.8 | set by the KCD11 body, not the 6.0 mm cell |
| PCB | 12.4 – 14.0 | 1.6 | given |
| Headroom | 14.0 – 19.1 | 5.1 | J3/J4 **4.8** + 0.3, SW1–SW3 4.3, J2 3.3, U1 2.6 |
| Lid plate | 19.1 – 20.7 | 1.6 | 0.6 cyan deboss + 1.0 web |
| Die plateau | 20.7 – 21.6 | 0.9 | locked relief — a bonded insert since KYB-26 (§1) |
| **External** | | **20.7** | |

Derived, all in `case.scad`: straight wall band 3.16–17.90; horizon
groove at 0.49 H = **10.14**; rocker centre **7.80**; USB-C shell centre
**15.63**; seam **20.09**; step land 20.09–20.35. Only `H` and `head_h`
are typed; everything in this paragraph follows them.

## 4. Footprint

76.6 × 57.4 locked (they are the canvas the r8 type lockup is solved on).
The 6.6 mm of x slack and 7.4 mm of y slack are spent:

| | west | east | south | north |
|---|---|---|---|---|
| wall | 1.2 | 1.2 | 2.0 | 2.0 |
| board gap | 0.3 | 3.9 | 3.0 (raceway) | 0.4 |

The east/west walls are **1.2 mm (3 perimeters at 0.4)**, not the old
1.6: the module's 3.5 mm overhang plus 0.4 mm of air leaves no other
budget. Thin is fine on the east wall (it is the RF window and 1.2 mm of
PLA costs < 0.4 dB at 2.4 GHz) and acceptable on the west (short spans,
braced by the USB cutout's chamfer). North/south stay 2.0 — the south
wall is the KCD11 snap panel and must be inside its 1–3 mm range.

Exterior plan corners r 3.0; cavity corners r 2.0, with the **NW corner
locally squared** (fitcheck caught the r2.0 fillet clipping the sharp
board corner by 0.44 mm³; NW is the only corner tight on both axes).

## 5. Fastening — the screws moved to the underside

**M2 heat-set inserts, in the LID pillars, screws entering from below.**

The r6/r8 face is a solved composition with no fasteners in it. Four
Ø4.2 counterbores on the face collide with it — measured, not guessed:
the NE screw (model 59.5, 52.5) lands on the Greek line's ink band
(y 50.81–52.40, x 47.0–71.6), and the two south screws graze the
QREG-2000 and KYBOS baselines by ~0.1 mm. Concept A said "screws from
below (clean face)" from round 1; the port honours it.

```
M2x18 countersunk (A2) → 90-deg seat in the floor underside
  → Ø2.4 clearance up through floor + bay (12.4)
    → PCB hole at (3,3) (3,47) (58,2.5) (45,47) board frame
      → M2 heat-set insert (Ø3.6 L4.0, Ø3.2 pilot) in the LID pillar
```

Engagement: the insert occupies pillar z 14.15–18.35; an M2×18 driven
from z 0.4 reaches 18.4 → **full 4.0 mm engaged**. M2×16 is the fallback
(2.0 mm / ~5 threads — acceptable for a lid opened tens of times, not
preferred). `screw_len` and `insert_depth` are parameters.

**Clamp stack.** The lid seats on the tub's rim at the seam (the visible
seam wins), so the clamp pillars stop **0.15 mm above the board**: the
board is held down on its bosses by the shield foam's own reaction
(§7.3), not by an over-constrained pillar. Bosses (Ø6.5, floor → board
underside) double as the board's seat, so probing with the lid off needs
no fixturing.

**Registration.** No lip: the tub's cavity ramps inward at a true 45°
from z 16.09, ends 0.4 mm below the seam, and finishes in a **0.4 mm
vertical land at 1.2 mm wall** — exactly 3 perimeters at 0.4. The land
is a print-bureau finding: the first article's rim terminated its taper
at 1.0 mm, which slices as 2 perimeters plus an orphan 0.2 mm gap-fill
bead at the free top edge; the bead detached at the corners. Ending the
taper in a constant 3-perimeter band removes the failure mode instead
of moving it. *(The first cut of this ramp started at the top of the
band, z 17.90 — a measured 60–64° interior overhang, fixed in the KYB-26
audit; the ramp's hull also carries an oversized plan-corner radius,
because a matched-inset hull that is 45° on the flats runs ~48° on the
corner diagonals.)* The lid's plug is a constant inset 3.6 mm. The taper
self-centres the lid with ≤ 0.2 mm of lateral play and cannot bind,
because the plug is 0.2 mm smaller than the tightest point of the
opening. Occupant clearance at the ramp is gated by fitcheck (nearest:
the J3/J4 mated plugs' top corners, 2.15 mm perpendicular off the south
ramp plane).

## 6. Interfaces

### 6.1 USB-C, west wall ✓

Cutout **10.0 × 3.9** centred on the receptacle shell axis
(z 13.68–17.58, 0.32 inside the top of the straight band), 1.4 mm 45°
exterior chamfer. The routed J2 (HRO
TYPE-C-31-M-12) shell face sits at board x −0.5, i.e. **1.0 mm inside the
exterior surface**; with the chamfer, full seating needs ≈ 7.4 mm of
exposed plug barrel (USB spec minimum mating length 6.65; typical cables
expose 8–9). ✓ *Port note: the old spec assumed a 1.0 mm shell overhang;
the routed part gives 0.5, which costs 0.5 mm of seating depth.*

### 6.2 Power rocker, south wall — the part survived, its height did not

Panel-mount **KCD11** (KCD1-11 / RS-001G family): perforate 13.5 ±0.5 ×
9.0 ±0.5, bezel 15 × 10.5, overall 19 ±0.2, snap body ~13.2 × 8.8,
terminals 3 × 0.40 mm solder blades on 5.00 mm pitch (only two are used;
the third serves the illuminated variant), panel range 0.7–2.0 mm.
**Corrected 2026-08-13 from the RS601HL-1010011BB datasheet** — earlier
revisions of this document claimed 4.8 mm faston tabs, which this part
does not have.

- Cutout **13.7 × 9.2** (+0.2 FDM shrink compensation, inside the +0.5
  datasheet tolerance) at model x 36.0 (board x 34.5), **z 3.2–12.4**.
- **Centre z = 7.80, not the r6/r8 9.20.** 9.20 needs board_bottom ≥
  13.8 → a 21.6 mm case (§3). 7.80 is the lowest legal seat: the cutout
  sits *on* the bottom bevel's shoulder. The reading holds — the horizon
  groove at z 10.14 now runs **through** the rocker aperture, so the
  crown interrupts the line exactly as the round-3 precedent asks.
- Body + terminals occupy model y 0–14.0 under the board; the battery
  pocket's south rib starts at y 15.1 → **1.1 mm clear** (fitcheck).
- Wires: hand-solder a pre-crimped JST-PH pigtail to the tabs +
  heatshrink (the terminals are 0.40 mm solder blades, so wires attach
  directly; no faston receptacles, which would need ~10–12 mm and do not
  fit), then up the south raceway around board x 38–41 and west into
  J4's east-facing plug (§8).

### 6.3 Antenna keep-out, east side ✓ (and it re-sized the case)

> **Correction (2026-08-25) - this ✓ covers metal only, and the PCB side of
> the same keep-out is violated.** Two separate findings:
>
> 1. **On the board.** The GND pour fills **1.40 mm inside** the module's
>    antenna keep-out on both copper layers, and the fabricated gerbers have
>    it. See the correction in `production/README.md` SS3. Rev A is
>    non-conforming to Espressif's integration conditions regardless of what
>    the enclosure does.
> 2. **In the case.** The metal clearances below are correct and generous, but
>    Espressif's 15 mm recommendation is written as clearance **in all
>    directions**, not clearance to metal. The **0.4 mm of air to 1.2 mm of
>    PETG** noted below is a dielectric of er ~2.6-3.0 pressed against a PCB
>    antenna, which detunes it and shifts radiated power. Rev B target:
>    **>= 3 mm of air** to any plastic, and no wall thickening in that region.
>
> Also not covered here: the LiPo pocket's 40 mm rib limit is currently a
> mechanical convenience, but it is the only thing holding the cell 17.6 mm
> off the antenna feed point. In rev B that becomes an **RF clearance
> requirement** and belongs in the technical file.


The routed U1 (ESP32-C6-MINI-1, F.Fab board x 56.90–73.50, y 18.40–31.60)
**overhangs the board's east edge by 3.5 mm**, not the 2.5 mm the old
spec assumed. The cavity therefore extends 3.9 mm past the board edge and
the east wall thins to 1.2 mm: module east face at model x 75.0, wall
inner face 75.4, **0.4 mm of air**. Nearest metal to the radiator: the
lid-pillar insert at model (59.5, 52.5), **18.8 mm** away; the shield
foil ends at model x 47.0, **22.5 mm** away. Both ≫ 8 mm. ✓
No metallic filament, paint or foil anywhere east of x 47.

### 6.4 Zero apertures on the A-surface ✓

No porthole, no LED windows, no RST/BOOT pinholes, no port labels — the
r6/r8 policy, carried whole. RESET and BOOT are under-lid service
actions. The only holes in the lid are the button bore and the five pip
dishes (which are blind pockets fed from inside).

### 6.5 The five pips — light guides in foil-spanned grooves

The five die pips are firmware LEDs (board edit ad11d77). The LEDs sit in
one row at board y 33.7 (model y 21.3), the pips in the quincunx at model
(37 ± 3.9, 30 ± 3.9). Every pip is inside the shield fence and no LED is;
the guides bridge the gap.

**Mapping** (west → east = LED5, LED2, LED4, LED3, LED6 = NW, SW, C, NE,
SE — the firmware pin order needs no change), with the lateral offset
each guide has to cover:

| Pip | LED | board x | model x | offset |
|---|---|---|---|---|
| NW white (IO20) | LED5 | 28.9 | 30.4 | 2.7 |
| SW red (IO18) | LED2 | 32.0 | 33.5 | 0.4 |
| C blue (STATUS) | LED4 | 35.1 | 36.6 | 0.4 |
| NE emerald (IO19) | LED3 | 38.2 | 39.7 | 1.2 (to SE pip) |
| SE white (IO21) | LED6 | 41.3 | 42.8 | 1.9 (to NE pip, via a jog) |

All ≤ 3.7 mm as specified, all runs ≤ 14 mm (the r6 "25–30 mm run"
brightness flag is retired by the new LED row). Routes are L-shaped
except the NE guide, which jogs east to model x 43.8 before running
north — a straight run from LED6 would pass 1.9 mm from the SE pip well
and break into it. **No guide passes within 2.6 mm of a foreign pip.**

**Shield-legality ruling: guides run in foil-spanned grooves, not through
foil apertures.** The grooves open on the lid's inner face, so the
copper patch lies flat over their mouths and the shield stays
**aperture-free** — strictly better than five Ø3 holes over the analog
zone, and it costs nothing (the foil is applied to the same face
either way). Bonus: the foil is also the guide retainer — the filament
cannot fall out of a groove the tape covers. The pip dishes reach the
guides only through the die's Ø1.8 light holes, entirely inside the
foil-spanned footprint — nothing ever pierces the copper.

Geometry (since the KYB-26 die split): the groove is a 2.0 mm slot open
**through** the lid plate (19.10 → 20.70), roofed by the bonded die's
underside, which carries a matching 0.15 mm relief along every run —
1.75 mm total over the Ø1.75 filament, so the guide lies exactly flush
with the inner face, snug under the foil. Every run and every slot mouth
stays ≥ 1.0 mm inside the die's footprint (die south edge y 20.5,
nearest slot edge y 21.6): nothing opens on the visible face. Pip dish a
spherical cap, mouth Ø3.2, depth 0.55, fed through a Ø1.8 light hole in
the die (0.2 under the slot width on purpose: at Ø2.0 the hole wall
coincided exactly with the slot's end-cap cylinder — a non-manifold seam
in the die's mesh; Ø1.8 still passes the full Ø1.75 filament), coaxial
with the pip, slot to dish floor; the drop to each LED is a Ø2.4 slanted
bore in a Ø4.0 sleeve (wall 0.8 = 2 perimeters; the old Ø4.6 gave a
1.1 mm wall — 2 perimeters plus an orphan bead at the sleeve's free rim,
the same failure class as the tub rim) that **leans 1.5 mm north** of
the LED row (a vertical drop on the row itself would surface at y 20.1 —
outside the die, a hole in the visible face). Sleeve bottom z 15.8 =
board + 1.8.

> **PCB rule created by this**: within Ø4.6 of each LED centre — and in
> the 1.5 mm strip north of it — **no part taller than 1.8 mm**. Verified
> against the routed board (R31/R35/R44/R45 are 0603 at 0.5; U4 at 1.1 is
> outside). Encoded as an exclusion in the fitcheck blanket (§13).

### 6.6 The collapse button ✓

Locked: bore at model **(66.6, 10)**, beveled-square cap **10.0 → 8.2**
face at 45°, **0.9 proud** (exactly the die plateau's relief), Ø6 × 0.35
concave dish, blank and body-black. Square bore self-keys the cap;
chamfered mouth (12.0) echoes the bevel stack.

The switch is **SW3, PTS645SM43** (6 × 6, 320 gf, 0.25 mm travel, case
3.5, plunger 4.3) at board (62.5, 46.1) — which in the real frame (§2) is
**2.6 mm west and 1.1 mm south** of the cap axis, a 2.82 mm offset (the
r8 map's 1.36 mm assumed the centred board). The cap therefore carries an
offset **nub**, not a central plunger:

| Feature | z | Function |
|---|---|---|
| retention flange 11.6 sq, 0.4 thick | 18.70 – 19.10 | hard up-stop: its flat top lands on a **0.4 mm annulus of lid inner face** left outboard of the bore flare — this is what reacts the preload and holds the cap at exactly 0.9 proud. A 45° back-taper (10.4 → 10.0 over 19.10–19.30) supports the print's down-face from 10.4 inward, leaving a 0.6 mm cantilever ring |
| contact nub Ø4.0, on the switch axis | 18.20 – 18.70 | presses the plunger; **0.10 mm preload** at rest (plunger free height 18.30) kills rattle |
| end-stop collar Ø6.0 **ring, Ø4.4 plunger passage** through its protruding lip (17.85–18.20; ring wall 0.8 = 2 perimeters) | 17.85 – 18.70 | after **0.35 mm** of travel (0.25 actuation + 0.10 over) it lands hard on the switch's own case top at 17.50 |
| skirt 10.0 sq in a 10.4 bore | 19.10 – 20.70 | 0.2 mm sliding clearance per side |

All four rows are derived from the board plane and the lid inner face, so
they track `H` and `head_h` automatically — the cap simply grows 0.3 mm
longer at 20.7.

Two corrections from the KYB-26 print audit, both in the table above:

1. **The flange could not print.** Its up-stop face is the print's
   down-face, and it overhung the skirt by 0.8 mm all round — measured on
   the exported STL as 32 mm² floating flat at 2.50 mm of print height.
   It now tapers back at 45° from 10.4 to the skirt, and the lid's bore
   mouth flares to match on the inner face (10.8 at 19.10 → 10.4 at
   19.30): 0.2 mm clearance between the parallel 45° faces at rest,
   growing with travel. **The flare must stop 0.4 short of the flange
   per side** — the first KYB-26 cut flared to 12.0, wider than the
   11.6 flange, which deleted the up-stop entirely: the cap could float
   ~0.2 mm up on the parallel tapers, the preload vanished, and the cap
   rattled face-down. The 10.8 flare leaves a flat 0.4 mm landing
   annulus, verified by interference sweep (hard contact at +0.01 mm of
   up-travel, free through the full 0.35 down-travel). Local cost: the
   lid plug's wall is 1.0 mm over the flare's 0.2 mm-tall band at the SE
   corner (1.2 = 3 perimeters above it) — the plug is a registration
   feature, not a load path (the lid seats on the tub rim, §5),
   accepted.
2. **The collar was solid — a functional bug, not a print one.** A solid
   collar face at 17.85 would hold the plunger (free top 18.30) 0.45 mm
   depressed: the switch permanently actuated, the preload mechanism
   never engaged. The collar's protruding 0.35 is now a Ø6.0/Ø4.4 ring;
   the plunger passes through it and meets the Ø4.4 contact disc at
   18.20, which restores the 0.10 preload exactly as specified above.

That is the r7 finding built as geometry: **cap mass + preload + a hard
end-stop is most of the perceived click.** The offset nub does put a
moment on the cap; the 1.6 mm-deep square skirt and the 0.2 mm clearance
are what resist the tilt. First-print item: if the cap feels rocky,
narrow `cap_fit` to 0.15 before touching anything else.

### 6.7 Wall-carrier fallback pocket (dormant) ✓

The board's SE notch was reshaped to board **(68→70) × (38.5→50)** for
the r7 wall-carrier kit. The tub carries the pocket permanently — two
ribs forming a **1.3 mm slot** for a 1.0 mm vertical carrier PCB at model
x 70.3, spanning the notch's model y 5.5–16.0, floor to board underside.

Depth budget, exactly: carrier east face at model x 71.6, wall inner face
75.4 → **3.8 mm**, minus 0.3 assembly clearance = **3.5 mm of switch**.
That kills the r7 primary **B3F-4055** (7.3 mm projected plunger) and
pins the fallback to the **flat-plunger B3F-4005 class**; check the exact
catalogue height against `carrier_x` before ordering carriers, because
the margin is tenths. Enabling the fallback also needs the east-wall bore
and cap: set `wall_btn = true` (bore 9.4 sq at model y 10.75, z 9.2 —
r7's control-rail datum; the horizon groove dies into its bezel).

### 6.8 Test access ✓

Three screws out of four are enough to lift the lid; all probing targets
(TP row board y 2 x 8–29, TP9, TP4, TP5) are top-face and exposed with
the board still seated on its bosses.

## 7. Shield system (the "function" axis)

Goal, unchanged from rev A's original pattern: a grounded conductive
plane over the analog SHIELD ZONE — board rect **(1.5, 1.5)–(45.5,
29.5)** — anchored at **TP8 (29, 2)** and **TP9 (2, 16)**, re-made
automatically on every lid close, with no tools.

### 7.1 Parts

| # | Part | Example | Qty/unit | Est. |
|---|---|---|---|---|
| S1 | Copper foil tape, **conductive adhesive**, ≥ 50 mm wide | 3M 1181, or generic 50 mm × 5 m (~€8/roll) | 44 × 28 patch + 2 strips | < €0.30 |
| S2 | Conductive fabric-over-foam gasket, **3.0 mm**, conductive PSA | Würth 302x FoF, Laird/T-Global FoF sheet | 5 × 4 and 4 × 5 pads | < €0.20 |

### 7.2 Mechanism

- **Patch**: 44 × 28 mm foil on the lid inner face, located by a 0.2 mm
  debossed outline (`foil_outline`) — no measuring at assembly. Model
  frame x 3.0–47.0, y 25.5–53.5.
- **The patch spans the five light-guide grooves** (§6.5). This is the
  ruling: **no apertures**. Press the tape flat across each 2.0 mm groove
  mouth; the guides are underneath and are retained by it.
- **Ground pillars**: two pillars moulded into the lid inner face, faces
  at z 15.5 = **1.5 mm above the board**. Centres are offset from the
  pads toward the board edges — TP8's pad **5 × 4 at board (29.0, 1.3)**,
  TP9's **4 × 5 at board (1.2, 16.0)** — because centred pads would land
  on Q2 (SOT-23, body from board y 3.55) and D2 (SOD-123, from board x
  4.10). Clearances as routed: 0.25 mm to Q2, 0.90 mm to D2. Both Ø1.5
  target pads stay fully covered. Pillars are clipped to the cavity, so
  the part of each pad that overhangs the board edge is simply absent.
- **Foil-down-the-pillar**: a 6 mm strip of the same S1 tape runs from
  the patch, down each pillar's side, across its face.
- **Contact**: a 3.0 mm FoF pad on each pillar face compresses to 1.5 mm
  (**50 %**) on close, pressing its conductive fabric onto TP8/TP9.

### 7.3 Reliability ✓

FoF is rated > 10⁵ cycles; 50 % compression absorbs ±0.5 mm of lid bow,
print error and foam set. The clamp force comes from the four M2 screws —
the same event that closes the case makes the contact. The fabric wipes
the pad on each close (self-cleaning). The foam's reaction is also what
**holds the board down on its bosses**, which is why the clamp pillars
are deliberately 0.15 mm short (§5). Tallest part under the foil is a
4.3 mm button (top z 18.3) against a foil plane at 19.1 — 0.8 mm, and
button tops are grounded frames.

### 7.4 Verification (repeated in README)

1. Patch inside the outline. 2. Strips down both pillars. 3. Foam pads
on the pillar faces. 4. **Continuity: patch → each pad face < 1 Ω.**
5. With the board in, before final close: pad face → board GND (USB
shell) < 1 Ω. **There is no porthole in the r8 design — this check
happens with the lid off, not through a window.** Re-check after the
first open/close cycle.

### 7.5 The parting-line constraint, stated where the shield lives

The lid–tub seam must sit at the bevel step (z 20.09, §1). The shield
depends on it only indirectly (a two-swap lid would tempt a different
lid split) but the **foil patch, the pillars and the guide grooves all
live on the lid's inner face**, which exists as one continuous plane
only because the lid is the whole top plate down to 19.1. Any future
"split the lid at the chamfer" idea breaks the shield plane, the guides
and the colour scheme at once.

## 8. Battery bay, retention, strain relief ✓

- **602540 protected cell** (6.0 × 25 × 40), laid 40 wide × 25 deep, in a
  ribbed pocket centred at model (32, 29.0), 0.4 mm oversize per axis.
  The bay is 10.8 mm tall (the rocker's requirement, §3), so it also
  accepts an **8 mm or 10 mm pouch** with no other change — the runtime
  upside of the height decision. Do **not** stack foam to fill the extra
  height; a pouch must never be compressed. One 20 × 20 × 1 mm PU square
  on the pocket floor is the only sanctioned anti-rattle shim.
- **Clear of the rocker**: the pocket's south rib face is at model y 15.1;
  the KCD11 body owns y ≤ 14.0.
- **Strain relief**: leads exit a 6 mm slot in the south rib (model x
  18–24) and S-bend around an offset stub rib — a two-wall labyrinth, so
  a yank loads printed ribs, not the pouch tabs. Wire route then runs
  west of the rocker body to the raceway and up to J3.
- **Raceway**: the 3.0 mm south gap is the vertical wire channel for both
  pairs, and since board commit d53fc70 it is **free along its whole
  length** — J3/J4 now sit back-to-back in the south lane with their
  mouths pointing *outward* (west and east), fully inboard, 0.55 mm clear
  of the board's south edge. Nothing hangs into the raceway any more.

### 8.2 Wire exits — the tightest clearance left in the case

Both plugs mate **sideways, over the board, inside the headroom band**
(board top 14.0 → lid inner face 19.1). Budget **~3 mm of bend radius at
each exit**, in that band:

| | mouth | plug ends | clear run before | then |
|---|---|---|---|---|
| J3 (cell) | west | board x 16.75 | 2.27 mm to C27 | turn south into the raceway — lands on the existing battery lead slot at model x 18–24, so no enclosure change |
| J4 (rocker) | east | board x 37.95 | 3.75 mm to the H4 lid-pillar Ø6.6 keep-out | the rocker pigtail climbs the raceway around board x 38–41 and turns west into the plug |

The plug bodies themselves are fitcheck occupants (§13) and pass with the
lid at 19.1. The **bends are not modelled** — a 24 AWG pair at r ≈ 2.5
fits the 3 mm budget on paper, but this is a first-fit check, not a CAD
result: dress both pairs, close the lid, and look for witness marks on
the lid's inner face before torquing anything.

### 8.1 Battery safety

- **No compression, no rattle**: pocket 0.4 mm oversize in every axis;
  the cell is located by ribs, never squeezed.
- **No fastener aimed at the cell**: all four screws run vertically
  through bosses *beside* the pocket. Screw heads are on the underside
  and their clearance bores pass nowhere near the pouch.
- **Thermal separation**: the charger is on the PCB top face, the far
  side of the board from the cell (< 1 W total; no vents needed).
- **Protected cell mandatory** — the board's charger has no
  over-discharge protection until rev H. Kit lists and the shop page must
  state it.
- **User-interaction surface**: rocker, USB-C, the collapse button and
  the five pips. The battery is internal and non-user-serviceable.

  > **Correction (2026-08-25).** "Non-user-serviceable" is false, and the
  > distinction matters legally. No cell is supplied with the product — the
  > owner sources and fits their own — so the case is **user-openable by
  > design** and cell fitting is an intended user action. That puts the
  > opening procedure, the cell specification and the polarity check into the
  > user manual as a GPSR deliverable, not a nicety. See
  > `docs/EU-COMPLIANCE.md` §4. The neighbouring "protected cell mandatory"
  > bullet's reference to "rev H" is also stale — rev B is where the
  > on-board over-discharge cut-off lands.

## 9. Aesthetics — the r6/r8 language, carried number-for-number

- **Body**: hifi stacked bevels with a **symmetric bottom** — 45° up from
  an inset-2.9 landing to a 0.26 mm step land at inset 2.2, then to full
  width at z 3.16; straight wall to 17.90; mirrored chamfer to the step
  land at 20.09–20.35; small top bevel to inset 2.9 at the face. All
  overhangs ≤ 45° in the documented print orientations.
- **The die plateau's form is untouched**: 19 × 19 × 0.9 chamfered, five
  **concave** quincunx dishes at ±3.9 and centre, Ø3.2 × 0.55. Since
  KYB-26 it is a separate bonded insert (§1), seated inside a 0.1 mm
  reveal over a shadow-gap moat — the hairline reads as the same seam
  family as the button cap's, and the shadow gap is what makes the joint
  look drawn rather than glued.
- **Type** (all measured, all in `case.scad` as constants): KYBOS
  Audiowide 3.791 / sp 1.06 at X 4.6067; QREG-2000 Audiowide 1.8955 /
  sp 1.20 at X 35.452 — cap exactly ½ KYBOS's — both on the shared
  baseline y 10.0; descriptor Michroma, justified from x 5.00; Greek
  ΑΝΕΡΡΙΦΘΩ ΚΥΒΟΣ in Jura 1.7 / sp 1.25 at X 47.040, baseline 50.81,
  right-keyed NE. **NW quadrant empty.** The whole blue band is the r6
  composition uniformly scaled by k = 0.78979 into x = 5 → 57.6, four
  millimetres clear of the button's west flank.
- **`desc_scale` — the ROUND 8 open decision, still open, both render**:
  `0.8293` (default, the owner's proportional value; strokes 0.08–0.12 mm,
  **below what a 0.4 mm nozzle resolves** — it will print as a ghost) or
  `1.0` with spacing re-solved to `0.950` (minimum printable, ~20 %
  oversize, visually minor). `desc_widen = 0.12` offsets the cut outward
  in both cases. **Decide on the first print plate**, not in CAD.
- **Cyan is policy, and depth is the selector**: 0.6 mm deboss floors
  print cyan (KYBOS, QREG-2000, descriptor), 0.25 mm floors print body-dark
  (Greek). Printing the lid face-on-bed, the floors land at 0.60 mm and
  0.25 mm of print height — one swap at 0.60 with **no swap-back**,
  because everything above it is inside the case (§1; the seam at 20.09
  puts the last visible exterior layer just under the swap, exactly as
  before — the pivot and the swap plane moved together by the plateau's
  0.9). The tub gets one swap for the horizon groove. **Two swaps for
  the product** — with one new rule: the lid must be **alone on its
  plate** for the swap. The die and the cap have visible 45° chamfers in
  print z 0–0.9, and everything above 0.60 on that plate prints cyan;
  they print body-black with the base.
- **Dark step reveal** (r6 recommendation, kept): the 0.26 mm land stays
  body-dark. Cyan there would draw a closed rectangle round the face and
  dilute the horizon, which is the single sanctioned line.
- **Horizon groove**: one 1.0 × 0.5 mm groove around all four walls at
  0.49 H = 10.14, floor cyan. 0.5 deep, not the concept's 0.7 — 0.7 in a
  1.2 mm antenna wall leaves 0.5 mm of plastic.
- **Birth Byte**: 32 × 18 × 0.4 recessed seat on the underside for the
  serial plate (`brand/kybos-birthbyte.svg`,
  `KYB-2000-NNNNN · BORN bbb·bbb·bbb`). The one sticker on the product.
- **CMF**: matte black body, Quantum Cyan floors, black cap. Amber/gold
  only where physically real — the copper shield and the brass inserts,
  both internal. No metallic filament anywhere (also an RF rule, §6.3).

## 10. Cost (per unit, rev A qty ~10)

| Item | Cost |
|---|---|
| Filament, ~27 g total (22.3 cm³ measured from the STLs; ~1 g of it cyan) | ≈ €0.70 |
| 4 × M2×18 A2 + 4 × M2 heat-set inserts | ≈ €0.60 |
| Copper tape + FoF cuts (§7.1) | ≈ €0.50 |
| KCD11 rocker | ≈ €0.40 |
| JST PHR-2 pre-crimped pigtail + heatshrink | ≈ €0.35 |
| 5 × 30 mm clear filament offcuts (light guides) | ≈ €0.00 |
| **Total added by the enclosure** | **≈ €2.55** |

## 11. Height accounting

20.7 mm, every millimetre argued: 1.6 floor + 10.8 bay + 1.6 PCB + 5.1
headroom + 1.6 lid. The bay is the expensive one and it is **not** the
cell's fault — a 6.0 mm cell needs 6.4. It is the KCD11's 8.8 mm body
plus the 3.16 mm bevel shoulder (§3). Ways to get the 4.4 mm back, in
order of how much design they cost: (a) delete the wall rocker and power
the unit from the collapse button's long-press → 16.3 mm; (b) printed
paddle over a carrier-mounted slide switch → 18.3 mm; (c) nothing else.
The case makes 20.7 *read* thinner the way it always did: bottom bevel,
step reveal, horizon line at 49 %.

## 12. Open questions

1. **Rocker height, owner sign-off**: 20.7 mm with the KCD11 at z 7.80
   (shipped), 22.4 mm with it centred on the band, or 18.0 mm with a
   different switch architecture (§3, §11).
2. **`desc_scale`**: 0.8293 proportional vs 1.0 printable — first print
   plate decides (§9).
3. **Wire-exit bends at first fit** (§8) — the tightest remaining
   clearance in the case, and the one thing here that no CAD gate can
   prove.
4. Collapse-button feel (PTS645SM43 under the preloaded cap) vs the
   dormant wall-carrier fallback (§6.7).
5. Guide brightness with the white NW/SE pips fed through the two longest
   runs — verify before committing to one white part number.

**Closed since the first port**: J3/J4 mating (board commit d53fc70
moved and rotated them — see §8; the mated plugs are now fitcheck
occupants and pass); JST-PH mated height (4.8, not 4.5 — §3, and it is
what took the case from 20.4 to 20.7).

Resolved by this port: antenna overhang measured from the routed board
(3.5 mm, §6.3); LED→pip mapping needs no firmware change (§6.5);
shield-aperture question ruled in favour of foil-spanned grooves (§6.5,
§7.2); face screws moved off the A-surface (§5); light-guide runs cut
from 25–30 mm to ≤ 14 mm.

## 13. Fit audit & regression gate

```sh
cd enclosure
OPENSCAD_FONT_PATH=../brand/fonts \
openscad -o /tmp/fit.stl -D 'part="fitcheck"' case.scad
```

`fitcheck` intersects **base ∪ lid ∪ die ∪ cap** with an occupant model
of everything real inside the case. **PASS = `Volumes: 1`** (only the
infinite volume; nothing is enclosed). Intended contact planes leave
zero-volume coincident sheets — the "may not be a valid 2-manifold"
warning that comes with them is expected. Any real collision reads
`Volumes: ≥ 2` and the exported STL shows exactly what and by how much.
**Run it after every edit to shells, occupants or board positions.**

Occupants, all taken from `schematics/qreg.kicad_pcb` F.Fab outlines
(board frame): U1 56.90–73.50 × 18.40–31.60 × 2.6; J2 −0.50–6.80 ×
22.53–31.47 × 3.3; **J3 body 18.75–26.35 + its west mated plug
16.75–18.75, J4 body 28.35–35.95 + its east mated plug 35.95–37.95, all
y 43.55–49.45 × 4.8** (board commit d53fc70 — the mated plugs are
modelled, they are what used to fail); J5 × 1.5; SW1/SW2 (41–47 × 4–10 / 11.2–17.2) × 4.3;
SW3 59.50–65.50 × 43.10–49.10 × **3.5 (case only — the plunger is a
designed 0.1 mm interference, §6.6)**; a 2.0 mm everything-else blanket
over the whole board **minus** the documented-bare zones (Ø6.6 at the
four mount holes, the two foam footprints, the five Ø4.6 LED sleeves
with their 1.5 mm north lean, and the SE notch); the cell at the full
bay height; the KCD11 body 13.2 × 8.8 × 14 deep from the exterior face.

**Findings from this audit (2026-08-09):**

1. **Board NW corner vs cavity fillet** — 0.44 mm³. *Fixed*: NW cavity
   corner squared locally; min corner-diagonal wall 1.06 mm, accepted.
2. **Battery south rib coincident with the rocker body face** — zero
   volume but zero clearance. *Fixed*: pocket moved 0.5 mm north.
3. **Light-guide breakout** (visual, not fitcheck): a vertical drop on
   the LED row punched through the die plateau's 45° chamfer. *Fixed*:
   the drop leans 1.5 mm north (§6.5).
4. Structural, from the same pass: the case height (§3), the underside
   screws (§5), the east wall thickness (§4/§6.3), and the J3/J4 plug
   direction (then §12 Q1, now closed by board commit d53fc70).

**Second pass (2026-08-09), after the board fix**: J3/J4 occupants
replaced with the new positions **including their mated plugs**, and
`head_h` corrected 4.8 → 5.1 for the real 4.8 mm JST height (§3). No new
collisions: the plugs land in the open headroom over the south lane, and
the nearest shell feature is the H4 clamp pillar, 4.25 mm east of J4's
plug. **PASS, `Volumes: 1`**, residual geometry entirely in the z = 12.40
plane (the boss-top ↔ board-underside contact). Both shells and the cap
render `Simple: yes`; STLs in `stl/`.

**Third pass (2026-08-21, the KYB-26 print audit)** — triggered by a
print bureau, who were right and the repo was wrong: the exported STLs
had never been measured against the "no supports" claim. Every facet of
every part was then measured directly (down-facing horizontal area by
height above part minimum, plus a census of sloped overhangs past 45°).
Findings, all fixed and re-measured on regenerated STLs:

1. **The one-piece lid could not print face-down**: 246 mm² of bed
   contact (the die plateau) against 3,073 mm² of face floating 0.9 mm
   above the bed — 79 % of the part unbridgeable. Fixed by the die split
   (§1). Re-measured: the lid now beds on **3,271 mm²** (the face minus
   its designed recesses); the largest remaining down-face is an 89 mm²
   set of deboss floors bridging 1–1.5 mm strokes at 0.60 mm of print
   height. (The third pass claimed "zero sloped facets past 45°" —
   overstated: the r8 top bevel, ins 2.2 → 2.9 over 0.35, is a 63°
   surface around the whole face perimeter, ~190 mm² in the first
   0.35 mm of the face-down print. Per-layer step 0.30 mm at 0.15
   layers; prints unsupported with slight edge softness. Locked r8
   exterior — accepted, and present in every export since r8.)
2. **Cap retention flange**: 32 mm² up-stop face floating flat at
   2.50 mm of print height. Fixed with the 45° back-taper and matching
   bore flare (§6.6). Re-measured: gone; worst residue is 47.8° on the
   taper's corner arcs (radius mismatch, mm²-scale, accepted).
3. **Cap collar** — functional, found while fixing 2: a solid collar
   face would hold the plunger 0.45 mm depressed, switch permanently
   actuated. Fixed with the Ø4.4 passage (§6.6).
4. **Tub cavity ramp**: documented 45°, measured **60–64°** over
   ~450 mm² at the rim — sag risk exactly where the lid plug seats, and
   bait for a bureau's auto-support filling the tub. Fixed: the ramp is
   a true 45° starting at z 16.09, terminating in the 0.4 mm rim land
   (§5); the hull's oversized plan-corner radius keeps even the corner
   diagonals under 45° (fourth pass — the first fix left them at ~48°).
   Re-measured: 46–55° census on the whole tub is 4.8 mm², all of it
   the r8 bottom bevel's plan corners in the first 0.5 mm. Nearest
   occupants, the J3/J4 mated plug tops, clear the ramp plane by
   2.15 mm.
5. **Light-guide slot depth**, introduced by the first cut of the die
   split: 1.60 mm over a Ø1.75 filament. Fixed with the 0.15 mm die
   underside relief (§6.5).

Bridges that are *supposed* to be there, measured and accepted: the
Birth Byte seat roof (576 mm² at Z+0.40, an 18 mm two-side bridge, hidden
under the plate), the rocker roof (27 mm² over 13.7 mm), the horizon
groove roof (124 mm² × 0.5 mm deep), the finger and pip dish domes
(18–21 mm² each, shallow spherical closures over their own recesses),
the die-moat roof ring (41 mm², a 0.6 mm bridge over the 0.2 mm shadow
gap), the cap flange's 0.6 mm cantilever ring (25 mm², §6.6), and the
pillars' 0.2 mm micro-bridges where they stand across the foil guide
trench (~14 mm²). The USB opening has no flat roof at all — its 1.4 mm
chamfer swallows it. **PASS, `Volumes: 1`, die included in the union.**

**Fourth pass (2026-08-21, bureau feedback on the first article)** —
three findings from real slicing and print, all in the tub-rim /
thin-feature class, plus two regressions caught in adversarial review
of the third pass:

1. **Tub rim orphan bead** (bureau, on a real slicer): rim terminated
   its taper at 1.0 mm = 2 perimeters + a detached 0.2 mm gap-fill bead
   at the free edge. Fixed: rim_t 1.2 (3 perimeters) + the 0.4 mm
   vertical land (§5). Same rule then applied everywhere a thin free
   edge existed: guide sleeve OD 4.6 → 4.0 (wall 0.8), collar ring
   Ø5.6 → Ø6.0 over Ø4.4 (wall 0.8).
2. **NW corner notch** (found while re-slicing the rim): the NW
   cavity-corner relief cube ran to the seam and breached the exterior
   top bevel above z 19.1 — an open notch in the visible NW corner,
   present in every rev A export including the first article. Fixed:
   relief capped at z 16.1 (blanket top 16.0 + 0.1).
3. **Floating pillar bases** (bureau: "zonas flotantes"): the NW/SW/NE
   clamp pillars and both shield pillars overhang the lid plug's
   footprint by 1.0–2.1 mm; face-down those overhangs are crescents
   floating 1.0–1.6 mm over the body or bed. Fixed: two 45° half-space
   chamfers trim every pillar to its supported footprint
   (`pillar_trims`); pad faces and insert bores untouched. The
   sleeve-over-slot crossings got the same treatment: a 45° cone-swept
   arch (`guide_arches`) under every groove run replaces the 2.0 mm
   bridges whose sag would have intruded into the filament slots, and
   doubles as a lead-in chamfer at the groove mouths.
4. **Regression: the first KYB-26 bore flare deleted the cap's
   up-stop** (12.0 flare vs 11.6 flange — §6.6). Fixed with the 10.8
   flare and the 0.4 landing annulus, verified by interference sweep.
5. **Non-manifold seam in the die** (hole ≡ slot end-cap at Ø2.0).
   Fixed: light hole Ø1.8. All five STLs now pass an exact
   edge-manifold census except one knife-edge tangency line per
   north-trimmed pillar where the trim plane hinges on the inner face
   (2 edges in the lid — zero-volume, slicer-invisible, accepted).

Total printed volume ~22.3 cm³; the plate stays 159 × 118.5 mm.

**Fifth pass (2026-08-25, the first REAL fit test — a printed tub and the
actual board, in the owner's hands).** Four findings; the two that matter
were invisible to every gate the repo had, because `fitcheck` is a
*collision* test on the *seated* position — it never measures a clearance
and never simulates an insertion path. Full log: `archive/enclosure/FIT-TEST.md`.

1. **The board could not be put into the tub. At all.** The mouth,
   `ext_2d(ins_land + rim_t)`, was 69.8 mm against a 70.0 mm board and a
   73.5 mm board+module span. Tuck-and-drop needs lateral travel ≥ the
   2.2 mm ledge step; the cavity offers 0.70 mm. Root cause is
   architectural: the r8 top bevel insets the exterior 2.2 mm at the seam,
   so the cavity must neck back to 3.4 to leave any rim — and that neck is
   the mouth. **Fixed: `ins_land` 2.2 → 1.1** (mouth 72.0), with
   `bev_lo_1 = ins_top - ins_land` and `bev_hi = (H - z_seam) + ins_land`
   so both bevels stay 45°, and the r8 step land retired (`land_h` 0) to
   give the lid's edge bevel the full 0.61 mm. Chosen over widening W
   because `ins_top` — and therefore the face canvas and the entire r8
   type lockup — is untouched, and because `band_lo = ins_top + bev_lo_2`
   is *invariant* in `ins_land`, so the horizon groove, rocker cutout, USB
   opening and the print brief's colour-swap heights do not move. **Cost:
   the lid's face-down edge bevel goes from 0.30 to 0.44 mm per 0.15
   layer.** `ins_land` 1.6 gives 0.32 and trades ~0.5 mm of mouth back.
   The owner had independently proposed widening the case early on and was
   talked out of it on a wrong reading of the severity; that was our error,
   not his.
2. **A 0.36 mm hole through the west and east walls**, z 1.60–1.96, full
   length — found by the owner seeing daylight through the tub. The cavity
   is a straight prism from `floor_t` 1.60, but the bottom bevel has not
   finished flaring there: exterior east face x 75.040 vs cavity 75.400.
   Not a thin wall — an absent one. North/south (2.0 mm) never breach,
   which is exactly why light showed on two sides. **Fixed:** `cav_clamp()`
   holds the cavity `wall_min` 1.2 off the exterior skin.
3. **Module overhang clearance was 0.4 mm** — module east face x 75.0 vs
   cavity 75.4, the tightest gap in the case, and about 0.2 mm after FDM
   shrink. **Fixed:** `mod_relief`, a local 0.4 mm pocket in the east
   wall's inner face over the module's y span only (wall 1.2 → 0.8 there =
   exactly 2 perimeters, closed window, clear of the horizon groove).
4. **Assembly sequence, previously unspecified** (§8.2 said outright that
   the wire bends were not modelled): the board cannot go in vertically
   even now. South pigtails into the raceway first, board tilted, then
   rotate flat. Documented in the print brief.

**Gate after all three geometry fixes: `Volumes: 1`, PASS.** Exported
meshes re-measured: tub mouth inner face 74.30 (was 73.20), tub outer face
at the seam 75.50, rim exactly 1.20; lid widest 75.50 — flush seam. The
lid's bbox widens with the seam, so the four-up plate goes 159 × 118.5 →
**160.1 × 119.5 mm** (unchanged advice: still one plate, still fits).

**Recommended before rev B:** a minimum-*clearance* gate. Dilate the
occupants ~0.3 mm and re-intersect, so the script can catch findings 1–3
instead of the owner's fingers.

### 13.1 Datasheet sources

KCD11 perforate 13.5 ±0.5 × 9 ±0.5 and 4.8 mm terminals: Finglai
KCD1-11-2P; bezel 15 × 10.5, overall 19 ±0.2: Jameco RS-001G drawing;
panel range 1–3 mm is multi-source consensus — **snap-fit the switch into
the first printed base before printing more**. PTS645Sx43 geometry (6 × 6,
3.5 case, 4.3 plunger, 0.25 travel, 320 gf) from the footprint the board
uses (`Button_Switch_SMD:SW_SPST_PTS645Sx43SMTR92`) plus the CUI/C&K
datasheet family. Board positions are read directly out of
`schematics/qreg.kicad_pcb`, not retyped.
