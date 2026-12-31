# QREG-2000 — USB Edition

> **SUPERSEDED (2026-08-25) — read this first.** This document's central
> premise is that RED compliance costs EUR 10,000-25,000, so only a radio-free
> build can be sold. **That premise no longer holds.** Using a pre-certified
> module (ESP32-C6-MINI-1) and inheriting its RED assessment makes CE
> self-declaration affordable, and **rev B keeps BLE**. Consequences:
>
> - The "USB build is the product, radio build is the variant" framing in SS0
>   and SS1 is abandoned. There is one product and it has a radio.
> - **SS3.3 is wrong for rev B.** RED Article 3(3) and EN 18031 do *not* fall
>   away - that conclusion was reached for a radio-free build. Art 3(3)(d)(e)(f)
>   has applied since 1 August 2025.
> - SS3.4 (Cyber Resilience Act) **still stands and is the most urgent thing in
>   this file**: the Art 14 reporting duty starts **11 September 2026**.
> - SS2.3 (the `+HV_RAW` rail load) and SS4.2 (reverse-polarity protection)
>   remain correct and are load-bearing for the rev B design.
>
> Current compliance analysis lives in `docs/EU-COMPLIANCE.md`. Retained here
> for the reasoning and the citations, which are still good.

> **Status: draft for later work.** Nothing here is a committed plan. It is a
> design and compliance sketch written to be argued with, and several of its
> load-bearing numbers have not been measured on a bench yet — they are marked
> where that is true. No part of this document has been reviewed by a licensed
> attorney or a test house.

## 0. The framing, and a naming decision that is still open

There are two builds of this instrument, and only one of them can be sold.

- **The QREG-2000 is the USB build.** No radio, no cell in the box, USB-C CDC
  only. It carries the product name because it is the product: the one that can
  be put on the market in the EU by a small manufacturer in Spain without a
  five-figure certification campaign. This is the mainline. It is what anyone
  will actually own.
- **The radio build is the variant**, and it is the special case. Adding BLE
  adds RED 2014/53/EU and its whole test campaign; adding a cell in the box adds
  the Battery Regulation and lithium shipping rules. It remains a legitimate
  instrument and the validation record in `docs/VALIDATION.md` was taken on it —
  but it cannot be sold without spending an estimated €10,000–25,000 first.

**The radio build needs a new name, and this document does not choose it.** It
is referred to below as the **portable build** — a provisional placeholder, not
a decision. Naming is open.

The framing matters because it inverts the obvious reading. This is not a
cut-down model for people who will not pay for the good one. Same entropy
source, same conditioning, same measurement record, same enclosure. The USB
build is designed *backwards from EU compliance law* rather than forwards from
a feature list, and what it removes is not capability — it is certification
cost. The point is to delete every element that costs €10,000+ to certify while
keeping every element that makes the instrument worth owning.

## 1. What changes, and why

| | Portable build (as built, rev A) | QREG-2000 USB | Reason |
|---|---|---|---|
| Radio | ESP32-C6, BLE + Wi-Fi | none | RED does not apply to equipment with no transmitter |
| MCU | ESP32-C6-MINI-1 (`U1`) | radio-free MCU | Removes the argument, not just the firmware flag |
| Cell | shipped in the box | not supplied; socket fitted | No battery placed on the market |
| Charger | TP4056 (`U3`) | MCP73831 or ST STBC08 | TP4056 has no Western distribution at all |
| Battery protection | relies on the cell's own PCM | on-board PCM + reverse-polarity FET | Makes a user-supplied bare cell safe |
| HV rail | TPS61040 boost (`U5` + `L1`) | charge pump, or hardened boost | The biggest EMC risk on the board |
| Host link | USB-C CDC + BLE GATT | USB-C CDC | |

Everything else is unchanged: `D1`/`D2` MMSZ5240B avalanche sources, the two
`MMBT2222A` band-pass stages, the `LM393` comparator pair with self-tracking
references, the fourteen test points (`TP1`–`TP12`, `TP14`, `TP15`; this said
"nine" until 2026-08-29 — see `BRING-UP.md` §4), the shield zone and its
`TP8`/`TP9` ground
pads, the Birth-Byte serial panel, the enclosure.

## 2. Corrections to the brief, from the actual board

Three things in the design brief do not match what `schematics/gen_qreg_sch.py`
and `production/qreg_bom.csv` actually describe. Two are minor; one changes a
recommendation.

**2.1 There is no crystal to delete.** The brief credits a crystal-less USB MCU
with removing "the crystal and its two 22 pF caps" from the BOM. There is no
crystal on the QREG-2000. `U1` is an ESP32-C6-MINI-1 *module* with its
oscillator inside the can. The two 22 pF parts on the BOM are `C5` and `C11`,
and they are not load capacitors — they sit from `N_COLL`/`N_COLL2` to ground as
the upper roll-off of the two band-pass amplifier stages
(`gen_qreg_sch.py`, `('C5','1'): 'N_COLL'`). They stay on the board in every
variant. Crystal-less USB is still worth having on a discrete MCU — it is a
crystal you never add rather than one you remove — but it is not a saving
against today's BOM.

**2.2 The zener bias current is right; the arithmetic is worth writing down.**
The boost feedback divider is `R28` 1 MΩ / `R29` 75 kΩ against the TPS61040's
1.233 V reference, so `+HV_RAW` = 1.233 × (1 + 1M/75k) = **17.67 V**. `R1` (1 kΩ)
and `C1` (4.7 µF/50 V) filter that to the `+18V` net, which feeds `R2` and `R14`
(1 MΩ each) into `D1`/`D2`.

At microamp currents an MMSZ5240B sits far below its knee — the datasheet's 10 V
is specified at Izt = 20 mA, and Zzk is 700 Ω at Izk = 0.25 mA — so the actual
node voltage is somewhere around 9.0–9.5 V, not 10 V. That gives

    I = (17.67 − V_z) / 1 MΩ  ≈  8.2–8.7 µA per channel

So **~8.5 µA per channel is correct**, and the drop across `R1` at 17 µA total is
17 mV, i.e. `+18V` and `+HV_RAW` are the same node for any practical purpose.
Measure `TP1` against `TP8` on a real board to pin down V_z; that is a two-minute
bench task and it has not been done.

**2.3 — the one that matters — the 18 V rail is not a microamp load.** The
brief argues for a charge pump on the grounds that "the load is two zeners at
roughly 8 µA each plus bias — tens of microamps". That is true of the zener
branch and false of the rail. `U6`, the 78L05, runs from `+HV_RAW`, and it
supplies the **entire analog front end** through `FB1` to `+5VA`:

| Load on `+HV_RAW` | Estimate | Source |
|---|---|---|
| `R2` + `R14` zener bias | ~17 µA | above |
| `R28`/`R29` feedback divider | ~16 µA | 17.67 V / 1.075 MΩ |
| `U6` 78L05 quiescent | ~3 mA typ, 6 mA max | L78L05 datasheet |
| `+5VA` load: `LM393` `U2` | ~0.4 mA typ, 1 mA max | LM393 datasheet |
| `+5VA` load: `Q2`/`Q3` stages | ~0.3 mA each | R5/R61/R62/R63 sets V_B ≈ 1.0 V, R8 = 1 kΩ → I_E ≈ 0.3 mA |
| `+5VA` load: bias/threshold dividers | ~0.1 mA | R10/R11, R20/R21 100k pairs, R5, R15 |
| **Total** | **≈ 4–7 mA** | |

That is **two to three orders of magnitude** above "tens of microamps", and it
changes the charge-pump conclusion (§4.3). **These are datasheet-typical
estimates, not measurements.** Nobody has put a meter in series with `+HV_RAW`.
That measurement is the first bench task this document implies, and every number
downstream of it should be treated as provisional until it exists.

