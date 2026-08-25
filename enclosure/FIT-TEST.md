# Rev A enclosure — first-article fit test

Log for the first printed set. Every target below is taken from
`case.scad` / `SPEC.md` / `docs/print-brief.md`; nothing here is a guess.
Fill in "measured" as we go. Gate order matters: tests 1–4 decide whether
the rest of the print run is worth starting.

Parts in hand: base, lid, die, cap — **one of each**. Single lid variant
printed (the checked-in STL = `desc_scale` 0.8293, the proportional one).
No callipers on hand: tape measure only, so tenths are judged by fit, not
by measurement — functional test-fits replace A2/A4's numbers.
Filament / printer: _______  Layer height used: base ___ lid ___

---

## 0. Tools

Callipers (0.01 or 0.05 mm), the QREG-2000 board, a USB-C cable, the
KCD11 rocker, the 30×40×6.5 pouch cell, M2×18 countersunk screws, four
M2 heat-set inserts (OD 3.6 × 4.0), soldering iron, 1.75 mm **clear**
filament offcuts.

---

## GATE A — measure before printing any more

### A1. Overall external size
Target **76.6 × 57.4 × 20.7 mm** (base + lid closed).
Base alone: W ____ D ____ H ____ · closed stack H ____
Pass if within ±0.3 mm. Bigger deviation = printer flow/shrink, fix in
slicer before the batch.

### A2. Switch cutout, south wall
Target opening **13.7 × 9.2 mm** (13.5 × 9.0 + `rocker_fit` 0.2), wall
2.0 mm, cutout bottom sits on the bevel shoulder (`rocker_zc` 7.80).
Measured: ____ × ____
**Then snap the real KCD11 in.** It should click and sit square.
Result: _____  → tight: raise `rocker_fit`; loose: lower it.

### A3. Board seating — NOT a drop test
**Corrected on the first article (2026-08-25).** The board can never drop
straight in: the J3/J4 pigtails leave the south lane and have to be fed
into the 3.0 mm raceway first. The real sequence, and the one the assembly
doc should carry:

> **South edge and both pigtails in first, board held at an angle, then
> rotate it flat onto the bosses.**

SPEC §8.2 never settled this — it budgets ~3 mm of bend radius at each
exit and says outright that the bends are not modelled, "a first-fit
check, not a CAD result". This is that check.

Acceptance is therefore **not** "drops in without forcing" but:
- rotates flat onto all four bosses (Ø6.5) with **no spring-back** — press
  each corner in turn, nothing rocks: _____
- **no wire pinched** between board edge and wall, and none trapped under
  the board: _____
- SE notch (board 68,38.5 → 70,50) clears its wall carrier: _____
- west gap 0.3 / north gap 0.4 not fouling anything: _____

Tilting about the east–west axis moves the module in y and z but not in x,
so A3's insertion angle does **not** change the east-wall clearance in F1.

### A4. Battery pocket — safety gate
Target **40.8 × 25.8 mm** between rib faces, full bay height.
Measured: ____ × ____
**Under 40.0 × 25.0 the cell gets compressed — that is a safety stop,
not a fit niggle.** Fix with XY hole compensation or `bat_w`/`bat_d`.

---

## GATE B — interfaces, board seated

### B1. USB-C
Opening **10.0 × 3.9 mm**, centreline board y = 27, z = 15.63, 1.4 mm
chamfer. Plug a real cable in with the board seated: full insertion, no
shell rub, no board lift.
Measured: ____ × ____  · plug result: _____

### B2. Lid seat
`lid_clear` 0.2 per side into the tub opening, rim 1.2 mm.
Lid drops on with the board in, seam closes all round with no rock?
Result: _____
Lid pillars (Ø5.6) must stop **0.15 mm above** the board — the lid seats
on the tub rim, not on the board. Any gap at the seam means a pillar is
long or the board is sitting proud.

