> # ⛔ SUPERSEDED — THIS IS A **REV A** DOCUMENT. DO NOT PRINT FROM IT.
>
> The live document is **[`docs/print-profile.md`](../../docs/print-profile.md)**.
> This file is kept only as the record, next to `archive/enclosure/SPEC-revA.md`.
>
> It is not merely out of date; **following it damages the product.** Rev A
> was a 76 × 57 × 20.7 mm case with a lid and a tub. Rev B is 107.4 × 79.4 ×
> 24.60, split on the board plane into a base and a top shell. Specifically:
>
> - **"one change, no change back"** — the single most dangerous line here.
>   True of rev A's lid, **false for rev B's top shell**, whose deck stack
>   occupies print Z 0 → 6.30 and whose *entire* visible exterior lies below
>   print Z 12.30. Followed literally it prints 5.7 mm of visible deck, and
>   then the whole side wall, in cyan. `SPEC.md` §9 #36.
> - **The layer height** is 0.10 mm, not 0.15. `print-profile.md` §1 has the
>   arithmetic, and it is not a preference: three absolute swap heights and
>   the seam plane have to land on layer boundaries, and **0.15 already
>   misses the base's 0.40** — this document's own settings table has never
>   been printable as written. `SPEC.md` §9 #37.
> - **The swap heights** are 0.40 / 0.60 / 0.70 / 0.80 / 11.70, not 0.60 and
>   9.60 / 10.60. The horizon moved to the seam and became physical (§7.4).
> - **The files do not exist.** `qreg2000-lid.stl` and `qreg2000-plate.stl`
>   are gone; rev B exports `base`, `top`, `die`, `cap`, `tile`, `gauge`,
>   and a unit is **four plates**, not one.
> - **The dimensions** ("76.6 × 57.4 × 20.7", the 40.8 × 25.8 battery
>   pocket, the 13.7 × 9.2 switch cutout, `rocker_fit = 0.2`) are all rev A.
>   `rocker_fit = 0.2` in particular is over the RS601HL's datasheet maximum
>   — `SPEC.md` §9 #8.
> - **The material** is PETG. Not "PLA or PETG". `print-profile.md` §3.
> - **The bevel warning** ("steeper than 45° for its first 0.61 mm") is rev
>   A's bevel stack. Every rev B facet is exactly 45°.

---

# Kybos QREG-2000 — enclosure print brief (rev A, superseded)

For a Bambu Lab printer, Bambu Studio (or Orca). Everything here is FDM,
no resin, no exotic filament.

Four printed parts make one unit. All four print **without supports** in
the exported orientations — verified against the actual STL geometry,
facet by facet, not assumed.

## Files and quantities

STLs live in `enclosure/stl/`.

| File | What it is | Per unit | For 5 |
|---|---|---|---|
| `qreg2000-base.stl` | the tub — floor, walls, battery bay, USB and switch cutouts | 1 | 5 |
| `qreg2000-lid.stl` | the top — the visible face with all the graphics. **Already flipped for printing** | 1 | 5 |
| `qreg2000-die.stl` | the small 19 × 19 mm dice plateau — a separate insert we glue onto the lid afterwards. **Also already flipped** | 1 | 5 |
| `qreg2000-cap.stl` | the small square button cap. **Also already flipped** | 1 | 5 |
| `qreg2000-plate.stl` | all four arranged on one 160.1 × 119.5 mm plate | one complete unit per print | — |

`plate` isn't a fifth part — it's the other four already positioned, for
running one whole unit at a time (single colour only — see below). To
batch (five bases at once), use the individual files.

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

The lid prints **face-down, flat on the plate**, so **depth selects
colour**. Recesses cut 0.60 mm into the face have their floors at
0.60 mm of print height; recesses cut 0.25 mm have theirs at 0.25 mm.
Two tiers, one filament change.

**With an AMS**, this is just a filament assignment by height — no pauses
needed. **Without one**, use Bambu Studio's layer slider: right-click at
the target height and add a colour change (`M600`).