## 3. Regulatory position, verified

Every claim below was checked against primary sources — EUR-Lex authentic OJ
text, Commission guidance PDFs, and the BOE consolidated texts for Spain — on
2026-08-22. Where a claim in the design brief was wrong or overstated, it is
marked and corrected. Where I could not reach a primary source, that is said
rather than papered over.

**Three claims in the brief do not survive checking. They are §3.4 (the CRA does
not exempt a USB-only device), §3.6 (GPSR Article 9 is disapplied, not applied),
and §3.2 (a "no transmitter" argument is not by itself a RED scope argument).**

### 3.1 LVD 2014/35/EU — out of scope. Settled.

**Correct, and more settled than the brief claims.** Art 1: the Directive applies
to "electrical equipment designed for use with a voltage rating of between 50 and
1 000 V for alternating current and between 75 and 1 500 V for direct current".
A 5 V USB input is below the floor.

The internal-rail question is not merely arguable — the Commission's own LVD
Guide (Aug 2018) §6 answers it in terms: *"Voltage ratings refer to the voltage
of the electrical input or output, not to voltages that may appear inside the
equipment … Internally there may be higher voltages."* It adds that
battery-operated equipment outside the voltage rating "is obviously outside the
scope of the LVD".

Belt and braces: even under the contrary reading, the internal rail is 17.67 V,
still below the 75 V DC floor. The conclusion holds either way — **say both, and
the argument cannot be attacked from either side.**

- Directive: <https://eur-lex.europa.eu/eli/dir/2014/35/oj>
- LVD Guide: <https://ec.europa.eu/docsroom/documents/31221>

**The brief's warning about mains adapters is correct and worth escalating.** The
LVD Guide is explicit that the power supply unit accompanying sub-50 V battery
equipment is itself in LVD scope. So: **ship a cable at most, never an adapter,
and never specify a particular one.** Word the manual as "a computer USB port or
any CE-marked USB charger". A bundled €2 wall wart is the standard way a product
pulls itself back into LVD scope, and it would also drag in a second DoC and a
second set of technical documentation.

**Out of LVD is not out of safety law.** GPSR (EU) 2023/988 Chapter II picks up
the safety of products below the LVD threshold — see §3.6. (Note: the
Commission's LVD web page still points at the repealed GPSD 2001/95/EC here. That
is stale; do not copy it.)

### 3.2 RED 2014/53/EU — out of scope, but not for the reason the brief gives

**Partly correct, and the reasoning needs fixing.**

Art 2(1)(1) defines radio equipment as a product "which intentionally emits
**and/or receives** radio waves for the purpose of radio communication and/or
radiodetermination, **or** an electrical or electronic product which must be
completed with an accessory, such as antenna, so as to intentionally emit and/or
receive". Two consequences:

1. **"No transmitter" is not sufficient.** Receivers are in scope on the face of
   the definition, and the RED Guide §1.6.3.6 confirms broadcast receivers are
   covered. The correct claim is *no intentional emission and no intentional
   reception*.
2. **The firmware-disabled-radio argument is weaker than the brief suggests, and
   should not be relied on.** The brief says keeping the ESP32-C6 with the radio
   off in firmware "probably leaves you outside RED … but it is an argument you
   would have to make in writing". The RED Guide is worse than neutral on this.
   §1.6.3.9 treats as radio equipment both RF modules and "components that have
   an embedded RF Module", and integrated circuits "if they have the capacity to
   receive or transmit (radio) signals once they are integrated". Footnote 21:
   *"Includes also integrated circuits that need to be completed only with an
   accessory, e.g. an antenna **or software**, in order to receive or transmit
   signals."* Firmware-disabled radio silicon is exactly "completed only with
   software". Compare RED Art 17(1), which requires conformity assessment to
   confirm the essential requirements "in all possible configurations".

   So the honest position is not "probably outside RED, but you'd have to argue
   it". It is **"a market surveillance authority has a clean textual hook, and
   the argument would probably lose."** This is a much stronger case for §4.1's
   radio-free MCU than the brief makes: the RF part must come off the BOM, not
   just out of the build.

One further point the brief misses, which sharpens the stakes: **RED Art 1(4)
provides that where RED applies, the LVD's safety objectives apply "with no
voltage limit applying".** The 5 V escape from LVD (§3.1) evaporates the moment
RED bites. The two exemptions are coupled, and they fail together.

- Directive: <https://eur-lex.europa.eu/eli/dir/2014/53/oj>
- RED Guide (19 Dec 2018): <https://single-market-economy.ec.europa.eu/document/download/a0c7e4c5-27db-4c59-9c43-a380ed21563f_en?filename=20181219%20RED%20guide.pdf>

### 3.3 RED Article 3(3) cybersecurity / EN 18031 — falls away

**Correct, with the dates pinned.** Delegated Regulation (EU) 2022/30 originally
applied from 1 August 2024; Delegated Regulation (EU) 2023/2444 deferred that to
**1 August 2025**, and it is now live. Every requirement in 2022/30 Art 1 is
keyed to *radio equipment*, so no radio equipment means no Art 3(3)(d)(e)(f)
essential requirements and no EN 18031 obligation. That fall-away is clean.

For completeness, EN 18031-1/-2/-3:2024 were cited by Commission Implementing
Decision (EU) 2025/138, **with restrictions** — the rationale and guidance
sections confer no presumption of conformity, and clauses 6.2.5.1/6.2.5.2 confer
none where the user may decline to set a password. Not our problem here, but
worth knowing before anyone assumes EN 18031 is a clean checkbox on the portable
build.

- 2022/30: <https://eur-lex.europa.eu/eli/reg_del/2022/30/oj>
- 2023/2444 (the deferral): <https://eur-lex.europa.eu/eli/reg_del/2023/2444/oj>
- 2025/138: <https://eur-lex.europa.eu/eli/dec_impl/2025/138/oj>

**But do not write this up as escaping cybersecurity regulation.** See §3.4.

### 3.4 Cyber Resilience Act (EU) 2024/2847 — the brief is wrong here

The brief says Annex I product requirements and the CE route "are much lighter
for a device with no network stack". **The premise is wrong: there is no
no-network-stack exemption, and a USB-only device is squarely in scope.**

CRA Art 2(1): the Regulation applies to products with digital elements "the
intended purpose or reasonably foreseeable use of which includes a **direct or
indirect logical or physical data connection to a device or network**". Art 3(9)
defines physical connection as "a connection between electronic information
systems or components implemented using physical means, including through
**electrical**, optical or mechanical interfaces, wires or radio waves". Recital
10 confirms the intent: the obligation "relates to both products that can be
connected physically via hardware interfaces and products that are connected
logically".

A USB-C cable to a host PC is a direct physical electrical connection to a
*device*. The scope test says "device **or** network" — no network is required.
An exclusion would need a product with no data connection of any kind, and a
data-acquisition instrument whose entire purpose is streaming bytes to a host is
the opposite of that.

**Dates, verified:**

| Date | What |
|---|---|
| **11 June 2026** | Chapter IV (Arts 35–51) — notifying authorities and notified bodies. **An obligation on Member States and conformity assessment bodies, not on manufacturers.** The brief should not present this as a manufacturer duty. |
| **11 September 2026** | Art 14 reporting: actively exploited vulnerabilities and severe incidents, to the coordinating CSIRT and ENISA — 24 h early warning, 72 h notification, 14-day final report. **Three weeks away.** |
| **11 December 2027** | Full application: Annex I essential requirements, conformity assessment, CE marking. |

Art 71(2) carries all three.

