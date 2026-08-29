# Channel A vs channel B: the test-pad asymmetry, and what was done about it

**Decided 2026-08-29, before the Eurocircuits order. Board rev B.**

This file exists because the asymmetry was a *scientific-integrity* question,
not a convenience one, and because the answer is a deliberate choice that
someone will want to re-examine later. It records the reasoning, the numbers
behind it, and — explicitly — the part of the asymmetry that could **not** be
removed.

---

## 1. What was wrong

The two noise channels are meant to be statistically equivalent. On the board
they are an exact translation of one another by **−14.000 mm in x**: `D1`/`D2`,
`R2`/`R14` (both 1.24 MΩ), `C3`/`C9`, `Q2`/`Q3`, `R7`/`R17`, `R10`/`R20`,
`R11`/`R21`, `R12`/`R22` all sit at the same y, 14.000 mm apart. Measured, not
assumed.

With one difference:

| node | channel A | channel B (before) |
|---|---|---|
| avalanche | `N_AV` + **`TP1`** | `N_AV2`, no pad |
| comparator − | `N_CMP` + **`TP2`** | `N_CMP2`, no pad |
| comparator + | `N_REF` + **`TP3`** | `N_REF2`, no pad |

Channel A carried a 1.5 mm exposed ENIG test pad on all three of its sensitive
nodes. Channel B carried none.

## 2. Why that is not cosmetic

An exposed pad is two things at once: about **0.2 pF** of extra capacitance to
the plane 0.36 mm below, and — the one that matters — **a surface that collects
contamination, on a node biased at ~6 µA**.

That second mechanism is not speculative here. It is the same one
`production/ORDER-REMARKS.md` item 6 (item 6 since 2026-08-29; the wash was item 5 until the chamfered-outline remark was inserted ahead of it) uses to *demand* a post-assembly wash: an
8 V drop across a 100 MΩ residue film is 80 nA. Applied to the three nodes:

| node | its own impedance | 80 nA of leakage becomes |
|---|---|---|
| `N_AV` | 1.24 MΩ from `+18V` | **≈ 99 mV**, and it shifts the zener's operating point where its dynamic resistance is large |
| `N_CMP` | `R10`∥`R11` = 50 kΩ | **≈ 4 mV** on the comparator's − input |
| `N_REF` | `R12` = 10 kΩ divider | ≈ 0.8 µV — negligible |

So the dominant term by a wide margin is **`TP1` on the avalanche node**, with
`TP2` on the comparator threshold a distant second.

**The direction of the error is the whole point.** A leakage error that is
*identical on both channels* is common mode: it shifts both operating points
the same way, and the conditioning stack and the health monitor are built for
exactly that. A leakage error *on one channel only* is differential — it
presents as **channel bias**, which for a random number generator is a
statistical property of the output rather than a failure anyone sees. That is
the defect class this instrument can least afford, because the output *is* the
product.

## 3. The three options, and why "add" won

1. **Remove `TP1`/`TP2`/`TP3`.** Symmetric, and it removes the leakage
   entirely. Rejected: `TP1` is load-bearing for bring-up. The zener voltage
   at ~6 µA bias is a first-article measurement, and because a 10 MΩ DMM
   steals ~13 % of a 1.24 MΩ-fed bias, the correct procedure is a *bracket* —
   read `TP1`→`TP8`, then `TP6`→`TP1`, and the truth lies between. Both ends
   of `R2` have to be exposed for that. Deleting the pads would delete the
   measurement.
2. **Write down why the asymmetry is acceptable.** Rejected: it is not
   acceptable on the evidence above, and "we thought about it" is not a
   mitigation.
3. **Add the matching pads to channel B.** Chosen.

Option 3 also happens to be the pre-fab review's own highest-priority addition
for a different reason: today, if channel B is dead you can see it at `TP5`
(`BIT_B`) and you cannot localise it anywhere. Two arguments, one change.

**The honest cost of option 3.** It does not make the board *cleaner*; it
doubles the total exposed area on sensitive nodes. It trades a smaller
differential error for a larger common-mode one. That is the right trade for
this instrument, and it is a trade, not a free win.

## 4. What was actually built

Three new pads, `TestPoint_Pad_D1.5mm`, identical to `TP1`/`TP2`/`TP3`:

| new | net | at (board mm) | its channel-A twin | mirror position | deviation |
|---|---|---|---|---|---|
| `TP10` | `N_AV2` | **(13.000, 3.500)** | `TP1` (27.000, 3.500) | (13.000, 3.500) | **none — exact** |
| `TP11` | `N_CMP2` | (1.700, 29.500) | `TP2` (14.600, 31.500) | (0.600, 31.500) | 2.28 mm |
| `TP12` | `N_REF2` | (10.344, 41.925) | `TP3` (20.500, 44.400) | (6.500, 44.400) | 4.56 mm |

`TP10` — the one that carries the dominant term — is placed at the **exact
−14.000 mm mirror** of `TP1`, and its route is the exact mirror of `TP1`'s
route: north of the zener at y = 2.600 into `D2` pad 1, the same five segments
`TP1` uses into `D1` pad 1. Its clearance to the nearest foreign copper is
**1.170 mm to `D2.2`**, which is the same figure `TP1` reports to `D1.2`. The
two channels' avalanche nodes are now geometrically identical.

## 5. The residual, stated rather than glossed

**`TP11` and `TP12` are not at their mirror points, and cannot be.**

* `TP2`'s mirror is **x = 0.600 mm**. A 1.5 mm pad there has its west edge at
  −0.15 mm — off the board. The nearest legal seat on the same y was blocked by
  `TP9`'s courtyard, so `TP11` sits at (1.700, 29.500): same side of its own
  channel as `TP2` is of channel A, 2.28 mm from the mirror point, with a
  longer stub (**4.87 mm** of 0.25 mm track, against the 1.61 mm that
  reaches `TP2` from the east; `TP2` is an inline node on its channel's run,
  `TP11` is a spur off its channel's column).
* `TP3`'s mirror, (6.500, 44.400), is reachable but sits on the **far side of
  an `N_CMP2` diagonal** that an F.Cu stub cannot cross without a via and a
  layer change on a sensitive node. `TP12` was placed at (10.344, 41.925)
  instead — 0.28 mm from an existing `N_REF2` track corner, so its stub is the
  *shortest* of the six.

What this residual is worth: the remaining difference between the channels is
a few millimetres of position and a couple of millimetres of buried 0.25 mm
track. Track copper sits under solder mask and does not collect surface
contamination, and 4 mm of it is ≈ 0.11 pF against the 100 nF already on these
nodes — 10⁻⁶ of it. **The mechanism that mattered (an exposed ENIG surface on
one channel and not the other) is gone on all three nodes. The mechanism that
remains is second order and is on the two nodes where it was already smallest.**

## 6. What this is not

**It is not a measurement.** Nothing here has been on a bench. The 80 nA
figure is `ORDER-REMARKS` item 6's own arithmetic, the 0.2 pF is a
plate-capacitor estimate, and whether either is detectable in the output is a
first-article question. What is asserted is narrower and, I think, sound: a
*systematic physical difference between two channels that are supposed to be
equivalent* should not exist by accident on a board with no rev C, and it no
longer does.

**First-article check that would close it:** capture both channels with the
pips dark and again at full current, and compare per-channel bias and the
`TP1`/`TP10` zener voltages against each other, not just against spec. If the
channels differ, the pads are now identical enough that the difference is not
them.
