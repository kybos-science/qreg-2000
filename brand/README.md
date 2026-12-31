# Kybos brand assets

Visual identity for the **Kybos QREG-2000** — Dual-Channel Quantum Random Event Generator.

Aesthetic direction: **Lab-Grade Y2K** — Y2K-futurism chrome × 2000s instrument
nameplate vernacular × vintage research-instrument lineage.

## Files

| File | What it is |
|---|---|
| `kybos-digital.svg` | Digital mark for dark backgrounds |
| `kybos-avatar.svg` | Square avatar master with circular crop clearance |
| `kybos-github.png` | GitHub avatar exported at 1000 × 1000 |
| `kybos-mark.svg` | Hardware mark ("Superposition Five"), chrome on navy |
| `kybos-mark-mono.svg` | Primary mark, one-color master — silkscreen, engraving, stamps |
| `kybos-badge.svg` | Orbit Badge — box, sticker, merch |
| `kybos-cube.svg` | Uncollapsed Die — secondary mark |
| `kybos-birthbyte.svg` | Birth Byte template — per-unit packaging mark (9 pips = unit's first 9 bits) |
| `kybos-lockup.svg` | Horizontal lockup: mark + wordmark + descriptor |
| `silkscreen/gen_kybos_logo_mod.py` | Generates the KiCad 10 footprint (regenerate after editing geometry) |
| `silkscreen/kybos_logo.kicad_mod` | 12 mm F.SilkS footprint for `schematics/qreg.kicad_pcb` |

`kybos-badge.svg` and `kybos-lockup.svg` contain live text (Helvetica Neue/Arial +
Menlo fallbacks). **Outline the type before sending to any printer** (Inkscape:
Path → Object to Path). Target display face for final type: Eurostile Extended /
Microgramma; open-source stand-ins: Michroma, Jura.

## Palette

| Name | Hex | Use |
|---|---|---|
| Space Navy | `#0B1526` | ground |
| Quantum Cyan | `#4FC3E0` | orbits, accents on dark |
| Cyan (print) | `#1F8FAD` | accent on light grounds |
| Silkscreen White | `#F2F5F3` | one-color marks on dark |
| Ink | `#111827` | one-color marks on light |
| Indicator Amber | `#FFAF3C` | LED readouts only |
| Chrome gradient | `#FDFEFF → #C9D4DE → #8FA1B3 / #46586B → #7E93A6 → #E6EFF6` | hard stop at 49→51% = the horizon line |

## Source terminology

Use **quantum avalanche noise** for the QREG-2000 source and **quantum noise**
in Liminal’s invitation to explore. The source name describes the physical
mechanism. The fraction of measured noise attributable to it is unquantified.

## Nameplate tiers

1. `QUANTUM RANDOM EVENT GENERATOR` — tight spaces
2. `DUAL-CHANNEL QUANTUM RANDOM EVENT GENERATOR` — canonical, use everywhere
3. `DUAL-CHANNEL QUANTUM AVALANCHE RANDOM EVENT GENERATOR` — board silkscreen only

Tagline: **"Let the die be cast."** · Greek `ΑΝΕΡΡΙΦΘΩ ΚΥΒΟΣ` reserved for silkscreen
and engraving.

## Rules

- One-color marks must survive at 12 mm; never add colors to the mono master.
- Chrome gradient is vertical with a single horizontal specular break — never diagonal.
- Amber and gold appear only where physically real (LEDs, ENIG plating,
  copper shield foil, brass inserts).
- Motion, when any: slow orbits (~26 s/rev), never bounce or glitch.

## Physical surfaces (canon since the rev A design review — `docs/DESIGN.md`)

The product design language is **premium-Apple discipline carrying Y2K's
emotional payload**: every Y2K feature (visible screws, porthole, status
lights, translucency, instrument nameplate) must earn its place by Apple
rules — few perfect details, nothing arbitrary, nothing fake.

- The **horizon break** (49→51 %) may be made physical: exactly one
  engraved horizon line per surface family, never two.
- A-surface marks are **relief** (deboss/engrave), never stickers. The one
  sanctioned sticker is the **Birth Byte serial plate**
  (`kybos-birthbyte.svg`, serial `KYB-2000-NNNNN · BORN bbb·bbb·bbb`), in
  a recessed locating outline on the underside.
- Windows show the working shield, never bare electronics. Translucency is
  the honesty motif: the second color of the product is its interior.
- Greek tagline `ΑΝΕΡΡΙΦΘΩ ΚΥΒΟΣ`: silkscreen and engraving only.

## License

The hardware, firmware, and documentation of this project are open source
(CERN-OHL-P 2.0 / Apache 2.0 / CC-BY 4.0). **The Kybos name and these marks are
not licensed for use as a source identifier**: build the design freely, but
derived or cloned products must use their own name and logo. Reproducing the
marks unmodified to refer to this project (reviews, documentation, builds of the
official design) is fine.
