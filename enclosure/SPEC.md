# Kybos QREG-2000 — Enclosure rev A (printed)

Design document for the rev A two-shell printed case. Companion files:
`case.scad` (parametric OpenSCAD source, section references below;
**render-verified** — all parts render clean, STLs in `stl/`, and the
`fitcheck` interference gate passes at zero enclosed volume, §13) and
`README.md` (print/order/assembly instructions).

Design mandate: **balance aesthetics, cost and function (shielding)**. Every
decision below is argued against those three axes.

---

## 1. Overview

Two shells:

- **Base ("tub")** — floor, all four walls, battery bay, M2 bosses, USB-C and
  rocker cutouts. Prints flat on its bottom face, no supports.
- **Lid** — near-flat plate carrying the clamp pillars, shield porthole, LED
  windows, button pinholes, shield-foil pillars, and all brand marks. Prints
  outer-face-down, no supports.

The split line is at the **top of the walls** (z = 20.4). The lid is the
service door: 4 × M2 screws off → full access to the test-point row, TP4/TP5,
and TP9 for probing. The RF shield lives on the lid's inner face and re-makes
ground contact automatically on every close (§7).

Material intent: **translucent PETG** (FDM) or translucent resin (print
service). Translucency is load-bearing for the brand ("iMac move") *and* for
function: the charge/status LEDs need no light pipes, just locally thinned lid
windows (§6.4).

## 2. Coordinate conventions