**What is actually true, and it is a smaller claim than the brief's.** The CRA's
Annex I requirements are risk-proportionate, and a device with no network stack,
no remote attack surface, no credentials and no over-the-air update genuinely has
less to do — the vulnerability handling, SBOM, secure-update and
coordinated-disclosure obligations are lighter in substance on a product whose
only interface is a USB CDC pipe to a machine the user already controls. And the
open-source firmware in this repository is already most of a
coordinated-disclosure posture. But **"lighter" is not "out"**, and after 11 Dec
2027 the CE mark on this product derives from EMC + RoHS + **CRA**, not from two
directives. That is a third DoC line and a third technical documentation strand,
and it is the single largest thing this brief underestimates.

The near-term action item is the 11 September 2026 reporting duty: it needs a
named contact, a monitored channel, and someone who knows the 24/72-hour clock
exists. That is a process, not a document, and it should be stood up regardless
of when the product ships.

Recital 30 anticipates the Commission repealing or amending RED 2022/30 once the
CRA applies. That has not happened yet.

<https://eur-lex.europa.eu/eli/reg/2024/2847/oj> ·
<https://digital-strategy.ec.europa.eu/en/policies/cyber-resilience-act>

### 3.5 EMC 2014/30/EU — self-declaration confirmed, standards need updating

**Module A is genuinely available, with no notified-body trigger.** Art 14: "Compliance
of apparatus with the essential requirements set out in Annex I shall be
demonstrated by means of **either** of the following … (a) internal production
control set out in Annex II; (b) EU type examination …". The choice is
unconditional and the manufacturer's alone. Annex II is headed "MODULE A:
INTERNAL PRODUCTION CONTROL". Annex III is optional and may be used for only
some aspects. **There is no product class or risk level that forces a notified
body under the EMC Directive.**

**But self-assessment is not "no testing".** Annex II point 2 requires an actual
"electromagnetic compatibility assessment … on the basis of the relevant
phenomena", covering "all the possible configurations", and the technical
documentation must contain "an adequate analysis and assessment of the risk(s)".
This is the only real test exposure on the product, and the brief's €1,000–3,000
estimate for pre-compliance chamber time is the right shape — but it buys
evidence you are legally required to hold, not optional reassurance.

**Standards — the brief's references are incomplete.** The harmonised standards
list is Commission Implementing Decision (EU) 2019/1326, consolidated at
10 June 2022 (last amended by (EU) 2022/910). The cited entries are:

- **EN 55032:2015 + EN 55032:2015/A11:2020** — multimedia equipment, emission
- **EN 55035:2017 + EN 55035:2017/A11:2020** — multimedia equipment, immunity

Two corrections: **cite the A11:2020 amendments explicitly** — bare
"EN 55032:2015" understates the obligation — and note that the newer
**EN IEC 55032:2022 and EN IEC 55035:2025 are not cited in the OJ** and therefore
confer no presumption of conformity. Testing to the newest edition is not the
same as testing to the harmonised one.

Two further notes:

- **Do not reach for EN 61326-1.** It is tempting to classify a random event
  generator as laboratory measurement equipment. EN 61326-1 does not appear
  anywhere in the EMC harmonised standards list. Multimedia equipment under
  EN 55032/55035 is the only harmonised route, and a USB-powered data-acquisition
  device qualifies as MME (ITE lineage).
- **Do not rely on the R&D exclusion.** EMC Art 2(2)(e) excludes "custom built
  evaluation kits destined for professionals to be used solely at research and
  development facilities". Both "custom built" and "solely" fail for a catalogue
  product on a webshop. It is not available to us.

<https://eur-lex.europa.eu/eli/dir/2014/30/oj> ·
<https://eur-lex.europa.eu/eli/dec_impl/2019/1326/2022-06-10>

### 3.6 GPSR (EU) 2023/988 — right instinct, wrong legal basis

**The brief's list of obligations is a good list. Its legal basis is wrong, and
one article reference is wrong.**

GPSR applies from 13 December 2024 (Art 52). But Art 2(1) is explicit that for
products subject to Union harmonisation legislation as defined in Art 3(27) —
which, via Annex I to Regulation (EU) 2019/1020, includes both the EMC Directive
and RoHS — *"(a) Chapter II does not apply insofar as the risks or categories of
risks covered by Union harmonisation legislation are concerned; (b) **Chapter III,
Section 1**, Chapters V and VII and Chapters IX to XI do not apply."*

**Article 9 sits in Chapter III, Section 1.** So for this product, **the whole of
GPSR Art 9 is disapplied — flatly, not risk-by-risk.** The gap-filling the brief
describes is real, but it operates only through **Chapter II** (Arts 5–8, the
general safety requirement), which continues to cover risks *not* addressed by
EMC and RoHS — which for us means the thermal, chemical and mechanical risks of a
user-fitted lithium cell. That is exactly where our residual risk lives, so
Chapter II matters a great deal; it is just not Article 9 that does the work.

Also: **the complaints register is Art 9(12), not Art 13.** Art 13 is "Cases in
which obligations of manufacturers apply to other persons" — own-brand placing
and substantial modification — and is unrelated.

And the language duty, correctly stated: Art 9(7) requires instructions and
safety information "in a language which can be easily understood by consumers,
**as determined by the Member State** in which the product is made available",
with a carve-out where the product can be used safely without them. Spain
designates Spanish, so the practical answer is Spanish — but the statutory
formula is the one to write in the compliance file, and the carve-out plainly
does not apply to a product a user fits a lithium cell into.

**Practical drafting advice.** Do all the Art 9 things anyway — risk analysis and
technical documentation, type/batch/serial marking, name and postal and
electronic address, Spanish-language instructions, a complaints register. They
are excellent evidence of Chapter II compliance, and most of them are separately
required by the EMC Directive's own manufacturer-obligation articles (Arts 7–8)
and RoHS Art 7. **Just cite EMC Arts 7–8, RoHS Art 7 and GPSR Chapter II as the
basis — not GPSR Art 9.** Citing a disapplied article in a technical file is the
kind of error that makes an assessor doubt everything else in it.

<https://eur-lex.europa.eu/eli/reg/2023/988/oj>

### 3.7 RoHS 2011/65/EU — correct, with a caveat on the evidence route

EN IEC 63000:2018 is the harmonised standard for the RoHS technical
documentation file, cited by Commission Implementing Decision (EU) 2020/659,
which withdrew EN 50581:2012. It is the only harmonised standard under RoHS.
Art 7(b) requires the manufacturer to draw up the technical documentation and
carry out internal production control per Module A of Decision 768/2008/EC.

**Caveat on supplier declarations.** Neither the Directive nor Decision 2020/659
mentions supplier declarations — that route lives inside EN IEC 63000 itself,
which is a paywalled CENELEC document I have not read. So the OJ citation and
title are verified from primary sources, but the statement "supplier declarations
are the accepted evidence route" rests on the standard's internal text. **Buy
EN IEC 63000 (roughly CHF 100 via CENELEC or AENOR) before writing that sentence
into a technical file.** Note also that the standard applies a risk-based
approach: a bare supplier statement is weak evidence for a high-risk part, and
the depth of evidence is expected to scale with risk.

<https://eur-lex.europa.eu/eli/dec_impl/2020/659/oj> ·
<https://eur-lex.europa.eu/eli/dir/2011/65/oj>

### 3.8 Battery Regulation (EU) 2023/1542 — correct throughout

This is the part of the brief that checks out cleanly and completely.

- Producer duties attach to placing a **battery** on the market or putting one
  into service (Art 3(2), Art 3(4)). Both triggers are battery-anchored.
- "Producer" under Art 3(47) has four limbs, and every one requires supplying,
  reselling, importing or distance-selling *batteries* — "including those
  incorporated in appliances". **Ship no cell and none of them is met**, so Art 55
  (producer register) and Art 56 (extended producer responsibility) do not
  attach.
