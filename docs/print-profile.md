# Kybos QREG-2000 — the finish profile (rev B)

**Goal, in the owner's words: _"i dont want it to look printed, that was
never a goal" / "lets make it smooth yet fdm"._**

This document is the print profile. Everything here is **FDM** — no resin,
no powder, no casting. The parts, the swap heights and the gate commands
come from `enclosure/SPEC.md`; this file only says how to print them.

## 0. What this can and cannot deliver — read this first

The honest ceiling, stated before the settings so nothing below reads as a
promise it cannot keep:

| surface | what the process gives |
|---|---|
| **the face** (top shell, printed face-down) | **the build plate's own finish.** A mirror plate gives a mirror face. This is genuinely not "a 3D print" to look at |
| **the die plateau's top, the keycap's top, the pip crowns** | same — all three are bed surfaces by design |
| **the 45° bevels** | stepped, one step per layer. 0.10 mm steps instead of 0.15 |
| **the vertical walls** | **always textured.** A ridge every layer. Fine layers make the pitch finer and the ridges shallower; they do not remove them |
| **the Z seam** | a scarf/ramped seam painted into the square NE corner, which is the closest FDM gets to no seam at all |

**Glass-smooth sides would require hand sanding, and hand sanding is not
available on this part** — the cyan seam band at Z 11.70 is 0.20 mm of
coloured plastic on a 45° facet, and abrasive through it takes the branding
with it. Sanding is off the table for as long as the horizon is a filament
swap rather than a paint operation.

So: **bed-contact surfaces read as a finished product. Vertical walls read
as a fine, even, deliberate texture.** That is the deal, and the profile
below is tuned to make the second half look intentional.

## 1. THE LAYER HEIGHT IS 0.10 mm, AND 0.08 IS REFUSED

**0.08 mm was asked for and it does not work.** Three absolute print heights
carry the entire two-colour scheme, and a fourth carries the fit. A layer
height is only usable if it divides **all four**. The three colour ones:

| height | what it is | source |
|---|---|---|
| **0.40 mm** | base, floor-down: the underside regulatory marking's deboss floor. Swap to cyan here | `case.scad` `under_marks()`, SPEC §7 |
| **0.60 mm** | top shell + keycap, face-down: `cut_cyan`'s floor — every cyan glyph on the product. Swap to cyan here | `case.scad` `cut_cyan`, SPEC §7.6.1 |
| **11.70 mm** | both shells: `z_swap = z_seam − reveal`. The 1.2 mm cyan horizon round the whole 373 mm perimeter | `case.scad` `z_swap`, SPEC §7.4 |

A fourth height has to land too, for a different reason: **12.30 mm, the
seam plane** — it is the mating face of *both* shells, and it is an
intermediate horizontal surface on both (the top shell carries its
registration plug to 14.30 above it, the base its boss tops to 12.70). If
12.30 does not fall on a layer, the two halves stop meeting and the 1.2 mm
reveal band's two facets step past each other.

| layer h | 0.40 | 0.60 | 11.70 | seam 12.30 | verdict |
|---|---|---|---|---|---|
| 0.20 | ✅ 2 | ✅ 3 | ❌ 58.5 | ❌ 61.5 | no |
| **0.15 (current)** | ❌ **2.67** | ✅ 4 | ✅ 78 | ✅ 82 | **the underside swap is already broken** |
| 0.12 | ❌ 3.33 | ✅ 5 | ❌ 97.5 | ❌ 102.5 | no |
| **0.10** | ✅ **4** | ✅ **6** | ✅ **117** | ✅ **123** | **adopted** |
| **0.08** | ✅ 5 | ❌ **7.5** | ❌ **146.25** | ❌ **153.75** | **refused** |
| 0.06 | ❌ 6.67 | ✅ 10 | ✅ 195 | ✅ 205 | and 0.06 is under a 0.4 nozzle's floor |

