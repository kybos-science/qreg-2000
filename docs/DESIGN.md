# Kybos QREG-2000 — Design Language

> **PARTLY SUPERSEDED (2026-08-25).** This file is dated 2026-08-08 and calls
> itself "the design review of record", but `enclosure/SPEC.md` and
> `enclosure/README.md` (2026-08-21) are newer and contradict it on two
> load-bearing points. Where they disagree, **SPEC.md wins.**
>
> - **SS2.3 CMF is wrong.** This file commits rev A to "one material story:
>   frost and truth" in clear/natural translucent PETG or clear SLA resin.
>   The shipped design is **opaque matte black PLA/PETG** - the five pips are
>   fed by clear-filament light guides instead, so the shells can be properly
>   opaque (`enclosure/README.md` SS4.3, `enclosure/SPEC.md` SS4).
> - **SS2.1's height stack is stale.** The 22.0 mm total and its battery-bay
>   arithmetic were superseded by the routed board: external height is
>   **20.7 mm** (`enclosure/SPEC.md` SS3), and the bay depth is set by the
>   KCD11 rocker body, not the cell.
>
> Rev B changes more still: no cell shipped (socket only), a possible Cherry
> MX keyswitch replacing the printed collapse button and its cap subsystem
> (SS6.6), and a physically larger enclosure. The reasoning about the design
> language - the Apple/Y2K synthesis, the honesty doctrine, the relief
> markings - remains the canon and is why this file is kept.

This document is the design review of record for the rev A product: the
board as an object, the enclosure as a form, and the brand as it lands on
both. Geometry lives in `enclosure/case.scad` (SPEC: `enclosure/SPEC.md`);
brand canon lives in `brand/README.md`. This file explains **why the object
looks the way it does**.

## 1. The synthesis

Two design cultures, one object:

- **Apple's discipline** — few, perfect details; generous radii; confident
  negative space; nothing arbitrary; every line on a grid.
- **Y2K's emotional payload** — visible screws, status lights as events,
  instrument nameplates, translucency, portholes; an object that proudly
  announces its function.

The rule that fuses them: **every Y2K feature must earn its place by Apple
rules.** A porthole is allowed because it shows the working shield — never
as decoration. A screw is shown because it is the service interface — and
then it is framed like jewelry. Translucency is allowed because the
internals are the product — and then the internals are composed.

Nothing on this product is fake: no chrome paint, no gold ink, no printed
"vents". Amber and gold appear **only where physically real** — the copper
shield, the brass inserts, the LEDs. That doctrine is inherited from the
brand canon and it is also the enclosure's EMC strategy: the one visibly
golden thing on the device *is* the shield doing its job.

## 2. The five form questions, answered

### 2.1 Thinness — is 22.0 mm honest?

Yes, and every millimeter is accounted for:

| Layer | mm | Set by |
|---|---|---|
| Floor | 1.6 | print stiffness at a 76 mm span |
| Battery bay | 10.4 | the 10 mm pouch cell + 0.4 no-compression slack (safety rule, SPEC §8.1) |
| PCB | 1.6 | the board |
| Headroom | 6.8 | JST-PH receptacle (6.0) + 0.8 |
| Lid | 1.6 | shield foil carrier + LED windows thinned to 0.8 |
| **Total** | **22.0** | |

The only shaveable-looking number is the 0.8 headroom margin, and it is
not actually free: the J3/J4 receptacles are 6.0 mm *bare* — a mated
PHR-2 plug latch can stand taller, and that margin is its reserve.
(Verify mated height on the first build; it is the tightest number in the
case.) Going genuinely thinner requires a different battery or side-entry
JSTs — component changes, not enclosure changes.

So the honest answer is: the case is as thin as its parts, and the design
makes the 22 mm *read* thinner instead of lying about it — a 1.2 mm lift
chamfer floats the body off the desk on a shadow, the V-reveal at the
parting line makes the lid read as a thin plate riding on a body, and the
top facet pulls the visual mass inward. Perceived height is the chamfer
stack, not the wall.

### 2.2 Shape — box or form?

The rev A form is a **faceted ingot**: bottom lift chamfer (1.2 mm, 45°),
straight walls, a drawn V-groove reveal at the parting line, and a wide
45° facet returning the lid face — closer to a machined cover plate than
to a printed box. One engraved beltline runs around the body at the
rocker's centerline; the rocker crown interrupts it, deliberately.

Why not a crowned or domed top: the lid prints **outer-face-down** so its
A-surface comes off the build sheet glass-smooth, support-free, with all
engravings crisp. That pins the A-surface to a plane — a dome would print
point-first, and flipping the print puts the rough side out. We keep the
plane and spend the form budget on facets, which the 45° rule prints
perfectly in either orientation. This is a constraint honestly worn, not
dodged: the flat instrument face *is* the 2000s-instrument genre, and the
facets give the silhouette its stance.

