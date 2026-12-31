# Kybos QREG-2000 rev B — brief

> ## 📜 RECORD OF A PROPOSAL — the outcome lives elsewhere.
>
> This is the brief that *started* rev B, written 2026-08-25 out of the rev A
> fit test. It is the argument, not the answer. The design it asked for has
> since been made, and where this file and the built design disagree, **the
> built design wins**:
>
> | for | read |
> |---|---|
> | what the board actually is | [`REVB-INTERFACE.md`](../../docs/REVB-INTERFACE.md) |
> | what the case actually is | [`../enclosure/SPEC.md`](../../enclosure/SPEC.md) |
> | how to print it | [`print-profile.md`](../../docs/print-profile.md) |
>
> Its §2 **principles** — size inside-out, no clearance under 0.5 mm without a
> written reason, wall thicknesses in multiples of 0.4 — are still canon and
> are why this file is kept. Its dimensions and proposals are not.

Written 2026-08-25, out of the first physical fit test of the rev A
enclosure (`archive/enclosure/FIT-TEST.md`). Everything below is a **proposal**
except the sections marked *Established*, which are findings.

---

## 1. Why rev B exists

Six defects in one evening, on a design that passed its own gate at every
commit. Two root causes, both structural:

**The case was sized outside-in.** W 76.6 × D 57.4 are not mechanical
dimensions — they are the canvas the r8 type composition was solved on,
locked after eight rounds of face design. The mechanics were then packed
into the remainder. The result was six clearances, none above half a
millimetre, on a process with ±0.2 mm of its own:

| | |
|---|---|
| board → west wall | 0.30 |
| board → north wall | 0.40 |
| module → east wall | **0.25** (silkscreen; SPEC said 0.40) |
| rocker body → board underside | **0.14** (datasheet; SPEC said 0.24) |
| mated JST → lid inner face | **0.10** (measured; SPEC assumed 0.30) |
| wall left under the horizon groove | 0.70 |

**The gate could not see most of it.** `fitcheck` intersects the shells
with a hand-typed occupant model. It cannot see a clearance that is merely
too small, it never simulates an insertion path, and it cannot see one
occupant hitting another. Fixed in `8d34c15`: occupants are generated from
the PCB, and `part="internal"` and `part="minclear"` were added.

## 2. Principles

1. **Size inside-out.** Mechanics set the box; the face composition is
   solved on whatever canvas that produces. Never the reverse.
2. **No clearance below 0.5 mm** without a written reason. FDM is ±0.2.
3. **Wall thicknesses stay integer multiples of 0.4** (the existing rule —
   1.2 = 3 perimeters, 0.8 = 2). It is the one rule rev A kept and it
   never caused a defect.
4. **Every gate green before fab.** `fitcheck`, `internal`, `minclear`.
5. **Datasheet or caliper, never inheritance.** SPEC §13.1 cited the wrong
   switch family for the whole of rev A.

## 3. Board changes

*Established, from `schematics/qreg.kicad_pcb`:*

- **Move J3/J4 out of the south lane.** Their through-hole joints are the
  only things protruding below the board other than J2, and J4's land on
  the rocker. Anywhere north of the switch's reach solves F5 permanently.
- **Put five LEDs at the five pip coordinates.** They are currently a row
  at board y 32.2–34.9 while the pips are a dice pattern across y ~20–30.
  That mismatch is the *entire reason* the light guides exist. Placing the
  LEDs under the pips deletes the grooves, drop bores, sleeves, arches and
  the five hand-cut filament offcuts per unit.
- **Keep the module's overhang, and grow it.** *(Certification session,
  2026-08-25.)* The MINI-1 is the one fixed part in rev B — the whole CE
  strategy inherits its RED Art. 3(2) spectrum assessment, which evaporates
  if the part or the antenna changes. No external/U.FL antenna.
  Rev A is also **defective here**: 1.90 mm of the antenna keep-out sits
  over the board (keep-out boundary at board x 68.10, board edge 70.00) and
  the ground pour fills to x 69.4995 on **both** layers, so there is copper
  under the antenna's feed end in the fabricated gerbers. Rev B moves the
  module east until no board material sits under any part of the radiator:
  **overhang 3.65 → 5.55 mm** (silkscreen). Take the full 1.90; 1.40 is the
  absolute floor and only if mechanical support demands it.