**What 0.08 actually does to the branding.** `cut_cyan` is 0.60 deep, so the
glyph floors are at print Z 0.60 and the nearest 0.08 boundaries are 0.56
and 0.64. The filament change can only happen on a boundary. If the slicer
quantises the deboss floor **down** to 0.56 and the change goes in at 0.64,
the first layer laid into every glyph is **black** and the wordmark comes out
black-on-black — with the profile looking perfect and the preview looking
plausible. Which way a given slicer version rounds a floor that falls at
0.5 × layer is not something to bet the product's name on. Same argument at
11.70 (146.25): the horizon band starts up to 0.08 mm off, on both shells,
and the two halves stop meeting.

**A finding that pre-dates this work: 0.15 mm has the same defect on the
base.** `case.scad`'s `under_marks()` comment says *"Depth 0.4 puts every
floor at 0.40 mm of print height: one filament swap"*, and 0.40 / 0.15 =
2.67. At the layer height the repo currently documents, the underside
regulatory marking's cyan swap does not land. Nobody had printed it yet.
`enclosure/SPEC.md` §9 #37 records this.

**0.10 also survives a 0.20 mm first layer**, and that matters: a thicker,
squashier first layer is what replicates the plate best, and the top
shell's first layer **is the face**. `0.20 + n × 0.10` hits 0.40, 0.60,
0.70, 0.80, 11.70 and 12.30 exactly. `0.20 + n × 0.15` hits none of them —
so the profile the repo documents today is **only** correct if the first
layer is also 0.15, which it does not say.

**And the finish difference between 0.10 and 0.08 is 0.02 mm of step on a
45° bevel** — below what the eye separates at arm's length, against a 33 %
improvement from 0.15 that is clearly visible. 0.10 is not a compromise
here; it is the better number on both axes.

> **If 0.08 is ever insisted on**, it costs geometry, not settings:
> `cut_cyan` 0.60 → 0.64 and `reveal` 0.60 → 0.62 (giving `z_swap` 11.68 =
> 146 × 0.08). Both are dimensions SPEC has argued at length, part heights
> still do not divide, and it buys 0.02 mm. Not recommended, and not done.

### When a shop only offers 0.12 mm

0.12 mm works with a **0.20 mm first layer**, because its layer boundaries fall just
below each lettering floor. Every cyan band is still two layers. Change colour at
these heights instead of the ones in §2:

| part | cyan |
|---|---|
| top shell | 0.56 → 0.80, and 11.72 → end |
| keycap | 0.56 → 0.80 |
| base | 0.44 → 0.68, and 11.72 → end |

Starting the top shell's cyan one layer later, at 0.68, hides it behind black.

## 2. THE COLOUR PLAN — and the swap-back nobody wrote down

**`SPEC.md` §7.4 and `enclosure/README.md` both named the swap _to_ cyan and
never named the swap _back_.** Followed literally, the top
shell prints black for 0.60 mm and **cyan for the remaining 13.70** — the
whole deck, the whole side wall, the whole object. The top shell's *entire*
visible exterior lies between print Z 0 and 12.30 (it prints face-down, and
`H − model z` puts the deck at print 0 → 6.30 and the seam at 12.30). This
is `archive/docs/print-brief-revA.md`'s *"one change, no change back … everything after
is inside the case where nobody sees it"* — **true for rev A's lid, false
for rev B's top shell**, and it is why that document is superseded rather
than patched. SPEC §9 #36.

### The swaps, in full

**Top shell** (`qreg2000-top.stl`, face down) **+ keycap** (`qreg2000-cap.stl`,
top face down) — same plate, they take the same swaps:

| print Z | layer (0.20 first + 0.10) | do | why |
|---|---|---|---|
| 0.00 | 1 – 5 | **body black** | the face skin, and the Greek line's 0.25 floor |
| **0.60** | **6** | **→ Quantum Cyan** | fills every `cut_cyan` glyph floor and the keycap's mark |
| **0.80** | **8** | **→ body black** | **the shipping value, decided by the owner 2026-08-29.** Two layers of cyan is what makes the lettering solid; one layer risks black reading through |
| **11.70** | **117** | **→ Quantum Cyan** | the horizon. No swap back — the rest is the registration plug, inside a closed case |

