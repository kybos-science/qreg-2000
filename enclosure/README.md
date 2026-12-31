# Kybos QREG-2000 — enclosure

The case for the rev B board: `107.4 × 79.4 × 24.60 mm` (27.00 over the pips),
two shells split at exactly half the height, with a cyan line at the split. Why
it is shaped this way: **[`SPEC.md`](SPEC.md)**. Geometry:
[`case.scad`](case.scad). Pictures: [`img/`](img/). The first case, for the rev A
board, is in [`../archive/`](../archive/README.md).

## Parts, all support-free

| `part=` | prints | note |
|---|---|---|
| `base` | floor down | cell pocket, rocker cut-out, piezo vent, underside marking |
| `top_print` | **face down** | the instrument: face, shield plane, pips, key, and the board |
| `die_print` | **top face down** | the raised die plateau, 33.08 × 33.08, 2.00 proud. Snaps into the face on four barbed legs and holds the tile. SPEC §7.1 |
| `cap_print` | **top face down** | collapse keycap, 24.6 mm square: a plug that slides in its own aperture, on two legs that push into the switch. SPEC §7.6 |
| `tile` | pip faces down | the quincunx — **natural translucent PETG**, the only translucent part |
| `gauge` | flat | rocker go/no-go plug gauge. A tool, not a part |
| `capgauge` | **face down** | the keycap's sliding-gap coupon — the real aperture at three gaps in a 1.6 mm plate. A tool, and it only tells the truth if it is printed face down with the production profile, because what it measures is a first layer. `docs/print-profile.md` §5.2 |
| `stemgauge` | flat, legs up | three chips that test the keycap's leg fit in the real switch: 1, 2, 3 notches = 1.00, 1.10, 1.20 mm. Print it before the keycap and set `cap_leg[0]` |

## Hardware

| | qty |
|---|---|
| M2 × 16 countersunk screw | 4. **Not M2 × 20: it bottoms out and holds the case open** |
| M2 × 6 screw | 1, at H5 |
| M2 heat-set insert, 4.0 mm long | 5 |
| RS601HL rocker switch | 1 |
| Copper foil, foam-core conductive pads | the shield, joined to `TP8` and `TP9` |
| Silicone thermal pad, 2.5 mm | 1, between `RT1` and the cell |
| Protected Li-Po pouch, up to 50 × 34 × 8.0 mm | supplied by the owner. **Measure its polarity first** |

## Assembly

1. Melt five inserts into the **top shell**, square and flush.
2. Stick the foil and foam pads inside the top shell. Check patch to pad with a
   multimeter: under 1 Ω.
3. Set the **tile onto the face from the outside**, stubs down through the holes.
4. Press the **die plateau** over it until the four legs click. If a leg breaks,
   a dot of glue on the inside holds the plateau.
5. Put the board into the top shell from below: enter 0.9 mm south of its place,
   then slide north so the USB socket goes into its opening.
6. Fit the M2 × 6 at H5. **No screw goes at H4**: the keyswitch is over it.
7. Solder the rocker's leads, then snap it into the **east** wall of the base from
   outside. Plug it into `J4`.
8. Lay the cell in the pocket with the thermal pad under `RT1`, and plug it into
   `J3`.
9. Close with four M2 × 16 from underneath. Snug, not tight.
10. Push the keycap onto the switch.

## Printing: 0.10 mm, PETG, four plates

**[`docs/print-profile.md`](../docs/print-profile.md) is the print
document** — settings, the plate split, the finish argument and the
layer-height arithmetic.

- **Layer height 0.10 mm**, first layer 0.20, **adaptive layer height
  OFF**. It is the only sane height that divides all three swap heights
  (0.40, 0.60, 11.70) **and** the 12.30 seam plane. 0.15 misses 0.40;
  0.08, which was asked for, misses three of the four.
- **Material: PETG.** Not PLA — 0–40 °C declared, with a lithium cell in
  a closed black box, against a ~60 °C Tg.
- **Four plates**: top shell + keycap · base · die + gauges · tile. Print
  `gauge`, `capgauge` and `stemgauge` first: they set the three fits.

## The filament swaps: depth (or height) selects colour