The asymmetry lives in the composition, not the shell: the face is split
by one engraved **horizon line** at the 49→51 % break (the brand's chrome
horizon, made physical). North of it, the instruments: the copper
porthole (hero, ringed like a lens), the STATUS light and the quincunx
pips sharing one column at x = 54. South of it, the nameplate facia: the
wordmark, and on resin builds the descriptor and the Greek tagline.
Reset/boot pinholes get engraved rings — marked as intentional, framed
like purge valves, not stray drill hits.

### 2.3 Color — the CMF spec

Rev A commits to **one material story: frost and truth.**

| Part | Material | Color | Why |
|---|---|---|---|
| Both shells | PETG (FDM) or SLA clear resin | **Clear/natural translucent** | Translucency is the honesty motif; LED windows need it; internals are the second color |
| Shield patch | Copper foil | Copper | Real — the gold-where-real hero, visible in the porthole |
| Inserts | Brass | Brass | Real — visible through the translucent bosses |
| Screws | A2 stainless, pan head | Chrome | Real metal, worn openly |
| Rocker | KCD11 | Black | The one dark accent; its bezel frames itself |
| Light | LEDs | Red/green CHRG·FULL, blue STATUS | Light is the only "ink" on the face |

Named, purchasable finishes: any brand's "clear/natural PETG" (expect
frosted glass — that is the look); water-clear via SLA transparent resin
(JLC3DP 8001 or equivalent). Deliberately rejected: opaque navy shells
(kills the windows and the honesty motif), painted or metallic filaments
(fake chrome — doctrine violation), two-color body/lid contrast (the
internals already provide the second color; adding a third reads as
casework, not instrument). A light-smoke translucent PETG lid over a
clear base is the single sanctioned variant — it deepens toward Space
Navy without hiding the interior.

### 2.4 Markings — printed relief, not stickers

**The surfaces speak in relief.** All A-surface marks are debossed 0.4 mm
into the print — self-documenting, zero cost, permanent, and crisp off
the build sheet: wordmark and pips on the lid, engraved rings around
every aperture, `RST`/`BOOT` and the microtext tiers on resin builds.
No labels, no paint, no glued-on logos. (Builder option: wax/paint-fill
the deboss — the groove walls contain it.)

**Exactly one sticker exists**: the **Birth Byte serial plate**, in a
debossed locating outline on the underside — 32 × 16 mm, from the
`brand/kybos-birthbyte.svg` template, carrying the unit's serial
(`KYB-2000-NNNNN · BORN bbb·bbb·bbb`, the first 9 bits the unit ever
generated) plus regulatory/compliance text. It is the per-unit artifact —
a birth certificate, not a label — and the recessed outline means it is
placed, not slapped. The same serial has a write-in blank on the board's
back silk, so the record survives a case swap.

### 2.5 See-inside — what does the window show?

**Window over the shield, never over bare analog.** The Ø14 porthole sits
at the shield zone's centroid and shows the grounded copper foil spanning
the lid's inner face — the analog corner is never exposed, so the reveal
costs zero shielding. The porthole stays **open** (no glazing): you can
put a fingertip on the working shield, and the assembly manual uses the
hole for the ground-continuity probe. That is the product demo — the
mystique is a thing you can touch and measure.

Everything else is seen *through* the frost: board silhouette, battery,
brass, the light of the LEDs through their thinned windows. No bottom
window (it would show battery pouch), no additional apertures. One
window, one story.

## 3. The board as an object

The PCB is a designed surface — it ships visible through the frost and it
is the product photo for an open-hardware audience.

- **Front** is the working face: the shield zone is drawn as a
  survey-frame (corner brackets + mid-edge ticks) with a microcaps label —
  precise enough to place foil by, quiet enough to live among the
  components. The nameplate sits bottom-right: wordmark, Greek tagline,
  revision.
- **Back** is the instrument bottom plate: open-hardware banner, wordmark,
  the tier-3 descriptor (`DUAL-CHANNEL QUANTUM AVALANCHE RANDOM EVENT
  GENERATOR` — board silk only), the Superposition Five mark at dead
  center, the Greek tagline, and the serial/Birth-Byte panel with
  write-in rules.

  ![Board front](img/pcb-front.png)
  ![Board back](img/pcb-back.png)
- The Greek tagline `ΑΝΕΡΡΙΦΘΩ ΚΥΒΟΣ` appears only in silk and engraving,
  per canon. Data text is microcaps, wide-tracked, uppercase.

## 4. Type and composition rules (physical surfaces)

- Display face: Eurostile Extended lineage (open stand-ins Michroma/Jura);
  FDM deboss uses a bold sans at ≥ 3 mm caps; anything smaller is
  resin/silk only.
- One wordmark per surface. One accent axis per field. Apertures get
  rings; rings get one weight (0.5–0.8 mm groove).
- The horizon line appears **once** per surface family: engraved groove on
  the lid face, beltline on the body, the 49→51 % gradient stop in 2D
  media. Never two horizons on one surface.
- Motion (screen media only): slow orbits ~26 s; never bounce.

## 5. What this is not

No fake materials, no decoration without duty, no second accent color, no
sticker sheets, no "gamer" translucency-with-RGB. The object should look
like it shipped in 2001 from a company that took dice very, very
seriously — and was designed by someone who counted every line.