**Base** (`qreg2000-base.stl`, floor down):

| print Z | layer | do | why |
|---|---|---|---|
| 0.00 | 1 – 3 | **body black** | — |
| **0.40** | **4** | **→ Quantum Cyan** | the underside regulatory block's deboss floors |
| **0.70** | **7** | **→ body black** | three layers; the base's Z 0.40 sits on the recessed foot flare, so a wider band costs nothing here |
| **11.70** | **117** | **→ Quantum Cyan** | the horizon, the same number as the top shell — that is §7.4's whole point |

**Die plateau, tile, gauge**: single colour, **no swaps at all.**

### The one cost, stated plainly: a 0.20 mm cyan hairline on the face bevel

**Settled: the swap back is at 0.80, and the line is 0.20 mm.** The owner was
shown the three heights rendered side by side at product scale and chose the
middle one on 2026-08-29. Everything below is why, kept because the other two
numbers are what a reprint would have to argue against.

Between print Z 0.60 and 0.80 the top shell's outer boundary is on the
deck's 45° face bevel (which runs print 0 → 1.40). So the swap band paints
a **0.20 mm tall, 0.28 mm slant-width cyan line all round the face's
perimeter bevel.** It is unavoidable — the deboss floor and the bevel are at
the same print Z, and there is no vertical facet to hide the swap on below
1.40 mm.

This exists today at 0.15 mm too, at **0.30 mm**, and was never written
down. 0.10 mm halves it. Three integer-layer options, all valid:

| swap back at | cyan on the floors | line on the bevel | verdict |
|---|---|---|---|
| 0.70 | 1 layer | 0.10 mm — invisible | not taken: the lettering risks reading washed out |
| **0.80** | **2 layers** | **0.20 mm** | **CHOSEN — solid lettering, and a line that reads as deliberate** |
| 0.90 | 3 layers | 0.30 mm | not taken: solid lettering too, but a heavier line |

**It is not obviously a defect** — a cyan hairline tracing the deck's top
edge may well read as deliberate — but it is a *second* cyan line on an
object whose brand allots one horizon per surface family (§7.4), so it was
an owner call and not a designer one. **Decided 2026-08-29, SPEC §11 is
closed**, and `case.scad`'s `bevel_back` carries the same 0.80. The keycap
gets the same 0.20 mm line on its own 45° bevel, which at least makes the two
agree.

A fourth option — a ~1 mm vertical lip at the face's edge before the bevel
starts, so the band lands on a flat edge detail at constant width — was
offered and **not** taken. It is recorded in SPEC §11 so nobody re-derives
it; there is no geometry for it and none is to be added.

### Four plates, not one

`qreg2000-plate.stl` is a preview of every part laid out together. **Do not print
it:** the parts need different colour swaps, which act on a whole plate at once.

| plate | parts | filament | swaps |
|---|---|---|---|
| 1 | top shell + keycap | black + cyan | 0.60, 0.80, 11.70 |
| 2 | base | black + cyan | 0.40, 0.70, 11.70 |
| 3 | die plateau + gauge + **capgauge** + **stemgauge** | black | none — **0.10 mm**, the shell profile: the die's show face is a bed surface and its 45° bevel is the most looked-at edge on the product. `capgauge` is the sliding-gap coupon (§5.2) and it **must** be on a face-down plate with the production profile, because the thing it measures is a first layer |
| 4 | tile | **natural translucent PETG** | none — and it prints at **0.15 mm**, not 0.10 (§5) |

**The die must not go on plate 1 or 2.** Its show face and 45° bevel occupy
print 0 → 2.00 and it would come out two-coloured. This is the one
instruction `archive/docs/print-brief-revA.md` got right and it survives verbatim.

## 3. Material: **PETG**, and the source now says so

