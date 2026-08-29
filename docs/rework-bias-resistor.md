# Rework note: changing the zener bias resistor on rev A

> ## ⛔ SUPERSEDED — REV A ONLY. **THE COORDINATES IN §3 ARE WRONG NOW.**
>
> This describes a bench experiment on the **assembled rev A board**
> (2026-08-22). Rev A is a different, smaller PCB. §3 says its table is
> *"taken from `qreg.kicad_pcb`"* — that file is now the **rev B** board, and
> every row of that table disagrees with it:
>
> | part | this note says | rev B board actually |
> |---|---|---|
> | `R2` | 58.00, 55.00 | **64.98, 47.74** |
> | `R14` | 58.00, 65.50 | **50.98, 47.74** |
> | `TP1` | 58.00, 52.00 | **67.00, 43.50** |
> | `TP6` | 73.00, 52.00 | **57.50, 44.20** |
>
> The worst line is *"R14 is 10.5 mm further down, directly below R2"*. On
> rev B, **`R14` is 14 mm to the WEST of `R2`, at the same y** — not below it.
> `R14` is the untouched control the whole experiment depends on. Follow this
> note on a rev B board and you desolder the wrong resistor.
>
> **If this experiment is ever repeated on rev B, re-derive every coordinate
> from the board file first.** Kept for the technique — the removal method,
> the flux and leakage reasoning, and the verification table in §7 are all
> still sound and still worth reading.

