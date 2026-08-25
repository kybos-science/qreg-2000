# Kybos QREG-2000 rev B — brief

Written 2026-08-25, out of the first physical fit test of the rev A
enclosure (`enclosure/FIT-TEST.md`). Everything below is a **proposal**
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
- **Keep the module's overhang.** The MINI-1's antenna is designed to hang
  off the board edge; moving it inboard would demote RF, and r8 already
  rejected that trade. Buy the clearance from the case instead.

*Proposed:*

- **Board 90 × 60** (was 70 × 50). Still far inside JLCPCB's 100 × 100
  price tier, so the fab cost is essentially unchanged.
- **Replace the RS601HL mains rocker.** A 3 A 250 VAC panel switch is
  switching a 3.7 V LiPo, and it single-handedly sets `bay_h` = 10.8 —
  over half the internal height. It also causes F5 and F6.
- **Kailh Choc v1, tactile, for the collapse button.** Mounted on the PCB,
  stem and keycap through the lid. This deletes the entire cap mechanism
  (bore, retention flange, back-taper, end-stop collar, plunger passage,
  off-axis nub) which produced three of the KYB-26 audit's findings, and
  the `reaction_post` with it — at ~50–60 gf the board no longer deflects
  the way it does under the PTS645's 320 gf.
  *Note:* SW3 currently sits 8–11 mm from the antenna radiator against an
  8 mm metal keep-out. On a 90 × 60 board, move it clear.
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
| W | 76.6 | **~105** | mouth 96.6 vs a 93.65 span — 3 mm margin |
| D | 57.4 | **~73** | mouth 64.6 vs 60 mm board |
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

## 5. Open decisions

- Choc v1 tactile variant — to be chosen by feel, not spec. The owner's
  Toucan runs silent linear 35 gf Ambient Twilights; at ~1/9 the PTS645's
  force those are too light and too quiet for a deliberate collapse, but
  they establish the geometry, which is identical across Choc v1 variants.
- Cap symbol: single pip, Ψ, Ω, or other. Brand, not engineering.
- Battery capacity, hence H.
- Whether the face keeps SPEC §6.4's zero-apertures rule. A keyswitch
  needs a real hole. Break it deliberately or not at all.

## 6. Do not change

- Integer-perimeter wall rule.
- The shield architecture: foil on the lid inner face, foam onto TP8/TP9,
  no metal east of board x 47.
- The antenna keep-out, and the module's edge placement.
- Protected-cell requirement, no compression, no fastener aimed at the
  cell.