`archive/docs/print-brief-revA.md` said "matte black PLA **or** PETG"; `tools/render.py`
shaded PLA. **Settled: PETG.** The product declares 0–40 °C ambient with a
user-fitted lithium cell inside a closed black box in the sun; PLA's glass
transition is ~60 °C with measurable creep well below it, and the four M2
clamp pillars are under permanent load. PLA is not a candidate for a
shipping enclosure with a cell in it.

- **Body: matte black PETG.** Matte is intended — gloss fights the bevels
  and prints every layer line as a specular line.
- **Second colour: Quantum Cyan PETG**, `#4FC3E0` or near. ~1 g per unit.
- **Tile: natural translucent PETG** (SPEC §7.7) — the only translucent part
  and the only one where translucency is wanted.

**On flammability, for the record:** a materials review found
**Prusament PETG V0** to be the only candidate rated **UL94 V-0 at 1.6 mm**,
which is the case's actual wall. It ships in **Jet Black** and **Natural**
only, and the **Natural is translucent — which disqualifies it for the
shell**: it would light-pipe the whole body off the five LEDs and the
product would glow at the seams. So: **Jet Black for the shells**, and the
cyan and the tile are *not* V-0. Whether a mixed-rating enclosure is
acceptable is a compliance question, not a print one — `docs/EU-COMPLIANCE.md`.

**Dry it.** PETG is aggressively hygroscopic and moisture is the single
largest cause of a rough, hazy, bubbled wall — larger than layer height.
**65 °C for 8 h, then print from a dry box.** A wet spool will undo every
setting in §4. If the surface hisses or the extruder pops, stop and dry it.

## 4. The profile

**Targeted at Orca Slicer 2.x** (Bambu Studio is a fork of it and takes the
same keys; §4.5 translates to PrusaSlicer and Cura). Machine-readable
starting points are in `enclosure/print-profiles/`.

**UNTESTED, and said so on purpose: there is no slicer installed on the
machine that wrote this file.** Every number below is derived from the
geometry, from the material, or from published PETG practice. Slice it,
check the preview against §2's verification step, and record what actually
happened in SPEC §9.

### 4.1 The settings that decide the finish

| setting | value | why |
|---|---|---|
| **layer height** | **0.10 mm** | §1. Not 0.08, not 0.15 |
| **first layer height** | **0.20 mm** | more squish = better plate replication, and the face *is* the first layer. Still lands every swap |
| **adaptive / variable layer height** | **OFF — hard requirement** | it would move the swap heights off their layers and silently ruin §2 |
| **nozzle** | 0.4 mm | |
| **outer wall line width** | **0.40 mm** | with `wall_loops = 4` this fills the 1.60 mm wall **exactly**, so there is no gap-fill seam ghosting through the wall. `case.scad` sized `wall = 1.6` for precisely this |
| inner wall line width | 0.40 mm | same reason |
| **wall loops** | **4** | = 1.60 mm |
| **outer wall speed** | **30 mm/s** | the largest single finish lever after flow. Slow, constant-velocity outer walls |
| inner wall speed | 150 mm/s | invisible, keep the time |
| **wall order** | **inner → outer → inner** | outer-last would give the best face but hurts the rocker cut-out's ±0.05 mm; Orca's three-pass order keeps both |
| **precise wall** | **on** | removes the outer-wall overlap so the wall is its nominal width and not bulged outward |
| **seam position** | **aligned**, painted into the **square NE corner** | §4.2 |
| **scarf (ramped) seam** | **on, external perimeters, conditional** | §4.2 |
| infill | 25 % gyroid | as specified; the face plate is a 101 mm span and `face_t = 1.6` was chosen against drumming |
| **infill/wall overlap** | **10 %** (from 15–25 %) | infill pushing into the wall is what shows through as periodic shadow on a flat side |
| top / bottom shell | **8 layers each** (0.80 mm) | at 0.15 the old "5 layers" was 0.75; hold the *millimetres*, not the count |
| **elephant-foot compensation** | **0.15 mm** | a 0.20 mm first layer on a mirror plate will otherwise leave a bright squeeze-out ring round the face's edge |
| **XY hole compensation** | **0** initially | the rocker cut-out is a gauged dimension — print `part="gauge"` and set this from the go/no-go, do not guess |
| supports | **none, all parts** | every overhang is ≤ 45° by construction; auto-supports fill the base's bay and the tile's shafts |
| ironing | off | the show surfaces are bed surfaces; ironing would only touch internal tops |
| brim | none on the shells | the face is a 6 700 mm² bed contact; a brim would only leave a witness line to trim off the A-surface |

