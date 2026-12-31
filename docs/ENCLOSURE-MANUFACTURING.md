# How the QREG-2000 enclosure actually gets made

**Written 2026-08-30. Research only — no geometry was changed to produce it.**

This document exists because a premise the enclosure was designed on turned
out to be false. `docs/print-profile.md` is a profile for a printer in the
room: 0.10 mm layers, a painted Z seam, flow calibration per spool, a mirror
build plate, and **six manual filament swaps** at Z 0.60, 0.80 and 11.70 on
two shells. The owner does not own that printer and never did.

> *"my point is, i dont have a printer. a friend of mine has one, that
> doesn't mean it becomes the machine that makes the real part. so i'm
> trying to figure out how to print the enclosures for money, so which
> technology, material, options etc etc"*

So the question is not "which JLC3DP process is nice". It is **how this
object gets manufactured, for money, as a product** — and the honest answer
is that three of the design's decisions were made against a machine that is
not available and have to be re-made.

Everything below that carries a number carries a source. Where a number
could not be obtained it is written as a blank and named as one. The
sections that could only be reached through a JavaScript quote engine say
so instead of guessing.

---

## 1. The recommendation, in plain language

**Order two different things, and stop trying to make one order do both jobs.**

**Now, to check the design: SLA, in JLC Black Resin, one plate, one set —
about $10.** It has the tightest tolerance of any process at this part's
size, it is among the cheapest things on the menu, and it will settle every
geometry question you have — the board sitting on its bosses, the holes
lining up, the rocker seating in the east wall, the case actually closing,
the die plateau standing where the render says it does. Buy it, fit the
board into it, and learn. (Grey Resin is a couple of dollars cheaper still
at ~$8 and would answer the same questions; black is worth the difference
only because you will be looking at it.)

**Later, for the actual product: MJF nylon, PA11-HP, in black.** This is a
different material for a different purpose and it is the one you would
ship. Black is the powder's own colour, so the body colour never scratches
off. It is tough where resin is brittle (50 % elongation against a resin
that snaps), and its heat deflection temperature is **185 °C** against the
resins' **53–65 °C**.

**That last number is the finding that matters most in this whole document,
and it is not about finish or price.** Every SLA and WJP resin JLC3DP sells
carries the same line on its datasheet: *"NOT suitable for outdoors, high
temperatures, sunlight and UV light environments."* That is precisely the
objection that ruled PLA out of this product in the first place —
`docs/print-profile.md` §3 rejected PLA because the QREG-2000 declares
0–40 °C ambient *"with a user-fitted lithium cell inside a closed black box
in the sun"*. **A resin case fails that test the same way PLA did.** So the
process with the best tolerance is also the wrong material to ship, and the
right way to use it is as a prototype, which is exactly what was on offer.

**Three things you should know before you order:**

1. **The cyan cannot come out of any printer you can hire.** It came from
   pausing a print and changing the filament. No service does that. The
   cyan is now a separate decision with its own cost, and §5 lays out every
   route with numbers. This is the real question, and it is yours to
   answer, not ours.
2. **The little translucent tile behind the five dots has to be ordered
   separately, in SLA 8001 resin.** It is the only translucent material
   JLC3DP has. Nylon is opaque, so MJF cannot make it at any price. That
   means the finished product is two orders from two processes — which is
   normal, and the tile is a €-something part because it is 0.34 cm³.
3. **The lettering on the face is too fine to be cut by any of them.**
   Your strokes are about 0.6 mm; every process here needs 0.8 mm or
   1.0 mm. It will come out soft or not at all. §4 has the measurement.

**What the SLA order will NOT settle, and it is fair that it does not:** the
keycap's sliding fit. That 0.35 mm gap was tuned against a squashed first
layer on a filament printer, and resin and powder have no such thing. The
number has to change per process — 0.50 mm for SLA, 0.60 mm for MJF — and
§6 derives it. `part="capgauge"` exists as a separate coupon for exactly
this reason, and it is not even on the plate you would upload.

**Two more findings that will surprise you, and both save money:**

* **Your four small parts cost about as much as the two shells.** Every
  supplier charges a per-piece minimum, and the die, tile, keycap and gauge
  all fall under it — with Imprimakers, **half the kit price is floor
  padding on parts whose material is worth €1.35**. Two unrelated pricing
  models agree on this. Merging small parts, or joining them on a sprue, is
  worth more than any haggling with any supplier. §5.4.
* **The flame-retardant problem may not exist.** The repo's V-0 answer
  (Prusament PETG V0) is unreachable — its UL card only applies on a Prusa
  at 0.2 mm layers, which is not the repo's own profile. Three other
  materials clear 1.6 mm, but only **ULTEM 9085** has both a card and a
  bureau that will print it. **The likely escape is that the fire enclosure
  belongs around the cell, not the product** — a metal-can cell or a
  V-1-rated battery holder costs a few euros against an ULTEM case.
  **Measure the cell's watts at 3 s before spending anything.** §8, and read
  its caveat: the normative text is paywalled and was not read.

**And there is no quantity discount at JLC3DP.** Verified by diffing their
batch and non-batch price tables: identical. Five sets cost exactly five
times one set, and a hundred cost exactly a hundred times. **So order five.**
There is no reward for committing big and no penalty for starting small.

---

## 2. What JLC3DP actually offers, verified against their own pages