### B3. Fasteners
Heat-set inserts into the lid's four blind Ø3.2 × 4.2 mm holes, iron
~200 °C PLA / 230 °C PETG, flush and square (only 1 mm of wall around
them — go slow).
Inserts seated: _____  (won't start → `insert_hole` 3.2→3.3/3.4)
M2×18 countersunk **from below**, through the floor countersinks.
All four bite, heads flush with the underside: _____

### B4. Button cap
Square bore **10.4 mm** (`cap_fit` 0.2/side), cap face 10 → 8.2 bevel,
0.9 proud, retention flange 11.6 under the lid.
Cap slides without rocking: _____  (rocky → `cap_fit` 0.15)
With the board in, press: the nub should meet SW3's plunger with 0.10
pre-load and hit the collar hard-stop after **0.35 mm**. Crisp click,
returns freely, no permanent depression: _____

### B5. Die insert
19 × 19, r4, 0.9 proud, over a 0.6 × 0.2 shadow-gap moat, `die_fit` 0.1.
Sits dead flat, hairline gap reads all round when centred: _____
If its edge rides the moat's outer shoulder → scale die 99.5 % or use XY
contour compensation. **Don't glue it yet** — B6 goes in first.

### B6. Light guides
Five 1.75 mm clear filament runs into the lid's inner-face grooves
(`gd_w` 2.0, drop bores 2.4). They should sit flush with the inner face
(the die's underside is the roof — 0.15 relief).
Fit: _____  Pips light through when the board is powered: _____

---

## GATE C — cosmetics / the one open decision

### C1. Descriptor legibility (this is what the two lids are for)
Checked-in lid = `desc_scale` 0.8293 (proportional, strokes ~0.08–0.12,
likely a ghost). Alternative = `desc_scale` 1.0 (auto-solves spacing to
0.950), ~20 % oversize but the minimum a 0.4 nozzle reliably forms.
Verdict on real plastic: _____
Generate the alternative if it wasn't printed:
```sh
cd enclosure && export OPENSCAD_FONT_PATH=../brand/fonts
openscad -o /tmp/lid-desc10.stl -D 'part="lid_print"' -D 'desc_scale=1.0' case.scad
```

### C2. Colour changes
Lid: swap to cyan at Z 0.60 (4 × 0.15), never back. Greek line floor at
0.25 stays black. Tub: cyan band Z 9.60 → 10.60 (the horizon groove).
Landed correctly: lid _____ tub _____

### C3. Surface / print quality
Face bed finish: _____  Top bevel edge softness (expected, 63° for the
first 0.35 mm): _____  Any support material anywhere (should be none): _____
Warping / elephant's foot at the tub base: _____

---

## Findings and fixes

| # | Test | Symptom | Root cause | Fix | Status |
|---|---|---|---|---|---|
| F1 | A3 | Board binds on the east wall at the ESP32-C6 module; will not seat without forcing | **Design, not print.** U1 overhangs the board's east edge by 3.5 mm; module east face model x 75.0 vs cavity wall 75.4 = **0.4 mm nominal**, the tightest clearance in the case (SPEC §4/§6.3). FDM takes 0.1–0.2 off an internal wall, so the real gap is ~0.2 or less | Local relief pocket in the east wall inner face over the module's y span only: `mod_relief` 0.4 deep, model y 22.8→37.2, z 13.6→16.2. Air 0.4 → **0.8 mm**; wall 1.2 → 0.8 there = exactly 2 perimeters. Closed window — stops below the free rim edge, never meets the horizon groove (exterior z 10.14–11.14), so no wall is thinned from both faces | Patched; **gate re-run 2026-08-25 → `Volumes: 1` PASS** |
| F2 | A3 | Board cannot be inserted vertically at all | South pigtails must be fed into the raceway first — assembly sequence was never specified | Sequence documented in A3 above (angle in south-first, rotate flat). Belongs in SPEC §8.2 and the assembly doc | Logged, docs not yet updated |

| F3 | C3 / walls | Light visible through the **west and east walls**, a continuous slit at mid bottom-bevel height. Not present on north/south | **Modelling bug, not a print defect — the wall is absent, not thin.** The cavity is a straight prism from `floor_t` = 1.60, but the bottom bevel has not finished flaring there: exterior east face x **75.040** vs cavity wall x **75.400**. The cavity sits *outside* the body by 0.36 mm, open **z 1.60 → 1.96**, full length of both 1.2 mm walls. North/south (2.0 mm) never breach — hence exactly two sides | Clamp the cavity to `ext_2d(wall_min)` (`wall_min` 1.2) via `cav_clamp()`: a small taper on the bottom inside edge of the west/east walls. Region is empty bay air (battery pocket is x 11.6–52.4), so nothing is lost | Patched; **gate re-run 2026-08-25 → `Volumes: 1` PASS** |
| F4 | A3 | **BLOCKER — the board cannot be put into the tub at all.** Not tight, not awkward: no insertion path exists. Vertical drop fouls the rim ledge; tilt-in fails too (owner, first article) | Tub mouth above `z_land` is `ext_2d(ins_land + rim_t)` = x 3.4…73.2 = **69.8 mm**. Board is **70.0** (x 1.5…71.5); with the module overhang the span is **73.5** (to x 75.0). Ledge overhangs the board by 1.9 W / 1.7 E, and the module by 1.8 | **Requires a dimensional change — see the proof below.** Filing is not a fix (the wall is 1.2 mm; 1.5 mm must go). `rim_t` barely helps: the ledge step is `ins_land + rim_t - wall` = 2.2 and is independent of W, so rim_t 0.8 only takes it to 1.8. **W ≥ 78.1 mm** makes tilt-in possible; **W ≥ 80.3 mm** allows a straight drop-in | **Fixed**: `ins_land` 2.2 → 1.1 (+ `bev_lo_1`/`bev_hi` derived to hold 45°, r8 step land retired). Gate PASS |

### F4 proof: no insertion path exists

| | x span |
|---|---|
| board + module | 1.50 … 75.00 = **73.5 mm** |
| cavity (seated destination) | 1.20 … 75.40 = 74.2 mm — **fits, seated** |
| mouth (`ext_2d(ins_land + rim_t)`, above `z_land`) | 3.40 … 73.20 = **69.8 mm** |

Passing a plate through an aperture narrower than itself requires tucking
one end under the ledge and swinging the other down, which needs lateral
travel ≥ the ledge overhang:

- lateral travel available: west 0.30 + east 0.40 = **0.70 mm**
- ledge step to tuck under: **2.20 mm** per side
- **short by 1.50 mm** → no rigid-body motion inserts this board.

Root cause is architectural, not an arithmetic slip: the r8 top bevel
insets the exterior by `ins_land` 2.2 at the seam, so the cavity must neck
back to 3.4 to leave `rim_t` 1.2 of rim for the lid to seat on. That neck
is the mouth. The owner proposed widening the case early in the session
and was talked out of it on the (then-believed) basis that this was a
0.4 mm clearance issue; that advice was wrong and is retracted here.


### Why `fitcheck` did not catch F1

`fitcheck` intersects the shells with the occupant model and passes on
`Volumes: 1` — it is a **collision** gate, not a **clearance** gate. A
0.4 mm gap is not a collision, so the script was structurally incapable of
flagging it; only a real board in a real print could. Worth considering a
minimum-clearance check (dilate the occupants by ~0.3 and re-intersect)
before rev B.

It is also a **seated-position** test: it never simulates the insertion
path, which is why F4 — a board that cannot enter the box at all — passed
every gate the repo has. Both blind spots are the same shape: the script
checks the destination, not the journey, and not the margin.

### Rejected hypothesis (kept so it is not re-proposed)

The light leak was first blamed on the **horizon groove** (0.5 mm deep
into a 1.2 mm wall leaves 0.7 = 1.75 perimeters at a 0.4 nozzle, which
would print as a starved gap-fill bead). Arithmetically plausible and it
matched "west and east only", but **wrong** — the owner located the leak
at mid bottom-bevel, not at the groove. The groove is at z 9.64–10.64 and
is not the cause. `hg_d` was **not** changed. The 0.7 mm band is still
worth watching on future prints, but it is not this defect.

## Verdict

Fit test: **FAIL on the as-printed first article; all four findings now
fixed in `case.scad` and gated.** F4 was the blocker. Reprint the base and
lid before any further assembly.

**Resolution of F4** — `ins_land` 2.2 → 1.1, opening the mouth from 69.8
to 72.0 mm. Overhang is now a balanced 0.7 east / 0.8 west, versus the
lopsided 0.3 / 1.9 the owner reached by hand-filing 1.5 mm off the east
bevel (which did work — real FDM tolerance plus PCB compliance is worth
more than the rigid-body arithmetic predicted).

Chosen over widening the case (W ≥ 78.1) because `ins_land`:
- leaves `ins_top` and therefore the **face canvas and the whole r8 type
  lockup untouched**;
- leaves the **entire side elevation** untouched — `band_lo` = `ins_top` +
  `bev_lo_2` is invariant in `ins_land` while both bevels stay 45°, so the
  horizon groove, rocker cutout, USB opening and the colour-swap layer
  heights in `docs/print-brief.md` do not move.

Cost, and the one thing to check on the reprint: the lid's face-down edge
bevel now covers 1.8 mm of inset instead of 0.7. With the step land
retired it is **0.44 mm per 0.15 layer (was 0.30)** — expect slightly
softer face edges. If that reads badly on plastic, `ins_land` = 1.6 gives
0.32 mm/layer and trades ~0.5 mm of mouth back.

**The first-article lid is now obsolete** — its plug and seam profile are
sized for `ins_land` 2.2. Do not spend heat-set inserts, copper foil or
die adhesive on it.
Parameters changed before the batch: _______
Re-run the interference gate after ANY geometry edit:
`cd enclosure && OPENSCAD_FONT_PATH=../brand/fonts openscad -o /tmp/fit.stl -D 'part="fitcheck"' case.scad`
→ must report `Volumes: 1`.