### 4.2 The Z seam — the owner is right, and it is worth confirming why

**On a box the seam is more visible than the layers.** Layer lines are a
regular, high-frequency, isotropic texture and the eye integrates them into
"a matte surface". The Z seam is a single aperiodic vertical scar 12 mm
long, and the eye finds discontinuities, not textures. Halving the layer
height does nothing for it — worse, it **doubles the number of seam blobs**
in the same 12 mm.

Two things, together:

1. **Paint it into the square NE corner.** Rev B keeps the north-east corner
   **square** while the other three are R3.0 (SPEC §4.1, forced by the
   radiator clearance). A sharp convex corner already breaks the surface, so
   a seam laid in it is read as the corner. Orca: seam painting tool, one
   stripe down the NE corner on both shells. This is per-object and cannot
   live in the process profile — **it is a manual step and it is on the
   checklist in §6.**
2. **Scarf joint seam, external walls, conditional.** The scarf ramps the
   start and end of each perimeter over a short height so no layer starts
   and stops at the same Z, which turns a column of blobs into a diagonal
   nothing. `seam_slope_type: external`, `seam_slope_conditional: true`,
   `scarf_angle_threshold: 155°` so it does not fire on the corner itself.

Belt and braces: with the seam in the corner *and* scarfed, there is no
third thing worth doing.

### 4.3 Flow, and why it matters more than the layer height

**Over-extrusion is what turns fine layers into ridges.** Each layer is laid
against the one below; if every layer is 3 % too fat, the excess has nowhere
to go but sideways, and the wall becomes a stack of proud beads. At 0.15 mm
that reads as a coarse print; at 0.10 mm it reads as a *finer* coarse print.
**Calibrating flow is what makes a fine layer height pay.**

In order, in the exact spool that will print the parts, after drying:

1. **Flow rate — Orca's two-pass test.** Pass 1 in ±0.05 steps, pass 2 in
   ±0.01. PETG usually lands **0.94–0.98**. Pick by looking at the top
   surface: the correct pass is the one with no gaps and no ridges.
2. **Pressure advance.** Direct drive PETG is typically **0.03–0.06**. This
   is what stops corners bulging and the scarf seam smearing.
3. **Max volumetric flow**, so the outer wall is never the thing that hits
   the limit and slows unevenly mid-wall.
4. Only then, temperature tower if the finish still disappoints.

**Do not skip 1 and 2 and expect §4.1 to deliver.** They are the difference
between "smooth for a print" and "not obviously a print".

### 4.4 Temperatures, plate, and the PETG-on-PEI trap

