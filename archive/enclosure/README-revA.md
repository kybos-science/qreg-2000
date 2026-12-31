# Kybos QREG-2000 — rev A enclosure

Four-part printed case for the 70 × 50 mm QREG-2000 board — the
engineering build of CONCEPT A "SLATE" ROUND 8. Design rationale lives in
[`SPEC.md`](SPEC-revA.md); geometry in [`case.scad`](../../enclosure/case.scad) (parametric
OpenSCAD — every dimension is a top-of-file variable). The concept trail
is in [`concepts/CONCEPTS.md`](concepts/CONCEPTS.md).

External size: **76.6 × 57.4 × 20.7 mm**. All four parts print **without
supports** — verified facet-by-facet against the exported STLs (KYB-26),
not assumed. (20.7, not the concept's 18.0 — SPEC §3 does that
arithmetic. Four parts, not three: the die plateau is a separate insert
bonded onto the lid face, which is what makes the lid printable — SPEC
§1.)

> After ANY geometry edit, run the interference gate (SPEC §13):
> `OPENSCAD_FONT_PATH=../brand/fonts openscad -o /tmp/fit.stl -D 'part="fitcheck"' case.scad`
> — the render stats must say **`Volumes: 1`**.

## 1. Export STLs

Install [OpenSCAD](https://openscad.org) (macOS:
`brew install --cask openscad`), then:

```sh
cd enclosure
export OPENSCAD_FONT_PATH=../brand/fonts      # Audiowide / Michroma / Jura
openscad -o stl/qreg2000-base.stl  -D 'part="base"'      case.scad
openscad -o stl/qreg2000-lid.stl   -D 'part="lid_print"' case.scad  # pre-flipped, face down
openscad -o stl/qreg2000-die.stl   -D 'part="die"'       case.scad  # pre-flipped, dish-face down
openscad -o stl/qreg2000-cap.stl   -D 'part="cap"'       case.scad  # pre-flipped
openscad -o stl/qreg2000-plate.stl -D 'part="plate"'     case.scad  # all four
```

Checked-in STLs in `stl/` are current. Preview the whole thing (board,
cell and rocker ghosts included) with `part="assembly"`.

| Variable | Default | When to change |
|---|---|---|
| `desc_scale` | `0.8293` | `1.0` = the minimum-printable descriptor (spacing auto-solves to 0.950). **The first print decides** — see SPEC §9 |
| `desc_widen` | `0.12` | 2D offset that fattens the descriptor cut so a 0.4 nozzle can render it |
| `H` | `20.7` | the whole side elevation follows it (band, horizon, rocker, USB). Do not change without re-reading SPEC §3 |
| `head_h` | `5.1` | = the 4.8 mm mated JST-PH height + 0.3. Every +0.1 here is +0.1 on the case |
| `cap_fit` | `0.2` | tighten to 0.15 if the button cap feels rocky |
| `wall_btn` | `false` | `true` adds the east-wall bore for the B3F fallback (SPEC §6.7) |
| `rocker_fit` | `0.2` | FDM hole-shrink compensation on the RS601HL cut-out. **Under review** — the datasheet cut-out is 13.60-13.70 x 9.00-9.10, so +0.2 on the 9 mm axis lands at 9.2, over the maximum (FIT-TEST.md SS"SPEC 13.1 cites the wrong part") |
| `insert_hole` | `3.2` | match your heat-set insert brand |

## 2. Print

**Filament: matte black PLA or PETG for the body, Quantum Cyan for the
swap.** Rev A is *not* translucent — the pips are fed by clear-filament
light guides (§4.3), so the shells can be properly opaque.