**Every swap TO cyan has a swap BACK, except the seam.** The top shell's
whole visible exterior lies between print Z 0 and 12.30, so "swap and
never swap back" would print the entire
object cyan. SPEC §9 #36.

- **Top shell + keycap**, face down: **0.60 → cyan** (the `cut_cyan`
  glyph floors; the 0.25 mm Greek floor is below it and stays body
  colour), **0.80 → black**, **11.70 → cyan** and no swap back — what is
  above it is the registration plug, inside a closed case.
- **Base**, floor down: **0.40 → cyan** (the underside marking floors),
  **0.70 → black**, **11.70 → cyan**, no swap back.
- **Z 11.70 is the same number on both prints**, because the seam is at
  exactly 0.5 H and both shells are 12.30 mm tall to it. The two halves of
  the V-reveal meet as one continuous 1.2 mm cyan band round the whole
  object, and it dies into the rocker crown. SPEC §7.4.
- **The 0.60 → 0.80 band also paints a 0.20 mm cyan line round the face's 45°
  bevel**, because the lettering and the bevel are at the same print Z. SPEC §11.
- **Die, tile and gauge take no swaps at all**, and the die must not share
  a plate with either shell: its show face and bevel occupy print 0 → 2.00.
- Underside colour is cyan-on-black or white-face-black-text:
  `-D under_scheme="cyan"|"white"`.

## The one dimension that needs a gauge

The rocker cut-out is **13.65 ±0.05 × 9.05 ±0.05** into a 1.6 mm wall.
`case.scad` carries the **finished** size. The 9.05 short axis is a Z
dimension in the print and is trusted; the 13.65 is an XY hole at ±0.2 and
is **not**. Print `part="gauge"`, apply slicer XY hole compensation or
ream, and accept on go/no-go.

## Renders

**Engineering views** — OpenSCAD preview, fast, flat-shaded. These are for
looking at geometry.

```sh
./render_views.sh                 # all views
./render_views.sh hero face       # just those
```

**Marketing renders** — Blender/Cycles, real materials, lit pips, from
`tools/render.py`. Geometry comes from `render_parts.scad`, split by
MATERIAL (black PETG / the cyan deboss floors and seam band / the five lit
pips) rather than by printed part, because that split is what the
two-colour print actually produces.

```sh
just marketing                    # the whole set, into img/marketing/
just marketing "hero face"        # just those
SAMPLES=512 WIDTH=3600 just marketing   # print quality
```

Nothing in the set is hand-tuned: every camera, light rig and material
lives in `tools/render.py` and every mesh is generated, so re-running
after a geometry change is one command. That is deliberate — three open
items (`SPEC.md` §11) could still move geometry.

**The pip colours are not decoration.** Each of the five is lit by its own
LED and the schematic assigns them by meaning — NW white power, SW red
0/NO, centre blue STATUS, NE emerald 1/YES, SE white link. `PIP_LEDS` in
`tools/render.py` carries that mapping and it is checked against the
board's LED positions, not remembered.

**Honesty rule for the lit shots**, and it is a rule and not a
preference: every marketing view lights **all five pips**, which is a real
state and one in which pip-to-pip bleed is invisible. Shots with *some*
pips dark are the ones that could market something the part cannot do,
because tile crosstalk is unverified (`SPEC.md` §7.7.1). The only such
images in the set are `tile-bleed-*.png`, which are explicitly a pass card
for the print test and not a prediction.

## Gates

`just gates` runs the **shipping** configuration —
`rocker_mode="e"`, `cap_style="tight"`, **`sw3_prop=true`** — across the
seats `e` and `c`.

The keycap's place on the face depends on the switch being at board
(86.59, 60.00), which is where it is. `sw3_prop=true` pins that: move the switch
and the gate fails instead of quietly drawing the key somewhere else. The gate
does not check `SW3` against the board edge; `just pcb-verify` does.

**If the switch ever moves**, the fallback is
`-D cap_style="baseline" -D sw3_prop=false` — a 22.0 × 21.0 key on the
wordmark baseline, needing nothing from the board. See `SPEC.md` §7.6 and
`docs/EU-COMPLIANCE.md` §4.5.