Step-by-step for swapping **R2** (channel A's zener bias resistor) from 1 MΩ to a
larger value, in order to test the bias-current result from the 2026-08-22 bench
experiment on the real PCB. Written for someone who has not done surface-mount
rework before.

**Channel B's resistor is R14. Do not touch it.** It is the control, and the
whole value of the experiment depends on it staying exactly as it is.

## 1. Tools

**Essential**

| Tool | Notes |
|---|---|
| Temperature-controlled soldering iron | Fine conical or 1.5 mm chisel tip. Set to **330 °C** for leaded solder, 360 °C for lead-free. |
| **Leaded** solder, 0.5–0.7 mm | 60/40 or 63/37. Melts ~60 °C lower than lead-free and flows far better. If the board was assembled lead-free, adding leaded solder to the joint lowers its melting point — this is a feature, use it. |
| **Flux** — liquid or gel, rosin/no-clean | The single most important item, and the one beginners skip. Solder will not flow onto an old joint without it. A flux pen is fine. |
| Fine tweezers | Ideally non-magnetic. 0603 parts jump. |
| Isopropyl alcohol, 99% + brush | Flux residue is slightly conductive and this circuit runs at 1.8 µA. Cleaning is not optional here. |
| Magnification | 0603 is 1.6 × 0.8 mm — about a grain of coarse salt. A jeweller's loupe, a USB microscope, or a phone camera zoomed in all work. |
| Multimeter | For the verification step, which is not skippable. |

**Helpful but not required**

- **Hot air rework station** — makes removal trivial. If you have one, use method B.
- Desoldering braid (solder wick), 2 mm — for cleaning pads afterwards.
- Kapton tape — to shield neighbouring parts from hot air.
- Helping hands or a vice.

## 2. Vocabulary

- **Pad** — the bare copper rectangle on the board that a component leg solders to.
- **Flux** — a chemical that strips oxide so molten solder will actually stick. Old joints are oxidised; without flux the solder beads up and refuses to wet.
- **Tin** — to pre-coat a pad or a wire with a thin layer of solder before joining them.
- **To bridge** — to connect two points with solder. Used two ways here, and they are opposites in intent:
  - **Deliberate bridge (removal technique):** you *add* solder across both ends of the part so one blob touches both joints, letting a single iron melt both at once.
  - **Accidental bridge (a fault):** solder unintentionally connecting two things that should be separate. This is what the verification step in §7 checks for.
- **Solder wick / braid** — copper mesh that soaks up molten solder, used to clean pads.
- **Lifting a pad** — tearing the copper off the board because you pulled on a component whose solder was still solid. This is the failure you are avoiding, and it is nearly always caused by upward force.

## 3. Finding the parts

Coordinates in millimetres from the board origin, taken from `qreg.kicad_pcb`:

| Part | x | y | What it is |
|---|---|---|---|
| **TP1** | 58.00 | 52.00 | test pad, `N_AV` — channel A zener node |
| TP2 | 61.00 | 52.00 | test pad, `N_CMP` |
| TP3 | 64.00 | 52.00 | test pad, `N_REF` |
| **TP6** | 73.00 | 52.00 | test pad, `+18V` |
| **R2** | 58.00 | 55.00 | **the resistor to change** |
| D1 | 55.00 | 58.00 | channel A zener (SOD-123) |
| **R14** | 58.00 | 65.50 | **channel B's resistor — DO NOT TOUCH** |
| D2 | 55.00 | 68.50 | channel B zener |

How to find R2 by eye:

1. Find the **row of round test pads** along y = 52. TP1 is the leftmost of the group.
2. **R2 is the 0603 resistor 3 mm directly below TP1**, same x.
3. Sanity check: the black SOD-123 diode just below and to the left of it is D1, the zener.
4. **R14 is 10.5 mm further down, directly below R2, and looks identical.** Count carefully. Getting this wrong destroys the experiment.

Silkscreen designators should also be printed next to each part.

## 4. Before you touch anything

```sh
just selftest --json captures/reva-preswap-<date>.json
just validate both
just archive reva-preswap-<date>
```

Then **take a close-up photo of the R2 area**. If anything goes wrong you will want to know exactly what it looked like.

Finally: **power the board down completely** — unplug USB and disconnect the cell. Touch a grounded metal object before handling the board.

## 5. Removing R2 — method A, soldering iron only

This is the low-risk method. Read it all before starting.

1. **Flux both ends of R2.** A drop over the whole part is fine.
2. **Add fresh solder to both ends.** Counter-intuitive but correct: you want a
   single blob of solder sitting across the top of the part touching *both*
   ends. More solder means more thermal mass and better heat transfer, and if
   the board was built lead-free, your leaded solder mixes in and lowers the
   melting point.
3. **Rest the iron tip in the blob.** Hold it there. Watch the solder — after
   2–4 seconds it will visibly go from dull to shiny and liquid. **Both ends
   are now molten.**
4. **Slide the part sideways** with the iron tip or tweezers. It will move.
   **Never lift, lever, or pull upward** — that is what tears pads off.
5. If it does not move after ~5 seconds, stop, let it cool, add more flux and
   more solder, and try again. Repeated brief attempts are far safer than one
   long one. Do not exceed about 10 seconds of continuous heat.
6. **Clean the pads.** Lay solder wick over each pad, press with the iron for a
   second, lift. The pads should end up flat and shiny, not lumpy.
7. **Clean with isopropyl** and inspect under magnification. Both pads should be
   intact, with no torn copper and no stray solder balls.

### Method B — hot air, if you have it

350 °C, medium airflow, small nozzle. Cover R14 and D1 with Kapton tape so they
do not blow away. Circle the nozzle over R2 about 15 mm above the board for
10–20 seconds; when the solder goes liquid the part will "float". Lift it
straight off with tweezers — with hot air there is no sideways-only rule,
because both joints are definitely molten. Clean as above.

## 6. Fitting the new resistor

Your 4.7 MΩ parts are through-hole, so the resistor spans from **TP6 (+18 V)** to
**TP1 (N_AV)** — the two pads that R2 used to sit between electrically. They are
15 mm apart, which a standard resistor spans comfortably.

> **The trap: TP2 and TP3 sit directly between TP1 and TP6**, at x = 61 and
> x = 64 on the same row. A resistor lying flat across that line will rest on
> both of them. TP2 is `N_CMP` and TP3 is `N_REF` — the comparator's two inputs.
> Shorting either to the 18 V rail will destroy the channel.

So: **arch the resistor over them, and insulate the leg.** Slide a piece of
heatshrink or a scrap of wire insulation over the leg that passes above TP2/TP3,
and bend the body so it stands 2–3 mm clear of the board. Nothing may rest on
those two pads.

1. Bend the legs to about 15 mm apart, with an upward arch in the middle.
2. Sleeve the spanning leg.
3. **Tin TP1 and TP6** — touch each with the iron and a little solder so each
   carries a small dome.
4. Hold one leg against TP1, touch the iron to leg and pad together for about a
   second, add a touch of solder, remove the iron, **hold still for two seconds**
   while it solidifies. Moving it while it freezes gives a grainy, unreliable
   joint.
5. Repeat on TP6.
6. Trim the excess leg ends.
7. Clean thoroughly with isopropyl and let it dry. **At 1.8 µA of bias current,
   flux residue is a real leakage path** — an 8 V drop across a 100 MΩ residue
   film is 80 nA, about 4 % of the bias.

## 7. Verify before applying power

Board still unpowered, multimeter on resistance:

| Measure between | Expect | If wrong |
|---|---|---|
| TP6 and TP1 | **≈ 4.7 MΩ** | Near 0 Ω: a short — inspect for solder bridging. Open circuit: a joint did not take. |
| TP6 and TP2 | open / very high | Short: the resistor leg is touching TP2. Fix before powering. |
| TP6 and TP3 | open / very high | Same. |
| TP1 and TP2 | open / very high | Same. |
| TP6 and GND (TP8/TP9) | high, not a short | A short here means the 18 V rail is grounded. Do not power up. |

Only when all five are right, reconnect power.

## 8. First power-up

```sh
just status
```

Expected: `healthy: true`, `sample_hz` 100000, and `raw_duty_a` shifted upward
from its old ~0.46 (more toward 0.5). Then measure the new bias current exactly
as on the breadboard — DC volts, black probe on TP8 or TP9 (ground):

- red on **TP6** → the rail, expect ~17.7 V
- red on **TP1** → the zener node, expect ~9.5 V

`I = (TP6 − TP1) / 4,700,000`, expect **~1.8 µA**.

Then:

```sh
just selftest --json captures/reva-postswap-<date>.json
```

Compare `H_A` against the pre-swap baseline, with **`H_B` as the untouched
control** — if H_B has moved, something other than R2 changed and the result is
not trustworthy.

## 9. If it goes wrong

- **A pad lifted.** The trace is still on the board somewhere. Scrape the
  soldermask off the nearest bit of that trace with a scalpel, tin it, and solder
  the resistor leg there instead. TP1 and TP6 are themselves alternative
  connection points for exactly this reason.
- **The channel reads duty 0.000 or 1.000 after the swap.** No bias reaching the
  diode. Check the TP6–TP1 resistance again; most likely a cold joint.
- **`healthy` goes false and stays false.** Check `yield_gap` in the status JSON.
  A large negative number (around −0.3) means that channel is dead; a small one
  (around −0.01) means the channels have become correlated, which is a result,
  not a fault.
- **You want to undo it.** Remove the through-hole resistor and fit a 1 MΩ
  0603 back on R2's pads, or bridge TP6–TP1 with a 1 MΩ through-hole part. The
  board returns to its validated configuration either way.
