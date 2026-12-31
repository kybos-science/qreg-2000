# Rev A enclosure — three divergent concepts (drawing-board pass)

> ## 📜 HISTORICAL RECORD — REV A. Read for *why*, never as *what to build*.
>
> This is the drawing-board pass that produced rev A. The shipped design is
> **[`../SPEC.md`](../../../enclosure/SPEC.md)** (rev B). Everything in the "Shared facts"
> block below is rev A and is now wrong: the board is **96 × 68 × 1.55 mm**
> (not 70 × 50 × 1.6), the case is **24.60 mm** tall (not 22 / 18.5 / 13.2),
> **no battery is supplied**, and the M2 hole coordinates are rev A's.
>
> Cite this file for a *reason a past decision was made* — never as a reason a
> new one must follow.

Response to the design review that sent the "faceted ingot" back: three
**completely different** printed-enclosure directions, each answering the
review's questions (height, CMF, marking, self-explanatory features) a
different way. Massing-level OpenSCAD (`concept-a/b/c.scad`, renders in
`renders/`) — evocative CMF studies at honest external dimensions, not
print-ready engineering. None requires a board respin.

**Shared facts** (all three): board 70×50×1.6, components top-only;
USB-C left edge (y≈27); KCD11 rocker on a pigtail (13.5×9 snap cutout,
1–3 mm wall); battery = 30×40×6.5 protected pouch on a pigtail to J3 —
**its position is free**; JST latch ≈6.0 is the tallest top-side part;
antenna zone at the right board edge stays plastic-only (no metal within
8 mm); the grounded shield is copper foil on the lid inner face with
conductive-foam pads onto TP8/TP9 (rev A pattern, unchanged in spirit in
all three); M2 clamp stack through holes (3,3)(3,47)(58,2.5)(45,47).

**Why the old case was 22 mm**: it stacked a 10 mm cell under the board.
With the actual 6.5 mm pouch the same stacked architecture is 18.5 mm —
and moving the battery beside the board gets to 13.2 mm.

**Engrave or print? (plain answer)** On a printed case you don't engrave
afterwards — marks are modeled into the part and simply print (debossed
= recessed). That costs nothing, never wears off, and is crisp when the
marked face prints against the build plate. "Engraving" as a separate
process (laser/CNC on plastic) adds cost and chars edges — not worth it
on FDM. If you want *color*, not just relief: pause-and-swap the
filament at 0.6 mm so the recessed marks print in a second color
(Concept A), or wipe acrylic paint into the grooves (Concepts B/C).
Stickers stay banned from A-surfaces; the Birth Byte serial plate keeps
its recessed outline on the underside in all three.

---

## ROUND 8 — THE COLLAPSE BUTTON MOVES TO THE FACE (locked: candidate A)

Owner override after the r7 renders: "the square button on the right
looks good but **the button on the top is saying PRESS ME and it's a
no-brainer affordance**." The east-wall pick is superseded; the button
moves to the top face. Source of truth: `concept-a-r8.scad`
(params `variant`, `led_state`, `show_grid`, `show_finger`).

### Calibrated map (hardware sign-off; their earlier §4 had a y-flip)

Frame: board x = model x − 3.3, board y = 55 − model y. Model-frame:
sanctuary (hard veto, deboss OK) x 5.3–36.3 / y 32.4–53 · shield foil
(no plunger through) x 4.8–48.8 / y 25.5–53.5 · antenna radiator
x 71.4–76.9 / y 23.1–36.8, metal ≥ 8 mm radial · verified-empty board
corner x 66.3–73.3 / y 5–13 (7 × 8 mm) · 5-LED south bank
x 30.3–45.3 / y 21–24, guides fan north.

### The two candidates, and what killed B

- **A — SE front-right (LOCKED)**: Ø/□10 cap **kissing the margin
  corner (x = W−5, y = 5)**, centre (66.6, 10); switch directly under it
  at board (63.3, 45), inside the verified-empty zone, 12+ mm from the
  radiator, no module move, no pillar conflict. `r8a-*`.