- **Board frame** (used by the PCB and this spec's inputs): origin at board
  **top-left**, x → right (0–70), y → **down** (0–50). All connector/LED/TP
  coordinates in the mandate are in this frame.
- **SCAD frame** (used in `case.scad`): x identical; `y_scad = 50 − y_board`
  (so +y points "north"/up-the-drawing); z up from the exterior bottom face
  (z = 0). Helper `function by(y)` in the code does the conversion; every
  feature in the code is written with board-frame numbers passed through
  `by()`, so the code reads like this spec.

## 3. Z stack-up (external height 22.0 mm — on target)

| Layer | z range (mm) | Height | Rationale |
|---|---|---|---|
| Floor | 0 – 1.6 | 1.6 | 8 layers @ 0.2; stiff enough at this span |
| Battery bay | 1.6 – 12.0 | 10.4 | 10 mm pouch + 0.4 slack (pouches must NOT be compressed) |
| PCB | 12.0 – 13.6 | 1.6 | given |
| Headroom | 13.6 – 20.4 | 6.8 | tallest part = JST ~6.0 → 0.8 margin; buttons 4.3, USB 3.2, ESP32 2.4 |
| Lid plate | 20.4 – 22.0 | 1.6 | thinned to 0.8 at LED windows |
| **Total** | | **22.0** | |

## 4. Footprint (and the one target we cannot hit)

Gaps (board edge → cavity wall): left 0.4 (USB), right 3.0 (antenna overhangs
2.5 + 0.5 air), north 0.4, **south 3.0 = wire raceway** (§8). Walls: 2.0 mm
north/south (south hosts the KCD11 snap; 2.0 is inside its 1–3 mm panel
range), 1.6 mm left/right.

- **External: 76.6 (W) × 57.4 (D) × 22.0 (H) mm.**
- **Deviation from the ≤70 × 54 × 22 target:** the board itself is 70 mm wide,
  so 70 mm external width is geometrically impossible with any wall at all
  (minimum ≈ 70 + 0.4 + 3.0 gaps + 1.6 + 1.6 walls = 76.6). Depth exceeds 54
  by 3.4 mm, all of it the south raceway — without it there is no legal path
  for the rocker and battery wires to reach the topside J3/J4 connectors
  (board-to-wall gap elsewhere is 0.4 mm; a 24 AWG wire needs ≥ 2 mm).
  Height target met exactly. **Deviation accepted in design review**
  (TXU-9): the board is 70 mm wide, 76.6 external is fine.

Exterior corners r 3.0; cavity corners r 2.0 (keeps ≥ 1.6 mm wall on the
corner diagonal).

## 5. Shells, fastening, board mounting

### 5.1 Fastener decision: M2 heat-set inserts (not printed threads)

The lid is opened for **probing** — this is a bench instrument, so tens to
hundreds of open/close cycles, and the shield contact (§7) depends on
consistent clamp force. Thread-forming screws into printed PETG pilot holes
cost €0 extra but strip after ~10–20 cycles and lose preload before that.
Brass M2 heat-set inserts (Ruthex-style, M2 × 4.0 mm, Ø 3.6, into Ø 3.2
pilot) cost ≈ €0.10/pc — **€0.40 per unit** — and are rated for the life of
the part. Function wins at negligible cost. *Decision: heat-set.*

**Screw length (fit audit)**: **M2×14**, not ×12. Stack arithmetic: 14 −
0.8 lid web − 6.8 pillar − 1.6 PCB = 4.8 mm below the board → the **full
4.0 mm insert is engaged** (M2×12 gave only 2.8 mm — acceptable fallback,
not preferred for a lid opened hundreds of times). The insert pocket is
5.5 deep, so the screw tip has 0.7 mm spare below the insert. Same price
(DIN 7985 A2 M2×14 is stock everywhere).

### 5.2 Clamp stack (one screw does board + lid)

There are only four mounting holes, so the same M2 clamps both shells and the
board — with the useful side effect that closing the lid also torques the
board down onto its bosses (flat reference for the shield-foam compression):

```
M2×14 pan head → lid counterbore (Ø4.2 × 0.8)
  → lid pillar (Ø5, hollow Ø2.4, length 6.8, lands on board top)
    → PCB hole (Ø2.2 plated, at (3,3) (3,47) (58,2.5) (45,47) board frame)
      → base boss (Ø6.5, floor→z12.0) with heat-set insert in top
```

Engagement: 14 − (0.8 remaining lid + 6.8 pillar + 1.6 PCB) = 4.8 → **full
4 mm insert engaged**, tip 0.8 into the free pilot bore (pocket 5.5 deep).
The PCB must keep a **Ø 6 mm top-side component keep-out** at each hole
(pillar Ø 5 + tolerance) — encoded as a blanket exclusion in the fitcheck
occupant model (§13). With the screws out, the board still sits located
on the bosses (insert bosses double as seats), so probing with the lid off
needs no extra fixturing; the battery is below and does not push the board.

Bosses at (3,3) and (58,2.5) merge into the adjacent walls — intentional,
adds stiffness. Lid registration: a 1.2-deep, 1.5-wide perimeter lip
(0.25 clearance), notched around the two pillars that sit near walls.

## 6. Interfaces (function checklist items)

### 6.1 USB-C, left wall — insertion depth ✓ (audited worst-case)

Cutout **10 × 4.2 mm** at board (x=0, y≈27), z 13.1–17.3 — centered on the
plug-shell axis (receptacle center z 15.2; the old 4.0 cutout was 0.1 off
axis). Left wall 1.6 mm; the receptacle shell protrudes 1.0 mm past the
board edge and the board-to-wall gap is 0.4 mm, so the shell face sits
**0.6 mm below the exterior surface**. A **1.4 mm** 45° chamfer opens the
exterior mouth to 12.8 × 7.0. Worst-case aftermarket overmold (12 × 6.5):
its nose sinks ~0.25 mm into the chamfer, so full seating needs only
~6.9 mm of exposed plug barrel — typical cables expose 8–9 mm (USB spec
minimum mating length 6.65). ✓

### 6.2 Power rocker, south wall — datasheet-verified ✓

Panel-mount **KCD11** (KCD1-11 family / RS-001G). Datasheet numbers (§13.3
sources): perforate **13.5 ±0.5 × 9.0 ±0.5**, bezel 15 × 10.5, overall
rocker-top→terminal-tip 19 ±0.2, snap body ~13.2 × 8.8, terminals 2 ×
**4.8 mm faston tabs** (0.4 thick), snap panel range 1–3 mm.

- Cutout printed at **13.7 × 9.2** (+0.2 FDM shrink compensation, inside
  the +0.5 datasheet tolerance), centered at board **x = 34.0**,
  z 2.3–11.3. *Audit fix: at the old x = 35.5 the 13.2 mm body clipped the
  (45,47) boss by 0.35 mm (proven by fitcheck, 5.97 mm³); at 34.0 the body
  clears it by 0.8 mm and still sits under J4 (body span x 29.5–41.5).*
- 2.0 mm wall is inside the 1–3 mm snap range. ✓
- Body + terminals intrude 14 − 2 (wall) = **12 mm past the interior wall
  face** — into the under-board strip south of the battery pocket; 7 mm of
  free run remains to the pocket's south rib. ✓
- The bezel sits ~1.5 mm proud of the exterior wall and the rocker crown
  ~5 mm — normal rocker-switch proudness on a **side** wall; the case
  still sits flat. (Earlier "flush" wording corrected.)
- **Wires (kitting decision, closes old §12 Q1)**: **hand-solder** a
  pre-crimped JST-PH pigtail to the tabs + heatshrink. A straight fully
  insulated 4.8 mm faston receptacle needs ~10–12 mm beyond the tab tip
  and only 7 mm exists before the battery rib — straight faston pigtails
  physically don't fit. Solder + heatshrink needs ~4 mm and lets the wire
  exit sideways immediately: tabs → U-turn (24 AWG bend r ≈ 2.5 fits the
  7 mm strip) → south raceway → **J4 (35.5, 46)**. Kitting: one JST **PHR-2
  pre-crimped 2-pin pigtail**, 150 mm (Adafruit 261-style, ≈ €0.30; AliExpress
  10-packs ≈ €0.10/pc), cut to length, + 2 heatshrink sleeves. No-solder
  alternative if kits must be solderless: **flag (90°) insulated 4.8 mm
  faston** receptacles — they turn the wire sideways within ~7 mm; test-fit
  before committing. ✓

### 6.3 Antenna keep-out, right side ✓

Antenna position **confirmed from the board layout**: the module and its
overhanging antenna span board y ≈ 18.4–31.6 at the right edge. Cavity
extends 3.0 mm past the board's right edge (antenna overhang 2.5 + 0.5
air). Wall is plain 1.6 mm PETG along the entire edge — comfortably
covering the required y 17–33 RF-transparent band — with no metal, no
foil, no bosses, no inserts within 8 mm of the right board edge (nearest
metal: insert at board (58, 2.5) = 12 mm away; shield foil ends at board
x = 45.5 = 24.5 mm away). 1.6 mm PETG at 2.4 GHz costs < 0.5 dB, so the
wall is **not** thinned — uniform wall keeps strength and prints cleaner. ✓