*Proposed:*

- **Board 88 × 60 or 90 × 60 — the layout owner decides.** 88 lands the
  case on A7 (§4.1); 90 puts it at ~107 × 76. There is **no cost or
  compliance argument either way**: 52.8 and 54.0 cm² both sit inside the
  50.5–80 cm² window that is simultaneously optimal at Beta LAYOUT,
  Eurocircuits and AISLER.
  **Do not bet on 88.** Rev B's electronics are growing, not shrinking: the
  HV rail likely moves from an inductive boost to a five-stage charge pump
  (**net +10 parts**), four layers are recommended for the analogue return
  paths, and the pump wants its own ground-fenced compartment **≥ 25 mm
  from the analogue front end**. A7 is a windfall if 88 survives layout,
  never a target. A cramped analogue section is a worse outcome than an
  enclosure that misses a paper size.
- **Replace the RS601HL mains rocker.** A 3 A 250 VAC panel switch is
  switching a 3.7 V LiPo, and it single-handedly sets `bay_h` = 10.8 —
  over half the internal height. It also causes F5 and F6.
  A **genuine mechanical disconnect must remain**: deep sleep is not off
  (35–90 µA board floor, dominated by LDO quiescent, drains a cell into
  deep-discharge in 8–24 months). The proposal is a **board-mounted switch
  actuated through a side-wall slot**, which deletes J4, the PHR-2 plug and
  two hand-soldered leads. Mechanically this is strongly preferred:
  **J4 is the direct cause of F5** — its solder joints land on the rocker
  body, 10.4 mm³ of interference on the new `internal` gate — and removing
  it removes the need for `bay_h` +2.36. Conflicts with DESIGN.md §2.2,
  where the rocker crown interrupts the beltline deliberately: a
  product-designer call, not a mechanical one.
- **Kailh Choc v1, tactile, for the collapse button.** Mounted on the PCB,
  stem and keycap through the lid. This deletes the entire cap mechanism
  (bore, retention flange, back-taper, end-stop collar, plunger passage,
  off-axis nub) which produced three of the KYB-26 audit's findings, and
  the `reaction_post` with it — at ~50–60 gf the board no longer deflects
  the way it does under the PTS645's 320 gf.
  *Antenna:* a keyswitch contains metal, so it is squarely inside what the
  **15 mm** keep-out is about (§4.1b). Rev A's SW3 measures **15.30 mm**
  radially from the antenna region — it clears, by 0.30 mm. An earlier
  figure of "8–11 mm" in this brief was **wrong**: it was an x-projection,
  not a radial distance. See §4.3 for the rev B numbers.
- **Piezo on a gated GPIO**, driven by LEDC PWM. The C6 has no DAC, so
  samples would need I2S plus an amp — not worth the area or the current.
  **Hard requirement: silent during acquisition.** This instrument
  measures avalanche noise; a PWM buzzer near the front end is a
  deliberate noise source. Off the analog ground, outside the shield,
  physically distant, and gated in firmware.

## 4. Enclosure

*Established — the constraint that caused F4, stated so it is never
rediscovered:*

```
mouth = W - 2 x (ins_land + rim_t)
```

The top bevel insets the exterior at the seam, so the cavity must neck
back to leave any rim for the lid — and that neck is the aperture the
board has to pass through. **Bigger bevels shrink the mouth.** Rev A had
mouth 69.8 against a 73.5 mm board+module span, which is why the board
could not be inserted by any motion.

**The mouth, not the wall-and-gap sum, sets W once bevels get large.**

*Proposed:*