| | value |
|---|---|
| nozzle | **240 °C** (low end of PETG's band: less gloss, less stringing) |
| bed | **70 °C** |
| part cooling | **50 %** on the shells; **100 %** on the tile's bridge layers |
| plate | **smooth PEI, or glass** — the face's finish *is* the plate's finish |

> **⚠ PETG bonds to bare smooth PEI hard enough to tear the sheet.** This is
> not optional care, it is how PEI plates get destroyed. Apply a **thin,
> even film of glue stick** as a *release* layer — it does not texture the
> part, it is what people use precisely to keep a gloss face — and let the
> plate cool fully before removing anything. On glass, the same, or
> hairspray. A cold part releases itself.

**The scratchy first print is explained by this section**, not by geometry:
a textured PEI plate transfers its texture into the face 1:1, because the
face is the bed surface. If the first article felt like sandpaper on the
front, it was printed on the wrong side of the plate.

### 4.5 On a different slicer

Everything in §4.1 exists everywhere; only the names move. What genuinely
differs is at the bottom of the table.

| Orca / Bambu | PrusaSlicer / SuperSlicer | Cura |
|---|---|---|
| `layer_height` / `initial_layer_print_height` | Layer height / First layer height | Layer Height / Initial Layer Height |
| `wall_loops` | Perimeters | Wall Line Count |
| `outer_wall_line_width` | External perimeters extrusion width | Outer Wall Line Width |
| `outer_wall_speed` | External perimeters speed | Outer Wall Speed |
| `wall_sequence: inner/outer/inner` | External perimeters first (a boolean — **there is no three-pass order**) | Outer Before Inner Walls (boolean, same limitation) |
| `precise_outer_wall` | "Perimeter generator: Classic" + Arachne width control (**no direct equivalent**) | no equivalent |
| `seam_position: aligned` | Seam position: Aligned | Z Seam Alignment: User Specified |
| `seam_slope_*` (scarf seam) | Scarf joint seam (2.8+); **absent before that** | **no equivalent — use Z Seam Relative + a seam corner preference** |
| `infill_wall_overlap` | Infill/perimeters overlap | Infill Overlap Percentage |
| `elefant_foot_compensation` | Elephant foot compensation | Initial Layer Horizontal Expansion (**negative**) |
| seam painting | Seam painting (2.6+) | Z Seam X/Y (coordinates, not painting) |

**The two that actually cost you if they are missing:**

1. **No scarf seam** (older PrusaSlicer, Cura). Fall back to putting the
   seam in the square NE corner and nothing else. It is the larger half of
   §4.2 anyway.
2. **No three-pass wall order.** Choose **inner-first** and accept a
   slightly softer outer wall, rather than outer-first and a rocker
   cut-out that misses its ±0.05 mm. The gauge exists for a reason.

**What does not move on any slicer:** the layer height, the first layer
height, adaptive layers being off, and the swap Z values. Those are
arithmetic (§1), not preferences.

## 5. Geometry checked against 0.10 mm

Everything whose printability was argued at 0.15 mm, re-checked. Verified
with `host/stlcheck.py` on the exported, print-oriented STLs.

| feature | at 0.15 | at 0.10 | verdict |
|---|---|---|---|
| **45° deck bevels** (`deck_bev/und/fl`, all exactly 45°) | 0.15 mm steps | **0.10 mm steps** | better. Every rev B facet is exactly 45° |
| **`cut_cyan` 0.60 deboss floors** — bridged, strokes finish 0.60 mm wide after `type_fat` | 4 layers | **6 layers**, floor exact | fine. A 0.60 mm span is not a bridge in any meaningful sense |
| **keycap's Ø5.05 filled dot** — a genuine 5 mm bridged floor | flagged in SPEC §7.6.1 | **slightly worse**: a thinner first bridge layer droops more | unchanged risk, and unchanged fallback — `dot_fallback_ring = true` swaps it for a 0.90 mm ring with no long span. `stlcheck` now reports it (20.0 mm² floating at Z+0.60) because the cap is finally exported the right way up |
| **`cut_dark` Greek floor — now 0.45** (owner approved, was 0.25) | — | 0.45 is mid-layer (0.40–0.50) | **not a swap height, so either rounding is safe** — both are far below the 0.60 swap and the line stays body colour whichever way it lands. Free follow-up if it is ever reopened: **0.40 or 0.50 land exactly** and 0.45 does not |
| **the keycap aperture — now a SLIDING BEARING** | n/a, the cap was a top hat and never touched the hole | **the hole is in the first layers** and the plug runs in it | §5.2. This is the one clearance in the build that a coupon has to settle |
| **tile groove teeth** — 0.55 deep, 0.25 land, 0.30 root, 45° faces | root quantises ±0.075 | ±0.05 at 0.10 — but the tile is **not** printed at 0.10 (next row), so it stays ±0.075 | unchanged, and it is one of the things SPEC §7.7.1's mandated print test measures. Self-supporting at any face angle either way: the groove is a notch in the part's print-**top** face |
| **tile's 12 mm web bridge**, 213 mm² at print Z 3.20 | the one real risk | **worse at 0.10** — less material per bridge line, more droop, and PETG bridges worse than PLA | **so do not print the tile at 0.10.** It has no swap heights and no visible layer lines (its crowns are bed surfaces), so 0.10 buys it nothing. Going *coarser* is not free either — 0.20 swings the groove's 0.25 mm land by ±0.10. **Tile: 0.15 mm, 100 % fan on the bridge.** Plate 4 exists for this reason |
| **die plateau's facets** | 0.15 steps on the riser/bevel | 0.10 | better; 13.5 mm² of >45° is arc tessellation on the corner radii, not real overhang |
| **keycap aperture** (0.35 mm per side sliding gap, cap overhangs it 0.65 mm) | XY, not Z | **unchanged** | layer height does not touch it. It is an XY-tolerance item and belongs to the gauge/first-article measurements |
| **rocker cut-out 13.65 × 9.05 ±0.05** | the 9.05 is a Z dimension | **9.05 / 0.10 = 90.5** | the short axis does not land on a layer — but it did not at 0.15 either (60.33), so this is not a regression, and 0.10 halves the worst-case error from 0.15 to 0.10 mm. **Print `part="gauge"` and accept on go/no-go**, which `enclosure/README.md` already requires |

### 5.1 A defect this check found: the keycap was exported upside down

`just stl` exported `part="cap"` — the **assembly** position, top face **up,
25.80 mm in the air**. `host/stlcheck.py` read 26.1 mm² of bed contact
against 555.6 mm² floating and printed *"more area floats than rests on the
bed — this needs supports"*, about the one part whose entire ruling (SPEC
§7.6.1) rests on it printing **top face down**: *"its show surface is the
bed plane"* and *"the deboss lands at the same print Z as the shell's, so
the Z 0.60 swap colours it"*. Both statements were true of the model and
false of the shipped file.