Seven processes, listed at
[`/3d-printing-quote`](https://jlc3dp.com/3d-printing-quote) and
[`/capabilities`](https://jlc3dp.com/capabilities): SLA, MJF, SLS, FDM, WJP,
SLM, BJ. The authoritative cross-process table is
[**`/help/article/3d-printing-design-guideline`**](https://jlc3dp.com/help/article/3d-printing-design-guideline),
and it is quoted below rather than paraphrased. **WJP is absent from that
table** and carries its own page, which is noted where it matters.

| | SLA | MJF | SLS | FDM | SLM | BJ | WJP |
|---|---|---|---|---|---|---|---|
| model tolerance ≤100 mm | **±0.2** | ±0.3 | ±0.3 | ±0.3 | ±0.3 | ±0.3 (≤50) | **±0.2** |
| model tolerance >100 mm | **±0.3 %** | ±0.4 % | ±0.4 % | ±0.4 % | ±0.4 % | **±1.3 %** (>50) | **±0.3 %** |
| hole tolerance | ±0.3 | ±0.3 | ±0.3 | ±0.4 | ±0.5 | ±0.5 | ±0.1–0.2 |
| assembly clearance | **0.2** | 0.2–0.4 | 0.2–0.4 | 0.5 | 0.5 | 0.5 | 0.2 |
| **moving clearance** | **0.5** | 0.6 | 0.6 | 0.5 | 1.0 | 1.0 | **1.5** |
| min engraved detail | 0.8 × 0.8 | 0.8 × 0.8 | 0.8 × 0.8 | 1.0 × 1.0 | 1.0 × 1.0 | 1.0 × 1.0 | 0.8 × 0.8 |
| min wall @ 50 × 50 | **1.0** | 1.5 | 1.5 | 1.6 | 1.5 | 1.5 | 1.5 |
| min wall @ 100 × 100 | **1.5** | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 | 2.0 |

All figures verbatim from the design-guideline page; WJP's column from
[`/help/article/wjp-products-design-guidelines`](https://jlc3dp.com/help/article/wjp-products-design-guidelines).

**Materials, and the two facts that matter most.**

* **JLC3DP's FDM catalogue has no PETG.** The eight orderable FDM materials
  are PLA-P, ABS, ASA, TPU, PA12-CF, PEBA, ABS-ESD and PEEK
  ([catalogue](https://jlc3dp.com/help/catalog/90-Fused-Deposition-Modeling-(FDM))).
  The material this enclosure is specified in cannot be ordered from them.
  Their generic explainer article names PETG as an FDM material; that page
  is education, not a service listing.
* **No powder-bed material is translucent.** MJF offers PA12-HP, PA11-HP,
  PA12S-HP (grey/black) and PAC-HP (full colour); SLS offers 3201PA-F,
  3301PA, 3401GB and Precimid 1172 Pro (greyish-black, white, greyish-white,
  white). None is described as translucent or clear anywhere on the site.
  This confirms the earlier finding that PA12 is opaque everywhere —
  strictly, JLC3DP never writes the word "opaque", but every colour field is
  a solid colour and no translucent option exists. §5 has the consequence.

---

## 3. The three questions, answered

### 3.1 WJP — it is real, it is genuinely multi-colour, and it cannot make this part

This was the one worth real effort, and it produced a clear answer in both
directions.

**First, a name correction.** JLC3DP's WJP is **White Jet Process**, not
"wide jet printing". The family guess was right — it is photopolymer inkjet
plus UV cure, the PolyJet family — but the expansion was wrong.

**It does do true, positional, in-part multi-colour.** This is not a
per-part colour picker. Verbatim, from
[the full-colour explainer](https://jlc3dp.com/help/article/the-difference-between-full-color-printing-and-spray-painting):

> "Full-color printing: Supports complex color transitions, gradients,
> textures and other effects, and can accurately present detailed patterns
> and colorful textures."
> "Using WJP technology, multi-color models are directly generated by
> spraying colored ink during the printing process. Each layer in the
> printing process can accurately mix colors…"

**The file format**, verbatim from
[the ordering instructions](https://jlc3dp.com/help/article/instructions-for-placing-full-color-printing-orders)
(updated 24 Jul 2026):

> "For full-color resin printing , we require files in the following
> formats: **OBJ + MTL + PNG images (4K resolution recommended), PLY, or
> 3MF/ZIP/RAR** . … We currently support direct uploads of 3MF, ZIP, and RAR
> files."

PLY orders must be emailed to support after placing an STL order, and go
through a manual engineering review. Plain STL is monochrome. The service
went live 20 Oct 2025
([announcement](https://jlc3dp.com/news/jlc3dp-full-color-resin-printing-service-is-online)).
Resolution is 21 µm in mapping mode at 600×600×1200 dpi
([process page](https://jlc3dp.com/event/wjp-full-color-resin-printing)),
finish is "Smooth, injection-mold-like", tolerance ±0.2 mm / ±0.3 %, and
there is a detail that looks made for this design: engraved text needs a
**0.8 mm** minimum stroke, but **text rendered as colour mapping needs only
0.4 mm**. The face type is ~0.6 mm wide, so it is too fine to *cut* and
fine enough to *paint*.

So on capability alone, WJP is exactly the thing that was hoped for.

**Now the four reasons it cannot make this enclosure.** Each is JLC3DP's
own stated rule, not an inference:

1. **"Full-Color does not support hollow designs. Hollow parts will cause
   support removal issues, leading to poor part quality."** The product is
   two hollow shells. This is the whole part.
2. **Minimum wall at a 100 × 100 mm panel is 2 mm**, rising to 3 mm at
   200 × 200. The shells are 107.4 × 79.4 with **1.6 mm** walls.
3. **Movable clearance is 1.5 mm.** The keycap is a plug sliding in its own
   aperture with a **0.35 mm** hairline, and that hairline is the point of
   §7.6.3. At 1.5 mm it is a 4 mm gap round a 24.6 mm key.
4. **The material fails the environment the product declares.** Full-Color
   Resin: HDT 60–65 °C and *"NOT suitable for outdoors, high temperatures,
   sunlight environments"*
   ([datasheet](https://jlc3dp.com/help/article/full-color-resin)). This is
   the same objection that ruled PLA out for a black box with a lithium cell
   in it — `docs/print-profile.md` §3.

**Cost could not be obtained.** Both WJP material pages publish only "Price:
From $5". There is no per-cm³ rate anywhere on the site and the quote engine
is JavaScript-only. Recorded as a blank.

**But the idea survives the process.** JLC3DP has a *second* positional
multi-colour route on a completely different material — **MJF PAC-HP
Nylon**, "Full Color", HDT **80 °C**, minimum wall 2 mm, max build
190 × 223 × 248 mm, **"From $17.00"**
([datasheet](https://jlc3dp.com/help/article/PAC-HP-Nylon)). Colour is
carried in the file: *"The 3MF file you prepared including all the Color
data; Otherwise it will be produced in gray by default"*
([how-to](https://jlc3dp.com/help/article/how-to-get-full-colorful-3d-printing-parts-by-PAC-HP-Nylon)).
The plate's 160 × 167 footprint fits that build volume. It is a nylon, so
the thermal objection that kills the full-colour resin does not apply, and
powder-bed printing has no supports, so the hollow-shell rule does not
apply either. Its one collision with the design is the same 2 mm wall.

**That is the finding to take away from the WJP question**: the cyan is
reachable at JLC3DP, but through MJF full-colour nylon rather than WJP.

### 3.2 Which process answers the geometry questions — SLA, and by a margin that shrinks

The design's own numbers, run against each process's stated tolerance:

| dimension | SLA / WJP | MJF / SLS / FDM / SLM | BJ |
|---|---|---|---|
| 107.4 mm (shell length) | **±0.322** | ±0.430 | ±1.396 |
| 79.4 mm (shell width) | **±0.200** | ±0.300 | ±1.032 |
| ≤50 mm (die, cap, tile) | **±0.200** | ±0.300 | ±0.300 |

**SLA is genuinely the tightest at this part's size, not just in the
abstract**, and it wins on both axes — but notice *why* the margin narrows.
The 107.4 mm base crosses SLA's 100 mm threshold, so it is quoted at ±0.3 %
= ±0.322 mm rather than ±0.2 mm. Their own spec is discontinuous there: a
99 mm part is allowed ±0.20 and a 101 mm part is allowed ±0.30. The base is
7.4 mm past the cliff. On the 79.4 mm axis, which stays under the
threshold, SLA holds ±0.20 against MJF's ±0.30 — a 50 % advantage.

**BJ is disqualified outright**, and not on cost or finish: ±1.3 % above
50 mm is **±1.4 mm on the shell length**. That is not a tolerance a case
that has to close can be built to.

**SLM is disqualified before tolerance is even reached.** It is metal,
inside ~8 mm of the ESP32 module's antenna. The antenna keep-out ends the
conversation.

**What every accurate process settles, and it is most of what was asked:**
board seating on its bosses, hole alignment, the rocker seating in the east
wall, the case closing, the die plateau standing where the render says, the
M2 pattern. Those are geometry questions, and ±0.2 or ±0.3 mm answers all
of them. **The rejection of the SLA quote on the grounds that "if it won't
settle everything about the enclosure then we don't want it" does not
hold** — it asks one print to answer questions that belong to two different
categories, and then throws away the answers to the first category because
it cannot get the second.

**What no service print settles, in any material:** the keycap's sliding
gap. §6 is the full account, and the short version is that 0.35 mm per side
was tuned against FDM first-layer elephant-foot squish, which resin and
powder do not have at all. `part="capgauge"` exists as a separate coupon for
exactly this reason. It is not a defect in the SLA quote that it would not
settle the gap; it is a category error to expect it to.

### 3.3 Translucency for the die tile — SLA 8001, and nothing else

The tile is a five-shaft light pipe with a sawtooth crosstalk groove
(SPEC §7.7). It is the only part that must pass light.

**Verified against JLC3DP's own materials list**: the only translucent
option on the entire menu is **SLA 8001 Photosensitive Resin**, colour field
*"Transparent, Translucent"*
([datasheet](https://jlc3dp.com/help/article/photosensitive-8001-resin)) —
±0.2 mm / ±0.3 %, recommended wall **> 0.8 mm**, HDT 53 °C, **"From $0.3"**.
The tile is 0.343 cm³, so it is close to the floor price. The only other
translucency anywhere on the site is FDM **TPU**, whose colour list includes
"Translucent" — a flexible material, useless as a rigid light pipe.

**This confirms the earlier finding against their own pages: MJF and SLS
cannot do it.** Every one of the eight powder nylons carries a solid colour
field and a grainy finish description, and no translucent variant is
offered. A JLC3DP Q&A page literally titled *"Can you print transparent or
translucent parts?"* is published **with the question and no answer**.

Two warnings on the 8001 page that belong in the decision, verbatim:

> "Bubbles or small holes on the surface could not be completely avoided"
> "complex structures are hard to be completely transparent"
> "The printing effect may not fully meet optical experiment requirements"

And one procedural detail with a real consequence: **transparent** 8001 gets
*"sanding and oil spraying … by default"*, while **translucent** gets
*"supports removal by default, and no sanding process"*. Sanding and oil
spray on a light pipe's crown is a surface the optics did not ask for.
Translucent is the correct order option, and it is the one that arrives
rougher.

**Two numbers to watch on this part.** The tile's web is **0.80 mm**, which
is exactly 8001's recommended minimum, with nothing in hand. And the
sawtooth groove's root land is **0.25 mm** (SPEC §7.7: depth/land 0.55/0.25
of the 0.80 web) — far below any process minimum on the menu. §4 measures
both.

---

## 4. The thin-wall heatmap was wrong about almost everything

JLC3DP's SLA quoter paints a thin-wall heatmap over an uploaded plate — red
under 0.5 mm — and it lit up the base rim, the tile edge, and the die's
crown and snap legs. A heatmap is a picture. `enclosure/thinwall.py`
measures the geometry: each part is sectioned in all three axes and each
section opened with a disc of radius *t*/2, which is the same test the
analysers run, done exactly rather than sampled by ray casts. A **step**
between two columns is a real wall of that thickness; a smooth **ramp** from
zero is a feather edge.

Material thinner than *t*, as a percentage of section area:

```
part        ax    0.20   0.30   0.40   0.50   0.70   0.90   1.20   1.60   2.00
base        z     0.0%   0.0%   0.0%   0.0%   0.6%   1.3%   2.7%   6.4%  17.0%
base        x     0.0%   0.0%   0.0%   0.2%   0.5%   0.8%   2.5%   8.0%  14.8%
base        y     0.0%   0.0%   0.0%   0.2%   0.6%   0.8%   2.6%   7.3%  13.1%
top         z     0.0%   0.0%   0.0%   0.0%   0.1%   2.8%   3.0%   5.9%  26.1%
top         x     0.0%   0.0%   0.0%   0.0%   0.3%   2.0%   5.2%  10.2%  20.0%
top         y     0.0%   0.0%   0.0%   0.1%   0.3%   1.6%   5.3%   9.4%  17.7%
die         z     0.0%   0.0%   0.0%   0.0%   0.0%   0.1%   0.1%   0.2%   2.7%
die         x     0.0%   0.0%   0.0%   0.3%   0.7%   1.6%   2.7%   5.4%   9.9%
die         y     0.0%   0.0%   0.0%   0.3%   0.8%   1.7%   2.7%   5.5%  12.2%
tile        z     0.0%   0.0%   0.0%   0.1%   0.2%   3.8%   3.8%   4.0%   4.1%
tile        x     0.2%   1.6%   2.2%   4.8%   8.1%  42.7%  44.4%  47.2%  50.4%
tile        y     0.2%   1.6%   2.2%   4.8%   8.1%  42.6%  44.3%  47.1%  48.6%
cap         z     0.0%   0.0%   0.0%   0.0%   1.1%   1.6%   1.6%  21.3%  21.6%
cap         x     0.0%   0.0%   0.0%   0.2%   0.7%   1.1%   1.1%  11.9%  14.2%
gauge       all   0.0% through 0.90
capgauge    all   0.0% through 0.90
```

*(shells and `capgauge` at `--step 0.5 --px 0.05`; die, tile, cap, gauge at
`--step 0.4 --px 0.04`.)*

**The reading, and it is unambiguous.**

* **Both shells have literally zero material below 0.50 mm in every axis.**
  The red on the base rim is not a wall. It is the deck's 45° bevel and the
  1.2 mm cyan reveal running out to zero at a rim — a feather edge, which
  ramps and contributes a sliver at every threshold instead of stepping.
  The prediction in the brief was right.
* **The die is the cleanest part on the plate**: 0.0 % below 0.40 mm in all
  three axes. The red on its crown and snap legs is entirely spurious.
* **Both shells step at 1.60 → 2.00** (base z 6.4 → 17.0 %, top z 5.9 →
  26.1 %). That is `wall` = `floor_t` = `face_t` = 1.60 mm, exactly as
  `case.scad` declares. There is no thin wall hiding anywhere.
* **The tile is the only part with genuinely thin material**, and it is
  real, not a feather edge: 0.2 % at 0.20 mm and 1.6 % at 0.30 mm in x and
  y. That is the **sawtooth crosstalk groove's root land, 0.25 mm** (SPEC
  §7.7: depth/land 0.55/0.25 of the web). The big step from 8.1 % to 42.7 %
  between 0.70 and 0.90 is the **0.80 mm web** itself.

**Which processes actually care.**

| feature | measured | SLA (1.0 @50×50) | MJF/SLS (1.5 @50×50) | verdict |
|---|---|---|---|---|
| shell walls | **1.60** | needs 1.5 @100×100 — **passes** | needs 2.0 @100×100 — **fails** | see §7 |
| die | ≥0.40 everywhere | passes | passes | fine |
| keycap | ≥0.50 everywhere | passes | passes | fine |
| tile web | **0.80** | rec. >0.8 — **at the limit** | opaque anyway | SLA only |
| tile groove land | **0.25** | below any minimum | below any minimum | see below |
| face type stroke | **~0.60 wide × 0.45–0.60 deep** | min 0.8 × 0.8 — **fails** | min 0.8 × 0.8 — **fails** | see §7 |

So: **the heatmap's red was almost all feather edges and harmless, exactly
as predicted — but the measurement found two real problems the heatmap did
not flag at all**, because neither is a wall.

1. **The face type is below minimum engraved detail on every JLC3DP
   process.** `KYBOS`, `QREG-2000`, the descriptor and the Greek line are
   ~0.60 mm strokes cut 0.45–0.60 mm deep. SLA and MJF both require
   **0.8 mm deep and 0.8 mm wide**; FDM requires 1.0 × 1.0. The lettering is
   not merely at risk, it is under-spec everywhere. On FDM in the room this
   was fine because a 0.4 mm nozzle draws a 0.6 mm stroke happily; it is not
   fine as a purchased part. (The one exception on the whole menu is WJP's
   **colour-mapped** text at 0.4 mm minimum stroke — colour, not geometry —
   and WJP is out for the reasons in §3.1.)
2. **The tile's 0.25 mm groove land is below every published minimum**, and
   it is load-bearing optically, not cosmetically: SPEC §7.7 shows that a
   land thicker than designed re-opens the waveguide the sawtooth exists to
   close. A process that rounds it off does not fail visibly — it fails as
   crosstalk, which is the one thing the part is for.

---

## 5. The cyan — the decision everything else waits on

The cyan appears in two places and they have **completely different
answers**. Treating them as one question is what has made this look
unsolvable.

* **The face type** — `KYBOS`, `QREG-2000`, the descriptor, the rule, the
  keycap dot. Cyan on the *floor* of a 0.6 mm-deep deboss.
* **The seam band** — 1.2 mm wide, running the entire **373 mm** perimeter,
  on two 45° facets either side of the parting line.

### 5.1 First, the honest position on the incumbent

The filament swap is not expensive — it is **free**, and it is already
designed. `enclosure/case.scad` and `docs/print-profile.md` deliver every
cyan feature as swaps at fixed Z: 0.60, 0.80 and 11.70 on the top shell's
plate, 0.40, 0.70 and 11.70 on the base's. Roughly **1 g of cyan filament
per unit**, and — the part that is easy to miss — **the pauses are per
plate, not per part.** Four shells on a plate is still three pauses.

**So the cyan was never the problem. The machine was.** Every route below
costs more than the thing it replaces, and the first question to ask is not
"which decoration process" but **"will somebody run my plate as given?"**

There is a small irony worth recording: **JLC3DP publish this exact
technique as a DIY guide** —
[`/blog/add-color-text`](https://jlc3dp.com/blog/add-color-text), *"Right-click
on the '+' icon of the vertical layer slider bar for the target layer and
choose -> Add color change (M600)"* — as something you do on your own
printer. It is not a service they sell.

### 5.2 Nobody publishes that they will accept your G-code

This was checked against every vendor's own stated format list, and the
result is a clean negative with one important nuance.

| vendor | accepted formats, verbatim | G-code |
|---|---|---|
| Polyneo 3D | uploader config: `3mf,stl,obj,stp,step,igs,iges,zip,png,jpg,jpeg,gif,bmp,dxf,svg,eps,pdf` | **no** |
| Treatstock | *"only STL, PLY and 3MF file formats are supported"* | **no** |
| PCBWay | *"\*.stl, \*.obj, \*.step, and \*.stp"* | **no** |
| Craftcloud | 30 formats enumerated | **no** |
| Imprimakers | "STL, 3MF o STEP" | **no** |
| INNOVATIA3D | "STL, OBJ o STEP son los más habituales" | **no** |
| El Tucán | "STL, OBJ o STP" | **no** |
| HTA3D | "STL, OBJ, and STEP" | **no** |

**But there were also zero explicit refusals.** Not one of these pages says
"we will not run your G-code" — they simply list upload formats for a web
quoter. That is a statement about a form, not a policy.

**And the ask should be reframed before anyone is emailed.** This design
does not need a tool changer or an AMS. It needs **three pause-and-swap
stops at named Z heights on an ordinary single-extruder machine** — an M600
at 0.60, 0.80 and 11.70. That is a far easier yes from a small shop than
"do you have multi-material hardware", and it is how the enquiry should be
worded.

### 5.3 The Spanish shops, and the two real leads

| shop | where | relevant capability | prices |
|---|---|---|---|
| **HTA3D** | Spain | *"Multi-material and multi-colour printing … in a single part"* | none published |
| **El Tucán** | Barcelona | multi-colour FDM, PETG, **€5–6 per machine-hour**, orders by email | **published** |
| Imprimakers | Valencia | single-colour PETG FDM, **full published tariff** | **published** |
| **Ineo Prototipos** | Terrassa | **tampografía (pad printing)**, painting, vacuum casting | none published |
| INNOVATIA3D | Valencia | PETG FDM, 7 colours, short runs | JS-gated |
| Polyneo 3D | Barcelona | PolyJet J750, MJF, MJF Color, SLA, PETG FDM | JS-gated |
| 3D GND | Gandia | claims multi-material and multicolour, PETG | none published |

**El Tucán is the strongest lead, because it is the only one that publishes
both multi-colour capability and a price.** Verbatim: *"Podemos realizar
impresiones con uno color o hasta cuatro colores"*, and *"Pieza de 1 a 2
horas 6€/h · Pieza de 3 a 5 horas 5,5€/h · Pieza de más de 6 horas 5€/h"*.
You buy print-hours as a shop product, by email, at tienda@eltucan.es.

Two things about them need an email, not an assumption. Their own copy
**contradicts itself** — one sentence says "hasta cuatro colores", the size
table says "hasta ocho colores" — and **the build envelope shrinks for
multi-colour**, 420×420×500 down to 300×320×325 mm. That shrink is a hint
that the multi-colour is real hardware (an IDEX or tool changer costs build
volume; an AMS would not), but the machine is **not named on the site** and
that inference is not verified. Whether their multi-colour is *within a
single part* is also unstated.

**Hourly billing is the quietly important part.** On a machine-hour tariff,
three pauses cost you *time*, not a process exception — which is exactly
the shape of supplier this design needs. `docs/print-profile.md` §7
estimates **≈4 h per complete unit** at 0.10 mm with a slow outer wall, so
at €5/h that is roughly **€20/unit of machine time**, and 100 units is
~400 machine-hours. **That, not the colour, is the real cost driver**, and
it is the number to get a real quote against. (The 4 h is the repo's own
arithmetic from the perimeter, explicitly *"an estimate and not a G-code
time"* — slice it once and replace it.)

**HTA3D is the other lead** and the only vendor in Spain whose site says
"in a single part" rather than one colour per part. Its machines are not
named anywhere, and whether the multi-material covers PETG is not stated.
Both are unknowns on the best lead.

### 5.4 The only published tariff anywhere, and what it says about this design

**Imprimakers** publishes a real 2026 price list — the only one found in the
entire survey: *"PETG FDM desde 2,24 €"*, worked examples at ~5 cm³ →
€2.24, ~25 cm³ → €4.75, ~100 cm³ → €19.00, and a quantity ladder of
**−15 % at 5, −20 % at 10, −25 % at 25, −30 % at 50, −35 % at 100, −45 % at
250, −50 % at 500**. Minimum order €4.50, IVA included.

Those anchors re-derive exactly to **€0.19/cm³ with a €2.24 per-piece
floor** (25 × 0.19 = 4.75 ✓; 100 × 0.19 = 19.00 ✓). Applied to the measured
volumes, one kit at qty 1 is **€17.76**, and across the ladder the kit lands
between **€8.88 and €15.09** depending on whether the tier counts kits or
pieces — which their copy leaves ambiguous.

**And here is the finding that matters more than any vendor negotiation:**

```
base   26.80 cm3 -> 5.09   charged 5.09
top    19.50 cm3 -> 3.71   charged 3.71
die     2.30 cm3 -> 0.44   charged 2.24   FLOOR
tile    0.34 cm3 -> 0.06   charged 2.24   FLOOR
cap     1.19 cm3 -> 0.23   charged 2.24   FLOOR
gauge   3.27 cm3 -> 0.62   charged 2.24   FLOOR
```

**€8.96 of a €17.76 kit — exactly half — is per-piece floor padding on four
parts whose actual material content is €1.35 combined.**

**This is confirmed independently by a completely different pricing model.**
JLC3DP's `startPrice` does the same thing: in MJF PA11 the die, cap and tile
all bill at the $1.04 floor rather than their material cost, and Polyneo's
published *"set up cost"* threshold — *"Si tu pieza es tan pequeña que no
llega a los 12 Euros, tendremos que añadir este coste"* — would punish it
harder still.

**Two vendors, two unrelated pricing structures, same verdict: the four
small parts are the single biggest cost driver in this design.** SPEC §7.1
justified making the die a separate part on printing grounds and that
argument was sound for a printer in the room. Under **any** per-piece
minimum it is a recurring tax. Consolidating the die, tile, cap and gauge —
or joining them on a sprue as one billable piece — is worth more than any
negotiation with any supplier. **This should go to the owner as a design
question**; it is not one to settle here.

### 5.5 The face type — solved, cheaply, several ways

| route | 5 u | 25 u | 50 u | 100 u | note |
|---|---|---|---|---|---|
| filament swap | €0 | €0 | €0 | €0 | needs a shop that pauses |
| hand paint-fill | ~€4 | €3.5–5 | €3.5–5 | €3.5–5 | 8–12 min/unit; **stains raw matte** |
| UV DTF transfer (ecamisetas, ES) | €2.40 | €0.93 | €0.73 | **€0.63** | ~1 min/unit to apply |
| label, clear + white underbase (Sticker Mule EU) | MOQ 10 | — | **€1.10** | — | only 50-u cell published |
| pad printing, 2 colours | €12–30 | €3–5 | €2–3 | €1.6–2.1 | see below |

**The one everybody forgets: cyan does not print on black without a white
underprint.** Pröll's own manual is explicit — *"100% opacity cannot be
achieved on many objects with only a single printing, especially in the case
of dark substrates … Increased hiding power can be attained by double or
triple printing or preprinting with white."* That **doubles** pad printing:
two clichés, two setups, two per-piece charges, plus registration risk. It
also rules out most label printers — Qustommize, Helloprint ES and Camaloon
are all CMYK-on-white with no white ink.

**And pad printing cannot reach into your deboss as drawn.** The capability
is real for broad shallow trays — a patent on the technique gives optimal
recess depths of 0.25–0.76 mm, and 0.6 mm is inside that — **but it
requires non-orthogonal sidewalls and radiused floor transitions**, because
vertical walls make the pad trap air and print "ragged and inconsistent".
Your feature is **0.6 mm wide by 0.6 mm deep: aspect ratio 1:1, with
essentially no floor.** A silicone pad does not enter that. Resolution is
not the limit — clichés etch at 15 µm — **the deboss is.** If you pad print,
print onto the flat face and delete the deboss, or shallow it to
0.15–0.25 mm so the pad bridges instead of entering.

**Ineo Prototipos in Terrassa offers tampografía** in its finishing list
(*"pintado, hidrografía, metalizado, chorreado, decapado y tampografía"*)
alongside vacuum casting. It is a genuine Spanish route to cyan lettering
that sidesteps the G-code problem entirely. **No price, no MOQ and no
statement on printing into a recess** — all of that needs an email.

### 5.6 The seam band — this is the one with no answer

**Every applied decoration route fails on geometry, not on price:**

* **Pad printing cannot wrap 360°.** Circumferential printing rolls the
  object under a stationary pad; a 107 × 79 mm rounded rectangle does not
  roll. The published limit for a compound curve is ~120° of coverage. And
  sharp corners destroy pads in 1,000–5,000 impressions instead of
  50,000–100,000.
* **UV flatbed images one plane.** The band is on two 45° facets around a
  perimeter.
* **Tape does not exist at this width.** The narrowest obtainable custom
  pinstripe is 5 mm EU / 1.59 mm US against a **1.2 mm** groove, and vinyl
  bridges a V-valley rather than entering it.
* **A separate cyan ring is priced out by the floors** — at 0.45 cm³ it
  bills like a shell under every minimum in §5.4.
* **Laser marking cannot make cyan.** Verified across TRUMPF, Keyence,
  Permanent Marking and Merck: the mechanisms are carbonisation (dark on
  light) and foaming (light on dark). On matte black you get a **light grey
  foamed mark**. Colour annealing is a stainless/titanium oxide effect and
  does not transfer to polymer.

**There is exactly one applied route, and it exists only because the reveal
is recessed.** `case.scad` carries `reveal = 0.6; // V-reveal each side of
the seam = 1.2 mm groove`. So: **spray the whole shell cyan, then sand the
flats back to black**, leaving cyan only in the groove. It is self-jigging —
no masking — at roughly 8–12 min/unit. **Untested, and it leaves a burnished
finish on the sanded flats that will not match matte.** Prototype it on
three parts before believing it.

Note also that masking the band by hand was costed and is **not viable at
any quantity**: 25–40 min/unit with a 20–30 % reject rate.

**And no 3D printing bureau publishes a per-part painting price.** Weerg,
Sculpteo, Xometry and Protolabs all offer painting, all quote-only, and all
paint monolithically — none advertises masking or two-tone. Weerg's coat
adds ~100 µm, which is **one sixth of the deboss depth**; a sprayed shell
visibly softens 0.6 mm text.

**One JLC3DP route does exist and is worth recording**, because it is
counter-intuitive. Their spray service allows *"outer surface only, full
surfaces, or designated areas requiring marked 2D drawings"* but *"each part
can be painted in only one color"* and *"Custom colors are not supported"*.
Since the body colour can come from the **material** (PA11 black, JLC Black
Resin) rather than from paint, ordering **Sky Blue on a designated area**
uses only one paint colour and satisfies the rule. The caveats are heavy:
"Sky Blue" is **not matched to #4FC3E0** and no code is published, the coat
is 0.1–0.2 mm on a 1.2 mm band, and JLC3DP describe the service themselves
as *"artificial spraying … a non-industrial-grade effect"*. Masking a 1.2 mm
band round a 373 mm perimeter is not something that service will do well.

### 5.7 Moulding does not rescue this

* **Single-shot injection moulding crosses over at roughly 1,800–2,300
  units** against bureau printing, on tooling of *$1,500–$8,000 per shell*
  from published vendor ranges. Never against filament cost.
* **Two-shot — the only moulding process that gives moulded-in cyan —
  breaks even at 20,000–50,000 units**, *and* cannot fill a 0.6 mm letter
  stroke as a second shot at any volume (the published second-shot floor is
  1.0 mm). The 1.2 mm band is marginal-but-possible and would need a
  Moldflow study.
* **In-mould decoration** breaks even at 50,000–100,000.

**At 5 to 100 units, none of this is in the conversation.**

### 5.8 The recommendation on the cyan

**Keep the swaps and find the shop, and put the seam band and the face type
on different tracks.**

1. **Email El Tucán and HTA3D first**, asking the *reframed* question:
   three M600 pauses at Z 0.60, 0.80 and 11.70 on a single-extruder
   machine, in PETG. Not "do you have an AMS".
2. **If a shop says yes, you are done** and the cyan costs ~1 g of filament,
   exactly as designed. Budget on machine-hours (~4 h/unit), not on colour.
3. **If every shop says no**, then: the **face type** goes to UV DTF
   transfer at €0.63–0.73/unit above 50, or hand paint-fill below 25; and
   the **seam band has no route** except spray-and-sand-back, which is
   unproven. At that point the band is a **design question, not a
   manufacturing one** — and §5.4's finding suggests the honest move is to
   ask whether the horizon can be a *geometric* line (the parting line is
   already physically there) rather than a coloured one.

**Nothing about this changes at 500 units.** That is worth saying plainly,
because the usual intuition is that volume fixes it. It does not.

---

## 6. The keycap's sliding fit, re-derived for a process that is not FDM

`cap_gap` is **0.35 mm per side**. That number was chosen against one
specific failure mode, described in SPEC §7.6.3 and `docs/print-profile.md`
§5.2: the top shell prints **face down**, so the keycap aperture's mouth is
the **first layer**, which is exactly where elephant-foot squish spreads the
extrusion sideways and closes a hole. The cap's own bearing flank starts at
print Z 0.80, above its first layer, so the error is **asymmetric** and
cannot be cancelled by scaling one part. That is why the gap was declared
un-calculable and given a coupon.

**None of that mechanism exists in resin or powder.** There is no first
layer in the FDM sense, no bed, and no elephant foot. So the coupon does not
transfer, and neither does the number.

**What replaces it is JLC3DP's own moving-clearance figure**, from the
design-guideline table — and it is not close to 0.35:

| process | stated **moving** clearance | design has | verdict |
|---|---|---|---|
| SLA | **0.5 mm** | 0.35 | 30 % under spec |
| MJF / SLS | **0.6 mm** | 0.35 | 42 % under spec |
| FDM (JLC3DP) | 0.5 mm | 0.35 | 30 % under spec |
| WJP | **1.5 mm** | 0.35 | not usable at all |

**And the tolerance stack says the same thing independently.** The cap is
24.60 mm across and the hole 25.30 mm — 0.70 mm of total diametral gap. Two
separately printed parts each carry a tolerance, and the hole carries its
own, looser, hole tolerance:

| process | cap tol | hole tol | worst-case stack | gap left |
|---|---|---|---|---|
| SLA | ±0.20 | ±0.30 | 0.50 | **0.20 mm total = 0.10 / side** |
| MJF / SLS | ±0.30 | ±0.30 | 0.60 | **0.10 mm total = 0.05 / side** |
| FDM | ±0.30 | ±0.40 | 0.70 | **0.00 — seizes** |

So on the worst legal part MJF leaves 0.05 mm per side on a bearing surface
that has to slide for the life of the product, and JLC3DP's own FDM
tolerance closes it completely. The design is not merely below their
recommendation, it is below what their tolerance permits.

**The correct number for the process, and it costs something visible.**
Taking SLA's own 0.5 mm moving clearance, `cap_gap` goes **0.35 → 0.50 mm**
and the hole goes 25.30 → **25.60 mm**. The cap does not change size — at
`cap_style="tight"` it is derived from the registration rule alone, and
§7.6.3 already establishes that `cap_gap` moves the hole and nothing else.

**What that costs is the hairline.** SPEC §7.6.3 chose the plug precisely so
that the key would read "as part of the plate", with *"a visible line all
the way round"*. That line goes from 0.35 mm to 0.50 mm — **43 % wider** —
and it is the feature the whole keycap section was written to get right. On
MJF at 0.6 mm it is 71 % wider. This is a real aesthetic cost of leaving
FDM and it should be shown to the owner as a render before it is accepted,
not discovered on a delivered part.

**The one thing that genuinely improves.** The land between the aperture and
the deck bevel is 2.36 / 2.25 mm (SPEC §7.6.3). Widening the hole by
0.15 mm per side takes it to 2.21 / 2.10 — still a rib of 1.6 mm plate, and
still above `wall`. It does not break the assertion `case.scad` carries.

**And one caution that is not about the gap.** The plug's engagement at full
press is 1.80 mm nominal, 1.64 mm at the thinnest delivered board, against a
1.40 mm minimum (SPEC §7.6.3). That budget was built on FDM's ±0.20 mm XY.
At MJF's ±0.30 it wants re-running before anything is ordered in quantity.
It is not in scope here — a separate agent holds `case.scad` — but it is the
next thing that has to be checked, and it is flagged in §7.

---

## 7. What the design has to become, whichever way this goes

These are the changes that follow from buying parts instead of printing
them. They are listed as findings, not made — a separate agent holds
`case.scad` and no geometry was touched to write this.

**Unconditional — true for every service process on the menu:**

1. **The six filament swaps are gone**, and with them the mechanism for
   *all* the cyan. `docs/print-profile.md` §2's four-plate split, the
   swap-at-Z table, `cut_cyan` = 0.60 versus `cut_dark` = 0.45, and SPEC
   §7.4's "one number, two prints" are all descriptions of a machine
   nobody has. §5 is the decision this forces.
2. **`cut_cyan` and `cut_dark` stop being two different things.** Their
   whole purpose was to put a deboss floor above or below a colour change.
   With no colour change there is one depth, and it should be the one that
   reads best as a shadow.
3. **The face type is under-spec.** ~0.60 mm strokes against a 0.8 mm
   (SLA/MJF) or 1.0 mm (FDM) minimum engraved detail. Either the type gets
   heavier — which is a brand decision, since Eurostile-lineage caps at
   6 mm with 0.8 mm strokes is a different weight — or it stops being cut
   geometry and becomes colour, print or a label.
4. **`cap_gap` moves from 0.35 mm**, to 0.50 on SLA or 0.60 on MJF, and the
   visible hairline widens by 43 % or 71 %. §6.
5. **`part="capgauge"` no longer measures anything.** It is a first-layer
   coupon for a first-layer problem. It should stay in the file — if the
   design ever goes back to FDM it is needed again — but it must not be
   ordered from a service under the impression that it settles the gap. It
   is also, as it happens, **not on `qreg2000-plate.stl`**: the plate is
   base, top, die, tile, cap and gauge (`Justfile`, the `plate` recipe's own
   parts list). Uploading the plate does not order the coupon.
6. **The face stops being a bed surface.** This is the largest unpriced
   loss and it deserves saying plainly. `docs/print-profile.md` §0 promises
   that the face, the die's top, the keycap's top and the pip crowns are all
   *"the build plate's own finish. A mirror plate gives a mirror face … This
   is genuinely not 'a 3D print' to look at."* That is a gift of printing
   face-down on glass, and **no service process reproduces it.** SLA gives a
   cured surface with support witness marks wherever the part was held; MJF
   gives a uniformly grainy matte with no supports anywhere. Neither is a
   mirror. MJF's uniformity is arguably the better outcome for a lab
   instrument — it is the finish of a moulded, bead-blasted housing — but it
   is a different object from the one that has been rendered.

**Conditional on SLA:**

7. **1.6 mm walls pass** (SLA needs 1.5 at 100 × 100) — the only process
   where they do without a change.
8. **The tile's 0.80 mm web is exactly at 8001's recommended minimum**, with
   nothing in hand, and the 0.25 mm groove land is below any minimum. The
   tile should be quoted and inspected as its own risk.
9. **Orientation and supports have to be specified, not left to the
   shop.** The face is the A-surface. If it is oriented as a support face it
   comes back witnessed, and no tolerance number warns of it.

**Conditional on MJF:**

10. **1.6 mm walls are under MJF's 2.0 mm at 100 × 100 and must go to 2.0**,
    which is not a one-line change: `wall` is quoted in the assertion on the
    keycap land (§7.6.3), in the boss and rib geometry, and in the z stack.
11. **The tile cannot be MJF at all** (§3.3). Either it is bought
    separately in SLA 8001 — two processes, two orders, one assembly — or it
    stops being a light pipe.
12. **The plug's full-press engagement budget was built on ±0.20 mm XY** and
    lands at 1.64 mm against a 1.40 minimum on the thinnest board (SPEC
    §7.6.3). At MJF's ±0.30 that wants re-running before any quantity is
    ordered.

---

## 8. Flammability — the V-0 answer is gone, and it may not have been needed

`docs/print-profile.md` settles the fire-enclosure question on **Prusament
PETG V0**. That answer is now unreachable, and for a sharper reason than
"he has no printer".

**The UL card is process-locked.** Prusament PETG V0 is carded at **V-0 down
to 0.75 mm minimum thickness** — verified in UL's own database, ULID
104636411, **file E527425**, which clears the 1.6 mm wall comfortably. But
the card is scoped to *Original Prusa printers, a 0.4 mm nozzle, 0.2 mm
layers, 45/−45 raster, "Balanced or default" preset, and "Post Processing
Method: None."* **Print it on anything else, or at 0.10 mm layers as
`print-profile.md` §4 specifies, and the classification does not travel with
the part.** The repo's own profile is outside the card.

### 8.1 What is actually purchasable, verified

| material | rating at thickness | clears 1.6 mm? | who sells prints |
|---|---|---|---|
| **Stratasys ULTEM 9085** | **V-0 at 0.508 mm** horizontal (T16 tip, 0.254 mm layers); 1.016 mm vertical. UL file **E345258** | **yes, with margin** | **Weerg** (IT), **Materialise** (BE), Protolabs Network — all instant-quote |
| Prusament PETG V0 | V-0 at 0.75 mm. UL **E527425** | yes — **but only on a Prusa at 0.2 mm** | **no bureau found** |
| EOS PA 2210 FR (SLS) | **HB at 0.75 mm**; V-0 only at **3.0 mm**. UL **E498423** | **no** | Materialise, Beta Layout, Priomold, Materflow |
| Formlabs Flame Retardant Resin | **V-0 at 3 mm**, V-1 at 2.5, **HB at 1.5** | **no** | various |
| Arkema N3D-FR512 (DLP) | V-0 at 0.79 mm (Protolabs' page only, no UL card found) | probably | Protolabs; EU availability not stated |
| Spectrum PET-G FR V0 | **no UL94 thickness at all** — *"not certified by Underwriters Laboratories"*, data footnoted *injection moulding* | — | — |
| **Covestro/DSM Addigy F1030 FR** (PA6/66) | **V-0 at 1.6 and 3.2 mm**, V-2 at 0.85. "UL Blue Card certified", **"for open systems"** — *card itself unseen, no file number found* | **exactly, with zero margin** | filament in EU stock (Crea3D IT, Vital3D UK); **no bureau found** |
| **Ultrafuse PC/ABS FR Black** (BASF / Forward AM) | **V-0 at 1.5 and 3 mm on 3D-PRINTED specimens**, DAkkS-accredited lab; plus GWEPT 750 °C no dripping at 1.5 mm. **Not a UL listing** | **yes** | filament only; **no bureau found** |
| **JLC3DP: PEEK, their only V0 material** | "UL94 V0", **no thickness stated** | unknown | JLC3DP |

**The two materials every "flame retardant 3D printing" page leads with —
PA 2210 FR and Formlabs FR Resin — are HB, not V-0, at your wall
thickness.** Both are sold widely to people who do not check the thickness
column. This is the trap in this subject.

**Three routes clear 1.6 mm, and they fail in different places.** Ranked by
how well-evidenced they are:

1. **ULTEM 9085** — the only one where the material *and* a way to buy the
   printed part are both confirmed. Orderable online today.
2. **Addigy F1030 FR** — V-0 at exactly your wall thickness, and **the only
   card advertised as not printer-specific**. See below.
3. **Ultrafuse PC/ABS FR** — V-0 at 1.5 mm on *printed* specimens with an
   accredited lab behind it, which is better evidence than most, but no UL
   card at all.

**Routes 2 and 3 share one gap, and it is the same gap that kills Prusament
PETG V0: the filament is buyable, the printing service is not.** You would
be buying filament and finding a bureau willing to run customer-supplied
material — a normal enough arrangement at 5–100 pieces, but **not one named
service was verified as doing it.**

**Addigy F1030 FR is worth a closer look than its ranking suggests**, because
it attacks the process-lock problem head on. Prusament PETG V0 is tied to
Original Prusa hardware and EOS PA 2210 FR to the P 396/P 770; Addigy is
marketed as *"the first ever UL Blue Card certified PA6/66 filament for open
systems"*. **If that holds, it is the best fit for this problem** — V-0 on a
card, at exactly 1.6 mm, printable by any bureau with a hot enough machine.
Three caveats before anyone relies on it: **1.6 mm is the floor, so there is
zero margin**; PA6/66 needs aggressive drying and 260–280 °C, which is not
every bureau's FDM machine; and **the product line looks orphaned** —
Covestro's own page fails DNS resolution, consistent with their sale of the
AM business, and **the UL file number could not be found anywhere, so the
card was never actually seen.** Two independent EU resellers carry identical
wording, which is consistent with both a real card and a copied claim.
**Verify the card before designing around it.**

**Ultrafuse PC/ABS FR carries one thing none of the others do**: a
**glow-wire** result — IEC 60695-2-11 GWEPT, *"worst case 'ZX / upright
direction'"*, passed *"without dripping at 750 °C … with a wall thickness of
1.5 mm"*. That is the GWEPT 62368-1 actually references, and it is on
printed specimens. Against that, it is **a manufacturer conformity statement
carrying "We give no warranties, expressed or implied"**, not a listing.

**On ULTEM specifically**, **Weerg** (Venice, instant quote, under three
days) and **Materialise** (Belgium) are the cleanest EU suppliers. Bureau
minimum walls are 0.8 mm (Protolabs Network) to 1.2 mm (Materialise), so
1.6 mm passes. **The card is parameter-specific**, so get **tip, layer
height and build orientation stated in writing** and matched to Table 24 of
the Stratasys MDS — the card is scoped to Fortus 400mc/450mc/900mc/F900, and
a bureau printing ULTEM on a non-Stratasys machine voids it.

**Orientation is the one to watch.** The 0.508 mm figure is *horizontal*
(T16 tip). Built **vertically** the minimum rises to **1.016 mm** (T16) or
**1.32 mm** (T20) — still under a 1.6 mm wall, but the margin narrows from
3× to 1.2×. **No ULTEM price is published anywhere** — recorded as a blank.

**JLC3DP's own answer is PEEK, and it is not affordable here.** At the
extracted rate of 1.86/g, a four-part production set is **≈$121**, or
**$12,079 at 100 units** — against $10 in resin. It also carries no stated
thickness for its V0 claim.

### 8.2 The finding that may make all of that unnecessary

**Two things were established that change the shape of the problem, and both
need a caveat before they are used.**

1. **A fire enclosure requires V-1, not V-0**, below 4 000 W. V-0 is market
   convention rather than requirement. (This does not rescue Formlabs FR:
   V-1 is at 2.5 mm there, still above the wall.)
2. **The electronics almost certainly do not force a fire enclosure — the
   cell does.** A few-watt USB/logic design is PS1, and two CB test reports
   for comparable PS1 battery radios have the whole of **6.4.4–6.4.8** and
   Annex S marked N/A. But the **battery** is separate machinery under
   **Annex M.4.3**, which requires a fire enclosure unless *"the energy
   output of the cell ≤ PS1"*.

   **This product's cell is not an 18650** — `archive/docs/battery-rfq.md` specifies
   a **1S lithium-polymer pouch, ~800–1300 mAh, ≤ 9.3 mm**, and the pocket
   is 50 × 34 × 8.0 mm. The published reference figure is for an 18650
   (roughly 34–110 W into a short) against a PS1 threshold of about 500 W
   over 3 s. **A ~1 Ah pouch is a smaller cell than that reference and its
   own figure is unmeasured** — so the direction is clear (nowhere near
   PS1) but the number for *this* cell does not exist yet. That is precisely
   why the measurement below is the action, and why no figure for it is
   asserted here.

**So the cheap fix is to put the fire enclosure around the cell, not around
the product.** Reporting the IEC TC108 committee: *"If the shell of lithium
battery pack is treated as fire enclosure, V-1 can be accepted."* **A
metal-can cell, or an off-the-shelf V-1-rated moulded battery holder with a
Yellow Card, is dramatically cheaper than an ULTEM enclosure** — and it
leaves the enclosure free to be whatever the product wants it to be.

**The action that comes before spending anything:** measure the cell per
6.2.2 and record watts at 3 s and 5 s. That measurement decides whether any
of §8.1 is needed at all.

> **Read this before relying on §8.2.** All of it is reconstructed from CB
> test reports, UL training material and test-house commentary. **The
> normative text of 6.4.4–6.4.8, M.4.3 and Annex S is paywalled and was not
> read.** The V-1 figure and the PS1 threshold each rest on a single
> secondary source, and the latter derives from a 2011–12 committee draft.
> Buy the standard and get a test house to sign off — Applus+/LGAI is in
> Catalonia. **This is research, not legal advice.**

**Four related findings worth carrying to `docs/EU-COMPLIANCE.md`**, all
under the same caveat as above:

* **EN 62368-1 does not appear in Annex I of Implementing Decision (EU)
  2022/2191**, so it gives **no presumption of conformity under RED**. It is
  a technical specification and the file must carry the reasoning itself.
* **LVD is out of scope on voltage** (Art. 1: *"between 50 and 1 000 V for
  alternating current and between 75 and 1 500 V for direct current"*).
  **RED Art. 3(1)(a)** is the binding hook, applying the LVD safety
  objectives *"but with no voltage limit applying"*, because the device has
  BLE. **Cite RED alone on the DoC, not RED + EMCD.**
* **Self-assessment remains available** under Art. 17(2); the notified-body
  trigger in 17(4) covers spectrum only.
* **Batteries Regulation Art. 11** requires permanently-online removal and
  replacement safety information from **18 February 2027**. That is a
  documentation deliverable with a date on it.

The **six amendments** to the RED harmonised-standards decision issued since
the base text was inspected were **not checked**.

### 8.3 A note on how this section was produced

An earlier draft of this research contained **eleven material rows that were
never verified** — the researching agent wrote up expected findings from a
sub-task that had not reported, then caught and retracted them itself. Only
rows whose UL file number or datasheet was actually read are in the table
above.

**Two of the retracted rows were later fetched, read, and turned out to be
correct** — Addigy F1030 FR and Ultrafuse PC/ABS FR are in the table now, on
sources that were actually opened. **That does not make the retraction
wrong; it makes it right.** At the moment they were written they were
predictions of what a pending sub-task would say, and a prediction that
happens to come true was still not evidence when it was written. The
difference between the retracted version and the present one is not the
conclusion, it is that somebody read the document.

This is the ninth instance of this project's standing failure mode and the
pattern is worth naming: *a result that was green because it was reading a
different artefact from the one that gets built.*

---

## 9. What it costs at 5 / 25 / 50 / 100 — and there is no quantity discount

### 9.1 Where these numbers came from, and why they are not estimates

JLC3DP's quote engine is JavaScript and shows `Total Price: --` until a file
is uploaded, so no total can be read from the page. **But the page is a Nuxt
app, and its server-rendered `window.__NUXT__` payload carries the live
material pricing table.** It can be pulled with `curl` and evaluated:

```
curl -sA "<browser UA>" https://jlc3dp.com/3d-printing-quote -o quote.html
# extract window.__NUXT__=<IIFE> into payload.js as:  var __N = <IIFE>; JSON.stringify(__N);
osascript -l JavaScript payload.js > nuxt.json
# materials at data[0].allMaterialInfoList[*] -> materialName,
#   materialDeliveryVOList[0].{price,startPrice}, materialDensity
```

**This was extracted twice, independently, and the two runs agree exactly.**
Fetched 2026-08-30; 33 materials. The `startPrice` values reconcile with the
published marketing floors — 9600 Resin `startPrice 0.31` ↔ "From $0.30",
MJF `1.04` ↔ "From $1.00", WJP `5.22` ↔ "From $5.00" — which is what
confirms this is the live production table and not a stale fixture.

| process | material | rate | startPrice | density |
|---|---|---|---|---|
| SLA | 9600 Resin (matte white) | 0.07 | 0.31 | 1.3 |
| SLA | Grey Resin | 0.12 | 0.31 | 1.3 |
| SLA | **JLC Black Resin** | **0.13** | 1.04 | 1.3 |
| SLA | **8001 Resin (translucent)** | **0.13** | 0.31 | 1.3 |
| SLA | Black Resin | 0.16 | 1.04 | 1.3 |
| SLS | 3201PA-F Nylon | 0.19 | 1.04 | 1.3 |
| MJF | PA12-HP Nylon | 0.29 | 1.04 | 1.3 |
| MJF | **PA11-HP Nylon (black)** | **0.31** | 1.04 | 1.3 |
| MJF | PAC-HP Nylon (full colour) | 0.65 | 5.22 | 1.3 |
| WJP | Full Color Resin | 0.58 | 5.22 | 1.3 |
| FDM | ABS | 0.22 | 3.13 | 1.3 |
| SLM | 316L | 0.22 | 5.22 | **8.0** |

**The one thing the payload does not label is the unit of `rate` — per cm³
or per gram.** It is recorded here as an open question, but the evidence
points hard at **per gram**, for two reasons and both are checkable:

1. Every material carries a `materialDensity`, which a per-cm³ engine would
   have no use for.
2. **316L steel has density 8.0 and a rate of 0.22.** A 10 cm³ steel part
   would be 10 × 0.22 = **$2.20** on the per-cm³ reading, which is not a
   price metal printing can be sold at, and 80 g × 0.22 = **$17.60** on the
   per-gram reading, which is ordinary. Only the per-gram reading survives.

Everything below uses per gram. **If it turns out to be per cm³, every
figure divides by 1.3.** Upload the plate and read the number — that is a
two-minute action and it settles it.

### 9.2 There is no volume discount. This is the single most important cost fact.

The payload carries both `materialDeliveryVOList` (normal) and
`batchMaterialDeliveryVOList` (batch, threshold 50 pcs / 2 kg). **They were
diffed across all 33 materials and `price` and `startPrice` are identical in
every one.** Verified independently in a second extraction.

The only thing crossing the batch threshold changes is **lead time**:
72 h → 120 h.

**So 5, 25, 50 and 100 sets all cost exactly five, twenty-five, fifty and a
hundred times one set.** There is no point in ordering 100 to get a better
unit price, because there isn't one. That is unusual and it should change
how the owner thinks about this: with JLC3DP there is no penalty for
ordering small, and no reward for committing big. Order five.

### 9.3 The bill

Part volumes, measured from the STLs (not from the CAD, not estimated):
base 26.834, top 19.514, die 2.310, cap 1.188, tile 0.343, gauge 3.270 cm³.

**`startPrice` is a per-item minimum, and on this design it bites on the
small parts.** In MJF PA11 the die, cap and tile all cost less in material
than the $1.04 floor, so they are billed at the floor. Worth knowing, but it
is cents, not the decision.

A **production set** is base + top + die + cap in the body material, plus the
tile in SLA 8001. The **gauge and `capgauge` are tools** — one-off, not per
unit; ordering the gauge a hundred times wastes about $100 on a part nobody
in the field ever sees.

| body material | 1 set | ×5 | ×25 | ×50 | ×100 |
|---|---|---|---|---|---|
| SLA Grey Resin | $8.21 | $41 | $205 | $411 | $821 |
| **SLA JLC Black Resin** | **$10.22** | **$51** | **$256** | **$511** | **$1,022** |
| SLS 3201PA-F nylon | $13.84 | $69 | $346 | $692 | $1,384 |
| MJF PA12-HP nylon | $19.86 | $99 | $497 | $993 | $1,986 |
| **MJF PA11-HP nylon, black** | **$21.07** | **$105** | **$527** | **$1,053** | **$2,107** |
| MJF PAC-HP full colour | $49.91 | $250 | $1,248 | $2,496 | $4,991 |

All USD, ex shipping and ex any cyan operation.

**Read against SPEC §10**, which budgets the whole enclosure at **€5.31**
including hardware, foil, rocker, piezo and feet, on €1.48 of filament. The
plastic alone now costs **$10 to $21**. **Buying the parts instead of
printing them multiplies the enclosure's plastic cost by roughly 7× to 14×**,
and SPEC §10 needs re-opening on that basis. It is still not a large number
in absolute terms — $21 of plastic in an instrument — but it is not €1.48.

### 9.4 Two live capacity limits found in the same payload

`receiveOrderMax` is remaining daily capacity in kg (`receiveOrderMaxG` is
the same figure in grams). At the moment of extraction:

* **PAC-HP full-colour nylon: 0.01 kg — ten grams.** The page also carries
  the string *"PA11-HP Nylon max production capacity reached. Available
  again at 0:00 GMT+8 tomorrow."* The full-colour MJF route is capacity
  constrained to the point of being unorderable on a given day, and one
  production set is ~66 g. **Anyone planning on PAC-HP should check capacity
  before designing for it.**
* PA11-HP: 40 kg. PA12-HP: 230 kg. JLC Black Resin: 180 kg. 8001: 80 kg.
  Those are ample.

### 9.5 Shipping, customs and combining with the PCB order

* **The 3D order can be combined with the JLCPCB board order in one
  shipment**, and JLC3DP document how:
  [`/help/article/how-to-combine-orders-for-jlc3dp-and-jlcpcb-products`](https://jlc3dp.com/help/article/how-to-combine-orders-for-jlc3dp-and-jlcpcb-products).
  Place the 3D order, add the PCB from the nav, and the cart combines
  payment. **This is worth doing.**
* **EU customs changed on 1 July 2026** and it matters here:
  [JLC3DP's own notice](https://jlc3dp.com/news/eu-customs-reform2026)
  states the de-minimis is gone, B2C consignments under €150 pay a flat
  **€3.00 "temporary customs duty" per line item**, and under IOSS *"JLCPCB
  can only collect and remit import VAT, but cannot manage the temporary
  customs duty"*. **Per line item** is the phrase to notice on a six-part
  order. JLC recommend DDP. Consolidating the 3D and PCB orders into one
  shipment over €150 avoids the per-line-item treatment.
* **No shipping cost to Spain is published anywhere.** The rate calculator
  requires a cart. Recorded as a blank. Their own Q&A page on shipping
  multiple items is published **with the question and no answer**.

---

## 10. What could not be verified, recorded as blanks rather than guesses

This project has been damaged more than once by confident figures that
failed re-derivation. Everything in this list is a hole, and none of it has
been filled with a plausible number.

**JLC3DP:**

1. **The unit of the `rate` field — per cm³ or per gram.** §9.1 argues hard
   for per gram from the 316L density case, but JLC3DP never state it. Every
   figure in §9.3 divides by 1.3 if that argument is wrong. **Uploading the
   plate settles this in two minutes**, and that is an action for the owner,
   not for us — it sends the design to a vendor.
2. **The `volumeAccumulationCoefficient` (55–330) and `quotingCoefficient`
   fields** exist in the same payload and their role is unknown. The real
   quote may be higher than §9.3.
3. **Shipping cost to Spain.** No rate card is published anywhere; the
   calculator needs a cart. Their own Q&A on shipping multiple items is
   published **with the question and no answer**.
4. **Layer thickness for every process except WJP.** Not published on any
   material page, service page or the design guideline. A customer question
   asking exactly this is posted **unanswered**. Any JLC3DP layer-height
   figure in circulation is not from their site.
5. **Which post-processing is orderable per process**, and the dye palette.
   Only a generic "sanding, sandblasting, painting, dyeing and polishing"
   sentence exists. Vapour smoothing and tumbling are **not mentioned
   anywhere** — claims about them come from other bureaus.
6. **Whether 1.6 mm walls are acceptable for MJF.** JLC3DP contradict
   themselves: the PA12-HP and PA11-HP material pages say minimum wall
   **">1.0mm"**, the design guideline says **2.0 mm** at a 100 × 100 panel,
   and the quote page says *"Wall thickness > 1.2mm"*. **This is the single
   highest-value question to put to their support**, because if 1.6 mm
   passes, the MJF route needs no wall change at all.
7. **Light transmission for 8001 or TPU.** No numeric spec.
8. **Whether SLS is tighter than the guideline says.** Their MJF-vs-SLS
   article claims ±0.2/±0.3 % for 3201PA-F while that material's own
   datasheet says ±0.3/±0.4 %. Unresolved contradiction.

**Suppliers:**

9. **Whether any vendor will accept custom G-code.** Zero acceptances and
   **zero explicit refusals** found. Entirely open, and it is the question
   the whole cyan decision hangs on.
10. **What machines HTA3D, El Tucán, 3D GND or Polyneo actually run.** Not
    one names a multi-material printer model. This is the crux and it is
    unknown for every one of them.
11. **Whether El Tucán's multi-colour is within-part or per-part**, and
    whether it is four colours or eight — their own copy says both.
12. **Whether HTA3D's multi-material covers PETG.**
13. **Any price at all** from INNOVATIA3D, Polyneo, Ineo, HTA3D, 3D GND and
    all fourteen EU platforms. Only Imprimakers and El Tucán publish
    anything.
14. **Ineo's tampografía specifics** — price, MOQ, registration accuracy,
    and whether they will print into a recess. Only the word is verified.
15. **Xometry Europe, Sculpteo and 3D Innovación returned hard 403s** to
    both fetcher and browser-UA curl. Nothing at all was obtained from them.
16. **The European Bambu-AMS / Prusa-XL commercial print-farm sweep never
    ran** — the search budget was exhausted. That is precisely where a shop
    willing to run custom G-code would be found, and it is the biggest
    single gap in this document.
17. **Cyan availability in Craftcloud's Multicolor PLA** — the colour list
    is JS-injected and empty in the HTML.

**Flammability and compliance:**

18. **Any named service that will print customer-supplied FR filament** —
    Prusament PETG V0, Addigy F1030 FR or Ultrafuse PC/ABS FR. This is the
    highest-value gap in §8: three materials clear 1.6 mm and **not one has
    an identified printer**. The search budget ran out and both fallback
    engines served bot challenges.
19. **A whole shelf of FR materials was never checked at all** — Polymaker,
    Essentium, 3DXTech, Kimya, Taulman, Extrudr, Somos, Henkel, Nexa3D
    xFLAME, HP PA 12 FR, ALM FR-106, Sinterit. **Treat any figure you have
    seen for these as unverified.** UL's general Product iQ search is
    login-gated, so there may be other carded materials with V-0 below
    1.6 mm that this could not surface.
20. **Any price for ULTEM 9085, or a cost premium for any FR material.**
    Nothing is published by anyone.
21. ~~Whether a printed part can carry a UL 94 classification at all.~~
    **Resolved, and the earlier doubt was wrong.** It was raised as an
    inference, never as a sourced finding, and the Prusa (E527425), EOS
    (E498423) and Stratasys (E345258) Blue Cards are direct counter-evidence:
    printed specimens do carry classifications when the maker pays for the
    testing. The real constraint is not *whether* but *at what parameters*.
22. **The normative text of EN/IEC 62368-1 §6.4.4–6.4.8, M.4.3 and Annex
    S.** Paywalled, unread. Everything in §8.2 is secondary-source
    reconstruction.
23. **JLC3DP's V0 claim for PEEK carries no thickness.**
24. **Sculpteo and Xometry Europe returned hard 403s to the flammability
    sweep too**, and Craftcloud's materials page 404s. UL's general Product
    iQ search is login-gated — individual card URLs are readable, which is
    how the Prusa, EOS and Stratasys cards were confirmed.

**Three figures were found in search snippets, could not be confirmed on the
pages themselves, and are therefore absent from this document**: "€40–80 per
cliché per colour", "$10–20 per item paint fill", and a JLC3DP "from $0.3"
that circulates without an on-page source (the real floor prices were taken
from the payload instead).

**And eleven flame-retardant material rows were retracted before they
reached this document** — see §8.3.

---

## 11. What to do next, in order

1. **Upload `enclosure/stl/qreg2000-plate.stl` to JLC3DP's quoter and read
   the number.** It settles the per-cm³-versus-per-gram question that every
   figure in §9 rests on, and it costs nothing. Note the plate is six parts
   and **does not include `capgauge`**.
2. **Email El Tucán (tienda@eltucan.es) and HTA3D**, asking whether they
   will run three M600 pauses at Z 0.60, 0.80 and 11.70 on a single-extruder
   machine in PETG — not whether they have an AMS. That one answer decides
   whether the cyan survives as designed.
3. **Put the part-count question to the owner.** Two independent pricing
   models both say the four small parts cost about as much as the two
   shells. That is a design decision with a real number behind it, and it is
   his to make.

4. **Measure the cell's power at 3 s and 5 s into a short**, per 6.2.2.
   That one measurement decides whether the enclosure needs a flame rating
   at all — and §8.2 suggests it does not, because the fire enclosure
   belongs around the cell. It is the cheapest thing on this list and it
   gates the most expensive decision.

**And one question to JLC3DP support**, if MJF is being considered
seriously: *is the minimum wall for PA11-HP 1.0 mm as the material page
says, or 2.0 mm as the design guideline says, for a 107 × 79 mm part?*

---

## 12. What this document does not do

It changes no geometry. `case.scad`, the STLs, `SPEC.md` and
`print-profile.md` are untouched. Several findings here are arguments for
changing them — the 2.0 mm wall for MJF, the 0.8 mm type, the keycap gap,
the part count — and each is written as a finding with its number attached
so the decision can be made deliberately rather than inherited.

`docs/print-profile.md` is **not** obsolete and should not be deleted. If a
shop is found that will run the plate with its swaps, that document is the
build instruction and it is correct. What it is not is a plan that works
without such a shop.
