# Kybos QREG-2000 rev A — JLCPCB order package

Everything in this directory is generated. To rebuild:

```
python3 schematics/gen_production.py          # BOM + CPL + rotation audit
# gerbers/drill: see "Regenerating the gerbers" at the bottom
```

Board: **70.0 × 50.0 mm**, 2 layers, 103 placed components, 326 solder joints
(8 of them through-hole). Source of truth is `schematics/qreg.kicad_pcb`.

---

## 1. What to upload where

| File | Where |
|---|---|
| `qreg_gerbers.zip` | the **"Add gerber file"** drop zone at <https://cart.jlcpcb.com/quote> |
| `qreg_bom.csv` | PCB Assembly → **Upload BOM** |
| `qreg_cpl.csv` | PCB Assembly → **Upload CPL / Pick-and-Place** |

Do not unzip the gerbers first — upload the zip as-is.

`rotation_audit.csv` is **not** uploaded. It is your bench reference for the
placement-preview step (section 4), which is the step that decides whether this
order succeeds.

---

## 2. Options to select in the web UI

Defaults that are already correct are marked ✓ — you still want to eyeball them.

| Option | Set to | Why |
|---|---|---|
| Base material | FR-4 ✓ | |
| Layers | **2** | |
| Dimensions | auto-detects 70 × 50 mm | if it reads anything else, the Edge.Cuts layer did not come through — stop |
| PCB Qty | **5** | |
| Product type | Industrial/Consumer electronics ✓ | |
| Different design | 1 ✓ | single design, not a panel |
| Delivery format | **Single PCB** | **not** panelised — see section 3 |
| PCB Thickness | **1.6 mm** ✓ | |
| PCB Colour | your choice (green is cheapest and fastest) | |
| Silkscreen | White (auto-set by mask colour) | |
| Surface Finish | **LeadFree HASL** | RoHS. This board is for EU sales; do not pick leaded HASL |
| Outer Copper Weight | **1 oz** ✓ | 35 µm, what the design was routed for |
| Via Covering | Tented ✓ | |
| Min via hole size/diameter | **0.3 mm/(0.4/0.45mm)** ✓ | smallest drill on the board is exactly 0.3 mm |
| Board Outline Tolerance | ±0.2 mm ✓ | |
| Confirm Production File | **No** (optional) | JLC's own pre-production check; cheap insurance on a first order |
| Remove Order Number | **Specify a location** | otherwise JLC drops its order number anywhere on the silkscreen, possibly on the visible top face. Tell them: *bottom side* |

### Assembly options

| Option | Set to | Why |
|---|---|---|
| PCBA Type | **Economic** | 2-layer, ≤50 pcs, single-sided placement, and (since 2025) Economic does support through-hole. Standard costs more and buys nothing here |
| Assembly Side | **Top Side** | every placed part is on top. The only bottom-layer object is `G1`, a copper-only logo with no pads |
| PCBA Qty | **5** | |
| Tooling holes | Added by JLCPCB ✓ | |
| Confirm Parts Placement | **Yes** | ~$3. On a first order with polarised parts that have no reliable rotation table, have their engineers check orientation. This is the single best money you can spend here |

---

## 3. Panelisation — read this before choosing

**Order as single boards, not a panel.**

`U1` (ESP32-C6-MINI-1) is deliberately placed so its **body overhangs the east
board edge (X = 120 mm) by 3.5 mm** — the module hangs off the edge so its
antenna radiates into free air instead of over the ground pour. Measured from
the board file: module body extends to X = 123.5 mm; silkscreen to X = 123.65 mm.