| Setting | Base + cap | Lid + die |
|---|---|---|
| Nozzle | 0.4 mm | 0.4 mm |
| Layer | 0.2 mm | **0.15 mm** (the swap must land exactly on 0.60 — see below — the fine type prefers it, and the die's 0.15 underside relief is exactly one layer) |
| Perimeters | 3 (walls are 1.2 = exactly 3) | 3 |
| Infill | 25 % | 25 % |
| Supports | **None** | **None** |
| Orientation | as exported (bottom on plate) | as exported (lid: **face on the plate**; die: **dish face on the plate**) |

The lid and die share settings but **never the colour plate** — see the
swap rules below. For an all-black run they can share a plate freely.

Bridging: the rocker opening (13.7 mm) and the Birth Byte seat roof
(32 × 18, under the floor) bridge; the USB opening needs nothing — its
1.4 mm chamfer self-supports at 45°. On the lid the deboss floors bridge
their own 1–1.5 mm strokes and the die-moat ring bridges its 0.6 mm
shadow gap; on the die the dish floors close over their Ø1.8 light
holes. The lid's outermost face bevel is steeper than 45° for its first
0.35 mm (a 0.30 mm per-layer step at 0.15 layers — it prints, with
slight edge softness; that is the r8 profile). Stock settings cope with
all of it. Add a 0.2 mm first-layer chamfer relief if your printer's
elephant foot shows on the visible bottom bevel.

~27 g / ~2.5 h for the set (22.3 cm³ of geometry; the plate layout is
159 × 118.5 mm, so all four fit any 180 mm bed).

### Filament swaps (this is the whole colour scheme — SPEC §9)

The lid prints face-down flat on the bed, so **depth selects colour**:
recesses cut 0.60 mm into the face have their floors at **0.60 mm of
print height**, recesses cut 0.25 mm have theirs at **0.25 mm**. (Before
the KYB-26 die split these were 1.50 and 1.15 — the plateau used to hold
the face 0.9 mm off the bed. The mechanism is unchanged; only the pivot
moved.)

- **Lid — one swap, no swap-back, alone on its plate.** Pause at
  **Z = 0.60 mm** (after 4 layers at 0.15) and load cyan. Everything
  printed before it — the face skin and the Greek line's floor (0.25) —
  is body-black. Everything after is cyan: the KYBOS, QREG-2000 and
  descriptor floors, and then the rest of the lid, which is *inside the
  case where nobody sees it*. **That is why the lid–tub parting line
  sits at the bevel step (0.61 mm of print height):** the lid's visible
  exterior ends exactly at the swap layer. Do not move the seam. And do
  not add the die or the cap to this plate — their visible 45° chamfers
  live in print 0–0.9 and everything above 0.60 would come out cyan.
  They print body-black, with the base.
- **Tub — one cyan insert.** Pause at **Z = 9.60**, load cyan, pause at
  **Z = 10.60**, load body colour. That band is the horizon groove floor
  (z 9.64–10.64; the old 9.50/10.50 numbers predate the 20.7 case).
- **Die and cap — single colour, body-black.**

## 3. Hardware per unit

| Qty | Item | Note |
|---|---|---|
| 4 | M2×18 countersunk A2 screws | M2×16 works with ~2 mm of thread engagement |
| 4 | M2 heat-set inserts, Ø3.6 × L4.0 | **they go in the LID pillars**, not the tub |
| 1 | **RS601HL** rocker, SPST 3 A 250 VAC (LCSC `C2885782`, MPN `RS601HL-1010011BB`) | InvenTree `SW-RS601HL`. Datasheet on disk: `docs/datasheets/RS601HL-rocker.pdf`. **Not a KCD11** - SPEC 13.1's KCD11 / KCD1-11-2P / Jameco RS-001G citation is a different family with a different cut-out |
| 1 | JST PHR-2 pre-crimped 2-pin pigtail + 2 heatshrink | rocker leads |
| 1 | 602540 **protected** LiPo (6.0 × 25 × 40) | bay also takes 8 or 10 mm cells |
| ~150 mm | clear 1.75 mm filament | five light guides |
| — | a few drops of CA (or thin epoxy) | bonds the die insert (§4.2) |
| — | copper foil tape, conductive adhesive, ≥ 50 mm wide | 44 × 28 patch + two 6 mm strips |
| — | conductive fabric-over-foam gasket, 3.0 mm | one 5 × 4 and one 4 × 5 pad |

## 4. Assembly

### 4.1 Inserts (lid first, everything else after)

Melt the four M2 heat-set inserts into the **lid's** clamp pillars
(soldering iron, ~230 °C for PETG / ~200 °C for PLA) until flush with the
pillar end. Keep them square — the pillar is Ø5.6 and the insert Ø3.6,
so there is little wall to forgive a crooked push. The tub has **no**
inserts: its bosses are plain seats and its floor carries the countersinks.

### 4.2 Die insert, then light guides (×5) — do this before the foil

The die is a separate printed insert (SPEC §1) and the five guide slots
run open through the lid plate — the die's underside is their roof, so
**bond the die first**.

1. Dry-fit the die on its seat on the face, dishes out. Nothing frames
   it laterally — it sits proud on the face field, aligned by eye to a
   0.1 mm reveal over the 0.6 mm shadow-gap moat; the hairline is the
   design, the same family as the button cap's. Centre it so the reveal
   reads even on all four sides before the glue goes anywhere near it.
2. A few small drops of CA (or a thin bead of epoxy) on the face field
   *inboard* of the moat — never in the slots. Seat the die, hold a
   moment; squeeze-out goes into the moat, which is what it is for.

Each pip is then fed by one bent stub of clear 1.75 mm filament laid
into its slot from the inner face.

3. Cut five pieces ~25 mm long.
4. Warm each about 5 mm from one end (hot-air, or hold it near a
   soldering iron tip — do not char it) and bend ~70–80°, with a radius
   of roughly 3 mm. That bend is the drop from the slot into the
   sleeve over the LED.
5. Push the short leg down its sleeve until it stops (the sleeve ends
   1.8 mm above the board; the filament may protrude a little — good,
   it wants to sit close to the LED, and it must not touch it).
6. Lay the long leg into the slot — the die's underside relief holds it
   flush with the inner face — and follow the slot to the pip. The NE
   guide (the longest, from the easternmost LED) jogs east before
   turning north — follow the channel, don't shortcut it.
7. **Trim so the end sits under the pip's Ø1.8 light hole**, then dress
   the cut with fine sandpaper and, if you have it, a drop of clear
   glue to polish it. A frosted end scatters light and reads *softer*,
   which is fine — a torn end reads dirty.
8. Check from the outside: each dish should show one clean clear
   window in its floor opening, nothing proud of the dish surface.

### 4.3 Shield (SPEC §7)

1. Stick the **44 × 28 mm copper patch** on the lid's inner face, inside
   the debossed outline. Press it flat **across the five guide grooves** —
   the shield is deliberately aperture-free and the tape also retains the
   guides. Never punch a hole in it for light.
2. Run a 6 mm foil strip from the patch down each square pillar and
   across the pillar face.
3. Stick one FoF pad on each pillar face (5 × 4 on the TP8 pillar, 4 × 5
   on TP9's).
4. **Multimeter: patch → each pad face, < 1 Ω.**

### 4.4 Rocker, cell, board

1. **Rocker**: solder the JST-PH pigtail to the switch's two 0.40 mm solder blades
   (terminals 1 and 2; the third is unused) and
   heatshrink the joints **before** snapping the switch into the
   south-wall cutout from outside. Its body runs 14 mm back under where
   the board will sit — check it is fully snapped and square.
2. **Cell**: protected pouch only. Drop it into the ribbed pocket
   (40 mm side left-to-right), pass its lead through the rib slot and
   S-bend it around the stub rib. That bend is the strain relief.
3. **Board**: seat it on the four bosses and the reaction post, USB
   aligned to the west cutout. Both JST plugs mate **sideways over the
   board** — the cell's plug into J3 facing west, the rocker's into J4
   facing east — so the 3.0 mm raceway stays a pure wire channel.
   **Watch the two exits (SPEC §8.2):** the cell's lead leaves J3 heading
   west with 2.27 mm before C27, then turns south into the rib slot; the
   rocker pair climbs the raceway around board x 38–41 and turns west
   into J4. Roughly 3 mm of bend at each — dress them, close the lid dry,
   and check for witness marks on the lid's inner face before torquing.

### 4.5 Button

1. Hold the lid **face-down** on the bench.
2. Drop the cap into the square bore from the inside. It self-keys — the
   bore is square. Nothing retains it until the case closes, so keep the
   lid face-down from here.
3. Close the case (§4.6). The cap's flange stops against the lid's inner
   face; the switch's plunger holds it there with **0.1 mm of preload**,
   which is what stops it rattling.
4. Test: the press should be short and hard-stopping — 0.15 mm of cap
   travel to the click (0.10 of the switch's 0.25 mm stroke is already
   spent as preload), then 0.20 mm more until the cap's collar lands on
   the switch's own case. If it feels mushy the collar is not landing;
   if it feels rocky, re-print the cap with `cap_fit = 0.15`.

### 4.6 Close

Lid on — the tapered plug self-centres it, and the lid seats on the tub's
rim so the seam at the bevel step closes tight. Four M2 screws **from
underneath**, into the lid-pillar inserts. Snug, don't crush: the same
screws set the shield foam's 50 % compression and the foam is what holds
the board down on its bosses.

Re-opening for probing: four screws out, lift the lid (guides and foil
come with it — the cap will drop out if you turn the lid over). The
shield re-makes contact on every close.

## 5. First-print verification list

Things this design wants confirmed on unit 1, in the order they will
bite:

1. **RS601HL snap** into the printed cut-out in the south wall. **Check both numbers before printing:** the datasheet gives a cut-out of 13.60-13.70 x **9.00-9.10** (the 9.2 previously written here is over maximum) and a panel range of **0.70-2.00 mm**, so `wall_s` = 2.0 sits exactly at the top of the range and retention may be marginal.
2. **`desc_scale`**: print the lid once at 0.8293 and once at 1.0 and
   pick with your eyes (SPEC §9).
3. **The die insert's seat**: an even ~0.1 hairline all round, no proud
   edge, and the shadow gap reading as a drawn line — if the reveal
   pinches, scale the die 99.5 % in the slicer before touching
   `die_fit`.
4. **Button feel** under the preloaded cap, and whether the 2.82 mm
   offset nub makes it tilt (SPEC §6.6).
5. **Guide brightness**, especially the two whites on the longest runs.
6. **Wire-exit bends at J3/J4** — the tightest clearance in the case
   (SPEC §8.2); it is a first-fit check, not something CAD can prove.
7. **Shield continuity** before and after the first open/close cycle.
8. Elephant-foot on the visible bottom bevel; first-layer chamfer relief
   if needed.

## 6. Design language

The form (bevel stack, die plateau, the cyan band, the horizon, the Birth
Byte plate) is argued interface-by-interface in [`SPEC.md`](SPEC-revA.md) §9
and derived across eight rounds in
[`concepts/CONCEPTS.md`](concepts/CONCEPTS.md).