**This is the tile's bug, one part later** — SPEC §9 recorded the tile
shipping crown-up and the `_print` sibling pattern that fixed it, and the
cap was the remaining part with a forced orientation and no sibling.

**Fixed**: `cap_print()` added, `just stl` exports it, the manifest height
moves 25.80 → **8.55**. `stlcheck` now reports **497.5 mm² of bed contact
and 20.0 mm² floating** — and that 20.0 mm² is the cyan mark's bridged
floor, exactly the thing SPEC §7.6.1 predicted and no check had ever been
able to see. SPEC §9 #38.

### 5.2 The sliding gap — the one clearance that has to be measured

The keycap is a **plug** now (SPEC §7.6.3): the same size as its aperture,
sliding inside it, with the aperture wall as its bearing. `cap_gap` is
**0.35 mm per side** and it stopped being a static clearance the moment that
was decided — this surface slides for the life of the product.

**Why it is at risk, and it is entirely a first-layer story:**

1. **The hole is in the first layers.** The top shell prints face-down, so
   the aperture's mouth *is* the first layer — precisely where elephant foot
   squashes the extrusion sideways and closes a hole. §4.1 sets 0.15 mm of
   compensation and **0.15 is a starting value, not a measurement.**
2. **±0.20 mm of XY process tolerance**, on two separately printed parts.
3. The cap's own bearing flank is **not** at risk — it starts at print Z
   0.80, above its first layer, under the bevel. So the error is
   **asymmetric** and cannot be cancelled by scaling one part.

Worst case those stack to zero and the key seizes. **So this one is
measured, not calculated.**

**The coupon: `qreg2000-capgauge.stl`.** A 100 × 46 × 1.6 mm plate — the face
plate's own thickness — carrying the real aperture at **0.30 / 0.35 /
0.40 mm**. The holes are cut with `cap_plan(-g)`, the *same expression* the
face plate is cut with, so the coupon cannot test a shape the product has
not got.