- **Art 11(1) removability** reads: "Any natural or legal person that places on
  the market products **incorporating** portable batteries shall ensure that
  those batteries are readily removable and replaceable by the end-user…". An
  empty socket is not an incorporated battery, so Art 11 is not engaged — nor is
  Art 11(7)'s five-year spare-part duty. **Date confirmed: 18 February 2027**
  (Art 96(2)(a)).

**The caveat that matters.** If a cell is ever bundled — by us, by a reseller, or
as a customer-requested option — the whole picture flips: producer registration,
EPR fees, Art 11, a battery DoC, and lithium shipping. The no-cell posture is
load-bearing and has to be defended commercially, not just technically. A
"starter kit" SKU with a cell in it would undo this section by itself.

<https://eur-lex.europa.eu/eli/reg/2023/1542/oj>

### 3.9 REACH / SCIP — correct, with the electronics trap named

REACH Art 33(1) requires any supplier of an article containing an SVHC above
0.1% w/w to pass on sufficient information for safe use, at minimum the substance
name; Art 33(2) adds a consumer-on-request duty, free of charge, within 45 days.
"Supplier of an article" (Art 3(33)) plainly covers a small manufacturer.

SCIP notification's legal basis is the Waste Framework Directive 2008/98/EC
Art 9(1)(i), which requires Member States to ensure suppliers provide the Art 33(1)
information to ECHA. **A nuance worth getting right: the duty is imposed on
Member States and reaches us through national transposition** — in Spain, Ley
7/2022 art. 20 — so it is sloppy to cite the WFD as directly binding on us.

**No SME exemption and no de minimis** beyond the 0.1% threshold. And the
threshold is assessed **per component article**, not per product — the CJEU's
"once an article, always an article" ruling (C-106/14). **This is the trap for
electronics:** a connector housing, a cable jacket or a solder mask can carry an
SVHC above 0.1% *of that part* while being negligible against the product's total
mass. This is precisely why §7's argument for EU-distributor paperwork over LCSC
generics is the right one — it is the only thing that bounds an otherwise
unbounded effort.

**On the "no fee" claim:** correct, but phrase it carefully. ECHA's site is behind
a WAF and I could not open it. The legal basis is sound by absence — Regulation
(EC) No 340/2008 Art 1 sets fees for what is "provided for in Regulation (EC)
No 1907/2006", and SCIP arises under Directive 2008/98/EC, not REACH, with no EU
act providing any fee. **Write it as "no fee is provided for in EU law", not as a
citation to an ECHA page nobody here has opened.**

<https://eur-lex.europa.eu/eli/reg/2006/1907/2024-10-10> ·
<https://eur-lex.europa.eu/eli/dir/2008/98/2024-02-18> ·
<https://eur-lex.europa.eu/eli/reg/2008/340/oj>

### 3.10 PPWR (EU) 2025/40 — reference and date both correct

Verified in full. The title confirms it amends Regulation (EU) 2019/1020 and
Directive (EU) 2019/904 and **repeals Directive 94/62/EC**. Art 71: "It shall
apply from 12 August 2026" (with Art 67(5) from 12 February 2029). Art 70(1)
repeals 94/62/EC with effect from 12 August 2026, with several provisions
surviving on transitional timers into 2028–2029.

So "applicable since 12 August 2026" is right as of today — ten days ago.

**One thing not to imply:** the harmonised packaging label under Art 12 is not yet
operative. The implementing act was due *by* 12 August 2026 and the labelling
obligations phase in later. Plain single-material corrugated card is the right
answer, and it gets easier as PPWR's recyclability grades bite — but do not write
that full label compliance is due now.

<https://eur-lex.europa.eu/eli/reg/2025/40/oj>

### 3.11 Product Liability Directive (EU) 2024/2853 — correct, with an omitted limb

Art 2(1): "This Directive shall apply to products placed on the market **or put
into service** after 9 December 2026." Art 22(1) requires transposition by
9 December 2026. Art 21 repeals Directive 85/374/EEC with effect from the same
date, which continues to apply to products placed on the market before it.

The brief omits the "or put into service" limb. It matters slightly for
demonstration units, review samples and anything used before it is sold.

This is the strongest non-regulatory argument for §4.2's on-board protection.
Under the revised regime, "we told the user to buy protected cells" is a defect
argument you would rather not be making about a product where the safe
configuration was a documentation instruction rather than a property of the
hardware — particularly when the same repository records four cells arriving with
reversed polarity.

<https://eur-lex.europa.eu/eli/dir/2024/2853/oj>

### 3.12 WEEE and Spanish EPR — correct, with three refinements

- **WEEE 2012/19/EU Art 16(1)–(2)**: Member States keep a producer register
  "including producers supplying EEE by means of distance communication", and
  each producer must register. **Distance sellers register in the Member State
  they sell into**, or appoint an authorised representative under Art 17(2). So
  the brief's "Spain only if selling direct in Spain only" is right — and it is a
  real constraint on growth, not a footnote. Selling into France or Germany means
  registering there too.
- **RII-AEE**: Real Decreto 110/2015 art. 8 requires registration in the "sección
  especial para los productores de aparatos eléctricos y electrónicos del
  Registro Integrado Industrial". Write it as "sección de AEE del Registro
  Integrado Industrial (RII-AEE)" — RII-AEE is working shorthand, not the
  register's legal name. Art 8(4) also imposes **quarterly** electronic reporting
  (Anexo VI ap. 2), and the registration number must appear on commercial
  transactions. The quarterly cadence is an ongoing administrative load the brief
  does not mention.
- **SCRAP**: RD 110/2015 art. 38(2) — collection and financing duties "se
  cumplirán a través de los sistemas de responsabilidad ampliada". No
  small-producer exemption. An individual scheme is theoretically available and
  impractical at our volume, so a collective SCRAP it is.
- **Packaging**: Real Decreto 1055/2022 art. 14–15 require registration in the
  packaging section of the Registro de Productores, with a certificate of
  membership of an EPR scheme filed at registration and the registration number
  on invoices and commercial documentation. Art 28 imposes the financing duty.
  **Ecoembes is the authorised collective scheme for household non-glass
  packaging — a market fact, not a statutory designation**, so do not write it up
  as a legal requirement to join Ecoembes specifically. And note art. 16(1): under
  **15 tonnes of packaging per year** you report *"de forma simplificada"* — that
  is simplified reporting, **not an exemption**. You still register and still pay.

<https://www.boe.es/buscar/act.php?id=BOE-A-2015-1762> ·
<https://www.boe.es/buscar/act.php?id=BOE-A-2022-22690> ·
<https://eur-lex.europa.eu/eli/dir/2012/19/oj>

### 3.13 UN 38.3 / ADR SP 188 — correct in substance

Directive 2008/68/EC applies the ADR conditions to *the transport of dangerous
goods*. SP 188 and the UN Manual of Tests and Criteria Part III sub-section 38.3
are triggered by the Class 9 lithium entries UN 3090/3091/3480/3481. A parcel
containing no lithium cell contains none of those, so nothing in ADR or the IATA
DGR is engaged and it ships as ordinary post, EU-wide, with no carrier dangerous
goods account. **The brief is right, and this is one of the larger practical
savings in the whole exercise.**

**Sourcing caveat:** UNECE's server refused every fetch (WAF), so SP 188 is
verified in substance from Directive 2008/68/EC and general knowledge of the UN
Model Regulations, **not quoted verbatim from the ADR 2025 text**. If SP 188 is
ever quoted in a customer-facing or regulator-facing document, read it first at
<https://unece.org/transport/dangerous-goods/adr-2025-files>.

Two riders: this holds only while we genuinely ship no cell — a reseller bundling
one changes it — and if a cell is ever bundled, UN 38.3 is a *battery-type* test
whose summary the cell maker must make available, not something we would perform.