### 6.4 LEDs — visibility ✓ (no purchased light pipes)

Primary path (translucent PETG / translucent resin): lid thinned from 1.6 to
**0.8 mm** from the inside:

- CHRG red (9, 44.5) + FULL green (13, 44.5): one 10 × 4 mm window pocket.
- STATUS blue (54, 7.5): Ø 5 round pocket.

6.8 mm of air + 0.8 mm translucent wall gives a soft glow spot per LED —
distinct at 4 mm LED pitch. Fallback for opaque filament: drill nothing —
print the provided pockets through (`led_windows_through = true` parameter)
and fill with hot glue, the classic zero-cost diffuser. No Ø 3 mm commercial
light pipes fit an 0603 at this pitch anyway. ✓

### 6.5 Buttons — pinholes

RESET (44, 8.5) and BOOT (44, 16): **Ø 1.4 mm pinholes** through the lid
(spec said 1.2; 1.4 accommodates FDM hole shrinkage and still rejects
fingers). Paperclip/SIM-tool travel: 6.8 headroom − 4.3 actuator = 2.5 mm
past the lid before contact. Debossed `RST` / `BOOT` labels are in the
`micro_text` parameter (default off for FDM, on for resin — 2 mm text does
not survive 0.4 mm nozzles). Both pinholes pierce the shield foil; punch the
foil through the holes after applying it (§7.4). ✓

### 6.6 Test access — lid removal ✓

All probing targets (TP row y=2 x 8–29, TP9 (2,16), TP4 (48.1,18.9), TP5
(54,18.5)) are on the board top face; 4 screws off → lid off → everything
exposed, board still seated on its bosses (§5.2). ✓

### 6.7 Porthole (brand + honest engineering)

**Ø 14 mm** through-hole in the lid at the shield-zone centroid, board
(23.5, 15.5), with a 1.0 mm exterior chamfer bezel. The copper foil patch on
the lid inner face **spans the hole**, so the window shows the shield itself —
never bare analog. (You see the adhesive side of the tape: thin clear
acrylic over copper — reads as satin copper. Deliberate.) The porthole is
fully inside the patch (hole edge ≥ 5 mm from every patch edge).