1. Print it **face down, on the production plate, with the production
   profile.** Not a draft profile — the thing it measures is a first layer.
2. Print one keycap.
3. Push the cap into each hole. Take the **smallest that slides freely with
   no rattle** and set `cap_gap` to it.

`cap_gap` does not feed the cap's size — at `cap_style="tight"` the cap is
derived from its registration rule alone — so setting it from the coupon
moves the hole and nothing else.

**If all three seize**, the fault is the first layer, not the model: check
flow and elephant-foot compensation before enlarging the gap, or the gap
will be hiding a squish problem that also shows on the face.

### 5.3 The keycap's legs — measured on the switch

The keycap carries two legs that push into slots in the switch's stem. It is a
friction fit in a moulded part, so it is settled with `qreg2000-stemgauge.stl`:
three chips whose legs are 1.00, 1.10 and 1.20 mm thick, marked with one, two
and three notches. Print them legs up with the shell profile, push each into
`SW3`, take the thickest that seats by hand without force, and set `cap_leg[0]`
to it before printing the keycap. 1.10 is what the keycap is drawn at.

## 6. The checklist, in order

1. **Dry the filament.** 65 °C, 8 h. Print from a dry box.
2. **Calibrate** flow (2 passes) and pressure advance, in that spool. §4.3.
3. **Smooth PEI or glass, thin glue-stick film.** §4.4.
4. Load the profile. **Confirm adaptive layer height is OFF.**
5. **Paint the Z seam** into the square **NE** corner, on the base and on
   the top shell. §4.2.
6. Slice plate by plate (§2), and for each one **add the colour changes at
   the named Z** with the layer slider.
7. **Verify in the preview before printing.** Scrub to the change layer and
   look: on plate 1 the face skin must be black, the `KYBOS` / `QREG-2000` /
   descriptor floors cyan, the Greek line black, and everything from 0.80
   back to black. If the wordmark floors are black, the change went in one
   layer late — this is the failure §1 exists to prevent.
8. Print plate 3 and 4 first. They are small, single-colour, and they prove
   the plate and the flow before a two-hour shell. **Plate 4 uses the tile
   profile, not the shell profile.**
9. **Run the sliding-gap coupon** (§5.2) before printing five shells. It is
   the one clearance in this build that cannot be calculated, and it is in
   the product's only control.
10. **First-article measurements** are in `enclosure/README.md` — the battery
    pocket, the rocker gauge, and the tile's one-pip crosstalk test
    (SPEC §7.7.1).

## 7. Time

Exact layer counts (0.20 first layer + 0.10):

| part | height | layers @ 0.10 | layers @ 0.15 |
|---|---|---|---|
| top shell | 14.30 | **142** | 95 |
| base | 12.70 | **126** | 85 |
| keycap (the plug) | 5.70 | 56 | 38 |
| die plateau | 5.20 | 51 | 34 |
| tile (**prints at 0.15**) | 4.01 | 26 | 26 |

**≈ 1.5× the layers on the shells, plus a slow outer wall.** Arithmetic
from the perimeter (373 mm outer, 4 walls, 30 / 150 mm/s) puts a shell at
roughly **1.5–2 h**, and a complete unit at **≈ 4 h** against something
under 3 at 0.15.

**That is an estimate and not a G-code time** — no slicer is installed on
the machine that produced this document. Slice it once and replace this
paragraph with the real number.

The trade, on the project's own triangle:

| | aesthetics | cost | function |
|---|---|---|---|
| 0.15 → 0.10 mm | the point of the exercise: 33 % finer pitch on every visible wall and bevel | **+1 to 1.5 h per unit**, no material, no equipment | **positive** — 0.40 mm swap lands for the first time, part heights divide, tighter Z on the seam band |
| slow outer wall + flow calibration | the largest finish gain per euro anywhere in this document | ~30 min of calibration, once per spool | neutral |
| smooth plate + glue film | the face stops being a print | a glue stick | protects the plate, which is the real cost avoided |
