# Vendored third-party footprints

Footprints that KiCad 10 does not ship, copied into the repository so a bare
clone builds without a global library configured. Each entry records where it
came from, when, and under what licence.

## `kybos.pretty/SW_Kailh_Choc_V1_1.00u.kicad_mod`

Kailh Choc v1 (CPG1350) low-profile keyswitch, 1.00u keycap cutout — the
COLLAPSE button, `SW3`.

- **Source:** [kiswitch/kiswitch](https://github.com/kiswitch/kiswitch),
  `library/footprints/Switch_Keyboard_Kailh.pretty/SW_Kailh_Choc_V1_1.00u.kicad_mod`
- **Retrieved:** 2026-08-26
- **Licence:** dual **MIT** and **CC-BY-SA 4.0**, at the recipient's option
  (kiswitch README, "License"). We take it under **MIT**, which is compatible
  with this project's CERN-OHL-P hardware licensing without imposing
  share-alike on the board as a whole.
- **Attribution:** kiswitch contributors; the library credits
  [ai03](https://github.com/ai03-2725) as its baseline.

**It must be the `V1` variant, not `V1V2`.** The V1V2 footprints add a second
set of pin holes so one board can accept either a Choc v1 or a Choc v2, and
those extra holes are not interchangeable with the v1-only land — the rev B
brief calls this out explicitly.

**The three mounting holes are non-plated and must stay that way.** In the
file they are `np_thru_hole`: the central Ø3.45 mm stem clearance and two
Ø1.9 mm locating pegs. Plating them would foul the switch's plastic bosses.
They belong in the **separate non-plated drill programme** in the fab package
— when exporting drill files, do not merge PTH and NPTH into one file.

The `(model ...)` line points at `${KICAD6_3RD_PARTY}`, which this project
does not define. That is cosmetic: it affects the 3D viewer only, and the
enclosure's occupant model is generated from the board's footprint geometry
(`enclosure/gen_occupants.py`), not from the 3D model.
