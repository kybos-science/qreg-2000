# Kybos QREG-2000 — rev A enclosure

Three-part printed case for the 70 × 50 mm QREG-2000 board — the
engineering build of CONCEPT A "SLATE" ROUND 8. Design rationale lives in
[`SPEC.md`](SPEC.md); geometry in [`case.scad`](case.scad) (parametric
OpenSCAD — every dimension is a top-of-file variable). The concept trail
is in [`concepts/CONCEPTS.md`](concepts/CONCEPTS.md).

External size: **76.6 × 57.4 × 20.7 mm**. All three parts print **without
supports**. (20.7, not the concept's 18.0 — SPEC §3 does that arithmetic.)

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
openscad -o stl/qreg2000-lid.stl   -D 'part="lid_print"' case.scad  # pre-flipped
openscad -o stl/qreg2000-cap.stl   -D 'part="cap"'       case.scad  # pre-flipped
openscad -o stl/qreg2000-plate.stl -D 'part="plate"'     case.scad  # all three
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
| `rocker_fit` | `0.2` | FDM hole-shrink compensation on the KCD11 perforate |
| `insert_hole` | `3.2` | match your heat-set insert brand |

## 2. Print

**Filament: matte black PLA or PETG for the body, Quantum Cyan for the
swap.** Rev A is *not* translucent — the pips are fed by clear-filament
light guides (§4.3), so the shells can be properly opaque.

| Setting | Base + cap | Lid |
|---|---|---|
| Nozzle | 0.4 mm | 0.4 mm |
| Layer | 0.2 mm | **0.15 mm** (the swap must land exactly on 1.50 — see below — and the fine type prefers it) |
| Perimeters | 3 (walls are 1.2 = exactly 3) | 3 |
| Infill | 25 % | 25 % |
| Supports | **None** | **None** |
| Orientation | as exported (bottom on plate) | as exported (**die-plateau face on the plate**) |

Bridging: the rocker (13.7 mm) and USB (10 mm) wall openings bridge, and
the five pip dishes bridge over their guide grooves. Stock settings cope.
Add a 0.2 mm first-layer chamfer relief if your printer's elephant foot
shows on the visible bottom bevel.

~27 g / ~2.5 h for the set (22.0 cm³ of geometry; the plate layout is
159 × 118.5 mm, so all three fit any 180 mm bed).

### Filament swaps (this is the whole colour scheme — SPEC §9)

The lid prints face-down, so **depth selects colour**: recesses cut
0.60 mm into the face have their floors at **1.50 mm of print height**,
recesses cut 0.25 mm have theirs at **1.15 mm**.

- **Lid — one swap, no swap-back.** Pause at **Z = 1.50 mm** (layer 10 at
  0.15) and load cyan. Everything printed before it — the die plateau,
  the pip dishes (0.55), the face skin (0.90), the Greek line's floor
  (1.15) — is body-black. Everything after is cyan: the KYBOS,
  QREG-2000 and descriptor floors, and then the rest of the lid, which is
  *inside the case where nobody sees it*. **That is why the lid–tub
  parting line sits at the bevel step (1.51 mm of print height):** the
  lid's visible exterior ends exactly one layer after the swap. Do not
  move the seam.
- **Tub — one cyan insert.** Pause at **Z = 9.50**, load cyan, pause at
  **Z = 10.50**, load body colour. That band is the horizon groove floor.

## 3. Hardware per unit

| Qty | Item | Note |
|---|---|---|
| 4 | M2×18 countersunk A2 screws | M2×16 works with ~2 mm of thread engagement |
| 4 | M2 heat-set inserts, Ø3.6 × L4.0 | **they go in the LID pillars**, not the tub |
| 1 | KCD11 rocker, **13.5 × 9 perforate variant** | SPEC §13.1 — other KCD11s use different cutouts |
| 1 | JST PHR-2 pre-crimped 2-pin pigtail + 2 heatshrink | rocker leads |
| 1 | 602540 **protected** LiPo (6.0 × 25 × 40) | bay also takes 8 or 10 mm cells |
| ~150 mm | clear 1.75 mm filament | five light guides |
| — | copper foil tape, conductive adhesive, ≥ 50 mm wide | 44 × 28 patch + two 6 mm strips |
| — | conductive fabric-over-foam gasket, 3.0 mm | one 5 × 4 and one 4 × 5 pad |

## 4. Assembly

### 4.1 Inserts (lid first, everything else after)

Melt the four M2 heat-set inserts into the **lid's** clamp pillars
(soldering iron, ~230 °C for PETG / ~200 °C for PLA) until flush with the
pillar end. Keep them square — the pillar is Ø5.6 and the insert Ø3.6,
so there is little wall to forgive a crooked push. The tub has **no**
inserts: its bosses are plain seats and its floor carries the countersinks.

### 4.2 Light guides (×5) — do this before the foil

Each pip is fed by one bent stub of clear 1.75 mm filament running in a
groove in the lid's inner face.

1. Cut five pieces ~25 mm long.
2. Warm each about 5 mm from one end (hot-air, or hold it near a
   soldering iron tip — do not char it) and bend ~70–80°, with a radius
   of roughly 3 mm. That bend is the drop from the groove into the
   sleeve over the LED.
3. Push the short leg down its sleeve until it stops (the sleeve ends
   1.8 mm above the board; the filament may protrude a little — good,
   it wants to sit close to the LED, and it must not touch it).
4. Lay the long leg into the groove and follow the groove to the pip.
   The NE guide (the longest, from the easternmost LED) jogs east before
   turning north — follow the channel, don't shortcut it.
5. **Trim flush at the pip dish**, then dress the cut with fine
   sandpaper and, if you have it, a drop of clear glue to polish it. A
   frosted end scatters light and reads *softer*, which is fine — a
   torn end reads dirty.
6. Check from the outside: each dish should show one clean clear
   window, no filament proud of the dish surface.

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
4. Test: the press should be short and hard-stopping — 0.25 mm of switch
   travel, then 0.1 mm more, then the cap's collar lands on the switch's
   own case. If it feels mushy the collar is not landing; if it feels
   rocky, re-print the cap with `cap_fit = 0.15`.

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

1. **KCD11 snap** into the printed 13.7 × 9.2 cutout in a 2.0 mm wall.
2. **`desc_scale`**: print the lid once at 0.8293 and once at 1.0 and
   pick with your eyes (SPEC §9).
3. **Button feel** under the preloaded cap, and whether the 2.82 mm
   offset nub makes it tilt (SPEC §6.6).
4. **Guide brightness**, especially the two whites on the longest runs.
5. **Wire-exit bends at J3/J4** — the tightest clearance in the case
   (SPEC §8.2); it is a first-fit check, not something CAD can prove.
6. **Shield continuity** before and after the first open/close cycle.
7. Elephant-foot on the visible bottom bevel; first-layer chamfer relief
   if needed.

## 6. Design language

The form (bevel stack, die plateau, the cyan band, the horizon, the Birth
Byte plate) is argued interface-by-interface in [`SPEC.md`](SPEC.md) §9
and derived across eight rounds in
[`concepts/CONCEPTS.md`](concepts/CONCEPTS.md).
