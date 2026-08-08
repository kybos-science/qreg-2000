# Kybos QREG-2000 — rev A enclosure

Two-shell printed case for the 70 × 50 mm QREG-2000 board. Design rationale
lives in [`SPEC.md`](SPEC.md); geometry in [`case.scad`](case.scad)
(parametric OpenSCAD — every dimension is a top-of-file variable).

External size: **76.6 × 57.4 × 22.0 mm**. Both shells print **without
supports**.

> `case.scad` is render-verified: all parts render clean; exported STLs are
> checked into `stl/`. Re-run step 1 only after editing parameters — and
> after ANY geometry edit, run the interference gate (SPEC §13):
> `openscad -o /tmp/fit.stl -D 'part="fitcheck"' case.scad` — the render
> stats must say `Volumes: 1` (zero enclosed volume = nothing collides).

## 1. Export STLs

Install [OpenSCAD](https://openscad.org) (macOS: `brew install --cask openscad`), then:

```sh
cd enclosure
openscad -o stl/qreg2000-base.stl -D 'part="base"' case.scad
openscad -o stl/qreg2000-lid.stl  -D 'part="lid_print"' case.scad   # already flipped for printing
```

Preview the whole thing (PCB + battery ghosts included) with
`part="assembly"` in the GUI. Useful knobs before exporting:

| Variable | Default | When to change |
|---|---|---|
| `led_windows_through` | `false` | `true` for opaque filament — open holes, fill with hot glue as diffusers |
| `use_logo_svg` | `false` | `true` to deboss `brand/kybos-mark-mono.svg` instead of the quincunx pips (check the preview — SVG import quality depends on your OpenSCAD version) |
| `micro_text` | `false` | `true` for resin orders only: tier-2 descriptor + Greek tagline + RST/BOOT labels |
| `font_name` | Liberation Sans Bold | `"Michroma"` if you installed the brand stand-in face |
| `insert_hole` | 3.2 | match your heat-set insert brand's spec |
| `base_chamfer` / `reveal_ch` / `lid_chamfer` | 1.2 / 0.4 / 1.0 | the facet language (docs/DESIGN.md) — leave alone unless your printer's first layers flare |

## 2. Print (FDM, PETG)

**Filament: translucent/clear PETG** — the brand wants internals visible, and
the LED windows rely on it. Any brand's "clear PETG" works; expect frosted
glass, not window glass (that's the look).

| Setting | Value |
|---|---|
| Nozzle / layer | 0.4 mm / 0.2 mm |
| Perimeters | 3 |
| Infill | 25 % (mostly walls anyway) |
| Supports | **None** |
| Orientation | `stl/qreg2000-base.stl` as exported (bottom on plate); `stl/qreg2000-lid.stl` as exported (outer face on plate — debossed marks print crisp against the sheet; smooth PEI recommended) |
| Bridging | the rocker (13.7 mm) and USB (10 mm) wall openings bridge; stock bridging settings handle this — accept slight sag, it's inside a cutout |

~55 g / ~3 h total for both shells.

**After printing:**

1. Melt the 4 × M2 heat-set inserts into the boss tops (soldering iron,
   ~230 °C for PETG) until flush. Do this **before** anything else goes in.
2. Test-fit a USB-C cable through the left cutout; if your printer shrinks
   holes, a needle file on the chamfered mouth fixes seating in seconds.

## 3. Order (translucent resin service)

For the full "iMac move" — a genuinely water-clear case:

- **JLC3DP** (jlc3dp.com, ships EU): upload both STLs → process **SLA** →
  material **8001 / transparent resin** → no other options needed.
  ~€10–16 for the pair, ~1 week to the EU.
- Alternatives: PCBWay 3D (UTR-8100 transparent), any local SLA shop.
- Set `micro_text = true` before exporting — resin resolves the 1.4 mm
  descriptor line and RST/BOOT labels that FDM cannot.
- Clear resin yellows slightly with UV over months; that's patina, not
  failure. A 2 K clear coat slows it if you care.
- Heat-set inserts work in resin but push in gently at lower temp; or ask
  the service to tap M2 (skip — inserts are cheaper).

## 4. Assembly

Hardware per unit: 4 × M2×14 pan head, 4 × M2 heat-set inserts,
1 × KCD11 rocker (13.5 × 9 perforate variant — see SPEC §13.3), 1 × JST
PHR-2 pre-crimped 2-pin pigtail + heatshrink, copper foil tape (conductive
adhesive, ≥50 mm wide), conductive fabric-over-foam gasket 3 mm (two
5 × 5 mm cuts). See SPEC §7.1 and §10 for example parts and costs.

1. **Rocker**: solder the JST-PH pigtail leads to the KCD11's 4.8 mm tabs
   and heatshrink the joints **before** snapping the switch into the
   south-wall cutout from outside (SPEC §6.2 — straight faston pigtails
   don't fit behind the wall; solder is the rev A way). The leads route up
   the south raceway later.
2. **Battery**: must be a **protected** 30 × 40 × 10 pouch cell (integral
   protection PCB — the board charger has no over-discharge protection
   until rev H; SPEC §8.1). Drop it into the pocket (40 mm side
   left-to-right). Pass its JST lead through the rib slot and S-bend it
   around the stub rib (this is the strain relief — don't skip the bend).
3. **Board**: seat on the four bosses, USB aligned to the left cutout.
   Plug battery → J3, rocker leads → J4, dressing both up the south raceway.
4. **Shield** (SPEC §7.4): on the lid inner face, stick the 44 × 28 mm
   copper patch inside the debossed outline, first cutting a Ø7
   quarter-notch at the patch corner nearest the NW screw pillar. Run a
   6 mm foil strip from the patch down each square pillar, across its face.
   Stick a 5 × 5 × 3 mm conductive foam pad on each pillar face.
   **Multimeter: patch → each pad face < 1 Ω.**
5. **Close**: lid on (lip registers it), 4 × M2×14 through the counterbores.
   Snug, don't crush — the screws also set the shield foam compression.
6. **Verify**: through the porthole, multimeter from the visible copper to
   board GND (USB shell) — must beep. If not, re-seat the foam pads.

Re-opening for probing: 4 screws out, lid off; the board stays seated on
its bosses. The shield re-makes contact automatically on every close.

## 5. Design language

The form (facets, engraved horizon/beltline, aperture rings, CMF, the
Birth Byte serial plate) is specified in [`../docs/DESIGN.md`](../docs/DESIGN.md)
and argued interface-by-interface in [`SPEC.md`](SPEC.md) §9. Presentation
renders: `part="beauty"` in `case.scad` (preview renders only — CMF colors,
copper/brass/screws shown in place).