- **B — NE + Greek swap (owner's sketch)**: rendered honestly
  (`r8b-*`, cap capped at Ø8, kissing x = W−5 / y = D−5) and killed by a
  fact nobody had: the **H3 clamp-boss pillar at model (61.35, 52.45)**
  collides with any cap Ø ≥ ~8 near the NE grid corner; board-side a
  B3F is flat-out blocked (H3 + the 8 mm rule) and even a 6×6 SMD tact
  threads three constraints at 0.1–0.4 mm margins. The module-move
  rescue was **rejected outright** (geometric-maximum 8 mm slide, zero
  residual margin, full east-half reroute, antenna demoted from
  Espressif's optimal edge-midpoint, and it kills A + the wall
  fallback; the RF delta itself would be ≤ 1 dB — fragility and lost
  fallbacks were the argument). B stays in the record as the no-margin
  variant.

### The type solve (A) — OWNER-FINAL: the r6 band, uniformly scaled

Two owner corrections landed here. First he killed the quincunx-corner
reflow ("the qreg 2000 needs to be next to it [the button] … the greek
letters on the top right … the top left is empty like in the original
design"). Then he overruled the ⅓-cap hierarchy fix: **"the typeface
should be smaller, of all blue letters, kybos, qreg 2000 and the
tagline … proportionally smaller."** Final answer: the whole blue band
scales **uniformly by k = 52.6/66.6 = 0.78979** into the compressed
field x = 5 → 57.6 (button west flank − 4 gutter). The r6 composition
— half-cap ratio, shared y = 10 rail, same relative air — simply
shrinks. All spans re-derived by measurement (they agree with pure
scaling to < 10 µm, as they must — glyph metrics are linear in size):

| Element | Final metrics |
|---|---|
| KYBOS | Audiowide **3.791** / sp 1.06, X = 4.6067, ink 5.00→26.33 (measured width 21.328, LSB 0.393) |
| QREG-2000 | Audiowide **1.8955** / sp 1.20 — **cap 1.868 = ½ KYBOS cap, restored** — right-keyed x = 57.6: X = 35.452, ink 35.59→57.60 (width 22.012, LSB 0.136); air after KYBOS **9.26 mm = r6's 11.73 × k**; sits on the cap's west flank |
| descriptor | Michroma **0.8293** / sp **1.1499 (r6 spacing carries)** — uniform scale re-justifies automatically: X = 4.890, ink 5.00→57.595 (measured 52.5948 vs 52.60 target) |
| Greek | dark tier, **not part of the scale** — r6 NE keys unchanged (GR_X 47.040, x = W−5, cap top y = D−5) |
| NW quadrant | empty (as r6) |
| button | unchanged: cap kisses x = W−5, y = 5 |

**Honest flag — the descriptor is now below printability.** Michroma
strokes ≈ 0.10–0.15 mm at size 1.05 (the r6 flag) become
**≈ 0.08–0.12 mm at 0.8293**. A 0.4 mm nozzle can't render that even
with the r6 mitigations: the +0.10–0.15 offset-widen that rescued 1.05
would more than double these strokes and fill Michroma's counters
(R/A/O blob) before reaching a reliable 0.25 mm groove. The trade,
owner's call at case.scad time:
- **(a) accept it dark/near-invisible** — proportional purity, the
  descriptor becomes a ghost line (it still reads on renders and press
  photos, not on the print);
- **(b) descriptor rides slightly larger than proportional:
  size 1.0 / sp 0.950 (solved, same method: A+B·s = 55.23 pre-scale)**
  — the minimum that survives a 0.4 nozzle with +0.12 offset-widen and
  0.12 mm layers; ~20 % oversize vs proportional, visually minor;
- (c) scale the whole band a touch less aggressively (larger gutter
  sacrifice or tuck the button 1–2 mm — not recommended, the 4 mm
  gutter system is clean).
Recommendation: **(b)** — it preserves the owner's proportional read at
arm's length and actually prints. Renders carry the strict proportional
version (massing can't show stroke failure); decide (a)/(b) on the
first print plate. Grid: `r8a-grid-face`.

### The cap — the second plateau

Beveled-**square** plateau, **10 → 8.2 face, 45°, 0.9 proud — exactly
the die plateau's relief**, corners r2.1 (die's r4 scaled), blank,
body-black, one Ø6 × 0.35 concave finger dish: the little die shows
"1", the big die answers (`r8a-two-plateaus`). Concave = display,
convex/proud = control. Chamfered square counterbore mouth echoes the
bevel stack; square bore self-keys the cap against rotation.

### The switch (hardware ruling folded in)

A B3F on the face is out even at A (12×12 metal reaches 6.1 mm from
the radiator). Face switch = **PTS645SM43, 320 gf, 6×6 SMD (LCSC
C221880)** under the preloaded printed cap — the r7 finding carries:
cap mass + 0.1 mm preload + hard end-stop is most of perceived
quality; 320 gf keeps it distinct from the 250 gf RESET class. Stack:
board top 9.6 + switch ≈13.6 → printed plunger boss under the cap
bridges to the lid bore with ~0.3 mm preload. **The r7 wall notch gets
cut at fab regardless** (trivial cost): the B3F-4055 wall carrier stays
a drop-in swap through bring-up if the face switch disappoints.

### Interaction deltas (owner-locked)

- ~~**NO hold gate** — press = instant roll (the rocker handles bag
  safety). Supersedes r7's 150 ms gate everywhere.~~ **Superseded
  2026-08-22 at rev A bring-up: roll fires on RELEASE, not on press.**
  Roll-on-press cannot be reconciled with a long-press gesture on the same
  button — the verdict lands at T0+1.0 s, two seconds before pairing fires at
  T0+3.0 s, so every reach for pairing threw a die first and nothing could
  retract it. Releasing under 3 s rolls; a release that already fired pairing
  does not. The cost is the "instant" feel; the rocker still handles bag
  safety.
- **3 s long-press = BLE pairing: APPROVED** (SE white blinks feedback).
- Roll theater **retuned 2026-08-22 at rev A bring-up**: 56→3.3 Hz over
  3.0 s on a *quadratic* ramp (a fast blur that collapses into a visible
  teeter, rather than an even slow-down), verdict hold 6 s unchanged, exhale
  1.2 s → 2.0 s. R7's 40→8 Hz over 1.0 s read as a blink, not a measurement.
- **Theater blackout, added 2026-08-22 at rev A bring-up:** for the whole
  roll (spin, hold, fade) every pip except the two roll pips goes dark —
  STATUS exhales to full off over 200 ms rather than parking at its trough,
  and both white truth-tellers blank. With NW and SE solid and STATUS still
  glowing, the verdict had to compete with three other lights, and a
  fault-blinking NW actively fought it. The truth-tellers stop displaying, not
  sensing. Supersedes R7's "held-breath heartbeat" (STATUS parked dim) and the
  invariant that STATUS is never fully off while powered — during a roll the
  red/green pips make "alive" unambiguous. A **health alarm still outranks the
  blackout**: bad entropy means the verdict itself is suspect, so STATUS goes
  solid full-bright even mid-roll.
- Everything else from ROUND 7 stands: held-breath
  heartbeat, conditioned verdict bit, 6 s hold, 1.2 s exhale, white
  NW/SE truth-tellers, state matrix.

### Renders (r8)

`r8a-face` ★ · `r8a-hero` · `r8a-finger` (user's-eye, ghost finger) ·
`r8a-two-plateaus` (die + button kinship) · `r8a-grid-face` ·
`r8b-face` / `r8b-hero` / `r8b-grid-face` (for the record, H3-capped Ø8).

### Open (round 8)

- Descriptor printability decision, owner's call: proportional 0.8293
  (near-invisible on FDM) vs 1.0 / sp 0.950 minimum-printable (~20 %
  oversize) — see the type-solve flag; decide on the first print plate.
- PTS645SM43 feel under the preloaded cap vs the wall B3F fallback.
- Board SE corner press stiffness: nearest bosses are (45,47)/(58,2.5)
  — hardware to confirm deflection under 3.2 N or add a tub reaction
  post under the corner.
- Bore/guide check at case.scad time: button bore (square 10.8, centre
  (66.6,10)) vs the NE/SE guide runs — map says clear (guides end
  x ≤ 45.3); confirm with routed guide channels.

---

## ROUND 7 — FEATURE: the collapse button (+ the live pip system)

> **Superseded in part by ROUND 8**: placement moved to the top face
> (candidate A, SE corner); the 150 ms hold gate is deleted (instant
> press); long-press pairing approved. The pip system, roll theater,
> state matrix, cap language and wall-notch fallback all carry forward.

The r6 lock stands untouched (body, die geometry, typography, cyan policy,
rocker z = 9.2, USB z = 11.2, no labels). Round 7 adds the one sanctioned
feature: a **manual roll button** — press it, the die samples live quantum
bits for ~1 s, flickers, and latches an answer. Source of truth:
`concept-a-r7.scad` (params `button_pos`, `cap_shape`, `led_state`).
Hardware is respinning the board so **all five pips become firmware LEDs**
(TP4056 CHRG/STBY become MCU inputs).

### Pip semantics (owner-final; colors LOCKED)

| Pip | Color | Role |
|---|---|---|
| SW | red | roll result **0 / NO** |
| NE | **true emerald** (locked; was green) | roll result **1 / YES** |
| C | blue | STATUS — breathing heartbeat (Mac-sleep register) |
| NW | **white** (locked) | power: charging / full / low battery |
| SE | **white** (locked) | link: USB host open / BLE connected / advertising |

Zero labels on or near the die (owner: "when it's on it's on") — semantics
carried by color, position and motion; the quickstart card teaches it once.
The main diagonal (SW–C–NE) is the instrument: result + heartbeat. The
anti-diagonal (NW, SE) is the machine: power + link — truth-tellers that
never join the show. All five pips now carry glassy clear stubs — the
earlier 3-glassy/2-matte mismatch is resolved; an off pip reads as dark
glass, not a dead indicator.

### Placement study — the physics closes most doors (renders: `r7-place-*`)

The face and walls were mapped against the real board
(`gen_qreg_pcb.py` PLACE dict, U1 @ (62.5, 25), antenna toward +x):

- **Face, NW corner ("Nintendo dome", owner option A)** — composition
  genuinely works (Ø10 dome kissing the x=5 / y=D−5 grid corner, the
  Greek's diagonal counterweight; rendered honestly in
  `r7-place-face-nw`). **Function veto**: face NW sits directly over the
  ANALOG SANCTUARY. The plunger would pierce the shield foil on the lid
  inner face, every press flexes the lid over the TP8/TP9 foam GND
  contacts, and a thumb's capacitance rides the MΩ avalanche nodes —
  **during sampling, i.e. exactly while the roll is measured**. The one
  thing this product must never do is disturb the measurement while
  measuring. Dead on function, not on taste.
- **Face, anywhere else** — the antenna keep-out (8 mm radial from the
  overhung antenna, board y 18.4–31.6) pins any east-field switch to a
  0.5 mm-wide legal slot currently occupied by R34/TP5 routing; south is
  locked typography; west is shield zone. **The face has no vacancy —
  six rounds of composition used it up.** Zero-pinhole A-surface policy
  survives intact.
- **East wall (owner instinct: "maybe on the right")** — the antenna band
  crosses the wall at model y 23.4–36.6: the middle of this wall is
  **RF-dead, plainly**. But the **south end is legal**: button at
  y = 9.2, z = 9.2 keeps ~10 mm radial clearance (> 8 mm rule) for the
  switch-metal envelope. Bonus nobody planned: the board's SE corner
  (x ≥ 63, y ≥ 42) is the **only empty board-edge region on any wall** —
  the switch notch eats nothing.
- **South wall, east of rocker (x = 53.5, clear-span centre)** — legal and
  handsome (`r7-place-south-hero`, `r7-wall-south-btn`), but the switch
  body behind the wall lands on the M2 boss at board (45, 47) / C19 at
  (48.5, 41.5) neighborhood, and the N–S axis (57.4 mm) is the natural
  pickup pinch — a south button gets thumbed on every pickup.
- **Twin controls (owner option B: rocker shifts west, button mirrors)** —
  rendered (`r7-place-twin-*`): the pair reads cramped (1.4 mm air), the
  button centre lands on the M2 boss, it breaks the rocker x-lock, and it
  grants the once-per-session power switch equal billing with THE product
  interaction — false peer symmetry. Its motive ("impossible to press by
  accident") is fully served by the 150 ms firmware hold + flush-ish cap.
- **North wall** — reach-over press shadows the face on desk; back-panel
  semantics. Distant fourth.

**DECISION: east wall, south end — (y = 9.2, z = 9.2), both on the band
datum.** The owner's "right side" instinct survives every check the other
candidates fail: antenna-legal with margin; the only free notch zone;
right-hand index/thumb press at the SE corner (camera-shutter side); the
N–S pickup axis stays button-free; visible in the standard SE hero view
(`r7-place-east-hero`); and in rev B the east end panel is already the
custom polycarbonate part — the button hole there is free, while a south
button would mean milling the extrusion. The band datum rule generalizes:
**the z = 9.2 band is the control rail of the whole body** — rocker on the
south wall, trigger on the east, one rail. Horizon groove dies into the
button bezel exactly as it dies into the rocker (round-3 precedent).

### The part (with hardware's sourcing) + what "satisfying" means

Feel is snap ratio × solidity × sound, not travel length: bench
instruments and stopwatches are short-travel, high-snap, zero-rattle.
Keyboard switches (choc/MX) need ~11 mm of axial depth that no wall has
(≈3 mm behind-wall at board level), read "keyboard" not "instrument", and
their 3–4 mm travel with a wobbly cap is the wrong register — retired.
Panel-mount metal barrels die on the same depth. From hardware's landed
options, the mapping for an east-wall button:

- **Primary: Omron B3F-4055 (12 × 12, ~2.6 N, the loud crisp snap) on a
  vertical micro-carrier** (≈14 × 16 × 1.0 PCB, JST-SH pigtail to the new
  button header), clipped into a printed pocket behind the east wall,
  switch axis horizontal at z = 9.2. Needs a **board notch at the SE
  corner, ≈ board x 63→70, y 42→50** — the empty region; no parts, no
  holes, no reroute. Coordinate with hardware.
- **Fallback (no notch)**: side-actuated SMD tactile (EVQ-P7 class) on
  the main board top at the SE edge, printed cap with a +1.8 mm offset
  nub reaching the actuator. Auto-assembled, €0.10, softer key-fob click.
- Cap mechanics either way: printed cap slides in the wall bore, 0.1 mm
  preload against the switch (kills rattle), hard land on the wall after
  snap — the printed cap's mass + firm end-stop is most of the perceived
  quality. Bench A/B with printed caps before freezing (~€0 to test both).

### The cap — beveled square wins (renders: `r7-cap-{square,round,choc}`)

| Shape | Read | Verdict |
|---|---|---|
| **A · beveled square, 12→10.2, 45°, 0.9 proud** | the die's edge language at wall scale — "press the small die, the big die answers" | **★ chosen** |
| B · round Ø9 dome-dish | instantly "a button", but the only circles in this design language are pips — a wall circle is an off-family element | strong second |
| C · choc keycap verbatim | an orphaned keyboard key on an instrument | retired |

The square echoes without copying: same chamfer angle and 0.9 relief as
the plateau, **no pips, no plateau proportions** — kin, not rival; a
pipped cap would be a fake die (kitsch). It also matches the rocker's
rectilinear language (two squared controls, one rail), self-keys against
rotation (round caps need a D-flat), and a square bore in a vertical
FDM wall prints cleaner than a round one (no overhang sag crown). Face
carries a shallow Ø7 × 0.4 concave finger dish — functional seat first,
quiet "die face one" second. **Color: body-black, blank.** Cyan would
out-accent the horizon line (the single sanctioned line) and read as an
indicator — in this brand, cyan means light. A single blank chamfered
square on an instrument wall explains itself; the no-labels policy holds.

### Interaction spec (firmware handoff)

One paragraph: pressing the button (debounced, **150 ms hold required** —
bag-proof, and a roll is harmless anyway) starts a ~1.0 s roll: SW red and
NE emerald flicker with **live sampled bits** (each display frame shows
the current raw bit: red = 0, green = 1), decelerating 40 → 8 Hz —
roulette decelerando, the last 3 frames at 4 Hz so the landing reads as
deliberate. The center heartbeat **holds its breath** (dips to its 8 %
trough and freezes) while the die rolls; NW/SE never join the show. The
**latched result is one conditioned bit** drawn from the validated stack
at T₀ + 1.0 s (the flicker is raw-stream theater; the verdict is a fair
coin) — winner pip solid 6 s, then a 1.2 s exhale fade; heartbeat resumes.
Press during roll: **ignored** (a measurement in progress can't be
re-asked). Press during hold/fade: instant re-roll. Long-press 3 s:
proposed BLE pairing trigger (SE white blinks feedback) — firmware's call.
Each result is also emitted as a tagged event frame on USB/BLE; streaming
is unaffected (a roll consumes ~100 raw bits + 1 conditioned bit).

| Phase | Duration | SW red | NE emerald | C blue | NW / SE white |
|---|---|---|---|---|---|
| idle (battery) | — | off | off | breathe 4.0 s, 8→60 % | truthful state |
| idle (streaming) | — | off | off | breathe 2.0 s, 8→100 % | SE solid |
| roll | 1.0 s | live-bit flicker, 40→8 Hz | complement | trough hold 8 % | unchanged |
| latch snap | last 0.25 s | final frames 4 Hz | ″ | ″ | ″ |
| result hold | 6.0 s | solid if 0 | solid if 1 | trough 8 % | unchanged |
| fade | 1.2 s | exhale to off | ″ | resume breathing | unchanged |

Breathing curve (owner: "extra 1980s effect", Mac-sleep register): smooth
asymmetric exhale — ~30 % of period rising, ~70 % falling, gamma-corrected
LEDC hardware fade, trough 8 % (never off: alive, not blinking).

State matrix (whole face):

| System state | SW | C | NE | NW (power) | SE (link) |
|---|---|---|---|---|---|
| off | — | — | — | — | — |
| idle, battery healthy | — | breathe 4.0 s | — | off | off |
| BLE advertising | — | breathe 4.0 s | — | off | slow blink 0.5 Hz |
| linked + streaming | — | breathe 2.0 s | — | off | solid |
| charging | — | per above | — | breathe 3.0 s | per link |
| full & plugged | — | per above | — | solid | per link |
| low battery < 15 % | — | per above | — | double-blink / 3 s | per link |
| critical < 5 % | — | per above | — | double-blink / 1 s | per link |
| fault (entropy health / HV) | — | hard blink 4 Hz (only harsh blink in the system) | — | — | — |

Two whites (NW/SE) disambiguate by position + motion; blue-vs-white
by hue and by the center's breathing. First-build check: pick LED
wavelengths apart (royal blue ~465 nm center; neutral white corners).

### Enclosure deltas (→ case.scad port list)

1. **NW + SE pip channels**: Ø1.8 lid channels + clear-filament stubs
   trimmed at the pip well floor — all five pips glassy. NOTE: the
   quincunx sits over the SHIELD ZONE (board (31–39, 21–29) inside the
   (1.5,1.5)→(45.5,29.5) fence), so **no LED may sit under a pip** — all
   five LEDs live outside the fence with bent light-guide runs in the lid
   (r6 guide architecture extended from 3 to 5; ≤ 30 mm run flag carried;
   guide channels must dodge nothing new — the button is on the wall).
2. **East wall**: chamfered square bore 12.4 (mouth 14.8 at 45°) at
   (y = 9.2, z = 9.2); printed cap 12.0 → 10.2 face, 0.9 proud, Ø7 dish;
   0.1 mm sliding clearance, retained by inner flange.
3. **Tub**: printed clip pocket + guide ribs for the B3F micro-carrier
   behind the east wall; battery bay unchanged (cell placement keeps the
   SE strip clear — the bay was already position-free).
4. **Board (hardware)**: SE-corner notch ≈ (63→70, 42→50) for the carrier
   OR SE-edge side-actuated SMD switch; 2-pin button header; 5 LEDs
   outside the shield fence; CHRG/STBY → MCU inputs.
5. Horizon groove dies into the button bezel (rocker precedent).

### Renders (r7)

`r7-place-east-hero` ★ · `r7-wall-east` · `r7-place-south-hero` ·
`r7-wall-south-btn` · `r7-place-twin-wall` · `r7-place-twin-hero` ·
`r7-place-north-hero` · `r7-place-face-nw` (the darling, killed by
physics) · `r7-cap-square` ★ · `r7-cap-round` · `r7-cap-choc` ·
`r7-state-idle` · `r7-state-roll` · `r7-state-yes` · `r7-state-charging`.

### Open (round 7)

- Hardware confirm: SE-corner notch vs board-mounted side tactile (feel
  A/B on the bench with printed caps decides — both caps cost ~nothing).
- Antenna clearance sign-off on the final switch position (concept says
  ~10 mm radial; verify against the routed board + module datasheet).
- White LED choice: one white for both NW/SE (BOM simplicity) — confirm
  brightness matching through 25–30 mm guides (white vs colored dice).
- Long-press = BLE pairing: firmware decision, not blocking enclosure.

---

## ROUND 6 — LOCK-IN (final; the design that goes to engineering)

All owner verdicts, final. Source of truth: `concept-a-r6.scad`; the
one-pager (`renders/onepager-src.html` → `onepager.html`) was **rebuilt
as a clean single-design document** — rounds 1–5 left the page and live
here + in git (the round-5 page source is archived as
`renders/onepager-r5-src.html` until the tree is committed).

### The locks

- **Body**: A2 under-board stack, 76.6 × 57.4 × 18.0; hifi stacked
  bevels with **symmetric bottom** (mirrored 45° + step land).
- **KYBOS = Audiowide** (locked). **QREG-2000 = Audiowide too**,
  right-keyed to x = W−5. **Descriptor = Michroma**, justified
  x = 5 → W−5. **Greek = Jura** (unchanged), right-keyed NE.
- **Cyan = policy** (depth selects color: 0.6 mm deboss → cyan,
  0.25 mm → dark; lid 1 swap + tub 1 swap).
- **Rocker centred on the straight-wall band, z = 9.2** (locked;
  "beautiful"). **USB-C keeps the board-stack datum z = 11.2** and has
  **no text label — no port labels anywhere** (confirmed: the r5 model
  carried a debossed "USB-C" wall label; it is deleted in r6).
- **Die plateau untouched** (19 × 19 × 0.9, chamfer, quincunx) — locked
  geometry, do not edit.

### Final lockup metrics (solved, not eyeballed)

Widths measured from OpenSCAD SVG exports; width is linear in the
`spacing` parameter (W = A + B·s), so tracking is solved exactly.
OpenSCAD's `size` ≈ ascent: measured caps are Audiowide 0.986×size,
Michroma 1.064×size, Jura 0.934×size.

| Element | Face | Size | Spacing | Baseline y | Keys to | Ink span x |
|---|---|---|---|---|---|---|
| KYBOS | Audiowide | 4.8 (cap 4.73) | 1.06 | 10.0 | left, x=5 | 5.00 → 32.01 |
| QREG-2000 | Audiowide | 2.4 (cap 2.37 = ½ KYBOS) | 1.20 | 10.0 (shared) | right, x=W−5 | 43.73 → 71.60 |
| descriptor | Michroma | 1.05 (cap 1.12) | **1.1499 (solved)** | 5.0 (= the margin line) | justified x=5→W−5 | 5.00 → 71.60 (66.60, verified to 8 µm) |
| ΑΝΕΡΡΙΦΘΩ ΚΥΒΟΣ | Jura | 1.7 (cap 1.59) | 1.25 | 50.81 (cap on y=D−5) | right, x=W−5 | 47.10 → 71.60 |

Rationale: one face + one shared baseline = one instrument rail; the
only hierarchy is mass, and it is exact (model-number cap = half the
wordmark cap). Opposite-margin keying gives the pair 11.7 mm of clear
air — the round-5 "crammed" complaint answered structurally. The
descriptor's baseline *is* the y = 5 grid line: the justified line
draws the south edge of the alignment grid.

### Pip fix + verification

The **CSS mockup carried a bug** (owner-spotted): the NW die pip sat at
(5.6, 9.5) — centre-left instead of the quincunx corner. Fixed to
(5.6, 13.4). All five verified against the SCAD quincunx
(`PIPS5 = [[-1,-1],[1,1],[-1,1],[1,-1],[0,0]]` × 3.9 around die
centre): NW(5.6,13.4) SW(5.6,5.6) C(9.5,9.5) NE(13.4,13.4)
SE(13.4,5.6) die-local. **The SCAD was always correct** (confirmed in
the historical r5 renders); only the CSS drifted. Also corrected: the
mockup die's y offset (20.5 → 20.6 = die centre 30.1 − 9.5).

### Page + mockup workflow (carried forward)

The live face mockup now shows only the locked design (lockup buttons
deleted; cyan-mode + guides toggles retained with swap-cost notes).
Tracking in the mockup is fitted by a few lines of JS from the same
math as the SCAD (data-sp = spacing multiplier, data-span = absolute
ink span), so the justified descriptor is exact in the browser too.

### Fonts (final trio, license status)

Audiowide, Michroma, Jura — all **SIL OFL 1.1**, vendored in
`brand/fonts/` with license texts in `brand/fonts/licenses/`
(`audiowide-OFL.txt`, `michroma-OFL.txt`, `jura-OFL.txt`); web subsets
in `brand/fonts/web/` (Jura subset verified to contain the Greek
glyphs). Nothing missing. The other round-5 candidate faces stay
vendored as historical reference.

### Renders (fresh, locked design)

`r6-hero`, `r6-face`, `r6-grid-face`, `r6-edge`, `r6-wall-south`
(rocker on the band), `r6-wall-west` (USB at board datum, unlabeled),
`r6-die` (close-up). OpenSCAD, colorscheme "Tomorrow Night",
`OPENSCAD_FONT_PATH=brand/fonts`.

### Engineering flags (new in round 6)

- **Descriptor stroke width**: Michroma at the justified size has
  ~0.10–0.15 mm strokes — below a 0.4 mm nozzle's XY feature size.
  Options at case.scad time: widen the deboss cut with a 2D
  `offset(+0.10..0.15)`, print the lid at 0.12 mm layers, or demote the
  descriptor to the 0.25 mm dark tier. Verify on the first print
  before locking the swap layer.
- Carried from earlier rounds: light-guide brightness (25–30 mm runs),
  JST mated-latch height vs the 0.8 mm reserve, 0.2 mm first-layer
  chamfer relief for elephant-foot on the visible bottom bevel,
  shield-foam compression dimensioning.

### Open (owner decision pending): cyan top step?

Owner follow-up on the hero: can the "little indentation on the top
bevel" be cyan? Facts: the body carries exactly ONE cyan line today —
the horizon ring at 49 % H (it appears twice in the hero only because
it wraps the corner). The indentation is the 0.26 mm step reveal
between the wide chamfer and the small top bevel (z 17.39–17.65),
currently **dark**. A/B rendered same-crop:
`renders/r6-step-dark.png` / `r6-step-cyan.png`; SCAD param
`step_cyan` (color dressing only, geometry untouched).

**Print math** (lid face-down, plateau on plate; print heights: pip
wells 0.55, face skin 0.9, dark floors 1.15, reveal 1.25–1.51, cyan
floors 1.5): dark = 1 swap at 1.5; cyan = the SAME single swap moved
to 1.25 (side effect: top 0.25 mm of deep-deboss groove walls also
cyan). **Both are 1 swap — cost is not the argument.** Both require
the lid–tub parting line AT the step (lid = face + small bevel); fix
that in case.scad regardless, or the one-swap scheme breaks.

**Recommendation: keep it dark.** (1) Cyan at the step draws a closed
rectangle around the face — reinstates the "enclosed" framing deleted
when `none` beat `box` in round 4. (2) The horizon is the single
sanctioned line; a second ring dilutes it to glow-trim. (3) A vertical
reveal is angle-dependent — a sometimes-visible accent reads as
accident; a shadow gap reads as machining.

**Next: port to `enclosure/case.scad`** — engineering model (walls, M2
boss stack, KCD11 snap, USB clearance, antenna keep-out, shield foil +
foam pads, light-guide channels, tolerances), carrying every number
above as a named parameter.

---

## ROUND 5 — typography, cyan, switch datum, bottom bevel

Locked from round 4: **hifi** body + **none** framing (bare typographic
stack) + bare die plateau + plate nameplate content. Round-5 notes: the
KYBOS/QREG-2000 relationship is "crammed"; must they share a typeface?;
"can all the inner indentations be cyan?"; where does the rocker sit
vertically; is the bottom beveled too; and text must align to explicit
datums.

**WORKFLOW CHANGE (owner):** face graphics now iterate **CSS-first** —
the one-pager carries a live face mockup (true 76.6 × 57.4 proportions,
hifi bevel band + step land drawn, real embedded typefaces, lockup /
cyan-mode / guides switching in the browser). OpenSCAD is reserved for
genuinely 3D questions and ports the winning face design **once**
(parity proof: `renders/r5-lockup-pair-scad.png`). `concept-a-r5.scad`
carries the 3D side: params `lockup`, `cyan_mode`, `bottom_style`,
`rock_zc`, `show_grid`.

### Typography (the main event)

Reference language (specimens live in the one-pager, set in the
licensable stand-ins): Microgramma/Eurostile Bold Extended (Butti &
Novarese — the 2001/Kubrick/hi-fi-faceplate voice), Handel Gothic
(1965 techno-wide), OCR-B/terminal monos (the machine-readable data
voice), NASA worm (single-weight geometric discipline), 1999–2003 Apple
(one brand voice + wide-tracked technical microcaps on the object).
Conclusion: **KYBOS and QREG-2000 should NOT share a typeface** — name
vs data are different voices, which is also what un-crams them.

Lockup variants (`lockup` param, and live in the mockup):
| id | KYBOS | QREG-2000 + descriptor | note |
|---|---|---|---|
| `r4` | Liberation Sans Bold | same | round-4 reference — the crammed one |
| `solo` | Michroma | Michroma | one-face control |
| `pair` ★ | Michroma 4.2 | Share Tech Mono 2.6, baseline-aligned, 4 mm gutter | **recommended** |
| `stack` | Orbitron 5.6 | Share Tech Mono on its own spaced line | most air |
| `wide` | Zen Dots | Share Tech Mono, extreme tracking (~+1.7 em) | Y2K maximal |
| `tech` | Audiowide | IBM Plex Mono | Handel-Gothic flavor |
| `chakra` | Chakra Petch SemiBold | Chakra Petch tracked | one family, two voices |

Greek tagline: **Jura** (brand's listed alternate; only candidate with
real Greek). All faces **SIL OFL 1.1** — commercial use free; TTFs +
license files vendored in `brand/fonts/` (web subsets in
`brand/fonts/web/`, made with fontTools). Liberation Sans (rounds 1–4)
was always a massing placeholder.

### Cyan fills — the plain answer

Lid prints face-down; a filament swap colors every recess floor that
sits at the same layer height. **Depth is the color selector**:
- `policy` (recommended): lockup + descriptor cyan (0.6 mm deep);
  Greek dark by being debossed only 0.25 mm (its floor prints before
  the swap). **Lid = 1 swap, tub = 1 swap (horizon). Total 2.**
- `mid`: only the lockup cyan; descriptor joins the shallow dark tier.
  **Same 2 swaps.**
- `all`: pip wells sit on the raised plateau → different floor height →
  **second lid swap band; 3 swaps total.** Design cost: the two unlit
  pips read as dead indicators (why the brand rule exists), and the
  Greek loses the engraved register. Rendered in the mockup so the
  owner can overrule with eyes open.

### Switch datum & USB

Rule: **free wall features centre on the straight-wall band** (the only
flat zone between bevels). Sym-bottom band = 3.16–15.2 → rocker centre
z = 9.2 (≈ mid-height; cutout 4.6–13.8, legal in the 1.6 mm wall).
Flat-bottom band = 0.8–15.2 → centre 8.0. Aligning the rocker to the
USB datum (11.2) would need the cutout to reach 15.8 > 15.2 — illegal.
**USB-C is exempt**: its shell centre z = 11.2 is the board stack
(1.6 + 6.4 + 1.6 + 1.6), not styling; the mouth keeps the board's datum.
Elevations: `r5-wall-south-{flat-low,flat-band,sym-band}.png`,
`r5-wall-west-usb.png`.

### Bottom bevel — yes, symmetric

`bottom_style="sym"`: mirrored 45° bevel + step land; the section reads
as an extruded faceplate and the horizon groove sits symmetric.
Print truth: all bottom overhangs ≤ 45° → still flat, support-free;
first layer shrinks to 72.2 × 53.0 (adhesion fine); elephant-foot lands
on a visible bevel edge → 0.2 mm first-layer chamfer relief in the
slicer. `flat` remains one parameter away. Renders:
`r5-body-{flat,sym}-edge.png`, `r5-body-sym-hero.png`, and the current
best guess assembled: `r5-hero-pair.png`.

### Alignment grid (all lockups sit on it; `show_grid=true` renders it)

- **5 mm margin ring** inside the face; clears the step-land frame
  (inset 2.2–2.9) by 2.1 mm. Every text block keys to the ring.
- Lockup + descriptor left-key to x = 5; model number baseline-aligns
  to KYBOS with a 4 mm gutter (or its own line in `stack`).
- Greek right-keys to x = W−5; its cap line touches y = D−5 (holds the
  NE corner, diagonal counterweight to the SW lockup).
- The die is an object, not text: board-field centred, owns the middle,
  nothing keys to it. Static reference: `r5-grid-face.png`.

---

## ROUND 4 — plate locked, the body gets a form language

Owner decisions from round 3: **the `plate` wordmark wins** ("I love
plate — rule + lockup + descriptor + Greek deboss") and becomes the
baseline; die stays `plateau` (no ring). Two open notes drive round 4:
the plate's "outer outline I'm not too sure", and "let's make [the box]
a bit Y2K + Apple — it's 3D printed, we can do bevels and different
things". New file `concept-a-r4.scad`, params `body_style` ×
`frame_style`; renders `renders/r4-*.png`. Lockup, descriptor and Greek
deboss are constant everywhere — only framing and body form vary.

### Axis 1 — plate framing (`frame_style`, on the slab reference body)

| Style | What it is | Read |
|---|---|---|
| `none` | bare typographic stack | most confident; nameplate floats; face relies entirely on type quality |
| `rule` | top hairline rule only | the classic instrument move; separates die field from nameplate without enclosing anything |
| `band` | rule above **and** below the strip | reads as a 2001 rack faceplate band; frames the nameplate as an element, not the face |
| `bleed` | rule runs edge-to-edge, dying into the case sides | architectural — the rule becomes a feature of the box, not the graphics |
| `box` | round-3 field frame + rule (current) | the outline the owner doubts; boxes the whole face, most "labeled instrument" |
| `ticks` | corner registration marks + rule | lab-notebook/optical-bench flavor; frames without lines |

### Axis 2 — body form language (`body_style`) — "Y2K + Apple"

| Style | What it is | Cost/notes |
|---|---|---|
| `slab` | rounds 2–3 flat tile (reference) | 76.6 × 57.4 × 18.0 |
| `pillow` | r12 plan, barreled walls (max girth at 45 % height), 6 mm crowned shoulder into a flat 64.6 × 45.4 graphics field, pillowed base with flat landing pad | same 76.6 × 57.4 × 18.0; the iMac/iBook soap; die + plate live on the flat field (crown never touches the graphics) |
| `hifi` | straight wall → wide 45° chamfer → step land → small top bevel | same envelope; Y2K hi-fi faceplate; keeps the horizon groove |
| `capsule` | lozenge plan, r15 fully-radiused ends | **grows to 82 × 57.4 × 18.0** (+5.4 mm) so the board corners stay 0.65 mm inside the shell; iPod-shuffle soap bar |
| `bezel` | tub wraps up around the lid: 2.6 mm graphite rim 1.2 proud, lid field nested inside — two-tone via one filament swap at the tub parting line | **18.0 → 19.2 tall**; the round-3 horizon groove evolved into architecture |

Horizon wall groove carries over on straight-walled bodies
(slab/hifi/capsule); dropped on pillow (barrel walls) and bezel (the rim
*is* the horizon statement).

### Recommendation

1. **SLATE·PILLOW** (primary): `pillow` + `rule`
   (`r4-body-pillow-*.png`). The most literal "Y2K + Apple" answer at
   zero dimensional cost: same footprint, same 18.0 height, support-free
   both parts (barrel ≈ 11° overhang, shoulder ≈ 15° when the lid prints
   face-down). The crowned shoulder gives the box a soft-object presence
   in the hand; the flat graphics field keeps die + plate composition
   exactly as approved. Top rule only — the classic instrument line —
   answers the outline doubt by deleting the box and keeping one line.
2. **SLATE·BEZEL** (alternative): `bezel` + `band`
   (`r4-combo-bezel-band-*.png`, `r4-body-bezel-*.png`). The two-tone
   instrument: graphite rim wrapping a black lid, nameplate band between
   rules — the strongest "2001 bench unit" image, +1.2 mm height and one
   extra filament swap.

`hifi` is a good third (very Y2K, least Apple). `capsule` is the
friendliest object but pays +5.4 mm length and its corner arcs crowd
the frame styles that use the face corners (`box`/`ticks` don't fit it).

### Geometry notes / engineering flags (round 4)

- Die centre and pip quincunx unchanged in all bodies (capsule
  re-centres the board offset with it: `bx()` shifts by (W−76.6)/2).
- `pillow`: nameplate rule/descriptor start at x = 5, flat field starts
  at x = 6 — the outermost ~1 mm of the rule rides the start of the
  shoulder (imperceptible in massing; on the real part the deboss
  follows the surface). Greek tagline moves 52 → 48.5 to stay on the
  flat field. USB wall label omitted in the massing model (curved wall);
  the real deboss drapes the barrel.
- `bezel`: rim overlaps the slab's top chamfer band z = H−0.4..H —
  massing z-fight only, not a print issue; external height 19.2.
- `capsule` + `box`/`ticks` framing: face-corner graphics fall outside
  the r15 corner arcs — pair capsule with `none`/`rule`/`band`/`bleed`.
- All bodies keep A2 internals legal: same board plan, 6.4 bay, JST
  headroom (flat inner ceiling preserved under the graphics field in
  every style), USB-C/rocker positions, antenna keep-out, M2 stack.

---

## ROUND 3 — A2 locked, the character pass

Owner decisions from round 2: **A2 (under-board battery stack) is the
baseline** — 76.6 × 57.4 × 18.0 mm — and A1 is dropped. The five-pip die
display stays ("super clean") and remains the hero. Open questions were
the die surround (circle + frame felt uncertain), the wordmark ("anything
we can do to fancy it up?"), and the box being "very plain". Round 3 is a
**variation matrix** on the A2 baseline (`concept-a-r3.scad`, params
`die_style` × `word_style` × `box_style`; renders `renders/r3-*.png`),
spanning near-minimal to expressive so a point on the curve can be picked.
All marks stay printed relief / layer-swap inlay — no stickers (policy).

### Axis 1 — die surround (`die_style`)

| Style | What it is | Read |
|---|---|---|
| `flush` | pips cut directly into the lid — no plateau, no ring | most minimal; pips float on the plain face; loses the "object on the face" sculpture |
| `plateau` | the raised 19×19×0.9 chamfered die, **no surround** | the die alone, confident; nothing frames it because nothing needs to |
| `ring` | plateau + cyan hairline circle (round-2 current) | names the die as a dial/instrument; the circle re-frames rather than lets it be |
| `plinth` | 26×26×0.5 square pedestal under the plateau | museum piece; die-on-a-plinth, most sculptural |
| `well` | die face sunk 1.1 mm in a chamfered square recess | inverted die, protective, premium shadow line; pips sit below A-surface |

### Axis 2 — wordmark (`word_style`)

| Style | What it is |
|---|---|
| `corner` | KYBOS / QREG-2000 lockup, SW corner, cyan inlay (round-2 current) |
| `spine` | vertical wordmark spine along the east edge, reads S→N; face keeps one axis of asymmetry, south field empties |
| `wall` | KYBOS debossed on the south wall (uncolored relief); face carries only QREG-2000 microcaps — cleanest face |
| `plate` | full-width nameplate strip: hairline rule + KYBOS + QREG-2000 + `DUAL-CHANNEL QUANTUM RANDOM EVENT GENERATOR`; Greek tagline `ΑΝΕΡΡΙΦΘΩ ΚΥΒΟΣ` debossed dark (engraving-equivalent, never cyan) in the NE corner — the 2001 bench-instrument face |

### Axis 3 — box detail (`box_style`)

| Style | What it is |
|---|---|
| `clean` | round-2 slab: chamfers + hairline field frame |
| `horizon` | + **one** physical horizon groove around all four walls at 49 % of height, floor Quantum Cyan via a filament swap in the tub print — the brand's 49→51 % break made physical, ~€0 |
| `ribbed` | horizon + stepped lid reveal + grip-rib grooves on E/W walls (south end, clear of USB) + corner foot pads + Birth Byte recess reads with the feet |

### Recommendation — two points on the curve

1. **SLATE·QUIET** (primary): `plateau` + `spine` + `horizon`
   (`r3-combo-quiet-*.png`). Delete the circle: the plateau already *is*
   a die — the ring re-framed it as a dial and diluted the sculpture.
   The spine empties the south field and gives the face a single vertical
   axis (very instrument, very Y2K) while the die keeps the center. The
   horizon adds exactly one sanctioned physical brand detail at zero
   cost. Adds character; loses nothing of round 2's cleanness.
2. **SLATE·NAMEPLATE** (expressive alternative): `plinth` + `plate` +
   `horizon` (`r3-combo-plate-*.png`). The full 2000s-instrument
   fantasy: rule + lockup + canonical descriptor, Greek debossed, die on
   its pedestal. Denser face — for the shop-page hero shot it is the
   stronger image; in the hand QUIET is calmer.

`ribbed` is shown but not recommended for rev A: grip ribs read
tool-like and the printed grooves collect grit; the idea belongs to the
rev B aluminum extrusion where wall grooves are free.

### Geometry notes / engineering flags (round 3)

- Die centre unchanged at board-field centre (model (37, 30)); every
  `die_style` keeps the same pip quincunx coordinates, so the
  light-guide runs and LED mapping are untouched.
- `well` sinks the pip plane 1.1 mm: lid local thickness at the well
  floor ≈ 0.5 mm — verify shield-foil clearance under the well before
  choosing it.
- The horizon groove dies into the rocker bezel (south wall) and passes
  just under the USB mouth (west wall). Real instruments let parting
  lines cross ports; if it reads wrong on the first print, nudge the
  groove z by ±0.5 mm (one parameter).
- `ribbed` E-wall grooves thin the antenna-end wall to ~0.9 mm — still
  plastic-only (RF fine), but check print strength.
- `plate` pairs with `plateau`/`plinth`/`flush`/`well`; with `ring` the
  circle and the rule nearly touch (0.2 mm) — don't combine.
- Spine inlay sits over the antenna keep-out — it is pigment in PLA, no
  metal: allowed.

---

## ROUND 2 — Slate selected and iterated

The owner picked Slate. Round-2 changes (see `concept-a.scad`, params
`variant` and `die_mode`):

1. **Battery = 602540 protected cell** (6.0 × 25 × 40 mm, ~600 mAh,
   JST-PH pigtail). Two honest variants:
   - **A1 — thin bay**: bay shrinks to 25.8 mm deep →
     **76.6 × 81.8 × 13.2 mm** (5 mm shallower than round 1; stack
     unchanged: 1.6 + 1.6 + 1.6 + 6.8 + 1.6). The bay accepts up to an
     8 mm-thick cell (e.g. ~850 mAh 852540) with zero external change.
   - **A2 — under-board**: 6.4 mm bay under the board →
     **76.6 × 57.4 × 18.0 mm** at the original small footprint
     (1.6 + 6.4 + 1.6 + 6.8 + 1.6). The footprint-vs-height trade,
     side by side.
   - Runtime: 600 mAh ≈ 5–7 h BLE streaming; a 1200 mAh cell ≈ 12 h
     (needs the 8 mm bay headroom in A1, or +2 mm height in A2).
2. **The die IS the status display.** A raised die-face plateau
   (19 × 19 × 0.9, concave pips like a real die) replaces the CHRG/FULL
   capsule, the STATUS port, and all their labels. **No-respin default**:
   bent clear-filament light guides route the three board LEDs to three
   pips — SW = CHRG (red), CENTER = STATUS (blue, the heartbeat;
   firmware can raise its drive current), NE = FULL (green). The lit
   diagonal reads as die-face "3"; NW/SE stay concave black relief,
   completing the Superposition Five — real sculpture, not fake
   indicators. **Verify guide brightness on first build** (25–30 mm
   runs); fallback: slide `die_c` toward the charger LEDs. No letters
   near the pips — the quickstart card explains the die once; the colors
   carry it after that. `die_mode="full"` mocks the **future** option:
   five firmware LEDs in the quincunx, Indicator Amber, the die that
   rolls with entropy — **requires a digital-side board respin**, not
   part of rev A.
3. **RST/BOOT off the face** — under-lid rescue tools (4 screws off =
   service). The A-surface has zero pinholes.
4. **No window is now product policy** — the RF shield stays fully
   internal (Slate already had none).

Round-1 concept text below kept for reference; B and C remain the
fallback directions.

---

## Concept A — SLATE (the thin one)

Battery moves **beside** the board into a south bay → the case becomes a
flat matte-black tile. Biggest footprint, less than half the old height.

- **External 76.6 × 86.8 × 13.2 mm.** Stack: 1.6 floor + 1.6 standoff +
  1.6 PCB + 6.8 (JST 6.0 + 0.8) + 1.6 lid = 13.2. Battery zone: 1.6 +
  6.5 + 0.4 slack = 8.5 < 11.6 ceiling. Footprint depth: 2.0 + 0.4 + 50
  + 1.6 rib + 30.8 bay + 2.0 = 86.8.
- **CMF**: matte black PLA (e.g. Polymaker PolyTerra Charcoal) or black
  PETG; graphics as 0.6 mm recessed pockets whose floors print Quantum
  Cyan via a single filament swap (lid prints face-down; swap at layer 3).
- **Marks**: layer-swap inlay — printed-in color, zero stickers, zero
  post-processing. Face is fully labeled like a bench instrument
  (CHRG/FULL/STATUS ticks, ringed RST/BOOT, nameplate block, battery
  notice) — nothing on the face is unexplained.
- **Features**: no window (sealed instrument — shield works unseen);
  LEDs = Ø1.8 ports with clear 1.75 mm filament stubs trimmed flush
  (zero-cost light pipes); screws 4 × M2 from below into inserts in the
  lid pillars (clean face); rocker on the bay's south wall, SE.
- **Trade**: thinnest and most pocketable; largest desk footprint; the
  south bay adds a second internal compartment (slightly more complex
  base print). Wire runs get *shorter* (battery sits next to J3).

## Concept B — PEBBLE (the friendly one)

Stacked architecture (battery under board) in a fully-radiused warm
soap-bar. Smallest footprint, one jewel: the copper porthole.

- **External 76.6 × 57.4 × 18.5 mm.** Stack: 1.6 + 6.9 (6.5 + 0.4) +
  1.6 + 6.8 + 1.6 = 18.5.
- **CMF**: matte bone / fossil-gray PLA (PolyTerra Fossil Grey or Muted
  White), plan r8 corners, r3 edge roundover. Navy paint-filled deboss.
- **Marks**: debossed 0.4, wiped with Space Navy acrylic; "RF SHIELD"
  ring label under the porthole says what the hole is.
- **Features**: Ø14 porthole floored by the copper shield foil (the one
  visible internal, curated and labeled — never bare electronics); LEDs
  in one debossed capsule labeled CHARGE (red = charging, green = full)
  + STATUS port; **no face pinholes** — RST/BOOT under the lid, service
  = 4 screws (consumer-clean face); screws from below (M2×16 into lid-
  pillar inserts); rocker and USB in soft scooped bays.
- **Trade**: smallest footprint, calmest object; tallest of the three;
  reset requires opening the case (deliberate: it's a service action).

## Concept C — TERRACE (the instrument)

Stacked architecture, but the lid is sculpted: main deck drops to
16.7 mm (buttons only need 5.0 headroom) and a raised terrace runs over
the south JST strip. The step **is** the brand horizon line.

- **External 76.6 × 57.4 × 16.7 / 18.5 mm.** Deck: 1.6 + 6.9 + 1.6 +
  5.0 (buttons 4.3 + 0.7) + 1.6 = 16.7. Terrace: headroom 6.8 → 18.5.
  Shield foam pillars shorten to match the lower deck; same TP contact.
- **CMF**: two-tone — opaque Space Navy PETG tub + light-smoke
  translucent PETG lid (the one translucent element). The smoke is the
  window: it reveals exactly the copper shield patch (labeled RF SHIELD)
  and the board silhouette, softly. No open porthole.
- **Marks**: debossed 0.4; labels paint-filled white; terrace top is the
  nameplate facia (wordmark + pips + CHRG/FULL); LEDs glow through
  locally-thinned smoke windows, no pipes.
- **Features**: 4 × M2 pan heads worn openly in ringed counterbores
  (service interface framed as jewelry — 2 on deck, 2 on terrace);
  RST/BOOT pinholes with rings; grip-rib clusters flank the rocker and
  guard its proud crown.
- **Trade**: most brand-dense and most "2001 instrument"; middle height;
  the stepped lid is the most complex print of the three (still
  support-free face-down: the riser is a 45° chamfer).

---

## Comparison

| | A · SLATE | B · PEBBLE | C · TERRACE |
|---|---|---|---|
| External (mm) | 76.6 × 86.8 × 13.2 | 76.6 × 57.4 × 18.5 | 76.6 × 57.4 × 16.7/18.5 |
| Battery | beside (south bay) | under board | under board |
| CMF | matte black + cyan inlay | bone + navy fill | navy + smoke lid |
| Marking | layer-swap inlay | deboss + paint fill | deboss + paint fill |
| See-inside | none | Ø14 copper porthole | smoke lid (curated) |
| Screws | hidden (bottom) | hidden (bottom) | shown (top, ringed) |
| RST/BOOT | face pinholes | under lid | face pinholes |
| Print difficulty | low–mid (2 compartments) | mid (roundover) | mid (stepped lid) |

**Recommendation: A (SLATE)**, with B as the fallback if the larger
footprint is rejected. The owner's sharpest complaint was height, and A
is the only concept that answers it structurally (13.2 mm) rather than
by cell-swap arithmetic; its layer-swap marking answers "engrave or
print" with the cheapest durable color technique; and the fully-labeled
matte face directly fixes "I can't tell what the holes are". C is the
strongest *brand* object — its step-as-horizon idea can be folded into
either architecture later.
