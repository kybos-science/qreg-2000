# `SW3` — sourcing, assembly, and whether the switch should change

> **Outcome:** the switch stayed, and PCBWay sources it and fits it last. The
> consignment plan below is for ordering from Eurocircuits.

**Question put on 2026-08-29:** *"can we avoid hand soldering it? what are the
alternatives if its not the kailh choc switch? what are our options that avoid
a hand assembly and make the production easier"*

**Answer: keep the Kailh Choc, and stop calling it a blocker.** Two of the
three facts the block rests on are wrong, and the third is not a problem.

This is research and a recommendation. **Nothing in the board, the schematic,
the enclosure or the BOM was changed by this document.**

---

## 0. Recommendation, in one paragraph

Keep `SW3` as the Kailh Choc v1. Buy it from **splitkb.com** (Netherlands, EU,
in stock today at **€0.82/1, €4.62 per 10**) and **consign it to
Eurocircuits**, which is a documented route in their own component-sourcing
process. Ask them to **selective-solder** it — Kailh's own datasheet publishes
a wave/dip soldering profile for this part (260 ± 5 °C, ≤ 5 s immersion,
≤ 110 °C preheat), so machine soldering is the manufacturer-sanctioned
process, not a concession. The board is already ideal for it: the nearest
bottom-side component to `SW3`'s through-holes is **37.97 mm** away, so the
solder nozzle has a completely clear approach. Cost impact at any of 5 / 50 /
500 units is the switch price plus one line on a quote. Board changes: **none**.
Enclosure changes: **none**. Keycap changes: **none**.

**The one thing that genuinely needs deciding** is not the switch, it is the
**cleaning step**. §4 below.

---

## 1. Three claims in `production/README.md` §5.1, re-checked

> *"Kailh **CPG135001** (Choc v1) is carried by no mainstream distributor —
> nothing on Digi-Key, Mouser, Farnell or LCSC"*

| claim | verdict | what I actually found |
|---|---|---|
| nothing on LCSC | **WRONG** | LCSC catalogues three Choc v1 variants: **C400229 `CPG135001D01`**, **C400230 `CPG135001D02`**, **C400231 `CPG135001D03`**, each with a full published price ladder, each classed by JLCPCB as an **Extended Part**. Read from LCSC's own product pages, 2026-08-29 |
| …so it is orderable there | **NO — stock is 0** | All three read `stockNumber: 0` today. So does every other Kailh keyswitch in that block (`C400226`, `C400234`). It is *listed*, not *stocked* |
| no distributor path at all | **WRONG** | **splitkb.com** (Netherlands) has it in stock in every variant, singly or in tens, as a VAT-registered EU business that issues invoices |
| Digi-Key / Mouser / Farnell | **NOT CHECKED — and I will not pretend otherwise** | All three returned bot-block pages to this environment (Digi-Key HTTP 403, Farnell HTTP 403, Mouser served an explicit *"Access to this page has been denied"* interstitial). **This is exactly the page class that produced a fabricated part report on this project before.** I have no evidence either way and am recording a blank, not a guess |

**Why the LCSC search missed it.** The part is listed under the full order code
`CPG135001D01`, not the family code `CPG135001`, and `jlcsearch` — the
community index this project uses — indexes JLCPCB *assembly-available* stock,
so a zero-stock Extended Part is invisible there. Searching the family code
against the assembly index returned nothing and that was read as "not carried".
A negative result from a filtered index is not the same as absence from a
catalogue.

### Verified prices