<https://eur-lex.europa.eu/eli/dir/2008/68/oj>

### 3.14 Summary: what the CE mark actually derives from

| Instrument | Applies? | Route |
|---|---|---|
| **EMC 2014/30/EU** | **Yes** | Self-declared, Annex II Module A. EN 55032:2015/A11:2020 + EN 55035:2017/A11:2020. No notified body. **The only real test exposure.** |
| **RoHS 2011/65/EU** | **Yes** | EN IEC 63000:2018 documentation file, supplier declarations |
| **CRA (EU) 2024/2847** | **Yes** — corrected | Art 14 reporting from 11 Sep 2026; Annex I + CE from 11 Dec 2027 |
| GPSR (EU) 2023/988 | **Chapter II only** — corrected | Art 9 disapplied; Chapter II covers residual (battery/thermal/mechanical) risk |
| REACH / SCIP | Yes | SVHC screening per component article; ECHA notification; no fee |
| WEEE + packaging EPR | Yes | RII-AEE + quarterly reports, a RAEE SCRAP, RD 1055/2022 packaging registration |
| PPWR (EU) 2025/40 | Yes | Applicable since 12 Aug 2026; label duty not yet live |
| PLD (EU) 2024/2853 | Yes, from 9 Dec 2026 | Not a conformity route — a liability regime |
| **RED 2014/53/EU** | **No** | No RF silicon on the BOM. **This is the €10–25k line item that disappears.** |
| RED Art 3(3) / EN 18031 | No | Falls away with RED — but see CRA |
| **Battery Reg (EU) 2023/1542** | **No** | No battery placed on the market |
| **UN 38.3 / ADR SP 188** | **No** | No lithium in the parcel |
| **LVD 2014/35/EU** | **No** | 5 V input, below the 75 V DC floor |

**Until 11 December 2027 the CE mark derives from EMC + RoHS: two directives, one
DoC, no third party.** From 11 December 2027 it derives from EMC + RoHS + CRA.
The brief's "two directives, one DoC" is correct today and has an expiry date
sixteen months out, which is inside this product's likely life.

### 3.15 Cost, restated honestly

The brief's **€1,000–3,000 one-off, mostly pre-compliance chamber time, versus
€10,000–25,000 for the radio build** is the right shape and the right order of
magnitude, and the RED saving is real. Three things it does not count:

1. **CRA conformity work before 11 Dec 2027** (§3.4) — not costed here, but not
   zero, and it lands on both builds.
2. **Recurring administrative load** — RII-AEE quarterly reports, SCRAP fees,
   Ecoembes fees, SCIP notifications on every BOM change, DoC maintenance across
   revisions. Small per event, permanent, and it is the cost that actually
   surprises small manufacturers.
3. **The parallel distributor BOM** (§7), which is engineering time rather than
   fees.

None of this changes the conclusion. The USB build is cheap to place on the
market and the radio build is not, by an order of magnitude. That is the whole
argument of this document and it survives verification.

### 3.16 What is settled, what is defensible, what needs an attorney

**Settled** — clear primary text, no real counter-argument: LVD out of scope
(§3.1); Battery Regulation not engaged with no cell supplied (§3.8); UN 38.3/ADR
not engaged (§3.13); EMC Module A availability (§3.5); PPWR and PLD dates (§3.10,
§3.11); the CRA dates (§3.4).

**Defensible** — right, but resting on a reading someone could contest, or on a
source I could not fully open: RED out of scope *given no RF silicon on the BOM*
(§3.2 — solid, but it depends on the BOM actually changing); the EN IEC 63000
supplier-declaration route (§3.7 — standard unread); SP 188 (§3.13 — not read
verbatim); the "no SCIP fee" statement (§3.9 — argued from absence); the origin
claim (§7 — Annex 22-01 list rule unchecked).

**Needs a licensed attorney or a compliance consultant** before product is placed
on the market: the DoC scope statement itself; the GPSR/harmonisation-legislation
interaction in §3.6, which is the subtlest thing in this document and the easiest
to get wrong in a technical file; the CRA conformity route for an open-source
hardware product with community firmware contributions (the CRA's open-source
provisions are new, largely untested, and interact with this project's licensing
in ways nobody has litigated); and the residual-risk assessment for a
user-fitted lithium cell under GPSR Chapter II, which is the one genuine safety
question in the whole design.

**None of this is legal advice.** It is primary-source verification by an agent,
current at 2026-08-22, and it should be treated as a well-researched starting
point for a professional review rather than a substitute for one.

## 4. Design changes

### 4.1 A radio-free MCU

**This is the change §3.2 turns from a nicety into a requirement.** The brief
assumed that keeping the ESP32-C6 with the radio disabled in firmware "probably"
leaves the product outside RED, and that the only cost is having to make the
argument in writing. Checking the RED Guide reverses that: §1.6.3.9 treats
integrated circuits with the capacity to transmit or receive as radio equipment,
and footnote 21 extends it to ICs "that need to be completed only with an
accessory, e.g. an antenna **or software**". A firmware flag is software. The
argument would probably lose.

So the RF silicon has to come **off the BOM**, not out of the build. `U1` cannot
be an ESP32-C6-MINI-1 with `CONFIG_BT_ENABLED=n`. An MCU with no RF silicon
means nobody can ask the question — and, since §3.2 also shows RED dragging the
LVD safety objectives back in "with no voltage limit applying" (RED Art 1(4)),
getting this wrong costs both exemptions at once.

**Recommended: STM32F072C8T6.** Crystal-less USB via CRS clock recovery, 64 K
flash, LQFP-48, ~€3, stocked at Mouser, Farnell, RS, TME and Digi-Key, and ST is
the one genuinely European vendor that would appear on the BOM.

Alternatives: **RP2040** (cheaper, excellent TinyUSB support, but needs external
QSPI flash *and* a crystal, which is two parts back on the BOM and a slightly
larger footprint), **ATSAMD21** (well-trodden, Arduino-core support, more
expensive than the STM32).

One caveat the brief does not raise: **the STM32F0 family has no hardware RNG
peripheral.** `kybos_qreg.ino:217` seeds the xorshift32 whitener from
`esp_random()`. On an STM32F0 that seed has to come from somewhere else — the
96-bit unique device ID, an ADC noise read, or, most honestly, from the
instrument's own avalanche channels during a short boot-time warm-up. That is a
design decision with a validation consequence, not a line change: the whitening
PRNG's seed provenance is part of what `docs/VALIDATION.md` §"The whitening PRNG
contributes nothing measurable" argues about. If an MCU with a TRNG peripheral is
wanted instead, STM32L0/L4 and the SAMD21's absence of one are the fork in the
road.

### 4.2 Battery subsystem — socket yes, cell no

Fit `J3` (JST-PH `S2B-PH-K-S`), the charger and the fuel path exactly as now. Do
not ship a cell. Name a **specific cell part number and a specific EU seller** in
the manual, so the GPSR risk assessment is written against a known object rather
than against "whatever the user plugged in" — `archive/docs/sourcing.md` §1 already does
this work (EEMB 562438, 500 mAh, with the protection-circuit and dimension
caveats spelled out).

**Reverse-polarity protection is not optional.** `archive/docs/sourcing.md` records
**four cells arriving on this bench with mirrored pin assignments in identical
PH 2.0 housings** — including two EEMB 562438 cells on 2026-08-20, from the one
listing that named its mating housing explicitly ("JST-PHR-02"), which was the
whole reason that document preferred it. The doc's own conclusion is "there is no
listing you can trust on polarity, including the good ones". You cannot ship a
product whose safety depends on a customer catching what caught you four times.

The circuit: a P-channel MOSFET in series in the `VBAT` leg — source to the
battery positive at `J3` pin 1, drain to everything downstream, gate pulled to
board ground through 100 kΩ.