| | rev A | rev B | why |
|---|---|---|---|
| W | 76.6 | **105** | mouth 96.60 vs a 93.55 span — 3.05 mm margin |
| D | 57.4 | **74** | **A7 exactly** — see below; mouth 65.6 vs a 60 mm board |
| H | 20.7 | **~26** | see below |
| `ins_top` | 2.9 | **~4.5** | the bigger bevel stack |
| `ins_land` | 2.2 (now 1.1) | **~3.0** | ditto — and it is what forces W |
| `die_h` | 0.9 | **1.5–2.0** | prouder plateau, own bigger chamfer |
| die | 19 mm | **scaled to the new face** | bigger central sign |
| pips | Ø3.2 blind | **large, lit** | no longer limited by a 1.75 mm aperture |

Height is no longer dominated by the rocker once it goes. The extra goes
where it does something: **a larger cell**, i.e. real runtime, rather than
air. Budget from the bottom: floor 1.6 + bay + board 1.6 + headroom + lid.
Headroom must clear the Choc housing *and* a mated JST plus ~1.5 mm of
wire dressing — the 0.10 mm over the plugs in rev A is why the lid would
not close.

**Pips: multi-material, not inserts.** The die plateau is already a
separate printed part. Print it black-bodied with translucent pips on the
AMS the print brief already assumes — per-pip optical isolation comes free
from the black body between them. Off-the-shelf light pipes (Bivar,
Dialight, Mentor) are the alternative if a bought part is preferred to a
print trick.

**Keycap.** Printable, with the lid's existing colour-change-at-depth
trick giving a cyan symbol on black with no paint and no stickers. Keep
strokes ≥ 0.8–1.0 mm — the `desc_scale` question still open in rev A is
what happens when they are not. A blank commercial Choc cap with a printed
shell over it is the low-risk variant; a fully printed cap risks the
sub-millimetre stem retention at a 0.4 nozzle.

### 4.1 Footprint: A7, and the width budget that produces it

The east side is governed by certification, not by preference:

```
W_min = board + 5.55 (module overhang) + 3.0 (mouth insertion margin)
              + 8.4 (2 x (ins_land 3.0 + rim_t 1.2))
      = board + 16.95
```

| board | W required | |
|---|---|---|
| 88 × 60 | **104.95** | **lands on A7, 105 × 74** |
| 90 × 60 | 106.95 | A7 lost; ~107 × 76 keeps √2 |

At 88 × 60 in 105 × 74: mouth 96.60 against a 93.55 span (**3.05 mm**), D
gives **5.60**. The free x budget is 9.05 mm, spent as **east_air 4.0** —
clearing the ≥ 3 mm dielectric rule below with a millimetre spare — and
**west_gap 5.05**.

105 × 74 mm **is A7 paper.** Preferred over φ deliberately: a real
standard, self-similar (two A7s make an A6), and "the instrument is a
sheet of paper" reads as laboratory equipment in a way φ does not. φ would
need **118 × 73**, growing the width 13 mm for a number nobody can see.

**But the board decides, not the paper size.** Principle 1 cuts both ways:
if layout needs 90 × 60, the case follows to ~107 × 76. A7 is a windfall
if 88 works, never a constraint on the PCB.

### 4.1b Antenna clearance — dielectric, not just metal

*Established (certification session, 2026-08-25).* Two corrections to
SPEC §6.3:

- **The keep-out radius is 15 mm, not 8.** Espressif specifies at least
  15 mm in all directions inside the housing. Where SPEC's 8 mm came from
  is unknown. The foil (22.5 mm) and the nearest brass insert (18.8 mm)
  both clear it — but **re-verify after relayout; do not inherit the ✓**.
- **"All directions" includes plastic.** Rev A leaves 0.4 mm of air then
  1.2 mm of PLA against the radiator. εr ≈ 2.6–3.0 pressed onto a PCB
  antenna detunes it, and it is a documented deviation from the module's
  integration conditions. **Target ≥ 3 mm of air between the antenna and
  any plastic, and no local wall thickening there**.
  Note this does *not* forbid tonight's `mod_relief` pocket — that thins
  the wall 1.2 → 0.8 and doubles the air, both directionally right. It is
  simply **nowhere near enough**: 0.8 mm against a 3 mm target. Rev B's
  east_air 4.0 supersedes it, and the pocket disappears with it.