### 6.8 Bottom window — skipped

The board-back logo silkscreen faces the battery bay; a floor window would
mostly show battery pouch. Optional per mandate → **skipped** for rev A.

## 7. Shield system (the "function" axis)

Goal: a grounded conductive plane over the analog SHIELD ZONE, board rect
(1.5, 1.5)–(45.5, 29.5), grounded at TP8 (29, 2) and TP9 (2, 16), that
survives unlimited lid open/close cycles with no tools.

### 7.1 Parts (purchasable)

| # | Part | Example | Qty/unit | Est. cost |
|---|---|---|---|---|
| S1 | Copper foil tape, **conductive adhesive**, ≥ 50 mm wide | 3M 1181 (50 mm), or generic "copper foil tape conductive adhesive 50 mm × 5 m" (~€8/roll) | 44 × 28 mm patch + 2 strips | < €0.30 |
| S2 | Conductive fabric-over-foam EMI gasket, **3.0 mm thick**, conductive PSA one side | Würth 302x FoF series, Laird/T-Global FoF sheet, or generic "conductive foam gasket 3 mm" sheet | two 5 × 5 mm pads | < €0.20 |
| S3 | M2 hardware from §5 | — | — | — |

### 7.2 Mechanism

- **Patch**: 44 × 28 mm foil on the lid inner face over the zone. A 0.2 mm
  debossed outline frame on the lid inner face marks exact placement
  (`case.scad` §L6) — no measuring at assembly.
- **Ground pillars**: two 5 × 5 mm square pillars molded into the lid inner
  face over TP8 and TP9, faces at z 15.1 = **1.5 mm above the board**.
  Pillar/foam **centers are offset from the pads toward the board edges** —
  TP8's at board (29.0, 0.5), TP9's at board (1.2, 15.0) — because
  centered pads would land on neighboring components (Q2, a ~1.1–1.3 mm
  SOT-23 whose body sits 1.5 mm south of TP8's pad; D2, a SOD-123 with a
  body edge ~2 mm from TP9). The 5 × 5 foam still fully covers both
  Ø 1.5 mm target pads; TP8's foam overhangs the board top edge, where
  nothing is. (`sp8_c` / `sp9_c` in `case.scad`.)
- **Foil-down-the-pillar**: a 6 mm-wide strip of the same S1 tape runs from
  the patch, down each pillar's side, across the pillar face (conductive
  adhesive makes the strip-to-patch and strip-to-pillar-face joints).
- **Contact**: a 5 × 5 × 3 mm S2 foam pad sticks (its conductive PSA) onto
  the foil on each pillar face. On lid close the pad compresses 3.0 → 1.5 mm
  (**50 % compression** — middle of FoF working range), pressing its
  conductive fabric onto the TP8/TP9 pads.

### 7.3 Reliability across cycles ✓

- FoF gaskets are rated > 10⁵ compression cycles; 50 % compression gives
  ± 0.5 mm of tolerance absorption (lid bow, print error, foam set).
- Clamp force comes from the four M2 screws through rigid pillars — the same
  event that closes the lid creates the contact; there is no separate step
  to forget.
- Fabric wipes the gold/HASL TP pad slightly on each close — self-cleaning.
- **Verified against the actual layout**: the pillar/foam offsets above
  were set from board data so the compressed foam touches only the TP pads
  — clear of Q2 (SOT-23) and D2 (SOD-123). Any future re-spin that moves
  parts near TP8/TP9 must re-check the 5 × 5 foam footprints at
  (29.0, 0.5) and (1.2, 15.0).
- Foil sits at z 20.4, tallest part under it is a 4.3 mm button (top 17.9):
  2.5 mm air even before considering that button tops are grounded frames.

### 7.4 Assembly & verification (repeated in README)

1. Stick patch inside the debossed outline. 2. Run the two strips down the
pillars. 3. Stick foam pads on the pillar faces. 4. Pierce the foil through
the two button pinholes with a pin from outside. 5. **Continuity check**:
multimeter from patch (through porthole!) to each foam pad face — < 1 Ω.
6. Close lid, power on, re-check patch-to-board-GND through the porthole.

## 8. Battery bay, retention, strain relief ✓