Two corrections to how the brief describes it:

- **Normal operation conducts through the channel, not the body diode.** The
  body diode is oriented so it conducts in the normal direction, which is what
  gets the FET started; once V_GS goes to −V_BAT the channel enhances and shunts
  the diode with a few tens of milliohms. Saying it "conducts through the body
  diode" would imply a permanent ~0.4 V drop and a self-heating part, which is
  the opposite of what this circuit does.
- **Placement is the whole trick.** The FET must sit between `J3` pin 1 and
  *everything* — `C25`, the `R48`/`R49` sense divider, `J4` (the rocker leg to
  `VBAT_SW`), and the charger's BAT pin. If any of those hang off the connector
  side of the FET, they are still exposed to a reversed cell and the protection
  is decorative. This is a layout constraint as much as a schematic one.

Why it works: with the cell reversed, its positive terminal lands on `J3` pin 2,
which is hard-wired to the ground pour, and its negative on the blocked side of
the FET — the FET holds V_GS positive and stays off, so there is no return path
and no current flows.

V_GS never exceeds ±4.2 V in either polarity, so the brief's "rated V_GS ≥ ±12 V"
is conservative rather than necessary — but **DMP2035U** or **SI2333DDS** are the
right kind of part regardless, and the margin costs nothing. Note the board
already carries a P-FET, `Q1` (SI2301), but it is the USB/battery power-path
switch (gate to `VBUS`, source `VSYS`, drain `VBAT_SW`) and gives no reverse
protection: its body diode points battery-to-load, which is exactly the wrong
way round for this job.

**On-board over-discharge cutoff.** A TI **BQ29700** (or BQ29704) plus a dual
N-FET — **AO8810** or **DMG1024UV** — puts over-charge, over-discharge,
over-current and short-circuit protection on our board for about €1. A cell's own
PCM cascades harmlessly: whichever threshold is tighter trips first.

The payoff is a change of category. Today `README.md` and `enclosure/SPEC.md`
§8.1 both carry the warning **"Use protected cells only — the board has no
over-discharge cut-off of its own."** That is a warning the user has to honour.
With the BQ29700 fitted it becomes a property of the product, which is the
right side of the line to be on now that the revised Product Liability Directive
(EU) 2024/2853 is in play (§3).

**Charger.** MCP73831T-2ACI/OT, SOT-23-5, one resistor sets charge current, one
status output, ~€0.60, universally stocked. ST STBC08 is the European-vendor
alternative. Either removes the TP4056, which has no presence at Mouser,
Digi-Key, Farnell, RS or TME at any price. Note this loses a pin: `U3`'s
open-drain CHRG *and* STDBY outputs are both sensed today (`R46`/`R47` pull-ups
into IO22/IO23); the MCP73831 has a single tri-state STAT pin, so the firmware's
charge-state display collapses from two signals to one, or needs an ADC read of
the tri-state node.

**One enclosure consequence.** `enclosure/SPEC.md` §8.1 currently states "the
battery is internal and non-user-serviceable". If the cell is not supplied, the
user must fit it, so the case is by definition user-openable and that sentence
has to be rewritten — along with instructions for opening it, seating the cell in
the 0.4 mm-oversize pocket, and the polarity check from `archive/docs/sourcing.md`
§"Measuring a cell before its first plug-in". That instruction, in Spanish, is a
GPSR deliverable, not a nicety.

### 4.2.1 What the no-cell decision retires

Two live documents in this repo exist only because the product was going to ship
a cell: `archive/docs/battery-rfq.md` (an RFQ to Enix Power Solutions in Gavà, plus Jauch
and Honcell) and `archive/docs/battery-jauch-enquiry.md` (a connector-swap enquiry to
Jauch). Between them they demand, as hard requirements, a **UN 38.3 test
summary**, a **numbered IEC 62133-2 certificate** naming the part, an **EU
Declaration of Conformity under Regulation (EU) 2023/1542**, a toleranced
mechanical drawing and an SDS — and `battery-jauch-enquiry.md` notes that
third-party re-termination probably falls outside Jauch's certificate scope,
calling that "a hole in the CE safety evidence".

**Not shipping a cell closes that hole by deleting it.** The RFQ programme, the
connector-swap negotiation, the J3 → S3B-PH-K-S change with an NTC divider on the
charger's TEMP pin, the incoming-lot polarity inspection step, and the lithium
shipping account all become the *portable* build's problem. That is a large
saving, and it is the single clearest illustration of what "designed backwards
from compliance law" buys.

It also means those two documents should be relabelled rather than deleted — they
are the portable build's file now, not the mainline's.

(Aside, since it turned up while checking: `battery-jauch-enquiry.md` says "Two
cells on our own bench had mirrored pin assignments"; `sourcing.md` says four.
`sourcing.md` is the later and more detailed count. Not fixed here — this document
does not modify others.)

### 4.3 The 18 V rail — the real EMC decision

The TPS61040 is the loudest thing on the board: an inductor-based PFM boost with
a wandering pulse spectrum, sitting on a 70 × 50 mm two-layer board next to a
front end that amplifies microvolts. It is the reason to book chamber time.

The brief's preferred fix is a **Dickson charge-pump multiplier clocked from the
MCU** — four to six diode-capacitor stages off a 3.3 V square wave. The
advantages are real and worth restating:

- **No inductor**, so no magnetic radiator beside the analogue front end.
- **One switching frequency you choose**, rather than PFM's load-dependent
  wander.
- **Trivially filterable** — the existing `R1`/`C1` (1 kΩ, 4.7 µF, corner ≈ 34 Hz)
  already sits between the rail and the zeners.
- Cheaper, and no 4.7 µH `L1`.

And one advantage specific to this project, which is the strongest argument in
the brief: **the pump frequency becomes a firmware variable.** `host/prexor.py`
already hunts for converter periods in the raw channel intervals and reports any
frequency appearing in *both* channels. Being able to sweep the pump frequency
and re-run that analysis turns "no spectral peak at the converter period" from an
assertion into a repeatable experiment with a positive control — you can *make*
the peak appear at a frequency you chose, confirm the method detects it, then
show it is absent at the operating frequency. That is a measurement capability,
not just an EMC fix, and it is the thing this instrument's validation record has
most been missing.

**But the sizing in the brief is wrong, because the load is wrong (§2.3).** A
Dickson pump's output impedance is roughly N/(f·C). Sizing for ~5 mA at 1 V droop
with N = 6 needs f·C ≈ 0.03 — at 100 kHz that is 300 nF per stage — and the input
current is roughly N × I_out ≈ 30 mA drawn from a GPIO pin in hard-edged pulses.
An STM32F0 pin is rated 25 mA. So at today's rail load the pump is out of spec,
needs a driver stage, and puts 30 mA switching edges next to the front end, which
is precisely the radiator you were trying to delete.

**The pump only works if the rail load is cut first, and it can be.** The 78L05
is the problem: ~3 mA typical quiescent, and it is the reason `+HV_RAW` carries
milliamps at all. Replacing `U6` with a micropower LDO rated for ≥ 20 V input —
a **TPS7A16** (60 V, ~5 µA quiescent, 100 mA, SOT-23) or similar — drops that
term from 3 mA to microamps and leaves the rail at ~1.2 mA, the front end's own
consumption. Sizing at 1.5 mA: f·C ≈ 9 × 10⁻³, so 100 nF per stage at 100 kHz,
with ~9 mA of input current — comfortably within a GPIO's budget, or two pins in
parallel.

**So the recommendation is a sequence, not a swap:**

1. **Measure `+HV_RAW` current on a real board.** Everything above is datasheet
   arithmetic.