> **Correction (2026-08-25) — the second half of that sentence is false.** The
> overhang is real, but the ground pour is *not* clear of the antenna. The GND
> pour fills to X = 119.4995 on **both** F.Cu and B.Cu, which is **1.40 mm
> inside** the module's antenna keep-out boundary at X = 118.1 — roughly 60 mm2
> of pour per layer sitting under the antenna's feed end. Verified three ways:
> the fabricated gerbers in `gerbers/` have it, a headless `ZONE_FILLER` refill
> reproduces it, and `kicad-cli pcb drc` reports **zero** copper violations
> because KiCad 10.0.5 silently ignores the keep-out rule area embedded in the
> official ESP32-C6-MINI-1 footprint. Rev A boards are non-conforming to
> Espressif's documented integration conditions, and any CE claim that rests on
> inheriting the module's RED assessment does not hold for rev A as built.
> Rev B must use a **board-level** rule area plus a `qreg.kicad_dru` custom rule
> so DRC actually fails. Do not assume a GUI refill fixes this.

Consequences:

- **No V-score, no mouse-bite tabs, and no rail may touch the east edge.** A
  V-score there would run straight through the overhanging module.
- If you ever do panelise (rev B, volume), tabs must go on the north, south and
  west edges only.
- There is also an intentional **notch in the SE corner**: a 2.0 mm × 11.5 mm
  rectangle removed at X 118–120 mm, Y 88.5–100 mm. It is in `Edge.Cuts` and is
  not a drawing error.

---

## 4. The placement preview — do not skip this

After the BOM and CPL are accepted, JLCPCB shows a rendering of the board with
every part placed. **This is the only authoritative check on rotation**, because
JLCPCB's zero-degree datum is defined by how each part sits *on its tape/reel*,
per LCSC part number — not per footprint. No public footprint→rotation table is
authoritative, and the popular community ones contradict each other.

`qreg_cpl.csv` already carries corrections for the 11 parts where the maintained
tables agree (see `rotation_audit.csv`, and section 6). Everything else is at 0
and needs your eyes.

Walk this list in the preview. Open `ROTATION_CHECKLIST.md` next to it.

**If something is wrong**, fix the `Rotation` column in `qreg_cpl.csv` and
re-upload — or, since you ticked *Confirm Parts Placement*, raise it with the
engineer in the order chat.

---

## 5. Notes to send the fab

Paste into the order remarks:

```
1. U1 (ESP32-C6-MINI-1) intentionally overhangs the east board edge by 3.5 mm.
   This is by design for antenna clearance - not a placement error.
   Please do NOT panelise against the east edge.
2. The notch in the SE corner (2.0 x 11.5 mm) is intentional, per Edge.Cuts.
3. The U1 antenna region is a keep-out. NOTE: on rev A the ground pour
   encroaches 1.40 mm into it on both layers - this is a known defect, not a
   fab instruction. Build the artwork as supplied; do not "repair" it.
4. Two 0.65 mm NPTH holes are the USB-C connector's mounting pegs.
   The four 2.2 mm NPTH holes are M2 mounting holes - please keep unplated.
5. J3 and J4 are through-hole JST-PH; J2's shield legs are through-hole.
   8 through-hole joints in total.
6. Please place the JLCPCB order number on the BOTTOM side.
7. D1 and D2 are MMSZ5240B zeners in SOD-123. Pin 1 is the cathode and must
   connect to the R2/R14 side (the 18 V rail through a 1 MOhm resistor), not
   to ground. Please confirm the placement orientation matches the board
   silkscreen. These are polarity-critical.
```

### Why note 7 exists — check D1/D2 on every order

**D1 and D2 are the avalanche noise sources. They are the product.** Reversed,
the board still powers up, enumerates and lights its pips; only the entropy is
wrong, and you would suspect firmware for a week before suspecting a diode.

They ride out at rotation 0 because JLCPCB's datum is per LCSC part number
(tape/reel orientation, not footprint), and SOD-123 is a part the community
rotation tables disagree about — so `rotation_audit.csv`, which only corrects
the 11 parts where the tables *agree*, leaves these two to the placement
preview.

**Verify on arrival, before powering anything.** The reliable method needs no
interpretation of the silkscreen bar: meter on continuity, one probe on the
silver end cap of **R2** nearest D1 (the component's own end cap is
electrically its pad and far easier to hit than a 1.6 mm target), the other on
**D1's striped end**. A beep means the stripe is on the rail side, which is
correct. Repeat for **R14 → D2**. Then check the remaining boards by eye
against the first.

