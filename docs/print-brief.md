# Kybos QREG-2000 — enclosure print brief

For a Bambu Lab printer, Bambu Studio (or Orca). Everything here is FDM,
no resin, no exotic filament.

Three printed parts make one unit. All three print **without supports**.

## Files and quantities

STLs live in `enclosure/stl/`.

| File | What it is | Per unit | For 5 |
|---|---|---|---|
| `qreg2000-base.stl` | the tub — floor, walls, battery bay, USB and switch cutouts | 1 | 5 |
| `qreg2000-lid.stl` | the top — the visible face with all the graphics. **Already flipped for printing** | 1 | 5 |
| `qreg2000-cap.stl` | the small square button cap. **Also already flipped** | 1 | 5 |
| `qreg2000-plate.stl` | all three arranged on one 159 × 118.5 mm plate | one complete unit per print | — |

`plate` isn't a fourth part — it's the other three already positioned, for
running one whole unit at a time. To batch (five bases at once), use the
individual files.

Roughly **27 g and 2.5 h per unit**, so about 150 g of black plus 5 g of
cyan for the whole run.

## Filament

- **Body: matte black PLA or PETG.** Matte is intended — gloss fights the
  bevelled edges.
- **Second colour: cyan**, around `#4FC3E0`. Any cyan or sky blue is close
  enough. About 1 g per unit.

**The cyan is optional.** Printed all in black, the design still works:
the wordmark, product name, descriptor and the groove around the walls
are physically recessed, so they read as black-on-black relief, which
looks rather good in raking light. The colour is the intended finish, not
a functional requirement — nothing about fit or assembly depends on it.

## The colour changes

The lid prints **face-down**, so **depth selects colour**. Recesses cut
0.60 mm into the face have their floors at 1.50 mm of print height;
recesses cut 0.25 mm have theirs at 1.15 mm. Two tiers, one filament
change.

**With an AMS**, this is just a filament assignment by height — no pauses
needed. **Without one**, use Bambu Studio's layer slider: right-click at
the target height and add a colour change (`M600`).

- **Lid — one change, no change back.** Change to cyan at **Z = 1.50 mm**
  (layer 10 at 0.15 mm layer height). Everything before stays black: the
  die plateau, the five pip dishes, the face skin, the Greek line's
  floor at 1.15. Everything after is cyan — the wordmark and descriptor
  floors, and then the rest of the lid, which is inside the case where
  nobody sees it. **The visible exterior ends one layer after the change,
  so don't move the seam and don't swap back.**
- **Tub — one cyan band.** Change to cyan at **Z = 9.50 mm**, back to
  black at **Z = 10.50 mm**. That band is the groove running around all
  four walls.
- **Cap** — single colour, black.

## Settings

| | Base + cap | Lid |
|---|---|---|
| Nozzle | 0.4 mm | 0.4 mm |
| Layer height | 0.2 mm | **0.15 mm** |
| Walls | 3 | 3 |
| Infill | 25 % | 25 % |
| Supports | none | none |

The lid needs 0.15 mm for two reasons: the colour change has to land
exactly on 1.50 mm (10 × 0.15), and the fine text prefers it. At 0.2 mm
the change would fall mid-layer at 7.5.

## Orientation — the one that matters

- **Base**: as exported, bottom face down.
- **Lid**: as exported. The STL is **already flipped so the graphics face
  lands on the plate.** Don't re-orient it — printing the lid the other
  way up puts the entire visible surface on supports and ruins it.
- **Cap**: as exported.

All overhangs are 45° or shallower in these orientations. The switch
opening, the USB opening and the pip dishes all bridge; stock settings
cope.

## Please print two lids on the first plate

There's a line of small text under the wordmark whose stroke width sits
right at the edge of what a 0.4 mm nozzle can form. The model has two
candidate sizes and the choice is meant to be made by looking at real
plastic:

- the checked-in `qreg2000-lid.stl` is the proportionally correct size —
  strokes around 0.08–0.12 mm, likely to print as a ghost;
- the alternative is about 20 % larger, the minimum that reliably prints,
  and visually a minor difference.

To generate the second one you need OpenSCAD:

```sh
cd enclosure
export OPENSCAD_FONT_PATH=../brand/fonts
openscad -o /tmp/lid-desc10.stl -D 'part="lid_print"' -D 'desc_scale=1.0' case.scad
```

One of each on the first plate settles it.

## Measure these on the first part

Printed internal pockets usually come out 0.1–0.2 mm undersize, and this
design spends its clearances in tenths.

1. **Battery pocket in the base** — should be **40.4 × 25.4 mm**. Under
   40.0 × 25.0 and the cell gets compressed, which is a safety problem
   rather than a fit problem. Fix with XY hole compensation in the
   slicer, or by adjusting `bat_w` / `bat_d` in `case.scad`.
2. **Switch cutout in the south wall** — should be **13.7 × 9.2 mm**. Try
   snapping the real switch in **before printing the other four bases**.
   The wall is 2.0 mm and the switch's snap range is 1–3 mm, so it should
   click and sit square. Tight → increase `rocker_fit` (default 0.2);
   loose → decrease it.
3. **Overall**: the finished case should be **76.6 × 57.4 × 20.7 mm**, and
   the circuit board (70 × 50 mm) should drop onto its four internal
   posts without forcing — the gap on one side is only 0.3 mm.

## Afterwards (not the printer's job, but the holes are)

The **lid** has four posts with blind **Ø3.2 mm holes, 4.2 mm deep**, for
**M2 brass heat-set inserts, OD 3.6 × 4.0 mm long**. They go in with a
soldering iron at about 200 °C for PLA or 230 °C for PETG, pushed until
flush and kept square — the post is only Ø5.6 mm around a Ø3.6 insert,
so there isn't much wall to forgive a crooked one. **The tub gets no
inserts.** If they won't start, the model parameter is `insert_hole`
(default 3.2); different brands want 3.2–3.4.

## If anything gets edited

After any geometry change, the repo has an interference check that must
still pass:

```sh
cd enclosure && OPENSCAD_FONT_PATH=../brand/fonts \
  openscad -o /tmp/fit.stl -D 'part="fitcheck"' case.scad
```

The render stats must say `Volumes: 1` — that means nothing collides.

Tuning parameters live at the top of `case.scad`. `cap_fit` (0.2) tightens
the button cap if it rocks. **Leave `H` and `head_h` alone** — the whole
side elevation is derived from them.