- Pouch (30 × 40 × 10) mounts **rotated**: 40 wide × 30 deep, at board frame
  x 7–47, y 2–32. This clears (a) the boss column at board (3, 47)… i.e. the
  SW boss, (b) the ~14 mm rocker intrusion along the south strip.
- **Pocket**: ribs 1.6 wide × 8 tall on west/south/east (pocket 40.8 × 30.8,
  +0.4 slack each way); two Ø 3 posts near the north wall close the fourth
  side. Battery drops in, cannot translate; the board 0.4 mm above it
  prevents lift. Zero-rattle option: one 20 × 20 × 1 mm PU foam square on
  the pocket floor (do **not** use thicker — pouches must not be compressed).
- **Strain relief**: battery leads exit through a 6 mm slot in the south rib
  (x 19–25) and S-bend around an offset stub rib (x 17–27, 1.6 south of the
  main rib) — a two-wall labyrinth; a yank on the JST loads the ribs, not
  the pouch tabs. Then along the under-board strip and up the raceway to
  **J3 (22, 46)**.
- **Raceway**: the 3.0 mm south gap (§4) is the vertical wire channel for
  both the battery pair (to J3) and the rocker pair (to J4). Wires clear the
  lid lip (lip bottom z 19.2; wires lie against the board edge below 17).

### 8.1 Battery safety

What the geometry already provides, stated as requirements:

- **No compression, no rattle**: the pocket is 0.4 mm oversize in every
  axis and the bay is 0.4 mm taller than the pouch — the cell is located
  by ribs, never squeezed. The only allowed padding is the optional
  1 mm PU foam square (§8); nothing thicker.
- **Strain relief**: the two-rib labyrinth (§8) means a pull on the JST
  lead loads printed ribs, not the pouch's tab welds.
- **No fasteners aimed at the cell**: all four screws run vertically
  through bosses *beside* the pocket; no screw tip, insert, or metal part
  faces the pouch. The rocker body intrudes south of the pocket, clear of
  the cell.
- **Thermal separation**: the charger IC sits on the PCB top face — the
  far side of the board from the cell — with the 1.6 mm FR-4 and the
  0.4 mm air gap between them. (< 1 W total budget; no vents needed.)
- **Protected cell mandatory** (formal requirement from design review):
  the board's charger has **no over-discharge protection until rev H**,
  so rev A units must ship/build with a pouch cell that has an integral
  protection PCB (30 × 40 × 10 protected cells are standard). Kit lists
  and the shop page must state this.
- **User-interaction surface**: rocker, LEDs, USB-C, and porthole only.
  The battery is internal and **non-user-serviceable in normal use**; the
  lid opens with 4 screws for service/probing by someone who read this
  document.

## 9. Aesthetics (design language — full rationale in `docs/DESIGN.md`)

The rev A form is a **faceted ingot** with an engraved instrument face.
All of it is exterior-additive or shallow-subtractive: no internal
clearance changed (fitcheck re-proven, §13).

- **Silhouette** (`base_chamfer`, `reveal_ch`, `lid_chamfer` in
  `case.scad`): 1.2 mm 45° bottom lift chamfer (floats the body on a
  shadow line), a 0.8 mm V-groove reveal at the parting line (the seam is
  drawn, not hidden — the lid reads as a thin plate on a body), and a
  1.0 mm 45° top facet returning the lid face like a machined cover
  plate. All three obey the 45° rule in the documented print
  orientations — still support-free.