2. **Replace the 78L05 with a micropower high-voltage LDO**, regardless of what
   happens to the boost. This is a good change on its own — it is also a battery
   life change worth roughly 3 mA against the 90–130 mA total in
   `archive/docs/battery-rfq.md`, so small in relative terms but free.
3. **Then** size the charge pump against a measured load.
4. **Fallback:** keep the TPS61040, add LC filters on input and output, keep the
   switching loop physically tiny, keep the foil-lid shield. This is the known
   quantity — it is the circuit `docs/VALIDATION.md` §"Boost power" and
   §"Pre-XOR, per-channel" actually certify.

**A ripple caveat, which is also a measurement question (§6).** A Dickson pump at
1.5 mA into 100 nF stages has output ripple on the order of I/(f·C) ≈ 150 mV at
the pump frequency. Behind `R1`/`C1` that is nothing at the zeners. But the LDO
feeding `+5VA` also hangs on that node, and an LDO's PSRR at 100 kHz is poor —
tens of dB at best — so a few millivolts of pump-frequency ripple would land on
the front end's supply rail. Whether that matters is an empirical question, and
it is exactly the question `prexor.py` was written to answer. It is a reason to
build the pump on a bench board and measure before committing it to a spin.

### 4.4 A fourth change the brief does not make: four layers

The board is 70 × 50 mm, **two layers**, with ground pours and stitching vias on
both (`gen_qreg_pcb.py`). A two-layer board has no solid reference plane; return
currents follow pours interrupted by every signal trace. For a design whose
entire EMC story is "one switching converter next to a microvolt front end", a
four-layer stackup with an uninterrupted ground plane is the single largest
improvement available, and at this board size the JLCPCB price difference is
small. It should be costed before the chamber booking, because it is cheaper than
a failed test campaign.

### 4.5 USB port hardening

Keep both `USBLC6-2SC6` (`U7` on the data pair, `U8` on CC1/CC2). Add a
**common-mode choke on D+/D−** — Würth 744232090 or Murata DLW21SN900HQ2, ~€0.30.
On any small USB device the cable is the dominant antenna in both directions, and
this is the cheapest EMC insurance on the list. If exactly one change gets the
board through the chamber, it is this one.

Keep the foil-lid shield provision and the `TP8`/`TP9` ground pads — they are
already silkscreened as a survey frame and the enclosure's Ø14 porthole exists to
let you probe ground continuity through it (`docs/DESIGN.md` §2.5).

## 5. Firmware — the honest cost

There are already two firmwares: `firmware/kybos_qreg/` (Arduino, 955 lines, the
validated firmware of record) and `firmware/kybos_qreg_idf/` (native ESP-IDF,
entropy-validated 2026-08-22, UI not yet verified by eye). A third, on a
non-Espressif part with no ESP-IDF, is real work. `archive/docs/firmware-platform-notes.md`
already prices an Arduino→ESP-IDF move at **2–3 focused weeks, over half of it
BLE**. An STM32 port trades that BLE half away and buys a different set of costs.

**Ports essentially unchanged:**

- The conditioning arithmetic — sample → XOR → Von Neumann debias → xorshift32
  whitening — is integer work on a ring buffer. It is portable C.
- The health tests specified in `docs/HEALTH-TESTS.md` (RCT + APT on raw channel
  bits, pure observers, never touching a conditioned bit). Unimplemented today,
  and platform-independent when they are written.
- The host protocol: one-byte commands, the status JSON schema, the frame
  format. `host/capture.py`, `host/validate.py`, `host/monitor.py` should not
  need to know which MCU is on the other end of the CDC pipe. **That is the
  design goal and it should be treated as a requirement of the port**, not a
  hope — a QREG-2000 USB whose captures are not byte-comparable with the
  existing ones throws away the record.

**Does not port:**

| Today | On STM32F072 |
|---|---|
| `Serial` / `usb_serial_jtag` (USB Serial/JTAG controller) | TinyUSB CDC — descriptors, endpoint config, the whole device stack is now yours. Note `linkActive()` currently uses Arduino's `operator bool()` to know whether the host has the port open; TinyUSB exposes DTR, so this actually gets *better*. |
| `timerBegin` / `timerAlarm` / `gptimer` at a 1 MHz tick base, 100 kHz alarm | A general-purpose timer with prescaler + ARR and an update interrupt. Straightforward, but the 10 µs ISR budget at 100 kHz is now on a 48 MHz Cortex-M0 with no cache — about 480 cycles per sample, against the C6's 160 MHz RISC-V. **This is the single biggest technical risk in the port** and it should be prototyped before anything else. The M0 has no hardware divide. |
| `ledcWrite` / `ledcFade` (LEDC peripheral with a hardware fade engine) | TIM PWM channels plus a **software** fade — the STM32F0 has no fade hardware. The five pips and `statusBreathe()`'s wall-clock-scheduled segments become a timer-driven software ramp. |
| `analogReadMilliVolts` + curve-fitting ADC calibration | STM32 ADC with VREFINT factory calibration — a different but equally solid path for the `VBAT_SENSE` divider (`R48`/`R49`/`C27`). |
| `esp_random()` seeding `prngState` | No RNG peripheral on STM32F0 — see §4.1. |
| `IRAM_ATTR` / cache-safe ISR discipline | Not applicable. STM32F0 executes from internal flash with no cache coherency problem. **This is a genuine simplification** and it deletes the nastiest failure mode in `archive/docs/firmware-platform-notes.md` §"IRAM discipline". |
| NimBLE / Bluedroid GATT, ~90 lines of Arduino BLE, the 247-byte MTU, the 180-byte sequence-numbered frames, `BLE_ON_BOOT`, the 3 s long-press pairing gesture | **Deleted entirely.** So is the `'w'` host command, the SE "link" pip, and the BLE branch of `host/capture.py`. |

**Rough sizing.** Deleting BLE removes what `firmware-platform-notes.md` calls
80% of the difficulty of the IDF port; writing a TinyUSB CDC stack and a
software fade engine puts a good part of it back. **Call it 2–4 weeks to working
firmware, plus the revalidation in §6** — and treat that as a range, not an
estimate, because nobody here has written STM32 firmware for this project yet.
The one thing that would genuinely de-risk it is a two-day timebox on a Nucleo or
Blackpill board doing nothing but the 100 kHz ISR and a CDC pipe, to find out
whether the M0 sampling budget holds. Do that before committing to a part.

## 6. The measurement record — this is the part that costs most

Every capture in `docs/VALIDATION.md` was taken on Espressif silicon. The
2026-08-07 breadboard runs were on a XIAO ESP32-C6; everything from "Live radio"
onward was on the assembled rev A board with `U1` = ESP32-C6-MINI-1. **A
different MCU means every one of those captures describes hardware that the
QREG-2000 USB is not.**

This is stated plainly because `archive/docs/firmware-platform-notes.md` already reached
the same conclusion for a much smaller change: "New sampler code means the
captures no longer describe shipped firmware."

**What has to be redone:**

- The **NIST SP 800-22-style battery** on the conditioned stream, over USB, on
  battery and on USB power. One command — `uv run host/validate.py -t both`
  becomes `-t usb` — but it is a fresh capture campaign, and the reference
  captures in `captures/` need a new hardware-generation prefix alongside
  `bench-`, `reva-`, `idf-` and `arduino-`.
- The **pre-XOR, per-channel analysis** (`host/prexor.py` on `TP4`/`TP5`), which
  is the finding that actually matters, because it is the one the XOR cannot
  fake. This must be redone regardless of the MCU, because §4.3 changes the
  converter.
- The **transport-equivalence table** shrinks: there is one transport. That is a
  simplification, not a loss.