**splitkb.com, EUR, read 2026-08-29** (`/products/kailh-low-profile-choc-switches.js`,
Shopify's own product JSON — `"currency":"EUR"`, `available: true`):

| variant | 1 | 10 |
|---|---|---|
| Brown (tactile / 50 gf) | €0.82 | €4.62 |
| Red (linear / 50 gf) | €0.82 | €4.62 |
| White (clicky / 50 gf) | €0.82 | €4.62 |

VAT treatment on those listed figures is **unverified** — check at checkout.

**LCSC ladder, USD, read 2026-08-29 — for when stock returns, not for today:**

| | 1 | 10 | 30 | 100 | 500 | 1000 |
|---|---|---|---|---|---|---|
| C400229 / C400230 | $1.3352 | $1.0546 | $0.9143 | $0.7755 | $0.6925 | $0.6488 |
| C400231 | $0.6095 | $0.4924 | $0.4354 | $0.3784 | $0.3278 | $0.3088 |

**Which variant to order is an open question and it is a *feel* question.**
`gen_qreg_sch.py` says *"~50-60 gf tactile"*, which means **Brown**. The
datasheet I read is for `CPG135001D01`, which is hosted by Adafruit under the
title *"Kailh Choc Red Datasheet"* — i.e. the **linear** 50 gf. **The
`Dxx` suffix ↔ colour mapping is NOT verified here.** Order by colour name from
a keyboard vendor, where it is unambiguous; if you ever order by LCSC code,
confirm the mapping with the vendor first.

### What the switch actually is, from Kailh's own document

Read from the primary PDF, not from a shop listing
(`PG1350 Push Switch 料号:CPG135001D01`):

| | value |
|---|---|
| Full travel | **3.0 mm** (+0 / −0.5) |
| Pre-travel (actuation) | **1.5 ± 0.5 mm** |
| Operating force | **50 ± 10 gf** (≈ 0.49 N) |
| Endurance | **70,000,000 cycles** |
| Operating temperature | **−20 … +80 °C** |
| Contact rating | 12 V AC/DC max, 10 mA max, 10 µA / 2 V min |

The operating range comfortably contains the product's declared **0 … +40 °C**
(`docs/REVB-INTERFACE.md` §3b). **This part is not near any limit** — worth
saying, because this repo has a habit of only recording what was wrong.

---

## 2. Can we avoid hand soldering it? Yes.

### Eurocircuits does through-hole as a normal part of the service

From their own technical guidelines:

* *"Through hole components can be either soldered by hand by one of our very
  experienced operators or using our selective soldering machine. **In most of
  the cases we use a selective soldering machine as the process is more
  reliable.**"*
  — [Assembly Manufacturing Technology → Selective Soldering](https://www.eurocircuits.com/technical-guidelines/assembly-manufacturing-technology/selective-soldering/)
* *"Since we process only a few through-hole components, **our THT assembly is
  not automated**… Before placing the TH components we first cut the leads to
  the required size."*
  — [THT Mounting](https://www.eurocircuits.com/technical-guidelines/assembly-manufacturing-technology/tht-mounting/)
* *"we need less extra for through hole components **as they are placed
  manually**"*
  — [Component Sourcing](https://www.eurocircuits.com/technical-guidelines/assembly-manufacturing-technology/component-sourcing/)

So: the switch is **placed** by hand (one part, seconds) and **soldered** by
machine. "Hand-fit" was never the same thing as "hand-soldered", and neither
is unusual here.

### Kailh publishes a wave-solder profile for this exact part

Datasheet §4.1, *Soldering condition* — this is a dip/wave spec, not a
reflow spec:

| | |
|---|---|
| Preheat temperature | **110 °C max** (ambient at the board's solder surface) |
| Preheat time | **60 s max** |
| Solder temperature | **260 ± 5 °C** |
| Immersion time | **≤ 5 s** |
| Number of solder passes | **≤ 2** |
| Hand iron, if used | **280 °C max, 3 s max** (English column; the Chinese column of the same table says 350 ± 10 °C — an internal contradiction in the document. **Use 280 °C / 3 s**, the conservative one) |

The manufacturer has qualified the machine process. That closes the question.

### The board is already laid out for it — measured, not assumed

Measured out of `schematics/qreg.kicad_pcb` with `pcbnew`:

* `SW3` sits on **F.Cu**, so all five holes solder from the bottom.
* Two plated signal holes (**Ø1.2 mm** drill), three NPTH bosses (Ø1.9 / Ø3.45
  / Ø1.9).
* **Nearest bottom-side component to any `SW3` through-hole: `RT1` at
  37.97 mm.** Then `BZ1` 43.81 mm, `G1` 45.46 mm.

A selective-solder nozzle needs a few millimetres of keep-out on the solder
side. It has **thirty-eight**. There is nothing to design around.

### What it costs, at 5 / 50 / 500

**The switch itself (verified, splitkb, EUR):**

| qty of boards | switches | cost |
|---|---|---|
| 5 | 10-pack | **€4.62** |
| 50 | 5 × 10-pack | **€23.10** |
| 500 | 50 × 10-pack **€231** — but at this volume buy direct from Kailh or a bulk vendor; a lower price is likely and is **UNVERIFIED** |

**The assembly charge: NOT PUBLISHED, and I am not going to invent it.**
Eurocircuits quotes assembly from an uploaded BOM + CPL through their
calculator; they publish no per-joint or per-hand-fit tariff anywhere in the
19 assembly guideline pages. **This has to be asked.** Add to the existing
question list in `production/README.md` §6:

> 1. `SW3` is a Kailh Choc v1 keyswitch, THT, 2 plated holes + 3 NPTH bosses,
>    on the top side, with **no bottom-side component within 37 mm**. **Can you
>    selective-solder it, and what does the THT position add to the assembly
>    price at qty 5, 50 and 500?**
> 2. The part's datasheet specifies **preheat ≤ 110 °C for ≤ 60 s** and
>    **solder at 260 ± 5 °C for ≤ 5 s**. **What are your selective-solder pot
>    temperature, dwell and topside preheat?** If your pot runs hotter than
>    265 °C or the dwell exceeds 5 s, we want the position hand-soldered
>    instead — the switch housing is thermoplastic and this is the one
>    parameter that can quietly damage it.
> 3. We will **consign** this part (your Component Sourcing page says customer
>    supply is available when a part cannot be sourced). **How many spares do
>    you want, and where do we ship them?**
> 4. **See §4 — the cleaning question.** It is the one that actually matters.

At 5 units the answer barely changes the total. At 500 it is a line item worth
negotiating, and it is still one manual placement out of ~200 positions.

---

## 3. Alternatives, ranked — and none of them wins

Ranked by *"is this better than the thing we already have?"*. Nothing here is
recommended; this table exists so the option is not reopened in three months.

| option | machine-placeable? | travel / force | keycap | sourcing | rework bill | verdict |
|---|---|---|---|---|---|---|
| **Kailh Choc v1** `CPG135001Dxx` | placed by hand, **selective-soldered by machine** | **3.0 mm / 50 gf**, 70 M cycles (datasheet) | our printed cap already has the Choc v1 stem socket | splitkb **in stock €0.82**; LCSC C400229/30/31 listed, **0 stock** | **none** | **KEEP** |
| **Cherry MX ULP** (Ultra Low Profile) | **yes — true SMD reflow**, 3.5 mm profile | **1.8 mm total / 0.8 mm actuation / 65 cN** (Cherry) | proprietary wide stem — **new cap CAD** | **no distributor MPN found.** Cherry sells 36-piece "switch kits" direct. Digi-Key/Mouser stock **UNVERIFIED** (blocked) | new footprint, `SW3` land + local reroute, **all** DRC exceptions re-derived, keycap stem socket redesigned, travel drops 3.0 → 1.8 mm so the aperture bearing depth, the reaction post and the three CAD gates all re-derive | worse feel, worse sourcing, days of work |
| **Cherry MX / MX2A** full-size, e.g. `MX1A-E1NW`, `MX2A-E1NA` | THT — same manual placement as the Choc | 4.0 mm travel | MX stem, cheap caps everywhere | Digi-Key product pages exist (found via search); **stock/price UNVERIFIED** | **taller than the Choc** — the lid stack and the whole keycap ruling (`enclosure/SPEC.md` §7.6) re-derive | solves nothing the Choc doesn't, costs the enclosure |
| **Cherry ML** `ML1A-11JW` | THT | 3.0 mm travel (Cherry marketing) | ML stem — new cap CAD | **UNVERIFIED.** Reichelt returned 35 hits for "cherry ml" and **all of them were complete keyboards**, no switches. Distrelec, Rutronik, TME, Conrad, Schukat: blocked or no hit | new footprint + full cap redesign | a legacy part with a worse sourcing story than the one we have |
| **Tall SMD tactile**, best case **Panasonic `EVQP7A01P`** | **yes, reflow** | **0.2 mm travel / 2.2 N**, **100,000 cycles** (Panasonic datasheet, via LCSC `C79167`, stock 8,312, $0.16) | none — needs a **captive plunger with its own return**, which is *more* CAD than a keycap, not less | excellent | full cap + aperture + retention mechanism redesign | see below |
| **Kailh Choc hot-swap socket** | socket is SMD; switch then just presses in, zero solder | unchanged | unchanged | splitkb €6.57/pack | **socket mounts on the BOTTOM side under the switch — directly where `H4`'s support boss and the reaction post live** (`docs/REVB-INTERFACE.md`, `enclosure/case.scad`) | the one place on this board it cannot go |
| **Capacitive touch** | yes, it's a copper pad | none | cap becomes decoration | free | firmware, ESD, and the product loses its only tactile affordance | no |
| **Off-board button on `J5`** (already designed) | n/a | Omron `B3F-4055`, LCSC `C84931`, **stock 279,360, $0.1234**, 1 M cycles | separate carrier PCB + pigtail | fine | already specified as `_FALLBACK_KIT_OFFBOARD` in `qreg_components.json` | keep as the bring-up fallback it is |

### How bad is the tactile-switch loss, really? Worse than "0.25 mm suggests"

Against the best premium SMD tactile I could verify from a primary datasheet:

| | Choc v1 | Panasonic EVQP7A01P |
|---|---|---|
| travel | **3.0 mm** | **0.2 mm** |
| operating force | **0.49 N** | **2.2 N** |
| life | **70,000,000** | **100,000** |

**Fifteen times less travel, four and a half times more force, seven hundred
times less life.** And the sentence that usually rescues a premium tactile —
*"the click ratio makes up for the travel"* — cannot apply here, because a
0.2 mm switch under a 24.6 mm printed keycap does not transmit a click ratio;
it transmits a cap rattling on an unguided plunger. The cap would need its own
return spring and travel stop, which is a mechanism to design, print,
tolerance and gate. **The tactile option is not the cheap option. It is the
expensive option that also feels worse**, and I found no long-travel SMD
tactile that changes this: long-stroke tactiles (1 mm and up) are through-hole
parts, which puts them back in exactly the process we were trying to leave.

---

## 4. The finding that actually matters: solvent cleaning

Kailh datasheet, §4, precaution 1:

> *"After switches were soldered, please be careful **not to clean switches
> with solvent**."*

`production/README.md` §5 specifies **"Post-assembly clean, not
no-clean-and-leave"**, because the analogue front end has 1 MΩ-class
impedances that flux residue will degrade.

**These two requirements are in direct conflict, and nothing in the repo has
noticed.** A cleaning process that is good for the front end will wash flux
and solvent into an open keyswitch mechanism, where it is a contact-resistance
problem and, worse, a *feel* problem — the thing the whole enclosure was
rebuilt around.

**The resolution is free, and it is an argument for the current plan, not
against it:** solder `SW3` **after** the wash. A consigned, manually-placed,
selectively-soldered THT position is naturally the last operation on the
board. Say so explicitly in the order remarks:

> `SW3` (Kailh keyswitch) must be fitted and soldered **after** the
> post-assembly clean. Its datasheet forbids solvent cleaning of the switch.
> If your process cannot sequence it that way, mask `SW3` or leave it
> unpopulated and we will fit it.

**If we had replaced the Choc with a reflow SMD switch to "simplify
production", this conflict would have got worse, not better** — an SMD switch
goes through the wash by definition. The part that is awkward to place is the
part that is easy to protect.

---

## 5. What to change — **ALL THREE DONE, 2026-08-29**

Nothing in the artwork, then or now. Three text edits, and every one of them
has landed. Recorded here rather than deleted, because the *heading* is the
thing that was dangerous: §4 identified a failure mode that no electrical test
catches, and it sat for a day under a heading that read "proposed — not done",
which is a licence for the next reader to skip it.

1. ✅ **`schematics/gen_qreg_sch.py`, the `SW3` `BLOCKED` string.** Rewritten.
   It no longer says "NO DISTRIBUTOR PATH … returns nothing on LCSC". It now
   says the part IS available (LCSC `C400229/30/31` at 0 stock, splitkb EU
   stock at €0.82, Kailh's own wave-solder profile) and that what blocks it is
   the **wash order**, with the datasheet quote attached.
2. ✅ **`production/README.md` §5.1.** Rewritten as "blocked for a PROCESS
   reason, not a sourcing one", with the fit-after-wash instruction stated
   outright.
   **On the question this section raised — should `just fab` still exit 2?**
   Decided: **yes**, and the two-way `_BLOCKED` ↔ BOM check was left exactly
   as it was. Exit 2's stated meaning is "built and self-consistent, but not
   orderable as a complete turnkey assembly", and that is precisely the state:
   the assembler cannot fit this part in the normal flow. The bare-board half
   of the order is unaffected, which is what the exit code exists to say.
3. ✅ **The questions.** The cleaning-sequence question is now
   `production/ORDER-REMARKS.md` **item 11**, in the block that gets pasted
   into the order, phrased so either answer ("yes we can sequence it" / "no,
   fit it yourself") is usable.

**And one thing this section did not ask for, which was also wrong.** `SW3`
was in `qreg_cpl.csv` *and* marked DO NOT POPULATE in `qreg_bom_assembly.csv`.
Both files get uploaded, so an operator got one instruction from each.
`gen_production.py` now excludes every `_BLOCKED` designator from the CPL and
keeps it in the BOM; `verify_fab_package.py` asserts that split in both
directions.

**Still open, and it is the one real gap in this document:** the Kailh
datasheet is **not archived in `docs/datasheets/`**. The no-solvent quote that
all of the above rests on cannot be checked from inside the repo. Given this
project's history with citations, that is worth closing before the assembly
order — not before the bare-board order, which does not depend on it.

## 6. What I could not check

Stated plainly, because a blank is worth more than a plausible figure:

* **Digi-Key, Mouser and Farnell stock for anything in this document.** All
  three bot-blocked. No numbers taken from them.
* **Eurocircuits' price for a THT / hand-fit position.** Not published. Must
  be quoted.
* **Cherry MX ULP order codes and availability.** No distributor MPN surfaced.
* **`CPG135001D01/D02/D03` ↔ Red/Brown/White.** Inferred from a datasheet
  title, not confirmed by Kailh.
* **Bulk Choc pricing at 500.** Extrapolated from a 10-pack, which is not a
  quote.
* An **EasyEDA mirror reported C400229 as "stock 445, $0.4758"**; LCSC's own
  page says **0 stock** and a $1.3352 single price. The mirror was checked
  against a control part (`C14663`, which reads 7,361,200 in stock correctly),
  so the extractor is sound and the mirror is simply stale. **Recorded because
  a mirror that is wrong in a believable direction is the exact failure this
  project keeps hitting.**

---

*Sources: [Kailh CPG135001D01 datasheet (PDF)](https://cdn-shop.adafruit.com/product-files/5113/CHOC+keyswitch_Kailh-CPG135001D01_C400229.pdf) ·
[LCSC C400229](https://www.lcsc.com/product-detail/Tactile-Switches_Kailh-CPG135001D01_C400229.html) ·
[splitkb Kailh Choc switches](https://splitkb.com/products/kailh-low-profile-choc-switches) ·
[Eurocircuits THT Mounting](https://www.eurocircuits.com/technical-guidelines/assembly-manufacturing-technology/tht-mounting/) ·
[Eurocircuits Selective Soldering](https://www.eurocircuits.com/technical-guidelines/assembly-manufacturing-technology/selective-soldering/) ·
[Eurocircuits Component Sourcing](https://www.eurocircuits.com/technical-guidelines/assembly-manufacturing-technology/component-sourcing/) ·
[Cherry MX Ultra Low Profile](https://www.cherry.de/en-us/products/switches/mx-ultra-low-profile) ·
[Panasonic EVQP7 datasheet via LCSC C79167](https://www.lcsc.com/product-detail/C79167.html)*