- **Engraved lines** (all shallow + narrow, so they bridge cleanly when
  the lid prints face-down): one **horizon groove** across the lid face at
  the 49→51 % break (the brand's chrome horizon made physical); one
  **beltline** around the body at the rocker centerline (the rocker crown
  interrupts it, deliberately); **lens rings** around the porthole and the
  STATUS window; **marker rings** around the RST/BOOT pinholes; a
  **capsule outline** unifying the CHRG/FULL window pair; a 0.4 mm
  countersunk rim on each screw counterbore (the four A2 pan heads are
  worn openly, as jewelry).
- **Face composition**: the horizon splits the face ~50/50. North field =
  instruments (porthole hero at the shield centroid; STATUS ring and
  quincunx pips sharing the x = 54 column). South field = nameplate facia:
  `KYBOS QREG-2000` debossed 0.4 at 3.2 mm caps; `micro_text = true`
  (resin) adds the tier-2 descriptor, the Greek tagline `ΑΝΕΡΡΙΦΘΩ ΚΥΒΟΣ`
  (silk/engraving only, per canon), and `RST`/`BOOT` labels.
  `use_logo_svg = true` swaps the pips for `../brand/kybos-mark-mono.svg`
  at 14 mm (> 12 mm brand minimum).
- **CMF**: both shells **clear/natural translucent** (PETG frost, or
  water-clear SLA). The second color is the truth inside: copper shield in
  the porthole, brass inserts through the bosses, A2 screws, black rocker,
  LED light through the thinned windows. Amber/gold only where physically
  real. Sanctioned variant: light-smoke translucent lid over clear base.
  Rejected: opaque shells, metallic/painted filaments, added accent
  colors.
- **Markings**: relief only on A-surfaces. The one sticker is the **Birth
  Byte serial plate** (32 × 16 mm, template `brand/kybos-birthbyte.svg`,
  serial `KYB-2000-NNNNN · BORN bbb·bbb·bbb` + regulatory text) placed in
  a debossed locating outline on the underside (`sticker_*` params).
- **Porthole**: stays open — the copper is touchable, and §7.4's
  continuity check probes through it. Window over the shield, never over
  bare analog; no other windows.

## 10. Cost summary (per unit, rev A qty ~10)

| Item | Cost |
|---|---|
| PETG, ~55 g both shells | ≈ €1.40 |
| 4 × M2×14 + 4 × M2 heat-set inserts | ≈ €0.60 |
| Copper tape + FoF gasket cuts (§7.1) | ≈ €0.50 |
| KCD11 rocker | ≈ €0.40 |
| JST PHR-2 pre-crimped pigtail + heatshrink (rocker leads, §6.2) | ≈ €0.35 |
| **Total added by enclosure** | **≈ €3.30 (FDM)** / ≈ €10–16 (resin service, §README) |

No ventilation features: < 1 W dissipation, sealed case is fine (and better
for the shield and dust).

## 11. Height accounting (the thinness audit)

22.0 mm external, every millimeter argued: 10.0 cell + 0.4 no-compression
slack + 1.6 PCB + 6.0 JST receptacle + 0.8 headroom margin + 1.6 floor +
1.6 lid = 22.0. The 0.8 margin is **not free**: it is the reserve for the
mated PHR-2 plug latch above the 6.0 mm bare receptacle (see §12). Going
thinner means a thinner cell or side-entry JSTs — component changes, not
enclosure changes. The design makes 22.0 *read* thinner instead: lift
chamfer, V-reveal, top facet (§9).

## 12. Open questions

1. Confirm the **pouch lead exit side** of the chosen LiPo (assumed exit on
   a 40 mm edge, toward the slot; if it exits on a 30 mm edge the leads
   simply take one extra bend — geometry already tolerates it). Must be a
   **protected cell** either way (§8.1).
2. **Measure the mated J3/J4 height** (PHR-2 plug seated in the 6.0 mm
   receptacle) on the first build. The fitcheck occupant models the bare
   receptacle; the 0.8 mm headroom margin is the reserve for the plug
   latch. If a mated plug exceeds 6.8 mm above the board, the fitcheck
   occupant must be updated and the case grows — do not discover this at
   lid-close.

Resolved: antenna y-extent confirmed at 18.4–31.6 (§6.3); TP8/TP9 foam
footprints verified against layout via offset centers (§7.2/§7.3); the
76.6 × 57.4 footprint deviation is accepted (§4); `case.scad`
render-verified, STLs in `stl/`; **KCD11 wire dress decided — hand-solder
pre-crimped JST-PH pigtail (§6.2, fit audit: straight faston pigtails
physically don't fit)**; fit audit passed (§13).

## 13. Fit audit & regression gate (TXU-9, 2026-08-08)

Product-owner mandate: *"make sure that with the enclosure design, the
actual rocker switch dimensions and so on, everything fits together
nicely."* Answered with math, not eyeballs: the interference check is now
**permanent CAD**.

### 13.1 The `fitcheck` gate

```sh
openscad -o /tmp/fit.stl -D 'part="fitcheck"' case.scad
```

`fitcheck` = `intersection()` of both shells with an occupant model of
everything real inside the case. **PASS = zero enclosed volume** — the
render stats read `Volumes: 1` (only the outer void). Intended contact
planes (boss tops under the board, pillar feet on it) leave zero-volume
coincident-face sheets; any *real* collision shows `Volumes: ≥ 2`, and the
exported STL shows exactly what collides and by how much.
**Run it after every edit to shells, occupants, or board positions.**

Occupants (`occ_*` modules in `case.scad` §[5], also drawn as the assembly
ghosts): PCB slab 70 × 50 × 1.6 at z 12.0; ESP32-C6 module 13.2 × 16.6 ×
2.4 with its 2.5 mm right-edge overhang; USB-C 9 × 7.3 × 3.2 with 1.0 mm
left overhang; JST J3/J4 bodies 12 × 6 × 6 at (22,46)/(35.5,46); buttons
6 × 6 × 4.3 at (44,8.5)/(44,16); a 2.0 mm everything-else blanket over the
whole board **minus** the documented-bare zones (Ø 6 annuli at the four
mount holes, 6 × 6 shield-foam footprints at `sp8_c`/`sp9_c` — these are
PCB layout rules, not modeling conveniences); battery pouch 40 × 30
modeled at the full 10.4 bay height (worst legal case); KCD11 body
13.2 × 8.8 × 14 deep from the panel exterior face.

### 13.2 Findings & fixes (this audit)

Baseline run caught **two real collisions** (5.97 mm³ + 0.27 mm³):

1. **KCD11 body vs (45,47) boss** — at rocker x = 35.5 the 13.2 mm body
   clipped the boss by 0.35 mm (x 41.75–42.10, z 2.4–11.2). *Fix: rocker
   moved to x = 34.0 (0.8 mm clear, still under J4).*
2. **Board NW corner vs cavity fillet** — the r 2.0 cavity corner bulge
   overlapped the sharp 70 × 50 board corner by 0.26 mm; NW is the only
   corner with 0.4 mm gaps on both sides (verified against
   `schematics/qreg.kicad_pcb`: Edge.Cuts is a sharp rectangle). *Fix:
   local corner relief squares that one cavity corner; min corner-diagonal
   wall 1.28 mm, accepted.*

Non-collision fixes from the same audit:

3. **M2×14 replaces M2×12** — full 4.0 mm insert engagement instead of
   2.8 (§5.1/§5.2); insert pocket deepened to 5.5 for tip clearance.
4. **USB-C cutout** re-centered on the plug axis (z 13.1–17.3, h 4.2) and
   chamfer widened to 1.4 for worst-case 12 × 6.5 overmolds (§6.1).
5. **Rocker cutout** now datasheet-driven: 13.5 × 9 + 0.2 FDM shrink
   compensation, inside the +0.5 tolerance (§6.2).
6. **Quincunx pips moved** (57,35)→(57,33) model frame: the NW pip deboss
   overlapped the STATUS LED window, locally thinning its 0.8 web to 0.4
   and letting the pip glow. Cosmetic, but on the hero face.
7. Faston size corrected in docs: KCD11 tabs are **4.8 mm**, not 2.8.

Post-fix run: **PASS, 0.000000 mm³ enclosed** (volume computed from the
exported intersection STL). Positional checks, verified against the same
parameters the shells are built from: LED windows cover CHRG (9,44.5) and
FULL (13,44.5) with ≥ 2 mm margin and STATUS Ø5 is centered on (54,7.5);
porthole Ø14 at (23.5,15.5) = shield-zone centroid, edge ≥ 5 mm inside
the foil patch; TP row (y=2, x 8–29), TP4, TP5, TP9 all top-face and
exposed with the lid off.

### 13.3 KCD11 datasheet sources

Perforate 13.5 ±0.5 × 9 ±0.5 and 4.8 mm terminals: Finglai KCD1-11-2P
(manufacturer page, 13.5×9 family). Bezel 15 ±0.1 × 10.5 ±0.1, overall
19 ±0.2, 0.4 mm terminal stock: Jameco RS-001G (KCD11) series drawing.
Panel range 1–3 mm: multi-source consensus (no single sheet states it) —
**snap-fit the switch into the first printed base before building more**.
Note the 14 × 9 / 13.8 × 9.2 cutouts quoted by some retailers are other
KCD11 variants; buy the 13.5 × 9 perforate (KCD1-11 / KCD5-101 family).
