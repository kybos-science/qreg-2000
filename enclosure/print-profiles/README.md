# Slicer profiles

**Canon is [`docs/print-profile.md`](../../docs/print-profile.md).** These
files are a convenience, not the source of truth: if a number here and a
number there disagree, the document wins and the file is stale.

**UNTESTED.** No slicer is installed on the machine these were written on.
They are the settings from §4 of the document transcribed into Orca's key
names. Import them, read every value against the document, and slice a test
before trusting them.

| file | what |
|---|---|
| `kybos-qreg2000-0.10-finish.json` | the shells, the keycap and the die — Orca **process** profile |
| `kybos-qreg2000-0.15-tile.json` | the tile only — 0.15 mm, for the 12 mm web bridge (§5) |
| `kybos-petg-black-matte.json` | Orca **filament** profile, matte black PETG |

## Importing into Orca / Bambu Studio

Orca process profiles inherit from a printer-specific system profile, and
this repo cannot know which printer you have. **Set `"inherits"` to your
own base process profile before importing** — e.g.
`"0.20mm Standard @BBL X1C 0.4 nozzle"` — then
*File → Import → Import Configs…*.

Or, equivalently and with less to go wrong: start from your own working
PETG profile and type in §4.1 of the document. It is 20 fields.

## Two things these files CANNOT carry

1. **The seam painting.** Painting the Z seam into the square NE corner is
   per-object, not per-process. It is a manual step every time. §4.2.
2. **The filament changes.** The swaps at Z 0.40 / 0.60 / 0.70 / 0.80 /
   11.70 go in with the layer slider, per plate. §2.

Neither of them is optional and neither is in the JSON. Do not read a
successful import as "the profile is loaded".