- **Lid — one change, no change back, and the lid must be ALONE on its
  plate.** Change to cyan at **Z = 0.60 mm** (after 4 layers at 0.15 mm
  layer height). Everything before stays black: the face skin and the
  Greek line's floor at 0.25. Everything after is cyan — the wordmark
  and descriptor floors, and then the rest of the lid, which is inside
  the case where nobody sees it. **The visible exterior ends at the
  change layer, so don't move the seam and don't swap back.** The die
  and the cap must not share this plate: their visible bevelled edges
  occupy the first 0.9 mm of print height and would come out
  two-coloured.
- **Tub — one cyan band.** Change to cyan at **Z = 9.60 mm**, back to
  black at **Z = 10.60 mm**. That band is the groove running around all
  four walls.
- **Die and cap** — single colour, black.

## Settings

| | Base + cap | Lid + die |
|---|---|---|
| Nozzle | 0.4 mm | 0.4 mm |
| Layer height | 0.2 mm | **0.15 mm** |
| Walls | 3 | 3 |
| Infill | 25 % | 25 % |
| Supports | none | none |

The lid needs 0.15 mm for two reasons: the colour change has to land
exactly on 0.60 mm (4 × 0.15), and the fine text prefers it. At 0.2 mm
the change would fall mid-layer at 3. The die shares the lid's 0.15 mm —
a functional 0.15 mm step in its glue face is exactly one layer — but
never the lid's colour plate (see above).

## Orientation — the one that matters

- **Base**: as exported, bottom face down.
- **Lid**: as exported. The STL is **already flipped so the graphics face
  lands flat on the plate** — the visible surface takes the bed finish.
  Don't re-orient it: any other way up puts supports on that surface and
  ruins it.
- **Die**: as exported, dish face down — same logic as the lid.
- **Cap**: as exported.

Overhangs are 45° or shallower in these orientations, with two known,
deliberate exceptions that print fine without supports: the lid's
outermost edge bevel is steeper than 45° for its first 0.61 mm (a
**0.44 mm per-layer step** at 0.15 — expect some edge softness there; it
is the design's profile, widened from 0.35/0.30 when `ins_land` dropped
to 1.1 to let the board into the tub at all, see `archive/enclosure/FIT-TEST.md`), and the button cap has a small internal
overhanging ring under its flange (hidden inside the case). The switch
opening, a shallow pocket under the base's floor, the recessed text
floors on the lid and the small dish domes all bridge over their own
recesses; stock settings cope. The USB opening needs nothing — its
chamfer self-supports. **Keep supports OFF for all four parts** — every
remaining overhang is designed to print unsupported, and auto-supports
would fill the tub and the light-guide slots with material that is very
hard to remove.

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

1. **Battery pocket in the base** — should be **40.8 × 25.8 mm**
   (measured between the rib faces on the STL). Under 40.0 × 25.0 and
   the cell gets compressed, which is a safety problem rather than a
   fit problem. Fix with XY hole compensation in the
   slicer, or by adjusting `bat_w` / `bat_d` in `case.scad`.
2. **Switch cutout in the south wall** — should be **13.7 × 9.2 mm**. Try
   snapping the real switch in **before printing the other four bases**.
   The wall is 2.0 mm and the switch's snap range is 1–3 mm, so it should
   click and sit square. Tight → increase `rocker_fit` (default 0.2);
   loose → decrease it.
3. **Overall**: the finished case should be **76.6 × 57.4 × 20.7 mm**.
4. **The board goes in at an angle, not straight down.** Feed the J3/J4
   pigtails into the south raceway first, hold the board tilted, then
   rotate it flat onto its four posts — no spring-back, no wire pinched.
   (On the first article the board could not be got in at all; fixed, but
   the mouth is still only 1.5 mm wider than the board+module span, so
   this stays a tilt-in assembly. `archive/enclosure/FIT-TEST.md` F4.)
5. **Check the west and east walls for light** at the bottom bevel. The
   first article had a 0.36 mm slot there — the cavity fell outside the
   body. Fixed by `cav_clamp()`; if light still shows, that regressed.
6. **The die insert** sits proud on the lid's face over a shallow
   shadow-gap groove — nothing frames it laterally; it is aligned by
   eye and glued later. What matters is that it sits dead flat and that
   a hairline gap reads all round when centred. If its edge lands on
   the groove's outer shoulder (printed oversize), XY contour
   compensation or scaling the die 99.5 % in the slicer restores the
   gap.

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