**What survives:** the *method* — `host/validate.py`, `host/prexor.py`,
`host/purity.py`, the pass threshold, the pre-XOR reasoning, and the two negative
controls that make the record credible (`docs/VALIDATION.md` §"A dead entropy
source passes the NIST battery" and §"The whitening PRNG contributes nothing
measurable"). Those are arguments about method, and they transfer intact. So do
the open items — charging-while-capturing, and the lit-pip/converter
intermodulation noted as KYB-28 — which remain open on the new hardware and are
*more* pressing there, since §4.3 changes the converter that KYB-28 is about.

### 6.1 The charge pump is not measurement-neutral

This deserves its own statement, because it is easy to file the HV rail change
under "compliance" and move on.

The QREG's entropy source is a zener avalanche amplified by a two-stage
band-pass and sliced by a comparator against a self-tracking reference. It is a
threshold-crossing process in a noise environment. **Changing the converter
changes that environment**, in at least three ways:

1. **Spectrum.** PFM boost noise is broadband and load-dependent; a clocked
   charge pump is narrowband at a frequency you choose. Deleting a wandering
   spectrum and adding a sharp line is not obviously an improvement for a
   threshold detector — a single strong line is exactly what could phase-lock
   crossings, and it is what `prexor.py`'s interval-histogram test is built to
   catch.
2. **Ripple on `+5VA`** through the LDO's finite high-frequency PSRR (§4.3),
   landing directly on the front end's supply.
3. **Magnetic coupling deleted.** `L1` goes away, and with it the one component
   that radiates a near-field magnetic loop next to `D1`/`D2`. This one is
   unambiguously good.

Items 1 and 2 could push in either direction, and the honest position is that
**we do not know**, and cannot know from a datasheet. What we do have is the tool
to find out — and, uniquely, the ability to run it as a controlled experiment,
because the pump frequency is a firmware variable. The experiment writes itself:

- Sweep the pump frequency across the band, capture `TP4`/`TP5` at each setting,
  run `prexor.py`. A peak that tracks the pump frequency is coupling, proven.
- If a peak appears, that is a *positive control* for the method — the first
  direct evidence that `prexor.py` can detect converter coupling at all, rather
  than the current evidence, which is that it has never found any.
- If no peak appears at any frequency, that is a much stronger null result than
  the one in `docs/VALIDATION.md` today.

Either outcome is worth having. **A negative outcome — the pump couples where
the boost did not — is a reason to keep the boost and harden it (§4.3 fallback),
and that must be an acceptable answer before the experiment is run**, or the
experiment is not an experiment.

## 7. Other things that make it EU-friendly

**Buy branded parts from EU distributors** — not for origin, for paperwork.
Mouser, Farnell, TME and RS supply RoHS certificates and often full REACH/SVHC
declarations per line item; LCSC generics mostly do not. Since REACH/SCIP is the
obligation with no fee and unbounded effort, distributor paperwork is what bounds
it. This is a real change from today: `production/qreg_bom.csv` is entirely
LCSC-numbered, because it is a JLCPCB assembly package. **A sellable BOM probably
needs to be a second, parallel BOM** — same design, distributor part numbers,
declarations on file — and the fab package generator would need to emit both.
That is unbudgeted work and it should be named.

**Enclosure filament from an EU maker** — Extrudr (AT), Fillamentum (CZ),
Spectrum (PL), FormFutura (NL), Smart Materials (ES). They publish REACH and RoHS
declarations, and the enclosure is the one component with genuinely EU origin.

**Packaging**: plain corrugated card, printed not labelled, no plastic. PPWR gets
easier every year for single-material packaging, and the Ecoembes fee at this
weight is a rounding error.

**Origin claim: "Designed and assembled in Spain"**, not "Made in EU" or "Made
in Spain". The brief's reasoning is that under the Union Customs Code's
last-substantial-transformation test (Regulation (EU) 952/2013 Art 60(2), with
the product-specific list rules in Delegated Regulation 2015/2446 Annex 22-01),
reflowing Asian parts onto an Asian board does not confer Spanish origin.

**Verify this before relying on it.** I could not check Annex 22-01's rule for
the relevant HS heading within this pass, and the answer is genuinely
heading-dependent: for some electronics headings the list rule is a change of
tariff heading or a value-added threshold that assembly *can* satisfy. What is
safe is that the qualified claim sidesteps the question entirely — "designed and
assembled in Spain" describes what we do without asserting customs origin, so it
is true whichever way the origin rule falls, and it costs nothing. Use it, and
do not upgrade to "Made in Spain" without checking the list rule.

**Serial numbers**: the Birth-Byte panel already does this. `docs/DESIGN.md` §2.4
specifies a 32 × 16 mm plate in a debossed locating outline on the underside,
carrying `KYB-2000-NNNNN · BORN bbb·bbb·bbb` (the first nine bits the unit ever
generated) "plus regulatory/compliance text", with the same serial written on the
board's back silk so the record survives a case swap. That is a type/batch/serial
identifier and a place to put the CE mark, the manufacturer name and the postal
address. Keep it. The one thing to check is that the plate has physical room for
everything that must legally appear on it — that is a layout task for
`brand/kybos-birthbyte.svg`, not a legal question.

## 8. What must not be claimed

Carried forward from the project's standing position, and restated here because a
sellable product is where these bite:

- **Never "certified random", never "cryptographically certified".** The
  instrument has not been evaluated to SP 800-90B or AIS 20/31 and this document
  does not propose it should be. `docs/HEALTH-TESTS.md` is explicit that
  extraction belongs on the host and that the device stays a measurement
  instrument. Claims stay evidence-framed and point at `docs/VALIDATION.md`.
- **No medical, diagnostic or therapeutic framing**, in any language, on any
  surface, including the shop page.
- **No "guaranteed"**, of randomness or anything else.
- The CE mark means EMC and RoHS conformity. It is not a quality mark and must
  not be presented as one.
- Export control: RNGs as such are fine; the thing that would create an issue is
  claiming a cryptographic function or certification, which we do not.

## 9. Open questions

1. **Name for the portable/BLE build.** Open. "Portable build" in this document
   is a placeholder.
2. **`+HV_RAW` current, measured.** Gates §4.3 entirely.
3. **Does the 100 kHz ISR fit on a Cortex-M0 at 48 MHz?** Two-day timebox on an
   eval board. Gates the MCU choice.
4. **Two layers or four?** Cost it against chamber time.
5. **Does the charge pump couple?** §6.1. Needs a bench build.
6. **A parallel distributor BOM** — who maintains it, and does the generator emit
   it?
7. **Which specific cell is named in the manual**, and does its supplier's stock
   outlive the product?
8. **Is a pre-compliance chamber day booked before or after the layout freeze?**
   Before is cheaper and later is more informative; the usual answer is one of
   each.
9. **CRA readiness (§3.4).** Two separate questions: who is the named contact for
   the Art 14 reporting duty that starts **11 September 2026**, three weeks from
   now; and what does Annex I conformity look like for an open-source hardware
   product with community firmware contributions before **11 December 2027**?
   The second needs professional advice — the CRA's open-source provisions are
   new and untested, and they interact with this project's Apache-2.0 firmware
   licensing in ways nobody has litigated.
10. **Who defends the no-cell posture commercially (§3.8)?** A "starter kit" SKU
    with a cell in it, or a reseller bundling one, re-engages the Battery
    Regulation, EPR registration, Art 11 and lithium shipping in a single stroke.
    This is a policy decision that has to be written down and held, not a
    technical property of the board.
11. **Does the Birth-Byte plate have physical room** for the CE mark, the
    manufacturer name, a postal address, the serial, and the electronic address?
    Layout task on `brand/kybos-birthbyte.svg` (§7).
12. **Rewrite `enclosure/SPEC.md` §8.1 and the README safety note** once the cell
    is user-fitted and the BQ29700 is on the board (§4.2). Both currently say the
    opposite of what this document proposes.