Two consequences elsewhere: the **cell pocket's rib limit is an RF
requirement**, not a mechanical convenience, and must be annotated as such so
nobody optimises it away — **but not at 17.6 mm. STALE, 2026-08-28.** 17.6
is what rev A happened to achieve, recorded here once and thereafter quoted
as though it were derived. Nothing derives it. The rule is **15 mm from the
radiator quad, as a radius** (`REVB-INTERFACE.md` §6.4); the achieved figure
is 20.61 mm; and the finished case must be **range-tested after housing
integration** — the enclosure is inside the RED campaign, not downstream
of it.

Preferred over φ deliberately. A7 is a real standard, it is self-similar
(two A7s make an A6), and "the instrument is a sheet of paper" reads as
laboratory equipment in a way the golden ratio does not. φ would require
**118 × 73**: D cannot go below ~72 with a 60 mm board, so the width would
have to grow 13 mm, making the object wide and flat for the sake of a
number nobody can see.

### 4.2 USB-C on the north wall

Proposed, and it does more than tidy the cable.

A USB-C receptacle must sit within **1–1.5 mm of the outer skin** — the
plug inserts ~6.5 mm and its overmould is wider than the opening — so the
board edge carrying the port is **pinned to that wall at any case size**.
In rev A that is the west edge, which is precisely why "grow the case
westward" was not available when the board would not fit.

Moving the port north **swaps which edge is pinned**, freeing the west
wall completely — and the west is exactly where insertion clearance wants
to live. It also leaves both side elevations with no aperture at all.

Cost: the north gap collapses to ~0.3 mm and the depth budget moves south.

### 4.3 The button returns to the corner

The r8 face wanted the collapse button kissing the SE margin corner. Rev A
could not quite deliver it: SW3's position was fixed by the board, so the
cap's nub sits **2.6 mm off-axis out of a 3.0 mm budget** — 0.4 mm from
running out.

On a new board **the switch follows the face** instead. The button goes
where the composition wants it and the PCB places the switch to suit.
Three constraints on the result:

- **Antenna distance — a number to measure, not a rule to satisfy.**
  Espressif's wording is "a clearance of at least 15 mm is *recommended* in
  all directions". It is not a limit in a harmonised standard, there is no
  pass/fail line at 15.00, and nothing in the RED file turns on which side
  of it you land. (Rev A's 8 mm is folklore and appears in no Espressif
  document — do not use it.) A keyswitch does contain metal, so this is the
  metal case rather than a dielectric argument.
  Indicative rev B layout (88 × 60 in 105 × 74, module at the east edge
  midpoint, cap 17.5 mm on a 5 mm margin): **SE corner 16.5 mm, NE 16.5 mm,
  SW 81.9 mm**; rev A's SW3 is 15.30 mm.
  **Do not let this drive the industrial design.** Clearing 15 by 0.3 mm
  and missing it by 0.3 mm are the same engineering situation and resolve
  the same way — the post-integration range test — and the east wall is
  already a far larger deviation than anything the button does. If a future
  layout puts the button at 13 mm, that is an input to the range test, not
  a violation to redesign the face around.
  **What is real is the sensitivity:** the SE margin depends on the
  module's y-position and moves by millimetres when someone nudges the
  layout. Record and re-measure that; treat the 15 itself as soft;
- clear of the shield foil, since a keyswitch needs a lid aperture and the
  foil is on the lid's inner face. Keeping the switch in the east half
  also keeps a mechanical press away from the analog front end;
- the cap is now ~17.5 × 16.5 mm against the old 10 mm square, so a 5 mm
  margin puts its centre ~14 mm in from each edge. That reads on a
  105 × 74 face; it would have dominated rev A's 76.6.

### 4.4 Face composition — NOT YET SOLVED