The 2026-08-21 batch came back correct.

---

## 6. Cost expectation (5 boards, Economic PCBA)

Prices as published at the time of writing — treat as an estimate, the live
quote governs.

| Line | Estimate |
|---|---|
| PCB fabrication, 5 × 70 × 50 mm 2-layer | ~$2–10 |
| PCBA setup fee (Economic) | $8 |
| Stencil | $1.50 |
| **Extended-part feeder fee: 14 × $3** | **$42** |
| Assembly, 326 joints × 5 × $0.0016 | ~$2.61 |
| Hand-soldering labour (through-hole J3/J4) | ~$3.50 |
| Components for 5 boards | ~$41.75 |
| Confirm Parts Placement | ~$3 |

The feeder fee is the largest controllable line. See section 7.

---

## 7. Part tiers

38 unique part numbers: **21 Basic, 3 Preferred, 14 Extended.**

On **Economic** PCBA only Extended parts carry the $3 feeder fee → **14 × $3 = $42**.
(On Standard PCBA the model is different: $1.50 per unique part, Basic included,
= 38 × $1.50 = $57. Another reason to stay on Economic.)

R9/R19/R45 were moved from `C105588` (Yageo RC0603FR-07100RL, Extended) to
**`C22775`** (Uniroyal 0603WAF1000T5E, 100 Ω ±1 % 0603, **Basic**, 7.3 M in
stock, $0.0023). That took Extended from 15 to 14 and saved one feeder fee.

The remaining 14 Extended parts are all genuinely necessary — they are the
module, the regulators, the connectors, the ESD parts and the switches. None has
a Basic equivalent in the same footprint.

---

## 8. Regenerating the gerbers

```
cd schematics
KC=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
$KC pcb export gerbers --output ../production/gerbers \
    --layers "F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts" \
    --no-protel-ext --subtract-soldermask qreg.kicad_pcb
$KC pcb export drill --output ../production/gerbers/ --format excellon \
    --drill-origin absolute --excellon-zeros-format decimal \
    --excellon-oval-format route --excellon-units mm \
    --excellon-separate-th --generate-map --map-format gerberx2 qreg.kicad_pcb
cd ../production/gerbers && zip -j ../qreg_gerbers.zip *.gbr *.drl *.gbrjob
```

Gerbers and the CPL share one coordinate frame: no auxiliary origin is set, so
both are in absolute board coordinates (the board occupies X 50–120, Y 50–100).
If you ever set an aux origin, you must re-export **both** or every part will be
placed at an offset.

---

## 9. Silkscreen state

JLCPCB clips silkscreen silently where it would land on a pad, so silk warnings
never block an order — but unreadable designators cost you at bring-up. Silk
DRC warnings went **273 → 103** for this order:

- **20 footprints were plotting their LCSC part number onto the silkscreen** at
  1.27 mm (the `LCSC` property was on `F.SilkS` and not hidden). This printed
  strings like `C25803` across the south-central area, on top of real
  designators. Now hidden on all 22.
- **9 reference-designator pile-ups fixed** by nudging 6 labels: `R161/R162/R163`
  (three near-identical names overlapping), `J3/J4` (LiPo vs rocker — a genuine
  mis-plug hazard), `C18/LED4/R44`, `LED5/R35/U4`, `R28/U5`, `R29/L1`.
  **Zero reference-vs-reference collisions remain.**

Known and deliberately left alone:

- The branding text `KYBOS QREG-2000` / `ΑΝΕΡΡΙΦΘΩ ΚΥΒΟΣ` in the SE corner
  overlaps `SW3` and `J5` and will be partly clipped. Cosmetic only, hidden by
  the enclosure, and re-placing brand artwork is a design call — **rev B**.
- 43 `silk_over_copper` and 47 `silk_overlap` warnings remain, all minor
  clipping of footprint outlines. Not worth the churn on a 5-board prototype.
- 12 `silk_edge_clearance` warnings are U1's silkscreen running off the east
  edge — expected, because U1 deliberately overhangs (section 3).