Deliberately left open. The r8 lockup (KYBOS, QREG-2000, the descriptor,
the Greek line, the die plateau, the button) has to be re-solved on the
new canvas, and it should be solved **once**, after two things are known:

- whether certification reserves a label or marking area — rev A keeps the
  top face free of every aperture and label, and that may not survive;
- whether the board outline is settled at 90 × 60.

Both are out with the other sessions working on rev B. Solving the
composition before they answer would mean solving it twice.

### 4.5 Marking area — the Birth Byte plate is too small

*Established (certification session).* Minimum marking set on the product:
**CE ≥ 5 mm** (the reduced-size option is unavailable — RED Guide §2.6(f)
denies it where RoHS also applies, and it does), the WEEE crossed-out bin
at comparable size, manufacturer name and **full postal address**,
model/type identifier and serial. Markings must be indelible and durable.

The current seat is **32 × 18 × 0.4**. **Reserve ≥ 45 × 30 mm** on the
underside. Deboss the fixed content into the shell — permanent, free on
FDM, and it makes the permanence argument by itself — leaving only the
serial on an applied plate. Band and max RF power are documentation, not
product marking, so they don't compete for the space.

The top face staying free of apertures and labels is confirmed fine.

### 4.6 The case is user-openable by design

*Established (certification session).* Rev B ships **no cell** — the owner
fits their own — so opening the case is an intended user action, not
service. That makes the opening procedure a **GPSR deliverable**, and the
case must open and reclose without damage or marring tools. SPEC §8.1's
claim that the battery is "internal and non-user-serviceable" has already
been corrected there.

**GPSR does not require tool-free**, and the four M2 countersunk screws
into brass heat-set inserts are fine — arguably better, since they
discourage casual opening of a lithium compartment. GPSR requires that the
product be safe and the procedure documented, not that it be toolless.

Battery Regulation Art. 11 (the rule that *does* carry removability
language) **is not engaged**: it binds those placing products
*incorporating* portable batteries on the market, and rev B ships no cell.
Even if that changed, Art. 11 permits commercially available tools and
bars adhesives and soldering, not screws. **The screws are therefore safe
under either posture**, so this decision never has to be revisited if the
cell strategy changes.

What does follow: the opening procedure, the compatible-cell specification
and the polarity check are **manual deliverables**, and repeated opening
must not degrade safety — so the inserts must survive the cycle count,
which brass heat-sets comfortably do.

## 5. Open decisions

- Choc v1 tactile variant — to be chosen by feel, not spec. The owner's
  Toucan runs silent linear 35 gf Ambient Twilights; at ~1/9 the PTS645's
  force those are too light and too quiet for a deliberate collapse, but
  they establish the geometry, which is identical across Choc v1 variants.
- Cap symbol: single pip, Ψ, Ω, or other. Brand, not engineering.
- Battery capacity, hence H.
- Whether the face keeps SPEC §6.4's zero-apertures rule. A keyswitch
  needs a real hole. Break it deliberately or not at all.
- USB-C on the north wall (§4.2) — proposed, not settled.
- Board 88 × 60 vs 90 × 60 — layout owner's call, and it sets whether the
  case is A7 or ~107 × 76.
- Whether the SE corner button survives the final module placement (§4.3).
- Choc v1 distributor availability — may end up consigned or hand-fitted,
  which is fine if deliberate. The v1 and v2 footprints are **not**
  interchangeable, so the footprint must be specified explicitly.
- Coordination: the ESP32 module certification session has answered in
  full (folded in above; underlying citations in `docs/EU-COMPLIANCE.md`
  §3.1 and §3.11 on main). `kybos-8f` on components/standards is still
  outstanding.

## 6. Do not change

- Integer-perimeter wall rule.
- The shield architecture: foil on the lid inner face, foam onto TP8/TP9,
  no metal east of board x 47.
- The antenna keep-out, and the module's edge placement.
- Protected-cell requirement, no compression, no fastener aimed at the
  cell.
