# EU Compliance — Kybos QREG-2000

**Status:** research-grade analysis, current at **2026-08-25**. Not legal advice. Every load-bearing claim is quoted verbatim with its source in §8 so a Spanish compliance lawyer or test house can verify it quickly and cheaply.

> **This document supersedes `archive/docs/QREG-2000-USB.md` for all compliance purposes.** That file is retained for its reasoning and its citations, which remain good; but it was written for a radio-free USB-only build and several of its conclusions — most importantly §3.3 on RED Article 3(3) — are wrong for rev B. Where the two disagree, this document governs.

Confidence markers are used throughout:

- **[VERIFIED]** — quoted from primary legal text or an official authority document
- **[DEFENSIBLE]** — correct on the standard reading, but resting on an interpretation someone could contest, or on a source not read verbatim
- **[SECONDARY]** — from a practitioner, consultant or vendor source, not primary law
- **[UNVERIFIED]** — could not be confirmed; flagged for follow-up

---

## 1. Scope and product description

### 1.1 What the QREG-2000 is, as a regulator would classify it

A pocket-sized, mains-isolated electronic instrument. Two zener diodes (MMSZ5240B) reverse-biased into avalanche from a 19.87 V rail generate physical noise; two band-pass amplifier stages and an LM393 comparator pair digitise it; firmware XORs the two channels, applies Von Neumann debiasing and a light xorshift whitening, and streams ~25 kbit/s over **USB-C CDC** or **Bluetooth Low Energy**. An **ESP32-C6-MINI-1** module provides the MCU and the radio. A **7-stage Dickson charge pump** (8 × 1N4148W, 7 × 68 pF C0G, clocked at 648.15 kHz by an MCPWM complementary pair) generates the avalanche rail. *(Corrected 2026-08-27: this sentence described a **TPS61040 boost converter** producing 18 V. That circuit — U5, L1, D4, R28–R30, C18 — was deleted on 2026-08-27 and replaced by the charge pump, which puts no inductor and no switching magnetic near-field on the board. A conformity file that describes a circuit the product does not contain is worse than one with a wrong number in it.)* Power is 5 V from USB-C, or a **single-cell LiPo which we do not supply**.

**Declared operating range: 0 °C to +40 °C ambient** (owner decision, 2026-08-27). This is a **product claim with regulatory weight**, not a note: RED Art. 3(1)(a) safety and the GPSR Chapter II risk assessment are both assessed against the declared conditions of use, and it must appear on the datasheet and in the user manual as well as here. **Three components depend on it directly** — the `S-8240A` protector (`U9`), the reverse-polarity clamp, and **`U2`, the `LM393DR` comparator pair, whose rated minimum is *exactly* 0 °C** — and §4.3 records what breaks first, and at what temperature, if it is ever widened.

**Rev B configuration, which this document is written against:**

| Attribute | Rev B |
|---|---|
| Radio | **BLE (and Wi-Fi/Thread/Zigbee silicon present)** via ESP32-C6-MINI-1 |
| Wired interface | USB-C, CDC |
| Lithium cell | **Not supplied.** JST-PH 2.0 socket (`J3`) fitted; user sources and fits their own |
| Input voltage | 5 V USB / ~3.7 V cell — well below every LVD threshold |
| Manufacture | EU (PCBA + enclosure), Spain |
| Seller of record | Us, established in Spain |
| Channel | Lectronz marketplace, shipping from Spain |
| Retail | ~€150–250 |
| Volume | Tens to low hundreds of units per year |

**Regulatory classification:** *radio equipment* under RED Art. 2(1)(1), and simultaneously *electrical and electronic equipment* (EEE) under WEEE, an *article* under REACH, a *product with digital elements* under the CRA, and a *product* under GPSR and the Product Liability Directive. It is a **consumer-reachable product** — see §1.4.

### 1.2 The regimes that apply, and the ones that do not

| Instrument | Applies? | Route / reason |
|---|---|---|
| **RED 2014/53/EU** | **Yes** | The BLE transmitter. Carries Art. 3(1)(a) safety, Art. 3(1)(b) EMC and Art. 3(2) spectrum. Self-declaration under Annex II available. See §3.1 |
| **RED Art. 3(3)(d)(e)(f)** via Del. Reg. (EU) 2022/30 | **Yes — (d) only** | Live since **1 Aug 2025**. EN 18031-1. **See §3.11 — this is the section that supersedes `QREG-2000-USB.md` §3.3** |
| **EMC Directive 2014/30/EU** | **No — superseded** | EMC Art. 2(2)(a) excludes equipment covered by RED. EMC requirements reach us **through RED Art. 3(1)(b)**, not the EMC Directive. **[DEFENSIBLE]** |
| **LVD 2014/35/EU** | **No — superseded** | RED Art. 1(4). But the LVD safety *objectives* apply through RED Art. 3(1)(a) **with no voltage limit**, so the 5 V escape does not help. **[VERIFIED]** |
| **RoHS 2011/65/EU** | **Yes** | EN IEC 63000:2018 documentation file, Module A internal production control |
| **REACH / SCIP** | **Yes** | SVHC screening per component article; ECHA notification; no fee |
| **WEEE 2012/19/EU** + RD 110/2015 | **Yes** | Producer registration **per destination member state** |
| **PPWR (EU) 2025/40** + RD 1055/2022 | **Yes** | Applicable since **12 Aug 2026**. Registration per destination member state |
| **Battery Reg. (EU) 2023/1542** | **No** | No battery placed on the market. Load-bearing — see §3.7 |
| **UN 38.3 / ADR SP 188** | **No** | No lithium cell in the parcel. Ships as ordinary post |
| **GPSR (EU) 2023/988** | **Partially** | Chapter II + Arts. 19–21 only. Arts. 9 and 16 disapplied — see §3.8 |
| **CRA (EU) 2024/2847** | **Yes** | Art. 14 reporting from **11 Sep 2026**; Annex I + CE from **11 Dec 2027** |
| **PLD (EU) 2024/2853** | **Yes, from 9 Dec 2026** | Liability regime, not a conformity route |
| **VAT Directive 2006/112** | **Yes** | Entirely ours — see §3.9 |

### 1.3 The decision that dominates everything: keep the radio or not

**The radio is the single most expensive component in this product, and its cost is regulatory rather than material.**

Dropping the RF silicon from the BOM — not merely disabling it in firmware — removes RED, removes EN 18031, restores the LVD exemption, and drops the conformity route to **EMC Directive Module A + RoHS**: two directives, one Declaration of Conformity, no notified body, and a realistic bill of **€1,000–3,000** in pre-compliance chamber time.

Keeping the radio costs a realistic **€5,000–12,000**, and up to €25,000 if the design needs remediation.

**Firmware-disabling the radio does not work.** The RED Guide §1.6.3.9 treats as radio equipment both RF modules and "components that have an embedded RF Module", and integrated circuits "if they have the capacity to receive or transmit (radio) signals once they are integrated". Footnote 21 extends this to integrated circuits "that need to be completed only with an accessory, e.g. an antenna **or software**". RED Art. 17(1) requires conformity assessment "in all possible configurations". **A market surveillance authority has a clean textual hook and the argument would probably lose.** **[DEFENSIBLE — strong]**

**If the decision is ever revisited, the RF part must come off the BOM.** This document assumes it stays on, and prices accordingly. A boxed note appears in each section where dropping the radio changes the answer.

### 1.4 One framing to reject

Lectronz's terms assert that products on the platform are "intended exclusively for professional users… not intended for general consumer use" and "may… **Not be certified (e.g., CE marking)**". **We must not adopt this framing.** CE obligations attach to *placing on the market*, not to who buys; GPSR scope turns on whether a product is intended for or likely to be used by consumers; and Lectronz's own terms simultaneously grant the 14-day consumer right of withdrawal. A €150–250 pocket device with a die-roll button, sold to anyone with a card, is consumer-reachable on its face.

Adopting the platform's framing would buy nothing and would directly contradict the GPSR Chapter II risk assessment in §4. **Our copy stays consistent: a CE-marked, risk-assessed, properly-identified consumer-reachable instrument.** On this marketplace that is a differentiator, not a burden.

---

## 2. What Lectronz does and does not discharge

**Lectronz (OMZLO IKE, Greece) is a storefront with a good VAT calculator and a Stripe integration. For an EU-established seller it discharges no regulatory obligation whatsoever.**

| Obligation | Lectronz | Us |
|---|---|---|
| **EU VAT collection & remittance** | Applies a rate table **we enter per country**. Never deemed supplier for us — VAT Directive Art. 14a(2) requires the underlying supplier to be *not established in the Community*, and we are established in Spain | **All of it.** Registration, collection, declaration, remittance |
| **IOSS** | Offered — **to non-EU sellers only**. Irrelevant to us; we ship intra-EU from Spain | n/a |
| **UK VAT** | "Lectronz does not manage VAT for the UK" | Ours, or don't ship to the UK |
| **DAC7 reporting** | **Yes** — reports our identity, TIN and income to the Greek authority, exchanged to AEAT | Supply TIN/VAT. Our income is visible to AEAT automatically |
| **Invoicing** | **Yes** — customer and supplier PDF invoices, plus CSV order export | Retention, and building an OSS return from the export |
| **OSS return generation** | **No documented report** **[UNVERIFIED — behind seller login]** | Derive from CSV export |
| **GPSR Art. 19 listing fields** | **None.** No GPSR content anywhere on the site, no announcement at any date, no fields on live listings — I inspected several EU-seller listings and store pages: trade name and city only, no postal address, no electronic address, no warnings | **Ours.** Put the Art. 19 block in the listing body by hand |
| **CE / DoC evidence** | **Requires and stores nothing** | All of it |
| **WEEE / packaging / battery EPR** | **Nothing.** Zero mentions in terms, FAQ or tax pages | All of it, per destination country |
| **PPWR Art. 45(4) registration check** | **Legally required to check, does not** | Our registration remains our duty |
| **Restricted products** | **No prohibited-items list exists.** No radio/RF, battery or lithium policy | Our own gating |
| **Shipping labels / customs documents** | **No.** Data fields yes (10-digit HS code, ISO country of origin, weights, API); document generation no | Buy postage, produce CN22/CN23 |
| **Per-product country restriction** | **Yes — and this is the one feature that matters strategically.** Implemented April 2024, in the shipping tab | Configure it. See §5 |
| **Consumer 14-day withdrawal** | Runs the refund tool; sellers cannot refuse | Honour it. Stripe fees are non-recoverable on refunds |

### 2.1 Fees — corrected figures

The `/pages/sell` page is stale and understates processing fees. The binding text is the T&Cs:

> "Our commission is calculated based on the product's price **excluding taxes**, plus the shipping cost."
> "For European businesses, fees start at **1.5% + €0.25 for European cards and reach 3.25% + €0.25 for non-European cards**."

**All-in for us: ~6.5% + €0.25 on an EU-card sale; up to ~8.25% + €0.25 on a non-EU card.** No listing fee, no subscription. Commission waived on the first five orders. Stripe only, no PayPal; daily payouts by default. All purchases settle in **EUR** at the daily ECB rate. On refunds, "**Payment fees are not recoverable**… We will refund our commission to the seller, however." As a Spanish VAT-registered business the 5% fee is a reverse-charge B2B service — 5% net, no Greek VAT.

### 2.2 The one thing worth asking Lectronz for

**PPWR Art. 45(4)**, final subparagraph, permits packaging producer obligations to "be met by the provider of the online platform, on behalf of the producer" **on the basis of a written mandate**. **[VERIFIED]**

Lectronz's founder has already proposed exactly this himself, in his article of **24 August 2026**: *"Allow marketplaces to represent and manage micro-enterprises collectively as if it were a single producer… For Lectronz, this would have a non-trivial impact in terms of cost and administrative work, but **it might be achievable under the right conditions**."*

**Email him.** He is a responsive solo founder — 79 public issues, several closed same-day. If a mandate scheme materialises, EU-wide selling becomes economically viable for us; if it does not, §5's geo-restriction is the answer. This is the highest-leverage single action in this document.

### 2.3 Platform risk

Lectronz is a **one-person business** (Alain Pannetrat) that "generates roughly the equivalent of **one modest salary**", running ~229 stores and ~1,600 products, that absorbed the 2026 Tindie exodus (129 stores, 956 orders, 0% downtime) and that has publicly stated the EPR rules "could also make Lectronz itself unviable". It is nonetheless the best of the three options — Tindie has **no VAT tooling at all** and had seller payouts broken for ~2.5 months in 2026 after its acquisition by EETree LLC; Crowd Supply routes all fulfilment through Portland, Oregon, which for a Spanish manufacturer means EU manufacture → export to the US → re-import each unit, at ~16% plus per-item fees and US export-control classification.

**Mitigation: keep our customer list and product data exported. The API and CSV export make this trivial. Do not build the business so that Lectronz's disappearance ends it.**

---

## 3. Obligation by obligation

### 3.1 RED 2014/53/EU — applies; self-declarable; the largest single cost

**The module does not do this for us.** The ESP32-C6-MINI-1 carries its own RED assessment, and we reuse its **EN 300 328** spectrum data. We cannot reuse its EMC or its safety. **REDCA TGN 01 §5.1** states the principle bluntly: **"CE + CE ≠ CE"**. **[VERIFIED]** The full scope of what module inheritance does and does not buy is set out in **§3.11.6**.

**And we are in the unfavourable case for re-testing.** **ETSI EG 203 367 cl. 5.1.1.3** requires re-assessment against Art. 3.1(b) "if during normal operation … the constituent radio product and the constituent non-radio product **operate at the same time**". Our avalanche front end streams over BLE by definition — they always operate simultaneously. **Full EMC re-assessment on the finished product, in its enclosure, with the boost converter running.** Cl. 5.1.1.2 adds that even in the favourable case, "Assessment of the non-radio function of the combined equipment … would still need to be carried out." **[VERIFIED]**

This is the right technical call anyway: a 100 kHz avalanche front end sharing rails with a 648 kHz charge pump, a 2 MHz LM2775 and a 2.4 GHz transmitter is precisely the design that needs measuring rather than assuming. *(Updated 2026-08-27: previously said "a TPS61040 boost converter". The boost is gone; the argument is unchanged and if anything stronger, because there are now two switchers on the board rather than one.)*

**What we must produce:**

| Item | Standard | Notes |
|---|---|---|
| Art. 3(1)(a) safety | EN IEC 62368-1:2020+A11 | LVD objectives, **no voltage limit** (RED Art. 1(4)) |
| Art. 3(1)(a) RF exposure | **EN 62311 / EN 50665** | See the 20 cm issue below |
| Art. 3(1)(b) EMC | EN 301 489-1 + EN 301 489-17 | **Verify current OJ citation status before relying on presumption of conformity** **[UNVERIFIED]** |
| Art. 3(2) spectrum | EN 300 328 | Reuse module data — conditionally, see §3.11.6 |
| Art. 3(3)(d) | **EN 18031-1** | See §3.11 |

**The 20 cm trap.** Espressif's module certificate (Sporton **SN23C0148 Rev. A**, NB 2907, 28 Sep 2023) carries Note 1: *"The transmitter antennas must be installed to provide a **separation distance of at least 20cm from all persons**."* A USB-tethered desk instrument with a button you press is used well inside 20 cm. **Do the EN 62311 / EN 50665 low-power exclusion calculation** — at the declared **18.46 dBm EIRP** it normally passes on paper, at €0 — rather than inheriting a manual statement our intended use contradicts. **[VERIFIED — certificate text]**

**Cell-to-antenna clearance is DECLARED, NOT MEASURED, and it belongs in the
RED file as such.** The enclosure holds the user's lithium cell **20.61 mm**
from the radiator quad (`enclosure/SPEC.md` §6.4a). The declared rule is
**15 mm**, which is Espressif's module integration keep-out — the achieved
figure is above it because the 2026-08-28 bay re-layout took the extra
distance for free rather than paying for it.

**None of that is evidence.** A keep-out written for a module integration is
about the board and its immediate surroundings; the thing being held back
here is a **substantial conductive mass a few millimetres from a 2.4 GHz
radiator**, and whether 15 mm is adequate against a cell is a detuning
question only a **radiated measurement** answers. That measurement is
required anyway — §3.1 above establishes that EMC and spectrum must be
re-assessed **on the finished product, in its enclosure**, because the
avalanche front end and the radio operate simultaneously.

So the file records: **cell-to-antenna clearance declared at 15 mm minimum,
achieved 20.61 mm, PENDING CONFIRMATION BY RADIATED MEASUREMENT.** If the
measurement shows detuning, the cell moves on evidence. **[DECLARED —
pending test]**

> Retired at the same time: the **17.6 mm** figure that circulated in
> `REV-B-BRIEF.md` and `REVB-INTERFACE.md` as though it were a requirement.
> It is what rev A happened to achieve, quoted once and inherited ever after.
> Nothing derives it, and a conformity file must not carry a number whose
> provenance is an accident. The rule is 15 mm and the form is a **radius
> from the radiator quad**, not a board latitude — the latitude form was
> additionally unsound, reading 16.58 mm at x ≈ 88.

**Declared radio parameters for the Art. 10(8) documentation — enabled modes only:** BLE 2400–2483.5 MHz @ **18.46 dBm EIRP**. (The module also supports Wi-Fi 2.4 GHz @ 19.81 dBm, Zigbee @ 10.40 dBm, Thread @ 10.29 dBm — declare only what we enable, and make sure firmware genuinely disables the rest.)

**CE mark size:** RED Guide §2.6(f) — *"If the radio equipment is subject to other pieces of EU legislation which do not allow the CE marking to be smaller than 5 mm, then the possibility of using a smaller CE mark cannot be used by the manufacturer (**e.g. RoHS**)."* **Use a ≥5 mm CE mark.** Check the Birth Byte serial plate has room. **[VERIFIED]**

**Cost: €5,000–12,000 realistic, €25,000 worst case. Timing: complete before first sale, no exceptions. Lead time months, not weeks.**

> **If the radio is dropped:** RED, EN 18031 and the RF-exposure work all disappear. EMC returns as the EMC Directive with Module A self-declaration against **EN 55032:2015/A11:2020** and **EN 55035:2017/A11:2020** (cite the A11 amendments explicitly; **EN IEC 55032:2022 and EN IEC 55035:2025 are not OJ-cited and confer no presumption of conformity**). Cost falls to €1,000–3,000. Do **not** reach for EN 61326-1 — it is not in the EMC harmonised list; multimedia equipment under EN 55032/55035 is the only harmonised route for a USB data-acquisition device.

### 3.2 EMC — via RED, not the EMC Directive

For rev B, EMC obligations arrive through **RED Art. 3(1)(b)** and are assessed under EN 301 489-1/-17 as part of the RED campaign above. The EMC Directive 2014/30/EU does not separately apply (its Art. 2(2)(a) excludes equipment covered by RED). **[DEFENSIBLE]**

**Regardless of route, self-assessment is not "no testing".** The manufacturer must hold an actual EMC assessment covering all possible configurations, with an adequate analysis and assessment of risk in the technical documentation. **Book one pre-compliance chamber day (~€700–1,500) before the formal campaign** — on this board it is the highest-return euro in the entire budget, because finding a problem in the formal campaign costs a re-test.

**Do not rely on the R&D exclusion.** EMC Art. 2(2)(e) excludes "custom built evaluation kits destined for professionals to be used solely at research and development facilities". Both "custom built" and "solely" fail for a catalogue product on a webshop.

### 3.3 RoHS 2011/65/EU — applies

EN IEC 63000:2018 documentation file, Module A internal production control per Art. 7(b). It is the only harmonised standard under RoHS, cited by Commission Implementing Decision (EU) 2020/659 which withdrew EN 50581:2012.

**Caveat: the supplier-declaration evidence route lives inside EN IEC 63000 itself**, a paywalled CENELEC document. **Buy it (~CHF 100 via CENELEC or AENOR) before writing that sentence into a technical file.** The standard applies a risk-based approach — a bare supplier statement is weak evidence for a high-risk part, and evidence depth is expected to scale with risk. **[DEFENSIBLE — standard unread]**

**Cost: ~€100 one-time + supplier declaration collection. Before first sale.**

### 3.4 REACH / SCIP — applies, no fee, unbounded effort

REACH Art. 33(1) requires any supplier of an article containing an SVHC above 0.1% w/w to pass on sufficient information for safe use, at minimum the substance name; Art. 33(2) adds a consumer-on-request duty, free of charge, within 45 days. SCIP notification's legal basis is the Waste Framework Directive Art. 9(1)(i), reaching us through Spanish transposition in **Ley 7/2022 art. 20** — cite the Spanish law, not the WFD directly.

**The electronics trap: the 0.1% threshold is assessed per component article, not per product** — CJEU C-106/14, "once an article, always an article". A connector housing, a cable jacket or a solder mask can carry an SVHC above 0.1% *of that part* while being negligible against total product mass. **No SME exemption, no de minimis.**

**This is why the sourcing decision matters.** Mouser, Farnell, TME and RS supply RoHS certificates and often full REACH/SVHC declarations per line item; LCSC generics mostly do not. Our production BOM (`production/qreg_bom.csv`) is currently entirely LCSC-numbered because it is a JLCPCB assembly package. **A sellable BOM needs to be a second, parallel, distributor-numbered BOM with declarations on file, and the fab package generator needs to emit both.** That is unbudgeted engineering work and it should be named as such. Distributor paperwork is the only thing that bounds an otherwise unbounded obligation.

**Cost: €0 in fees. Real engineering time. Before first sale, and re-checked on every BOM change.**

### 3.5 WEEE / RAEE — applies, per destination member state, and this is a cost driver

**The structural rule.** WEEE Art. 16(1)–(2) requires each member state to keep a producer register "including producers supplying EEE by means of distance communication", and each producer to register in it. **Art. 17(2)** lets a distance seller appoint an authorised representative in the destination state instead. **There is no EU-wide registration and no meaningful de minimis in any member state.** A single unit shipped to Germany triggers the obligation there.

**And Spain enforces this against us at home.** RD 110/2015 **art. 3(j)** transposes Art. 17(2) as a duty binding *us*: a producer "establecido en España [que] venda AEE en otro estado miembro … **nombrará a un representante autorizado** en dicho estado miembro … mediante **apoderamiento por escrito**." Germany mirrors it in ElektroG § 8(5). **[VERIFIED]**

→ This closes the "who would ever find out" gap. It is not only the German or French regulator who can act; it is MINTUR's and the AEAT's business too.

**Spain, what we must do:**

1. **Join a RAEE SCRAP first.** MINTUR's official guide (rev. 07/2024): *"**Para que tu empresa pueda inscribirse en el RII-AEE, previamente se deberá haber implantado un Sistema de Responsabilidad Ampliada del Productor.**"* RD 110/2015 art. 38(2) requires collection and financing duties to be met "a través de los sistemas de responsabilidad ampliada". **No small-producer exemption.** An individual scheme (SIRAP) is legally available and impractical at our volume. Candidates: Ecolec, Ecotic, ERP España. **[VERIFIED]**
2. **Then register in RII-AEE** — RD 110/2015 art. 8, "sección de AEE del Registro Integrado Industrial". *(RII-AEE is working shorthand, not the register's legal name.)*
3. **Quarterly electronic reporting** — art. 8(4), Anexo VI ap. 2. This is a permanent administrative load.
4. **Display the registration number on the Lectronz product page.** Art. 9 is explicit for distance sales: *"en el caso de ventas a distancia … **tanto en la página o instrumento que dé soporte a la venta a distancia**, como en la factura emitida al usuario."* **[VERIFIED]** — not just invoices. This goes in the listing text alongside the GPSR block.

**Costs [VERIFIED where marked]:**

| | |
|---|---|
| RII-AEE registration | Apparently free; **any *tasa* unconfirmed** **[UNVERIFIED]** |
| Spanish RAEE SCRAP | **None publish tariffs — must request quotes from Ecolec/Ecotic directly.** The largest unpriced item in this document **[UNVERIFIED]** |
| Germany, Stiftung EAR | **4 × €32.80 = €131.20/yr recurring**, plus €50.60 one-off Bevollmächtigtenbestätigung. Worked B2C example for 5 device types: **€47.50 one-off + €150.20/yr in authority fees alone** **[VERIFIED]** |
| France, Ecologic | cat. 6 eco-fee €0.04/unit for a 0.05–0.2 kg device, **but "LE MINIMUM ANNUEL DE FACTURATION EST DE 200 € HT"**. Non-removable-battery penalty **+€0.79/unit** — another argument for the absent cell **[VERIFIED]** |
| Per-country authorised representative | €170/yr (DE), from €300/yr (AT); bundled multi-country packages ~€299/country/yr **[SECONDARY]** |

**Realistic all-in: €200–600/yr for Spain; €250–500/yr for each additional country.** Fixed, volume-independent.

### 3.6 Packaging / PPWR — applies, per destination member state, with two reliefs worth having

**PPWR (EU) 2025/40 has applied since 12 August 2026** (Art. 71), repealing Directive 94/62/EC. Art. 3(1)(15)(d) makes us a producer in every destination member state; Art. 44(2) requires registration there; Art. 45(3) requires an EPR authorised representative there.

**Relief 1 — the micro-enterprise manufacturer shift, Art. 15(12) [VERIFIED]:**

> "Where the natural or legal person that has the packaging designed or manufactured under its own name or trademark **falls within the definition of micro-enterprise** … and the natural or legal person that supplies the packaging … **is located in the Union, the natural or legal person that supplies the packaging shall be considered to be the manufacturer** for the purposes of this Article."

If we are a micro-enterprise (<10 staff, ≤€2m turnover) and buy **stock boxes from an EU supplier**, the PPWR *manufacturer* duties — conformity assessment, technical documentation, Arts. 5–12 sustainability and labelling — sit on the box supplier. The *producer*/EPR duties (Arts. 44/45) still sit on us.

→ **Buy stock EU-made boxes. Never bespoke-branded boxes from outside the EU.** This is a purchasing decision that removes a compliance workstream for free.

**Relief 2 — Spain, the courier owns the outer carton. RD 1055/2022 art. 17.5 [VERIFIED]:**

> "Para los envases de transporte empleados en la venta a distancia facilitados por las empresas de mensajería o paquetería, **serán estas empresas las que, en nombre de los productores de producto, cumplan con las obligaciones financieras y de información**"

**The outer shipping carton is Correos'/the courier's EPR problem. Only our product box is ours.**

**Also available:** Art. 29(13) exempts micro-enterprises under **1,000 kg/member state** from re-use targets; Art. 44(8) gives a reduced reporting dataset below **10 tonnes/year** per member state. We are trivially under both.

**Spain, what we must do — same sequencing trap as WEEE.** RD 1055/2022 **art. 15.2**: *"se deberá aportar **en el momento de la inscripción, un certificado de pertenencia a un sistema individual o colectivo** de responsabilidad ampliada del productor."* **Join the scheme first, register second.** Art. 15.3: the registration number *"**deberá figurar en las facturas**"*. Art. 16.1's 15-tonne figure is **simplified reporting, not an exemption** — we still register and still pay; deadline 31 March. **The 50,000 kg figure applies only to *envases comerciales e industriales* and is a shift of who registers, not a threshold. For household packaging there is no de minimis at all.** **[VERIFIED]**

Ecoembes is the dominant collective scheme but this is a **market fact, not a statutory designation** — Ecotic Envases, Cartón Circular and Procircular are authorised alternatives with published 2026 tariffs. Shop them.

**Cost, Spain:** Ecoembes has **no adhesion fee**; punto verde 2026 papel/cartón **0.041 €/kg**. At 300 boxes × 0.4 kg = 120 kg → **≈ €5/year**. **[SECONDARY]** The material contribution is trivial; the administration is the cost.

**Packaging design decisions with deadlines [VERIFIED]:**

- **PPWR Art. 67(5), from 12 Feb 2029** adds to the prohibited list: *"**Chips of polystyrene and other plastics** that are used to protect packed goods during transport and handling"*. **Specify die-cut moulded pulp or corrugated now.** Foam void-fill is a dead end.
- **≤50% empty-space ratio for e-commerce packaging from 1 Jan 2030** (Art. 24(1)).
- **Harmonised sorting label from 12 Aug 2028** (Art. 12(1)). **Not operative yet** — the implementing act was due by 12 Aug 2026 and labelling phases in later. Do not write "full label compliance due now" into anything.
- **France's Triman / Info-tri is mandatory today** (décret 2021-835). A real artwork change, and a reason to settle the France question before printing.

Plain single-material corrugated card, printed not labelled, no plastic, is the right answer and gets easier as PPWR's recyclability grades bite.

### 3.7 Batteries — not engaged, and the posture is load-bearing

**Because we ship no cell, none of the following attaches:**

- **Battery Regulation (EU) 2023/1542.** Producer duties attach to placing a **battery** on the market or putting one into service (Art. 3(2), Art. 3(4)). "Producer" under **Art. 3(47)** has four limbs, and **every one** requires supplying, reselling, importing or distance-selling *batteries* — "including those incorporated in appliances". Ship no cell and none is met, so **Art. 55** (producer register) and **Art. 56** (EPR) do not attach. **[VERIFIED]**
- **Art. 11(1) removability** binds persons who place on the market "products **incorporating** portable batteries". **An empty socket is not an incorporated battery** — Art. 11 is not engaged, nor Art. 11(7)'s five-year spare-part duty. (Art. 11 applies from **18 Feb 2027**, Art. 96(2)(a).) **[VERIFIED]**
- **UN 38.3 / ADR SP 188.** Directive 2008/68/EC applies the ADR conditions to transport of dangerous goods. SP 188 and the UN Manual of Tests and Criteria Part III §38.3 are triggered by the Class 9 lithium entries **UN 3090/3091/3480/3481**. **A parcel with no lithium cell contains none of those** — ordinary post, EU-wide, no carrier dangerous-goods account, no state-of-charge limit, no lithium handling mark. One of the largest practical savings in the whole exercise. **[VERIFIED in substance; SP 188 not read verbatim — read the ADR 2025 text before quoting it to a regulator]**

**This is "settled" — the cleanest conclusion in this document. It is also fragile, and three things in the repository currently threaten it:**

1. **`README.md` states, under "## Safety": "Contains a rechargeable lithium cell."** This is a direct assertion that we place a battery on the market, in the public repository, in text that has a way of becoming shop-page text. **Rewrite before the listing goes up.**
2. **`archive/docs/battery-rfq.md` and `archive/docs/battery-jauch-enquiry.md`** are live RFQs to Enix Power Solutions (Gavà), Jauch and Honcell for a custom pack, "for a battery-powered scientific instrument assembled in the EU and sold within the EU". **If these are still live, the no-cell decision has not actually been made.** Kill them or mark them superseded.
3. **`enclosure/SPEC.md` §8.1 states "the battery is internal and non-user-serviceable".** If the user fits the cell, the case is by definition user-openable. False as written, and it undercuts §4.

**What would pull the regime back in:** any cell in any box we ship — bundled by us, offered as a "starter kit", or added by a reseller. Then: battery producer registration and EPR **per destination country**, Art. 11 removability, a battery DoC, and lithium transport rules.

**A counter-intuitive point if commercial pressure ever forces the issue: a cell sold as a standalone accessory is *harder* to ship than a bundled one.** A loose cell is **UN 3480** (PI 965 — state-of-charge limits, Class 9 label, shipper training, air-cargo restrictions); a cell **packed with** equipment is **UN 3481** (PI 966/967), materially lighter. [SECONDARY] Correos accepts UN 3481 in-equipment under PI 967 at max 4 cells ≤20 Wh per parcel — but **publishes a destination list where battery items are refused outright, and Germany is on it**. Bare cells are effectively not a Correos product. **Bundling is the less-bad option; both destroy the Battery Regulation position.**

**One design point that survives regardless:** ADR SP 188(e) requires equipment with an installed cell to have "an effective means of preventing accidental activation". **A board that boots the instant a cell is attached should have a power switch** — relevant even for the no-cell build, because a user *will* fit a cell.

### 3.8 GPSR (EU) 2023/988 — applies more narrowly than the usual advice, and in two specific places

**The structural finding, which most published guidance gets wrong for products like ours.** Art. 2(1) provides that for products subject to Union harmonisation legislation:

> "(a) Chapter II does not apply insofar as the risks or categories of risks covered by Union harmonisation legislation are concerned; (b) **Chapter III, Section 1**, Chapters V and VII and Chapters IX to XI do not apply."

Article placement, verified:

| Article | Chapter/Section | Applies to us? |
|---|---|---|
| Art. 9 (manufacturer obligations: risk analysis, technical file, complaints register) | Ch. III **Section 1** | **No — disapplied** |
| Art. 16 (responsible person in the Union) | Ch. III **Section 1** | **No — disapplied** |
| **Art. 19 (distance sales listing information)** | Ch. III **Section 2** | **YES** |
| **Art. 20 (accident reporting)** | Ch. III **Section 2** | **YES** |
| Art. 21 (information in electronic format) | Ch. III **Section 2** | **YES** |
| Chapter II (Arts. 5–8, general safety) | Ch. II | **Partially** — only for risks not covered by RED/RoHS. **This is where §4 lives.** |

**Two practical consequences.**

**(a) We need no EU responsible person, authorised representative, or paid third-party service.** Art. 19(b) requires responsible-person details only "**where the manufacturer is not established in the Union**". We are established in Spain and are therefore our own economic operator for **Regulation (EU) 2019/1020 Art. 4** purposes. **This is the one regime where EU establishment saves us outright** — non-EU sellers pay €300–1,500/yr for this.

**(b) Art. 19 must be satisfied by us, by hand, in the listing body.** The offer must "clearly and visibly indicate at least": (a) name, registered trade name or trade mark of the manufacturer **and the postal and electronic address** at which they can be contacted; (b) [n/a to us]; (c) information identifying the product, **including a picture of it**, its type and any other identifier; (d) any warning or safety information, in a language easily understood by consumers.

**Lectronz provides no fields for this.** GPSR **Art. 22(9)** obliges online marketplaces to "design and organise their online interface in a way that enables traders offering the product to provide" the Art. 19 information, and Art. 22(10) to collect a trader self-certification. I inspected live EU-seller listings and store pages: **trade name and city/country only — no postal address, no electronic address, no warnings, no CE statement.** That is Lectronz's exposure under Art. 22, and it does not excuse ours under Art. 19. **[VERIFIED — direct inspection]**

**The block to paste into the listing, in Spanish and English:**

```
Fabricante / Manufacturer: [legal name]
Dirección postal / Postal address: [full street address], [city], España
Correo electrónico / Email: [a monitored address]
Producto / Product: Kybos QREG-2000, tipo [model], nº de serie KYB-2000-NNNNN
Nº registro RII-AEE: [number]        (RD 110/2015 art. 9)
Nº registro de envases: [number]     (RD 1055/2022 art. 15.3)
Marcado CE. Declaración UE de conformidad disponible en: [URL]
Advertencias de seguridad: [see §4.5]
```

**Art. 20 — accident reporting.** If we learn of an accident causing death or serious adverse health effects, we must notify the competent authority of the member state where it occurred "**without undue delay**" via the **Safety Business Gateway**, giving product type, identification number and circumstances. **Register a Safety Business Gateway account before first sale** — it takes minutes and we do not want to be doing it during an incident.

**Language.** Art. 9(7)'s formula — instructions and safety information "in a language which can be easily understood by consumers, **as determined by the Member State** in which the product is made available" — is the right one to write in the file even though Art. 9 is disapplied, because Art. 19(d) imports the same substance. **Spain designates Spanish.** Each additional country adds a translated instruction set. The carve-out for products usable safely without instructions **plainly does not apply to a product a user fits a lithium cell into.**

**Drafting discipline for the technical file: cite RED Arts. 10–11, RoHS Art. 7, GPSR Chapter II and GPSR Art. 19 as the basis — never GPSR Art. 9 or Art. 16.** Citing a disapplied article is the kind of error that makes an assessor doubt everything else in the file. Do all the Art. 9 *things* anyway — risk analysis, technical documentation, type/batch/serial marking, name and addresses, Spanish instructions, a complaints register — because they are excellent evidence of Chapter II compliance and most are separately required by RED and RoHS.

### 3.9 VAT / OSS — entirely ours

**Lectronz cannot be our deemed supplier as a matter of law.** VAT Directive **Art. 14a** makes an electronic interface a deemed supplier only for (1) imports ≤€150 from third countries, or (2) supplies within the Community **by a taxable person not established within the Community**. We are established in Spain and ship from Spain — neither limb is met. Lectronz's own tax page agrees: **"The seller is responsible for collecting and declaring taxes/VAT in both approaches."** **[VERIFIED]**

| Situation | What we do |
|---|---|
| **Below €10,000/yr pan-EU B2C** | VAT Directive **Art. 59c**: place of supply stays Spain. Charge Spanish 21% IVA to every EU consumer; declare on **modelo 303**. No OSS, no foreign registration. Configure Lectronz to home-country rate. |
| **Above €10,000/yr pan-EU B2C** | Destination VAT on every sale. Register for OSS in Spain: **modelo 035** (effective from the first day of the following calendar quarter — **file early**), then quarterly **modelo 369**. Still no foreign VAT registrations. |
| **Intra-EU B2B** | 0% reverse charge with a valid VAT ID in another member state. Lectronz validates VAT IDs at checkout (Taxes tab). Declare on **modelo 349**. |
| **UK** | Lectronz does not handle it. Below £135 the UK expects the overseas seller to be UK-VAT-registered. At our volume: **don't ship to the UK at launch**, or ship DDU and let the buyer pay on import. |
| **US** | State-level rates configurable; economic-nexus thresholds unreachable at our volume. Lectronz has a per-shipping-rate tariff feature. |

**An operational cost I want named:** Lectronz **does not auto-maintain EU VAT rates for EU-established sellers.** Rates are **seller-entered per country**; the platform applies whatever table we configure against the shipping address. Automatic rate application happens only in the IOSS case, which is not ours. **Above the threshold we hand-maintain up to 27 rates and keep them current.** This is a recurring admin task, and an independent argument for a short country list.

**No OSS return report was found** — the CSV order export carries country, rate, net, VAT, fees and payout per order, so one can be derived. **[UNVERIFIED — behind seller login]**

**The SME scheme is not available to us.** Council Directive (EU) **2020/285** would let a small Spanish business sell VAT-exempt cross-border under an "EX" number. **Spain has not transposed it** and was **referred to the CJEU in March 2026** with a request for financial penalties. Spain is the only member state that has not implemented it. The Commission's SME portal page for Spain reads as though the scheme were available — treat it as aspirational. Additionally, **Lectronz has no field for an EX number and no way to express "0% because SME"** distinctly from "0% because hobbyist". Even if Spain legislates during 2026, the tooling gap remains.

**DAC7** (Council Directive (EU) 2021/514): Lectronz must report our identity, TIN and income to the Greek authority, exchanged to the AEAT, by 31 January each year. Sellers under **30 transactions AND €2,000/year** are excluded. Our Lectronz income will be visible to the AEAT automatically.

### 3.10 CRA and PLD — dated obligations, not conformity routes

**Cyber Resilience Act (EU) 2024/2847.** **Art. 14 reporting obligations begin 11 September 2026 — seventeen days from now.** Annex I requirements and CE coverage from **11 December 2027**. The CRA covers products with digital elements **regardless of the internet-connection test**, so it captures the QREG-2000 even on the narrowest RED-scoping reading. **Treat any 2022/30 scoping argument as a reprieve, not a permanent answer.** See §3.11.3 for the detailed interaction with RED Art. 3(3). The CRA's open-source provisions interacting with an Apache-2.0 firmware project taking community contributions is **new, largely untested, and on the attorney list**.

**Product Liability Directive (EU) 2024/2853.** Applies to products "placed on the market **or put into service** after 9 December 2026" (Art. 2(1)); transposition due the same date; repeals 85/374/EEC from then. The "or put into service" limb matters for demonstration units and review samples. **Art. 7(2)(a)/(b)/(d) put our assembly instructions and the user's own cell inside the defectiveness analysis, and recital 30 forecloses disclaiming our way out.** This is the strongest argument for §4's hardware measures.

---

### 3.11 RED Article 3(3) cybersecurity — applies to rev B, and does **not** "fall away"

> **⚠ This section supersedes `archive/docs/QREG-2000-USB.md` §3.3.**
> That paragraph concludes that RED Art. 3(3) and EN 18031 "falls away". **That conclusion is correct only for the radio-free USB-only build it was written for.** It reached that result because dropping the RF silicon takes the product out of RED entirely, and Art. 3(3) is a RED requirement. **Rev B keeps BLE, so Art. 3(3) is live.**
> Anyone reading §3.3 of that document in a rev B context will draw the wrong conclusion.

**The requirements have been applicable since 1 August 2025.** Delegated Regulation (EU) 2022/30 originally applied from 1 August 2024; Delegated Regulation (EU) 2023/2444 deferred that to **1 August 2025**. It is now live, and has been for a year. **[VERIFIED]**

#### 3.11.1 Which of (d), (e) and (f) actually bite

The three limbs are not activated as a block. Delegated Regulation (EU) 2022/30 Art. 1 switches each on for a different class of equipment, so each has to be worked separately.

#### Art. 3(3)(d) — network protection — **assume it applies**

2022/30 Art. 1(1) activates (d) for **"internet-connected radio equipment"**, defined as radio equipment "that can communicate itself over the internet, whether directly or **via any other equipment**".

**This is the genuinely contestable scope question in the whole analysis, and the honest answer is that we should not try to win it.** Three reasons:

1. **"Via any other equipment" is deliberately broad.** A BLE peripheral that streams to a phone or PC application which is itself internet-connected is, on a plain reading, communicating via other equipment. There is a narrower argument — that the BLE GATT link is purely local, that the device cannot initiate or terminate an internet communication, and that the host application is a separate product — but it is an argument, not a settled position.

2. **The ESP32-C6 has Wi-Fi and Thread silicon, and firmware-disabling it does not help.** This is the same trap as §1.3. RED Art. 17(1) requires conformity assessment "in all possible configurations", and the RED Guide fn. 21 treats integrated circuits that need to be completed "only with an accessory, e.g. an antenna **or software**" as radio equipment. A part with a Wi-Fi MAC on the die, disabled in our build, is exactly "completed only with software". **A surveillance authority has a clean textual hook and we would probably lose.**

3. **Our own host tooling weakens the narrow reading.** We ship `host/capture.py`, `host/monitor.py` and friends. If any host-side path relays device data onward, the "via any other equipment" limb reads more naturally still.

→ **Design as though (d) applies. [DEFENSIBLE — this is a risk decision, not a legal certainty.]** It is cheap insurance: EN 18031-1 conformity for a device this simple is mostly engineering we should want anyway, and it is the only route that keeps us out of a notified body (§3.11.2).

**If we ever want to argue the narrow reading, get a notified body's written opinion first and put it in the file.** Do not self-serve this one. It remains on the §7.1 unresolved list.

#### Art. 3(3)(e) — personal data and privacy — **probably does not apply, and we can keep it that way**

2022/30 Art. 1(2) activates (e) for four categories:

| Limb | Us? |
|---|---|
| (a) internet-connected radio equipment **if it processes personal data, traffic data or location data** (per GDPR Art. 4(1) and ePrivacy Directive 2002/58/EC Art. 2(b),(c)) | **The only live question** |
| (b) radio equipment designed or intended exclusively for childcare | No |
| (c) radio equipment covered by the Toy Safety Directive 2009/48/EC | No |
| (d) **wearable** radio equipment | No — a pocket instrument is not designed to be worn |

**On limb (a): the QREG-2000 processes no personal data in any ordinary sense.** No user accounts, no telemetry, no contacts, no location, no stored user content. The payload is a stream of random bits, which is the definitional opposite of personal data. **[DEFENSIBLE]**

**But the margin is thinner than it looks, and it depends on design choices we control:**

- **The BLE device address.** A static public BLE MAC is a persistent identifier that can be linked to a person over time, and a broad GDPR reading treats such identifiers as personal data. **Mitigation: use BLE Resolvable Private Addresses (RPA) with periodic rotation rather than a static public address.** This is standard practice, costs nothing, and materially strengthens the "no personal data" position.
- **The Birth Byte serial (`KYB-2000-NNNNN`)** is a persistent device identifier. If it is broadcast in the advertising payload it becomes a trackable identifier. **Mitigation: do not put the serial in the BLE advertisement.** Expose it only over an authenticated connection, or not at all over the radio.
- **No telemetry, ever.** The moment the firmware or the host tool phones home with anything, this analysis changes.

→ **(e) does not apply, conditional on those three design choices. Write them into the technical file as the basis for the scoping conclusion, so the reasoning is on the record rather than assumed.** **[DEFENSIBLE]**

Note the marginal cost of being wrong is modest: EN 18031-2 overlaps heavily with EN 18031-1's mechanism set, adding privacy-specific requirements on top. It is not a second campaign.

#### Art. 3(3)(f) — fraud — **does not apply, and this is the finding that protects the cost model**

2022/30 Art. 1(3) activates (f) for internet-connected radio equipment **"if that equipment enables the holder or user to transfer money, monetary value or virtual currency"**.

**The QREG-2000 does none of that.** It has no wallet, no payment function, no transfer capability, no account. It generates random numbers.

**This matters far more than it appears, because EN 18031-3 is the only standard in the family that carries the notified-body-forcing restriction.** Commission DG GROW guidance:

> **Restriction 4** (EN 18031-3 cl. 6.3.2.4) — "A manufacturer of products covered by harmonised standard EN 18031-3:2024 to which clause 6.3.2.4 applies **does not benefit from presumption of conformity regardless of the design of the product. A third-party conformity assessment is mandatory.**" **[VERIFIED]**

**(f) out → EN 18031-3 out of scope → Restriction 4 never engages → self-assessment remains available.** That is a multi-thousand-euro conclusion resting on one scoping decision.

#### ⚠ A marketing constraint that follows directly

**Never describe the QREG-2000 as a wallet seed generator, a cryptocurrency key generator, a blockchain device, or as suitable for generating payment keys.** Beyond the existing prohibition on cryptographic claims (§6.1), such a claim could be read as bringing the product within "enables the holder or user to transfer money, monetary value or virtual currency", pulling EN 18031-3 into scope and with it a **mandatory notified body**.

**This is the most expensive single sentence anyone could write on the shop page.** It belongs in the claims-discipline list, not just the export-control one. **[DEFENSIBLE — the scoping argument is ours to lose, and a marketing claim is exactly the kind of evidence a surveillance authority would use against it.]**

#### Summary of scope

| Limb | Applies? | Standard | Restriction risk |
|---|---|---|---|
| **3(3)(d)** network protection | **Yes — assume so** | **EN 18031-1:2024** | Restrictions 1 & 2 — **manageable, no NB** |
| **3(3)(e)** personal data | **No**, on three design conditions | (EN 18031-2) | Restriction 3 — n/a |
| **3(3)(f)** fraud | **No** | (EN 18031-3) | **Restriction 4 — avoided** |

#### 3.11.2 What EN 18031-1 conformity actually requires, and the notified-body question

**This is the point the cost model turns on, so it is worth stating with precision.**

#### The conformity-route rule

**RED Art. 17(2)**: where the manufacturer has applied harmonised standards, it may use **Annex II — internal production control (Module A)**, i.e. self-declaration, no notified body.

**RED Art. 17(3)**: where, in assessing compliance with **Art. 3(2) and Art. 3(3)**, the manufacturer **"has not applied or has applied only in part harmonised standards"**, the equipment **shall** be subjected to **Annex III (EU-type examination)** or **Annex IV (full quality assurance)** — both of which require a notified body. **[VERIFIED]**

Note what that means: **for Art. 3(3), partial application is not a middle path. It is the notified-body path.**

#### The restrictions do not force a notified body — incomplete application does

The OJ citation of the EN 18031 series carries four restrictions. Commission DG GROW guidance answers each one explicitly against the third-party-assessment question:

> **Restriction 1** (the standards' rationale/guidance sections) — "Does the manufacturer need to undertake a third-party conformity assessment as regards this restriction? **No.**"
> **Restriction 2** (default passwords, cl. 6.2.5.1 / 6.2.5.2) — "**No** if the manufacturer disregards the possibility of clauses 6.2.5.1 and 6.2.5.2 of allowing a user not to set any password."
> **Restriction 3** (parental control, EN 18031-2 only) — "**No**, if the manufacturer disregards the possibility…"
> **Restriction 4** (EN 18031-3 cl. 6.3.2.4) — "**A third-party conformity assessment is mandatory.**"
> And overall: "**Self-assessment is allowed only if the relevant harmonised standards of the EN 18031:2024 family is applied to the product and is not affected by the restrictions applied and described above.**" **[VERIFIED]**

**So the cost model is:**

| Our position | Route | NB fee |
|---|---|---|
| Apply **EN 18031-1 in full**; not in EN 18031-3 scope; **do not** use the passwordless option in 6.2.5.1/6.2.5.2; **do not** rely on the rationale/guidance sections for presumption | **Annex II, Module A, self-declaration** | **€0** |
| Apply it partially — e.g. a BLE GATT service with no access-control mechanism at all | **Annex III or IV — notified body, mandatory** | **Several thousand euros** |

**The single most consequential engineering decision in this document follows from that table: implement BLE access control and authentication properly, from the start.** Not because a restriction demands it, but because a product that simply has no such mechanism cannot be said to have applied EN 18031-1, and Art. 17(3) then removes self-declaration as an option. **This must be settled at firmware architecture time, not discovered during the campaign.**

#### The mechanisms, and which are likely applicable to us

EN 18031-1 is structured as a set of security mechanisms, each with a decision tree that first asks whether the mechanism is applicable to the product and then whether it meets the requirements. Our expected profile:

| Mechanism | Applicable? | What we must implement |
|---|---|---|
| **ACM** — Access Control | **Yes** | BLE GATT characteristics gated; no unauthenticated write access to anything that changes device behaviour |
| **AUM** — Authentication | **Yes** | BLE pairing with a real association model — **LE Secure Connections**, not Just Works for anything privileged. No default or blank credential |
| **SUM** — Secure Update | **Yes** | §3.11.5 — the load-bearing item |
| **SSM** — Secure Storage | **Yes, limited** | Protect any stored keys/credentials. Flash encryption on ESP32-C6 |
| **SCM** — Secure Communication | **Yes** | Encrypted BLE link for anything privileged. Note the random stream itself is not confidential data — but a **command** channel is |
| **CCK** — Confidential Cryptographic Keys | **Yes** | Secure-boot public key digest in eFuse; no hard-coded shared secrets; **per-device** keys, never a fleet-wide secret |
| **GEC** — General Equipment Capabilities | **Yes** | Documentation, no undocumented interfaces, minimal exposed services |
| **CRY** — Cryptography | **Yes** | Best-practice primitives only. **Use the ESP32-C6 hardware crypto, not our own entropy source, for security functions** — see the note below |
| **RLM** — Resilience | **Likely limited** | Behaviour under flooding/malformed input; graceful recovery |
| **NMM** — Network Monitoring | **Probably not applicable** | No routing or forwarding function |
| **TCM** — Traffic Control | **Probably not applicable** | Not a network node that forwards traffic |

**A trap specific to this product.** It will be tempting to use the QREG's own avalanche entropy for security functions — key generation, nonces, pairing. **Do not.** Our own documentation is explicit that the device is a *measurement instrument* whose raw statistics must stay inspectable, that extraction belongs on the host, and that it has not been evaluated to SP 800-90B or AIS 20/31. Using an unevaluated source for security functions would (a) create exactly the "cryptographic function" claim that §6.1 prohibits, (b) weaken the EN 18031-1 CRY assessment, and (c) risk dragging us toward the (f) scoping problem. **Security functions use the ESP32-C6's hardware RNG and crypto accelerators. The avalanche source is the product, not the security foundation.**

#### Documentation for the technical file

For each mechanism: the **decision-tree outcome**, a **justification** for any "not applicable" determination, and a **description of the implementation**. Non-applicability determinations are where assessors look hardest — each one must be argued, not asserted.

Plus, at the file level:
- Scoping analysis for (d)/(e)/(f) — **including the three design conditions in §3.11.1 that support the (e) exclusion**
- A statement that EN 18031-1 has been applied **in full**, with the express note that the passwordless option in cl. 6.2.5.1/6.2.5.2 is **not** used and that presumption is not claimed from the rationale/guidance sections
- Signing-key management procedure (§3.11.5)
- The Art. 3(3) portion of the EU Declaration of Conformity

#### 3.11.3 Interaction with the Cyber Resilience Act

> **Note:** `archive/docs/QREG-2000-USB.md` §3.4 covers the CRA for the radio-free scope. Its **dates are correct and carry over unchanged**; what changes for rev B is that the CRA now sits alongside a live RED Art. 3(3) obligation rather than replacing an absent one.

**Dates. [VERIFIED]**

| | |
|---|---|
| CRA in force | 10 December 2024 |
| **Art. 14 reporting obligations** — actively exploited vulnerabilities and severe incidents | **11 September 2026 — seventeen days from now** |
| Annex I essential requirements, conformity assessment, CE coverage | **11 December 2027** |

**Scope: the CRA captures us regardless of the (d) scoping argument.** It applies to "products with digital elements" and does **not** turn on an internet-connection test. So even if we ever won the narrow reading on Art. 3(3)(d), the CRA arrives in December 2027 and asks substantially similar questions. **Treat any RED Art. 3(3) scoping win as a reprieve of about fifteen months, not a permanent answer.**

**Does EN 18031 work count toward the CRA? Substantially, but only on one half of it.**

- **CRA Annex I Part I (product security properties)** — secure by default, no known exploitable vulnerabilities, protection against unauthorised access, confidentiality and integrity, minimised attack surface, secure update delivery. **EN 18031-1's mechanism set maps onto this closely.** Work done now is largely reusable. **[DEFENSIBLE]**
- **CRA Annex I Part II (vulnerability handling)** — **EN 18031 barely touches this, and it is process, not product.** Required: an **SBOM in a commonly used machine-readable format**; a **coordinated vulnerability disclosure policy** with a published contact address; security updates distributed **without delay and free of charge**; and a declared **support period** (CRA Art. 13(8): at least **5 years**, or the expected product lifetime if shorter). Plus Art. 14's reporting cadence to ENISA and the relevant CSIRT — **24 hours early warning, 72 hours notification, and a final report at 14 days or one month depending on the trigger.**

→ **Build the Part II process now**, alongside the RED campaign. It is cheap while the product is young and expensive to retrofit. An SBOM generator in the firmware build, a `SECURITY.md` with a disclosure policy and a monitored address, and a written support-period commitment cost days, not euros.

**Expected repeal of 2022/30.** The Commission has signalled that Delegated Regulation (EU) 2022/30 will be repealed when the CRA becomes applicable, to avoid double regulation of the same requirements. **[INFERRED — widely expected, not verified against an adopted repealing act. Verify before relying on it for planning.]** Do not assume the RED Art. 3(3) obligation lapses on its own; it is live today and we must be conformant today.

**The open-source complication, restated.** The CRA's free-and-open-source provisions do **not** exempt us. We are a commercial manufacturer placing a product on the market for consideration; the fact that the firmware is Apache-2.0 and takes community contributions does not change that, and it makes the Part II vulnerability-handling story harder rather than easier — we own the security posture of code we did not all write. **This remains on the §7.2 attorney list and is the least-settled item in this document.**

#### 3.11.4 Does the ESP32-C6-MINI-1 certification help here? **No.**

**Espressif's module assessment is irrelevant to Art. 3(3)**, for a structural reason rather than a technicality:

**Art. 3(3)(d)/(e)/(f) are requirements about the behaviour of the finished product's software** — how it protects the network, how it handles data, how it resists fraud. **A bare module has no application firmware.** There is no product whose network behaviour could have been assessed, because the thing that determines that behaviour is the code we write. Espressif cannot have assessed our GATT service, our pairing model, our update path or our attack surface, because none of those existed when the module was certified.

**What the module genuinely gives us is a toolbox, not conformity:** Secure Boot v2, flash encryption, eFuse key storage, the HMAC/Digital Signature peripheral, hardware crypto accelerators and a hardware RNG. These are **means of compliance we must invoke, configure and document.** Shipping a module that *supports* secure boot with secure boot switched off gets us nothing.

**REDCA TGN 01 §5.1 — "CE + CE ≠ CE"** applies with full force here. **[VERIFIED]**

#### 3.11.5 The firmware update path — the load-bearing item

EN 18031-1's **SUM (Secure Update Mechanism)** requires, in substance:

- updates **authenticated and integrity-protected** before installation
- **no downgrade** to a known-vulnerable version
- a **secure delivery** channel
- a mechanism to **apply updates in a timely manner**, or to inform the user that one is available

#### What to implement on the ESP32-C6

| Feature | Configuration | Why |
|---|---|---|
| **Secure Boot v2** | ECDSA-P256 (or RSA-3072) signature verification of bootloader and application; public key digest burned to eFuse. **Leave slots 1 and 2 unburned and unprotected** so the owner can add their own key | The core of SUM and CCK. Secure boot itself is irreversible once enabled, but **adding an owner key is additive and locks nobody out** — see the take-ownership note below |
| **Flash encryption** | AES-XTS, key in eFuse | SSM and CCK. Protects stored keys at rest |
| **Anti-rollback** | ESP-IDF `CONFIG_BOOTLOADER_APP_ANTI_ROLLBACK` with a monotonic secure-version counter in eFuse | The explicit no-downgrade requirement. **Define the version-increment policy before first release — the eFuse counter is one-way and mistakes are permanent** |
| **Secure download mode** | eFuse-restricted UART/USB download | Prevents flash readout and replacement over the physical port |
| **OTA transport** | If any remote update: `esp_https_ota` over TLS with server certificate verification | SCM |

#### Two architectural recommendations

**1. Do not implement BLE OTA.** Restrict updates to **USB-CDC with signed images**. This is the single largest attack-surface reduction available: it removes the remote update vector entirely, likely renders **TCM and NMM non-applicable**, simplifies RLM, and makes the whole EN 18031-1 assessment materially easier to argue. For a desk instrument that is plugged in anyway, there is no user cost. **If BLE OTA is ever added, the Art. 3(3) assessment must be redone.**

**2. Resolve the open-hardware tension honestly, in writing.**

Secure Boot v2 with our signing key means **users cannot flash their own firmware** — which sits badly with a CERN-OHL-P / Apache-2.0 project whose whole premise is that the design is yours to modify.

**The clean answer, which preserves both:**

- Ship with **Secure Boot v2 enabled and our key**. Units as placed on the market are conformant, and our DoC is defensible.
- **Document a supported path for the owner to take ownership** — burning their own secure boot key digest, which Espressif supports directly.

  > **Taking ownership is ADDITIVE, not a trapdoor — and a manufacturing requirement follows from that.** The ESP32-C6 holds **three secure-boot key digest slots, and every burned slot is valid simultaneously.** We ship with our key in slot 0; the owner burns theirs into slot 1, signs the open-source firmware with it, and flashes. **Both keys remain valid — our firmware is still flashable afterwards, and so is theirs.** The owner gains a capability and surrenders nothing.
  >
  > **This only holds if we do not destroy it at manufacture.** Therefore, as a production requirement: **leave slots 1 and 2 unburned, and do not write-protect the remaining key-digest eFuses.** Provisioning that write-protects the spare slots would convert a friendly, reversible-in-practice arrangement into exactly the lock-out this section exists to avoid — and it is a one-line difference in the provisioning script that nobody would notice until a customer complained.
  >
  > What genuinely cannot be undone: **secure boot cannot be disabled once enabled**, and there are only three slots. Neither prevents an owner running their own code. Do not describe the procedure as irreversible in the manual — it is not, and saying so would misrepresent the product to precisely the audience most likely to care.
- **State plainly what that does:** burning your own key ends the conformity of the unit as we placed it on the market. Under **GPSR Art. 13** and **RED Art. 12**, a person who substantially modifies a product becomes the manufacturer of the modified product and assumes those obligations. **This is legally clean, it is honest, and it is exactly the right answer for an open-hardware instrument** — the design is free, the specific unit we sold carries our conformity, and the moment you change it, it carries yours.

This should be written up in the manual and the repository, not buried. It is a better story than either "locked down" or "unsigned firmware, no security".

#### Signing key management — do this before the first signed build

The private signing key is now the most security-critical asset in the project.

- **Offline or HSM storage.** Never in the repository, never in CI secrets for a public repo, never on a laptop that browses the web.
- **A named signing procedure**: who can sign, on what machine, with what approval.
- **A key compromise / rotation plan** — including the uncomfortable fact that Secure Boot v2's eFuse key digest is not remotely revocable on fielded units. Provision the **multiple key digest slots** the ESP32-C6 supports so a future rotation is possible at all.
- **This procedure is a technical file document**, not an informal practice.

#### Documentation checklist for this item

- SUM decision-tree outcome and justification
- Update architecture description (transport, signature scheme, verification point)
- Anti-rollback policy and secure-version numbering scheme
- Signing-key management procedure and key-rotation plan
- **Support period commitment** (CRA Art. 13(8): at least 5 years) — publish it
- **Coordinated vulnerability disclosure policy** and a monitored contact address
- **SBOM**, machine-readable, generated in the build
- The take-ownership procedure and its conformity consequences

#### 3.11.6 For the record: module inheritance is not an exemption

**"We use a pre-certified module" is the most commonly over-claimed shortcut in small-scale radio product development. Its actual scope is narrow.**

**Using the ESP32-C6-MINI-1 does not make us anything other than the manufacturer of radio equipment in our own right.** The finished product requires:

| Requirement | What the module gives us | What remains ours |
|---|---|---|
| **EU Declaration of Conformity** | Nothing | **A DoC in our name, for the finished product.** Espressif's DoC covers Espressif's module |
| **Art. 3(1)(a) safety** | Module-level only | **Finished-product assessment** — EN IEC 62368-1, with **LVD objectives and no voltage limit** (RED Art. 1(4)) |
| **Art. 3(1)(a) RF exposure** | A certificate condition we cannot honour — Sporton SN23C0148 Rev. A Note 1 requires **"a separation distance of at least 20cm from all persons"** | **Our own EN 62311 / EN 50665 low-power exclusion calculation.** A desk instrument with a button is used well inside 20 cm |
| **Art. 3(1)(b) EMC** | **Nothing usable** | **Whole-product assessment**, not the module in isolation — EN 301 489-1/-17, with the boost converter and the avalanche front end running. **ETSI EG 203 367 cl. 5.1.1.3** puts us in the **full re-assessment** case because the radio and the non-radio function "operate at the same time", which for a device that streams entropy over BLE is always |
| **Art. 3(2) spectrum** | **The real inheritance** — EN 300 328 test data | Reuse is legitimate **but conditional** (below) |
| **Art. 3(3) cybersecurity** | **Nothing at all** — see §3.11.4 | All of it |

**The spectrum inheritance is conditional, and the conditions are ours to break.** Espressif's assessment holds only if we honour the module's stated integration conditions — antenna type and gain, PCB keep-out and ground-plane requirements, supply decoupling, and the mechanical constraints. **Violate any one and the inheritance collapses entirely**, taking the only genuine saving with it. **This is not hypothetical for us — see §7.1 on the rev A antenna keep-out violation.**

**And Espressif instructs that final products be range-tested after housing integration** — because the enclosure, the internal ground plane and nearby components detune the antenna and change the radiated pattern. **[VERIFIED — standard module-vendor practice and technically correct.]** Radiated spurious emissions are particularly sensitive to final assembly. Our enclosure is a frosted printed case with an internal shield zone (`TP8`/`TP9` ground pads) — **exactly the configuration that will move the antenna's performance.** Budget the range verification as part of the RED campaign, not as an optional extra.

**REDCA TGN 01 §5.1: "CE + CE ≠ CE".** The shortcut is real but narrow: **it saves us the 2.4 GHz spectrum campaign and nothing else.**

#### 3.11.7 Confidence summary for this section

**Settled** — clear primary text, no real counter-argument:
- The applicability date of **1 August 2025** (Del. Reg. 2022/30 as deferred by 2023/2444).
- That **Art. 3(3)(f) does not apply** to a device with no money, monetary-value or virtual-currency transfer function.
- That **Restriction 4 is confined to EN 18031-3**, and that Restrictions 1–3 do not require third-party assessment.
- That **RED Art. 17(3) forces a notified body** where harmonised standards are "not applied or applied only in part" for Art. 3(2) and 3(3).
- That **module certification is irrelevant to Art. 3(3)** — a bare module has no application firmware whose behaviour could have been assessed.
- That module inheritance is not an exemption: the finished product needs its own DoC, its own Art. 3(1)(a) safety and Art. 3(1)(b) EMC assessment, and honours the module's integration conditions or loses the Art. 3(2) reuse entirely.

**Defensible** — right on the standard reading, but contestable, or resting on a source not read verbatim:
- That **Art. 3(3)(d) applies.** We are choosing the conservative reading deliberately (see §7.1); the narrow reading is arguable but we are not relying on it.
- That **Art. 3(3)(e) does not apply**, conditional on the three named design choices — Resolvable Private Addresses, no serial in the advertisement, no telemetry.
- The **EN 18031-1 mechanism analysis**, which rests on a paywalled standard not read verbatim. Buy it before writing the mechanism table into the technical file.
- That **EMC reaches us through RED Art. 3(1)(b)** rather than the EMC Directive (EMC Art. 2(2)(a)).

**Inferred — verify before relying on it:**
- The **expected repeal of Delegated Regulation (EU) 2022/30** at the CRA's application date. Widely signalled, not verified against an adopted repealing act. **Do not plan on the RED Art. 3(3) obligation lapsing by itself.**

**Unverified:**
- Current **OJ citation status of EN 301 489-1 / -17**, which determines whether we get presumption of conformity on Art. 3(1)(b).

**Needs a notified body or a licensed attorney:**
- The **"internet-connected radio equipment" scoping question** under Del. Reg. 2022/30 — a written NB opinion, if we ever want to argue the narrow reading rather than design around it.
- The **CRA's open-source provisions** as they interact with an Apache-2.0 firmware project taking community contributions. This is the least-settled item in the entire document.

---

## 4. The GPSR residual-risk assessment for a user-fitted lithium cell

This is the one genuine safety question in the design, and the item most likely to be done badly.

### 4.1 Why it exists at all

RED and RoHS cover the product **as we place it on the market**: its electrical safety, its emissions, its spectrum, its substances. **They do not cover the hazard created when a user inserts a lithium cell we did not supply, did not test, and cannot control.**

That residual risk falls into **GPSR Chapter II**, which Art. 2(1)(a) disapplies only "insofar as the risks or categories of risks covered by Union harmonisation legislation are concerned". The thermal, chemical and mechanical risks of a user-fitted cell are not covered by RED or RoHS, so **Chapter II applies to them in full**. Art. 5 is the operative obligation: *economic operators shall place or make available on the market only safe products.*

**A useful way to think about it:** by declining to supply the cell we removed the Battery Regulation, the EPR fees and the dangerous-goods rules — a large and genuine saving. What we did not remove is the hazard. We moved it from a component we specify and buy into a component the customer specifies and buys. **GPSR Chapter II is the regime that notices that move.**

### 4.2 What the assessment must contain

A conventional risk assessment, documented, in the technical file. Anchor the methodology to **ISO 12100** (hazard identification → risk estimation → risk evaluation → risk reduction, iterated) and reference **EN IEC 62368-1 Annex M** (safeguards for equipment containing batteries) and **IEC 62133-2** (cell-level safety requirements) for the substantive criteria. None of these is mandatory here; using them makes the document legible to an assessor, which is the point.

**Structure:**

**1. Product and configuration description.** Including, explicitly, that the device is supplied **without** a cell, that a JST-PH 2.0 socket is fitted, and that fitting a cell is a foreseeable and indeed intended user action.

**2. Intended use and reasonably foreseeable misuse.** GPSR Art. 6 requires consideration of "the effect on other products, where it is reasonably foreseeable that it will be used with other products" and "the categories of consumers at risk when using the product". Foreseeable misuse for us is not exotic — it is the base case:

- fitting a **bare, unprotected** cell
- fitting a cell with **reversed polarity** in an identical-looking housing
- fitting a **physically oversized** cell and compressing it on reassembly
- fitting a **damaged, swollen, counterfeit or end-of-life** cell
- fitting a cell **while the device is powered or connected to USB**
- leaving the device **discharging** for months
- reassembling the enclosure with the cell leads **pinched**

**3. Hazard identification.** For each: reverse polarity → charger destruction, cell damage, possible venting; over-discharge → copper shunt formation, internal short on subsequent charge; over-charge → lithium plating, thermal runaway; external short via a foreign object or a pinched lead; mechanical compression → separator failure; thermal runaway → fire, toxic vent gases; and the electrical/mechanical hazards of opening the enclosure at all.

**4. Risk estimation** — severity × probability of occurrence, per hazard, for the unmitigated design.

**5. Risk reduction, in the three-step hierarchy.** This is the part that matters, and the order is not negotiable: **inherently safe design first, protective measures second, information for users last.** A hazard that can be designed out must not instead be warned about.

**6. Residual risk statement** — what remains after mitigation, and why it is acceptable.

**7. Verification** — how each measure was confirmed to work.

### 4.3 Why our answer must be hardware, with the evidence that settles it

**The repository itself contains the finding that decides this section.** `archive/docs/sourcing.md` records **four cells arriving on this bench with mirrored pin assignments in identical PH 2.0 housings** — including two EEMB 562438 cells on 2026-08-20, from the one listing that named its mating housing explicitly ("JST-PHR-02"), which was the whole reason that document preferred it. The document's own conclusion: *"there is no listing you can trust on polarity, including the good ones."*

**We cannot ship a product whose safety depends on a customer catching what caught us four times.** Under the revised PLD from 9 December 2026, "we told the user to buy protected cells" is a defect argument nobody wants to be making about a product where the safe configuration was a documentation instruction rather than a property of the hardware.

**Step 1 — inherently safe design (required before first sale):**

- **Reverse-polarity P-FET in series in the VBAT leg.** Source to `J3` pin 1, drain to everything downstream, gate pulled to board ground through 100 kΩ. With the cell reversed, its positive terminal lands on `J3` pin 2 (hard-wired to the ground pour) and its negative on the blocked side of the FET; V_GS stays positive, the FET stays off, no return path, no current. Normal operation conducts through the **channel**, not the body diode — the diode is oriented to conduct in the normal direction and gets the FET started, after which V_GS goes to −V_BAT and the channel enhances, shunting the diode with tens of milliohms. **DMP2045U-7** (Diodes Incorporated), which also serves `Q1`. Q4's gate sits on `VBAT_GATE` — R50 100 kΩ to board ground — so **\|V_GS\| never exceeds the cell voltage**, bounded at 4.28 V by the protector's own overcharge threshold. The DMP2045U's **±8 V** rating is therefore comfortable margin at no cost, and its 58 mΩ at V_GS = −2.5 V is the number that matters, because the gate drive is one Li-ion cell. *(Corrected 2026-08-27, twice. This line originally named **DMP2035U** and claimed a ±12 V rating; the DMP2035U is rated **±10 V** — Diodes DS31830 Rev. 11, read directly. The part then had to change regardless, because DMP2035U-7 does not restock until ~March 2027, and a safety-critical part that cannot be bought is a blocker in everything but name. A first attempt put **DMP2100U-7** here for its ±10 V headroom; that was withdrawn on two counts. DMP2100U is **NRND** — DS35718 Rev. 9-3 says "NOT RECOMMENDED FOR NEW DESIGN — USE DMP2045U" on every page — and the ±10 V argument rested on a **+5 V USB-insertion case that does not reach Q4's gate at all**. That case belongs to Q1. The conclusion survived every revision; three separate numbers did not.)*
  **Placement is the whole trick:** the FET must sit between `J3` pin 1 and *everything*. Anything on the connector side of the FET is still exposed to a reversed cell and the protection is decorative. **This is a layout constraint as much as a schematic one.** Note the existing `Q1` (SI2301) gives no reverse protection — it is the USB/battery power-path switch and its body diode points the wrong way for this job.

  *(Corrected 2026-08-27. This paragraph used to follow the rule with a list — "`C25`, the `R48`/`R49` sense divider, `J4`, and the charger's BAT pin" — and the list was **incomplete**. It omitted `R52` and `U9`, which is where the rule was actually being broken. A rule with an incomplete enumeration beside it is worse than the rule alone, because people check the list. The rule is now stated without one, and what is on which side of the FET is recorded below as fact to be verified against the netlist rather than as a list to be trusted.)*

  **As wired on rev B, verified against `schematics/qreg.net`:**

  | net | nodes | protected by Q4? |
  |---|---|---|
  | `VBAT` | `J3.1`, `J4.1`, **`R52.1`** | **NO — connector side** |
  | `VBAT_SW` | `J4.2`, `Q4.2` (S), `C28.2` | no — after the rocker, before the FET |
  | `VBAT_PROT` | `Q4.3` (D), `C25`, `R48`, `U3.9/10`, `Q1.3` | yes |

  **`R52` — and therefore `U9`, the protection IC itself — is on the connector side.** With a reversed pack, `V_DD − V_SS` = −3.7 V (−4.2 V on a full cell), against an S-8240A absolute maximum of `V_SS − 0.3 V` (ABLIC Rev.3.3_00, Table 10). That is **3.4–3.9 V beyond absolute maximum**, and the current — `(3.7 − 0.7)/330` = **9.1 mA**, 10.6 mA on a full cell — is limited only by `R52` through U9's substrate diode. The loop closes through the cell itself, so it is **continuous, not transient**. The protection IC is the one component the reverse-polarity FET does not protect.

  **Why it was missed, which matters more than the fix:** 330 Ω is ABLIC's own Table 15 *typical*, and it is correct for the circuit ABLIC designed — a pack-internal IC with a soldered-in cell. This board added a **user-fittable, reversible connector**, a fault case their application circuit does not have, and the value came across without re-derivation. It is the same failure as the `Q5` part choice in a different costume: a correct value from the wrong context.

  **Both mitigations, not one** (owner-ruled 2026-08-27; scheduled for the rev B re-spin):

  1. **`R52` 330 Ω → 1 kΩ.** Still inside ABLIC's stated 270 Ω–1 kΩ range, and it cuts the fault current to ~3.5 mA. It also brings `R1 × C1` to 100 µF·Ω, satisfying Table 15 footnote \*2 — which does **not** bind on the ordered `S-8240ADQ` (\|V_DIOV\| = 50 mV, and the footnote applies only at ≤ 20 mV), but 330 Ω × 100 nF = 33 µF·Ω would fail it if a future variant change ever made it bind.
  2. **A clamp diode from `BATT_NEG` (VSS) to `N_PROT_VDD` (VDD), cathode on VDD.** This is the actual fix: R52 only limits the current, and the IC is still driven far past absolute maximum without it. The clamp holds VDD no more than one diode drop below VSS.

  **Suggested part: `PMEG2010AEH`, which is already on this BOM as `D3`** — so it adds a designator, not a line. Nexperia's data sheet gives **V_F max 220 mV at I_F = 10 mA**, and the fault current with R52 = 1 kΩ is ~4 mA, so V_F is below that: **≥80 mV of margin against the −0.3 V absolute maximum, at 25 °C**. *Schottky V_F rises as temperature falls*, at roughly **−1.5 mV/°C**. **At the declared 0 °C minimum that is ~260 mV against the −0.3 V absolute maximum — still inside, with ~40 mV to spare.** Below about **−15 °C it goes marginal**, so this part is only correct while the declared range holds: **range-limited, see the declared operating range below.** That sensitivity is written down here deliberately — if anyone ever widens the range, this clamp is the first thing that breaks, and the reason should not have to be rediscovered.
- **On-board over-discharge cutoff.** A cell protector plus a dual N-FET puts over-charge, over-discharge, over-current and short-circuit protection on our board for about **€1**. A cell's own PCM cascades harmlessly — whichever threshold is tighter trips first. **This is the change of category: the warning stops being something the user must honour and becomes a property of the product.**
  **As built, this is an ABLIC `S-8240A` (U9) driving a dual N-channel pair (Q5) in the cell's negative leg.** *(Corrected 2026-08-27. Two earlier candidate parts named here were both wrong for this position and neither should be reinstated. **AO8810** is **TSSOP-8**, not SOT-23-6 — a good part, wrong package for the drawn land (AOS datasheet Rev 8.1, March 2024). **DMG1024UV** is a signal-level dual at **450 mΩ @ V_GS = 4.5 V**, ~0.9 Ω round-trip in the cell leg; because the protector senses over-current as the voltage across the FET pair, it would have put the trip at **56 mA against this board's own 249 mA charge current** — a **4.5× false trip**, i.e. it would not have charged at all. (V_DIOV and V_CIOV are ±0.050 V for the ordered `S-8240ADQ-M6T1U`, ABLIC Rev.3.3_00 Table 2. An earlier draft said 0.2 A, taken from the 0.200 V *series maximum* on the datasheet's front page instead of the ordered variant's own row.) The part in the position is now **DMG9926UDM-7**, 32 mΩ max at V_GS = 2.5 V. The BQ29700 was moved off separately, for optical inspectability of its DFN terminals.)*

  **DECLARED OPERATING RANGE: 0 °C to +40 °C ambient** (owner decision,
  2026-08-27). This subsection is why.

  The protector's overcharge threshold and the charger's regulation voltage
  overlap at the temperature extremes, by **3.5 mV**:

  | | |
  |---|---|
  | MCP73833-**FCI** `V_REG` | 4.20 V **±0.75 %** → max **4.2315 V** (Microchip `DS22005B`, PID table) |
  | S-8240A**DQ** `V_CU` min, +25 °C | 4.260 V — 28.5 mV of margin |
  | `V_CU` min, −10…+60 °C | 4.255 V — 23.5 mV |
  | `V_CU` min, −20…+60 °C | 4.245 V — 13.5 mV |
  | **`V_CU` min, −40…+85 °C** (ABLIC Rev.3.3_00 Table 14) | **4.235 V — 3.5 mV** |

  At that corner the protector cuts charging before the charger finishes. The
  failure mode is benign — CO opens, current falls below `I_TERM` (7.5 % =
  18.7 mA), the MCP73833 declares the charge complete, and the cell rests at
  ~4.23 V — but **a protection IC should never operate during normal
  charging**, and if the operating range declared in this file is wide, the
  overlap is on the wrong side of the line.

  **At the declared 0–40 °C the overlap does not arise.** `V_CU` min is
  4.260 V at +25 °C and 4.255 V across −10…+60 °C, so the applicable
  guaranteed minimum sits **~24 mV above** the charger's 4.2315 V worst case.
  The protector's threshold is outside the charger's regulation band, and
  `U9` therefore does not operate during normal charging — which is the
  property a protection IC has to have.

  The alternative was a 4.35 V-class `V_CU` variant, which the declaration
  makes unnecessary. **Do not substitute `ADZ`, `AEA` or `AEH`** if the part
  is ever re-sourced: all three have `V_CU` at or below 4.25 V and would
  overlap *worse* than the part they replaced, at any declared range.

  **This is a claim, not a note.** The declared range goes in the technical
  file, on the datasheet and in the user manual. **RED Art. 3(1)(a)** safety
  and the **GPSR Chapter II** risk assessment are both assessed against the
  declared conditions of use, so 0–40 °C is now part of what conformity
  *means* for this product. **Three** components depend on it directly — `U9`, the reverse-polarity clamp, and `U2` — and all three are annotated in `production/README.md` §5.1a so the dependency is visible at the component and not only here.

  **If the range is ever widened, these break first, in this order:**

  | at | what fails |
  |---|---|
  | below ~−15 °C | the reverse-polarity clamp. Schottky `V_F` rises as temperature falls at roughly **−1.5 mV/°C**, and `PMEG2010AEH` at ~4 mA has only ~80 mV of margin against the S-8240A's −0.3 V absolute maximum at +25 °C. It needs a lower-`V_F` part |
  | below −10 °C | the protector's overcharge margin falls from 24 mV toward the 13.5 mV (−20…+60 °C) and 3.5 mV (−40…+85 °C) corners |
  | **at 0 °C, i.e. immediately** | **`U2`, the `LM393DR`.** Its rated ambient range is **0…+70 °C** — the minimum is *exactly* the declared minimum, with zero headroom. Verified twice in TI `SLCS005AH` (rev. April 2025): §5.2 Recommended Operating Conditions gives *"LM393, LM393A — 0 … 70 °C"*, and the orderable addendum row for `LM393DR` reads `0 to 70` |
  | at 0 °C | the user-fitted cell's own charge window closes — lithium cells must not be charged below 0 °C, which is what the `RT1` thermistor network's 0.0 °C lower trip enforces |

  **`U2` is the tightest of the three dependencies, and it was not
  previously recorded anywhere.** The `LM393DR` is the plain commercial grade;
  TI's datasheet covers nine grades with different ranges, and this is the
  narrowest of them. At 0 °C the part is at the exact edge of the range over
  which TI guarantees *any* parameter, and one degree of overshoot — a cold
  room, a cold car, a windowsill in winter — puts it outside.

  That matters more here than it would in a general-purpose circuit. **`U2` is
  what digitises the avalanche noise, so its input offset voltage *is* the
  decision threshold against the noise distribution.** Offset drift appears
  directly as raw-bit bias. The XOR and Von Neumann stages downstream absorb
  it statistically, so this is not a safety issue and not a failure — but the
  honest position is that **the entropy source's threshold behaviour is
  unspecified by the manufacturer at and below the declared minimum ambient.**

  Pin-compatible wider-range grades exist in the same SOIC-8 `D` package and
  are Active orderables in the same document: **`LM2903DR` (−40…+125 °C)** and
  `LM393BIDR` (−40…+85 °C). **Neither is a paperwork substitution.** They have
  different input-offset and propagation-delay specifications, and
  `docs/VALIDATION.md` records the `LM393` as carried over from the
  NIST-validated bench build *unchanged and deliberately*. Swapping the grade
  changes the comparator's operating point and would require re-running the
  entropy characterisation. **At the declared 0–40 °C the present part is
  correct and no change is needed** — this is recorded so that a future
  widening of the range does not get treated as free.

  **One consequence of the declaration that is user-visible, and belongs in
  the manual.** `RT1`'s cold trip is derived to 0.0 °C, which is exactly the
  declared minimum ambient. At that point the interlock is *at* its threshold,
  and across the MCP73833's own tolerances the outcome is genuinely
  indeterminate: `V_THERM` = 47…53 µA × 24.00 kΩ = **1.128…1.272 V** against
  `V_T1` = **1.20…1.26 V**. So **at 0 °C, whether a given unit charges depends
  on where its charger IC falls in its tolerance band.**

  This is not a defect — it is the *safe* direction, because a lithium cell
  must not be charged below 0 °C, and the alternative (charging a cold cell)
  is the one that plates lithium. But it means the honest manual sentence is
  **"the instrument operates from 0 °C, and charges from a few degrees
  above 0 °C"**, not "operates and charges 0–40 °C". A user in a cold room
  who sees the instrument run but not charge is seeing correct behaviour, and
  should be told so rather than filing a fault.
- **A power switch**, so attaching a cell does not immediately energise the device (the ADR SP 188(e) principle, good practice regardless).
- **Pocket geometry that mechanically limits cell size** and prevents compression on reassembly — the 0.4 mm-per-axis oversize already specified.

**Step 2 — protective measures:** an insulating barrier or cell-lead routing that makes pinching a lead on reassembly physically difficult; strain relief; no exposed conductors in the battery bay.

**Step 3 — information (never a substitute for 1 and 2):**

- **A named cell.** Specify a **part number and an EU seller** in the manual, so the risk assessment is written against a known object rather than "whatever the user plugged in". `archive/docs/sourcing.md` §1 already does this work — EEMB 562438, 500 mAh, protected, JST-PHR-02, with UL and UN 38.3 on the listing. State that **only protected cells matching this specification are compatible.**
- **Spanish-language instructions** for opening the case, seating the cell, and **measuring polarity before first plug-in** (`archive/docs/sourcing.md` "Measuring a cell before its first plug-in"). This is a GPSR deliverable, not a nicety.
- Warnings at the point of hazard: on the packaging, in the manual, and **inside the battery bay** where the user is looking when it matters.

### 4.4 What this means for our documentation

| Document | Requirement |
|---|---|
| **Risk assessment** | In the technical file. Not published, but must exist and be producible on request. Update on every hardware revision that touches the battery path. |
| **User manual, Spanish** | Cell specification; opening procedure; polarity measurement; seating; reassembly; charging; storage; disposal. Plus the language of every other member state we open. **Must state the declared operating range, 0 °C to +40 °C**, and **"the cell only charges while the instrument is switched on".** Not a quirk to be discovered: `Q4`'s body diode points drain-to-source and the charger sits downstream of both the rocker (`J4`) and `Q4`, so with the rocker off there is no path into the cell. A user who plugs in USB overnight with the switch off gets a flat instrument in the morning and no indication why. |
| **Enclosure SPEC §8.1** | Currently says the battery is "internal and non-user-serviceable". **False under the no-cell posture. Rewrite**, and add the opening instructions. |
| **README safety section** | Currently says "Contains a rechargeable lithium cell". **Rewrite** — see §3.7. |
| **Complaints register** | Not legally required (Art. 9(12) disapplied) but keep one. It is strong Chapter II evidence and costs nothing. |
| **Technical file citations** | GPSR Chapter II, RED Arts. 10–11, RoHS Art. 7. **Never Art. 9 or Art. 16.** |

### 4.5 How the mechanical measures are verified — and one honest disclosure

Several §4.3 Step 1 measures are **geometric**: the cell pocket must limit cell size, must locate the cell by ribs without compressing it, must keep every fastener clear of the pouch, and must not pinch the cell leads on reassembly. Item 7 of §4.2 asks how each measure was confirmed to work. For those, the answer is machine-checked rather than asserted.

`enclosure/case.scad` carries **three CAD gates**, each an empty-intersection proof:

| Gate | `part=` | What it proves |
|---|---|---|
| Shell vs occupant | `fitcheck` | No component, cell or connector intersects a shell |
| Occupant vs occupant | `internal` | No two internal parts intersect each other |
| Minimum clearance | `minclear` | A 0.3 mm margin envelope is still empty |

The occupant model is **generated from `schematics/qreg.kicad_pcb` by `enclosure/gen_occupants.py`**, not hand-typed. That matters for the file: the mechanical verification is derived from the same source of truth as the fabrication outputs, so it cannot silently drift from the board that gets built.

**The gates are executable, so cite the command rather than describing the method.** An assessor can run them from a bare clone:

```
just gates        # runs all three; exit code 0 = pass, 1 = fail
just occupants    # regenerates occupants.scad from qreg.kicad_pcb
```

Because `just gates` returns a real exit code it is CI-usable, which turns this from a described procedure into reproducible evidence.

> **Status at 2026-08-25 — the gates FAIL, and that is the correct result.** Two rev A defects are open, both found by the physical fit test and both reproduced by the runner: **F6** (rocker terminals against the battery rib, `fitcheck`) and **F5** (J4's solder joints against the rocker body, `internal`). Both are scheduled for rev B. **F5 is deleted by geometry**: `J4` becomes the surface-mount `S2B-PH-SM4-TB`, which has zero through-hole pads, so nothing protrudes below the board to land on the rocker body — the collision becomes impossible rather than merely cleared. *(An earlier version of this line said F5 was deleted by replacing the rocker with a board-mounted switch. That was reversed by owner decision — the panel-mount rocker stays, on wires. Corrected 2026-08-27.)* **No conformity claim rests on rev A mechanics**, exactly as none rests on rev A's antenna keep-out (§7.1). When quoting this section, quote the failing state honestly; a green result on a case the board could not be inserted into is precisely what the predecessor gate produced.
>
> **Location: on `main` as of 2026-08-25** (merge commit `1f703c4`). `just gates`, `just occupants`, `enclosure/gen_occupants.py` and `archive/enclosure/FIT-TEST.md` are all present, so the commands above run from a bare clone. Verified by running `just gates` on `main` at that commit: it exits 1 and reports the two failures named above.
>
> **If this is ever replaced by an archived result rather than a runnable command**, the report must record **what it was run against** — the commit SHA, and ideally a hash of the generated `occupants.scad`. A green report with no provenance is weaker evidence than a red command with it, because the command can always be re-run against a known tree and the report cannot be re-attached to one. A submitted technical file eventually wants both: the command for reproducibility, the dated artefact for the record.

> **Second disclosure, rev B (2026-08-27): part of the occupant model is now hand-entered, and it can drift.** The power rocker is panel-mounted in a wall. `gen_occupants.py` reads *footprints*, and a switch screwed to a wall is not a footprint — which is precisely why rev A's two rocker defects (F5, F6) had to be found by hand on a physical build. The rocker's bezel, body, three terminals, its soldered leads, the cell, the thermal pad, the piezo duct and the wire corridor are therefore **declared by hand in `enclosure/case.scad` §[3] and §[11], from `docs/datasheets/RS601HL-rocker.pdf` drawing RS601HL-1010011BB**, with the datasheet's own dimension table transcribed beside them so a reviewer can check the model against the drawing in ten seconds. That is weaker evidence than the generated half and the file should say so: **the generated part cannot drift from the board, the declared part can drift from the datasheet.** The mitigation is the transcription and the drawing number, not a claim that it cannot happen.
>
> **And the generated half was itself wrong until 2026-08-27.** `gen_occupants.py` carried `X0, Y0 = 50.0, 50.0` as the Edge.Cuts origin. When the board grew to the 96 × 68 chamfered outline the origin moved to (40, 40) and the constant did not, so **every occupant was offset by 10 mm in both axes and all three gates were checking geometry that does not exist.** Found by cross-checking the generated positions against `docs/REVB-INTERFACE.md` §3 rather than by any gate; fixed, and verified against the Edge.Cuts vertices and against U1 at (79.288, 16.712). A second finding from the same check: the generator emits a *bounding box* built from pads ∪ F.SilkS, which is correct for a cardinal part and overstates a 45°-rotated one by up to 3.6 mm on the diagonal — enough to report the reserved support post at board (70, 20) as a collision against a real 3.04 mm clearance. `case.scad` overrides U1 with its true rotated body.
>
> **Both belong in the file for the same reason the first disclosure does.** A verification method that keeps finding its own blind spots, and is strengthened each time, is stronger evidence of a controlled process than one with no failure history — and an assessor who later discovers an undisclosed 10 mm offset will discount everything else.
>
> **What the gates assert, and what they do not.** `just gates` runs the **as-built** board configuration (`sw3_prop=false`, `rocker_mode="se"`), so the shells are checked against the same `occupants.scad` the generator produced from `schematics/qreg.kicad_pcb`. The rendering variants in `enclosure/render_views.sh` — other rocker seats, the proposed collapse-key position — are **design proposals** and are deliberately not what the evidence gate asserts. If a proposal is adopted, the board changes, `just occupants` regenerates, and the gate re-runs against the new truth.

**Disclose the known false pass.** An earlier single-gate version **passed a case the board could not physically be inserted into** — it checked shell-versus-occupant only, so an occupant-versus-occupant interference (J4's through-hole joints landing on the rocker body, with a 9.00 mm datasheet body against 8.8 mm modelled) went undetected until a physical fit test on 2026-08-25. The `internal` and `minclear` gates exist because of it.

Record this in the technical file rather than quietly presenting the current method as though it had always been adequate. A verification method that found its own blind spot, and was strengthened in response, is **stronger evidence of a controlled process** than one with no failure history — and an assessor who later discovers an undisclosed false pass will discount everything else in the file. The same reasoning governs `docs/VALIDATION.md`, which already keeps its two withdrawn conclusions.

**Caveat on scope:** these gates prove geometry, not force. They do not show that a cell is uncompressed under lid clamping load, that leads survive a reassembly cycle, or that insert pull-out holds over repeated openings. Those remain physical tests.

### 4.6 What this means for packaging and the listing

The packaging and the Lectronz listing must both make the no-cell configuration unmissable, for safety *and* to avoid a consumer-expectation mismatch that would generate returns:

- **"No se suministra célula de litio / No lithium cell supplied"** — prominent, on the box and in the listing's first screen.
- **Compatible cell specification** — chemistry, nominal voltage, maximum dimensions, connector, **and the mandatory protection circuit**.
- **Warnings** (Art. 19(d), reproduced on packaging, in the manual, and in the listing): use only protected cells meeting the stated specification; verify polarity before first connection; do not fit a damaged or swollen cell; do not compress the cell on reassembly; disconnect before opening.
- **No claim of battery runtime** unless it is expressly conditioned on the named cell.
- The box must be **designed for a product with no cell in it** — no cell-shaped void, nothing that reads as a missing item.

**Do not let this drift.** The moment marketing copy says "battery powered" without the qualifier, we have created the expectation that a cell is included, and both the safety argument and the Battery Regulation position start to erode.

### 4.7 Is the protected cell output PS1 (≤ 15 W)? — the fire-enclosure determination

**Answer: yes at steady state, with about 1.8× margin, and the result does not
depend on which cell the user fits. It is *not* yes during the first ~16 ms of
a fault, where up to ~25 W is momentarily available. Whether that matters turns
entirely on the measurement window in the standard text, which we have not
read.** Confidence: **high on the arithmetic and the circuit, low on the
criterion.** Do not spend money on enclosure material on the strength of this
alone — see "What would change the answer" at the end.

Written 2026-08-29. Nobody had done this sum before; §4.3 characterised the
protection qualitatively but never asked how much power gets through it.

#### 4.7.0 The criterion, stated as the assumption it is

The working criterion is: **EN IEC 62368-1 classifies a power source as PS1
when the power available under normal and single-fault conditions does not
exceed 15 W, measured after the source has been loaded for a defined settling
time (understood to be 3 s); a PS1 source does not require a fire enclosure,
and above PS1 the enclosure must meet UL94 V-1, rising to V-0 within 5 mm of
an ignition source.**

**[SECONDARY — the standard has not been read.]** This framing comes from IEEE
PSES practitioner discussion and a test-lab summary. EN IEC 62368-1 is
paywalled. **Every number below is ours and is verified; the 15 W line they
are measured against is not.** Three things in the criterion are load-bearing
and unconfirmed:

1. **The settling time.** If power is measured after ~3 s, we pass
   comfortably. If it is measured as a peak or instantaneous value, we fail —
   §4.7.4.
2. **Whether an electronic protective device may be credited.** Our entire
   margin comes from crediting the S-8240A's cut-off. Some safety standards
   require a protective device to be evaluated for reliability, or to be
   redundant, before it may be credited.
3. **Whether PS1 alone discharges the fire-enclosure requirement.** 62368-1
   couples PS classes to material and enclosure requirements through clause 6
   with conditions we have not seen.

**Buy the standard (~CHF 400 via AENOR/CENELEC) before the enclosure spend is
committed.** It is cheap relative to the spool-and-vendor decision it gates.

#### 4.7.1 The circuit, verified against the netlist not the summary

Checked against `schematics/gen_qreg_sch.py` and `schematics/qreg.net` on
2026-08-29. The §4.2/§4.3 description is **correct**, and two details it does
not state turn out to matter:

| | |
|---|---|
| Protector | `U9` **S-8240ADQ-M6T1U** (ABLIC), SOT-23-6 |
| Switch element | `Q5` **DMG9926UDM-7** (Diodes), dual N-ch common-drain, SOT-26 |
| Position | **In the cell's NEGATIVE leg.** `J3.2` (cell −) = net `BATT_NEG`; `Q5.1` = S1; `Q5.3` = S2 = board `GND`; drains commoned on `N_PROT_D` |
| Cell + | `J3.1` = net `VBAT`, whose *only* other nodes are `J4.1` (rocker) and `R52.1`. **No series element in the positive leg at all** |

**Detail one — the protection is total, and that is what makes the sum
tractable.** Because the FET pair sits in the negative leg between the cell
and board ground, **every milliamp the board or an external fault draws
returns through `Q5`**. There is exactly one bypass: `VBAT → R52 (1 k) → VDD
→ U9's internal R_VMD (750 kΩ–3 MΩ, ABLIC Table 12) → VM → R53 (470 Ω) → GND`.
That path is ≥ 750 kΩ, i.e. ≤ 6 µA, ≤ 25 µW. It is not a power source and
cannot become one. **There is no unprotected output.**

**Detail two — the sense element is the switch element.** The S-8240A does not
use a sense resistor. It measures `V(GND) − V(BATT_NEG)`, the drop across
`Q5`, on its VM pin. **The over-current threshold is therefore a *current*
threshold set entirely by parts on our BOM — the protector's detection voltage
and the FETs' R_DS(on) — and not at all by the cell.** This is the reason the
answer in §4.7.3 is cell-independent, and it is the same property that made
the old `DMG1024UV` a false-trip hazard (§4.3).

#### 4.7.2 The governing figures — all read from primary documents

Both datasheets are now **in the repository**, so these are citable rather
than remembered:

- `docs/datasheets/S-8240A_ABLIC_Rev3.3_00.pdf`
  — ABLIC Inc., *S-8240A Series*, **Rev.3.3_00**, © 2015-2024.
  SHA-256 `1ff76972d2cab2a8dfbeb6181fdc897519649abfa27b8994b78a9b7d205f0452`.
  Fetched from `ablic.com/en/doc/datasheet/battery_protection/S8240A_E.pdf`
  with `curl`, read with `pdftotext -layout`.
- `docs/datasheets/DMG9926UDM_Diodes.pdf`
  — Diodes Incorporated, *DMG9926UDM*, **DS31770 Rev. 4-2**.
  SHA-256 `6d56a90ef03170194c4b2df9d632c6a97b3a34b62dbf0a7cbded8d01c2d503b8`.
  Fetched from `diodes.com/datasheet/download/DMG9926UDM.pdf`.

| Quantity | Value | Source | Status |
|---|---|---|---|
| `V_DIOV` discharge over-current detection, ADQ | **0.050 V** | ABLIC **Table 2 (1/2)**, row `S-8240ADQ-M6T1U` | **[VERIFIED]** |
| `V_DIOV` tolerance | **± 0.005 V** → max **0.055 V** | ABLIC **Table 12** | **[VERIFIED]** |
| `V_SHORT` load short-circuit detection, ADQ | **0.300 V** | ABLIC **Table 2 (1/2)** | **[VERIFIED]** |
| `V_SHORT` tolerance | **± 0.040 V** → max **0.340 V** | ABLIC **Table 12** | **[VERIFIED]** |
| Delay-time combination for ADQ | **(4)** | ABLIC **Table 2 (2/2)** | **[VERIFIED]** |
| `t_DIOV` over-current delay, comb. (4) | **8 ms** typ | ABLIC **Table 5** | **[VERIFIED]** |
| `t_SHORT` short-circuit delay, comb. (4) | **280 µs** typ | ABLIC **Table 5** | **[VERIFIED]** |
| Delay tolerance, Ta = +25 °C | **×0.7 … ×1.3** | ABLIC **Table 12** | **[VERIFIED]** |
| Delay tolerance, Ta = −10…+60 °C | **×0.55 … ×2.0** → `t_DIOV` **≤ 16 ms**, `t_SHORT` **≤ 560 µs** | ABLIC **Table 13** | **[VERIFIED]** — this is the band that covers the declared 0…+40 °C |
| `R_VMS` (VM→VSS internal) | **10 / 20 / 30 kΩ** min/typ/max | ABLIC **Table 12** | **[VERIFIED]** |
| `Q5` R_DS(on) per FET | **22 typ / 28 max mΩ** @ V_GS 4.5 V; **25 / 32 mΩ** @ 2.5 V | Diodes DS31770 **Electrical Characteristics** | **[VERIFIED]** |
| `Q5` R_DS(on) **minimum** | **not specified** | — | **[UNVERIFIED — no min in the datasheet]** |
| `V_CU` overcharge detection, ADQ | **4.280 V**, ±0.025 V over −10…+60 °C | ABLIC Tables 2, 13 | **[VERIFIED]** |

One correction to the record while here: **§4.3 and the `gen_qreg_sch.py`
comment both describe the trip as "0.050 V / 0.064 Ω ≈ 0.78 A" and stop
there.** That uses the 2.5 V R_DS(on) figure and ignores tolerance in both
directions. It is the right order of magnitude and it correctly settled the
`DMG1024UV` question, but it is the *typical* trip, not a bound, and a bound
is what a PS classification needs. Nothing below contradicts it; §4.7.3
replaces it with worst-case limits.

**One derived correction that is genuinely new: the VM sense divider.**
`R53` (470 Ω) sits between the true sense node (`GND`) and the VM pin, and
`U9` pulls VM toward VSS through its internal `R_VMS`. The protector therefore
sees only `R_VMS/(R_VMS + 470)` of the actual drop across `Q5`, so the real
trip current is **higher** than the naive `V_DIOV / R_pair`: +2.4 % at typical
`R_VMS`, **+4.7 % at the 10 kΩ minimum**. Small, but it moves in the unsafe
direction and it is included below. `R53` is there for VM-pin protection and
should not be reduced without redoing this.

#### 4.7.3 Steady state — the number that decides it

At any current the FET pair is a resistor, and power delivered to an external
fault is `P = I × (V_oc − I·R_s)`, with `R_s = R_cell + R_wiring + R_pair`.
`P` rises monotonically with `I` until the impedance-matched point
`I = V_oc/(2R_s)`, which for any real cell is several amps — far above the
trip. So **the maximum sustainable power is the power at the highest current
the protector tolerates indefinitely.**

That current is reached when the drop across `Q5` hits `V_DIOV`:

```
I_trip  =  V_DIOV(max) / R_pair(min)  ×  (1 + 470 / R_VMS(min))
        =  0.055 V / R_pair(min)      ×  1.047
```

and the power available at the terminals is strictly bounded by

```
P  =  I_trip × (V_oc − I_trip·R_s)   ≤   V_oc(max) × I_trip
```

Take `V_oc(max) = 4.40 V`. That is deliberately above our own overcharge trip
(`V_CU` max 4.305 V) to cover a user who fits an **externally-charged 4.35 V
or 4.4 V "high-voltage" cell** — our protector inhibits *charging* above
4.28 V but does not prevent such a cell being connected already full.

| `R_pair` (round trip) | `I_trip` | `V_oc × I_trip` upper bound |
|---|---|---|
| **56 mΩ** (2 × 28 mΩ datasheet max) | 1.03 A | **4.5 W** |
| **44 mΩ** (2 × 22 mΩ typical) | 1.31 A | **5.8 W** |
| **30 mΩ** (assumed low corner, below) | 1.92 A | **8.5 W** |

**Worst case ≈ 8.5 W against a 15 W limit — PS1, with 43 % headroom.**

**The low corner, and why the conclusion does not rest on it.** Diodes give no
minimum R_DS(on). 30 mΩ round-trip is my assumption — 2 × 22 mΩ typical,
×0.8 for a low part-to-part tail, ×0.9 for operation at the declared 0 °C
minimum where silicon R_DS(on) falls (DS31770 Figs. 5-6 show the trend but
the curve values cannot be read out of the text layer). **[ASSUMED — the
0.8 and 0.9 factors are engineering judgement, not datasheet limits.]**

**Rather than defend that guess, invert the question.** The R_DS(on) at which
this becomes a 15 W source is:

```
R_pair(15 W)  =  0.055 V × 1.047 / (15 W / 4.40 V)  =  16.9 mΩ
```

i.e. **8.4 mΩ per FET, against a typical of 22 mΩ and a guaranteed maximum of
28 mΩ.** The determination would only fail if the parts came in at **38 % of
typical R_DS(on)**. MOSFET on-resistance does not distribute like that; the
guaranteed max is only 1.27 × typical. **The PS1 result therefore holds on the
part's specified behaviour, not on my estimate of its low tail.** That
inequality — `R_pair ≥ 17 mΩ` — is the real requirement, and it belongs in the
substitution rules (§4.7.6).

#### 4.7.4 The transient — where this actually gets interesting

Above `I_trip` the protector does cut off, but not instantly. Two detectors:

| detector | threshold current (at 44 mΩ typ) | worst-case delay, 0…+40 °C |
|---|---|---|
| discharge over-current, `V_DIOV` 0.055 V max | **1.31 A** | `t_DIOV` × 2.0 = **16 ms** |
| load short-circuit, `V_SHORT` 0.340 V max | **7.73 A** | `t_SHORT` × 2.0 = **560 µs** |

So a fault drawing **just under 7.7 A** evades the fast detector and is
carried by the slow one: **up to 16 ms of conduction.** Power in that window,
`P = I(V_oc − I·R_s)` at `I = 7.7 A`:

| `R_s` total (cell + wiring + FETs) | peak available power |
|---|---|
| 0.15 Ω | **25.0 W** |
| 0.20 Ω | 22.1 W |
| 0.244 Ω | 19.4 W |
| 0.30 Ω | 16.1 W |
| **0.323 Ω** | **15.0 W — the break-even** |
| 0.35 Ω | 13.8 W |
| 0.50 Ω | 9.7 W |

**Between roughly 0.5 ms and 16 ms, this output can deliver about 15–25 W for
a typical small pouch cell.** After 16 ms it is ≤ 8.5 W, and after cut-off it
is zero until the load is removed (the ADQ variant's release condition is
**load disconnection**, ABLIC Table 2 (2/2) — it latches, which is the
favourable behaviour).

**This is the whole exposure, and it is entirely a question about the
standard.** Under the assumed "measured after ~3 s" reading, a 16 ms transient
is not the measured quantity and **we are PS1**. Under a peak-power reading we
are not. **[UNVERIFIED — this is the single item to resolve when the standard
is bought.]** I am not going to guess which; a 3 s window is what the
practitioner sources describe and is also the physically sensible criterion
for an *ignition* hazard — 25 W for 16 ms is 0.4 J, which will not ignite
anything — but "physically sensible" is not the same as "what the clause
says", and this file has been bitten before by exactly that substitution.

#### 4.7.5 Dependency on cell choice — the requirement to write down

**The steady-state PS1 result is cell-independent.** `I_trip` is set by
`V_DIOV` and `R_DS(on)`, both ours; `V_oc` is bounded by chemistry; and
`R_cell` appears only in `−I·R_s`, which can only *reduce* the delivered
power. **No cell capacity and no cell discharge rating changes the ≤ 8.5 W
conclusion.** A user fitting a 3000 mAh 10C cell instead of a 500 mAh 1C cell
gets the same answer.

**The transient result is cell-dependent, and counter-intuitively so.** It is
governed by DC internal resistance, and **a bigger, better cell has lower
internal resistance and therefore a worse transient.** "Buy a larger cell" is
not a safety improvement here.

Two constraints for the cell-selection criteria, at different strengths:

1. **[REQUIREMENT — unconditional]** *The cell's fully-charged open-circuit
   voltage shall not exceed 4.40 V.* Excludes nothing normal; excludes
   4.45 V+ "high-voltage" pouch chemistries, on which our own overcharge
   protection is mis-set anyway (`V_CU` 4.280 V would hold such a cell in
   permanent charge cut-off). **This belongs in the manual's compatible-cell
   specification alongside the existing dimensional and connector limits.**

2. **[CONDITIONAL — only bites if §4.7.0 item 1 resolves against us]** *The
   cell's DC internal resistance, including its own protection circuit, shall
   be ≥ 0.25 Ω at 25 °C* (giving `R_s ≥ 0.323 Ω` with wiring and `Q5`).
   **Flag this honestly: it is a demanding number.** A 500 mAh protected
   pouch is typically 100–250 mΩ including its PCM, so this constraint is at
   the edge of what a normal cell provides and **cannot be relied on**. If the
   standard turns out to measure peak power, the fix is **not** a cell
   specification — it is hardware: a faster `t_DIOV` option (ABLIC Table 6
   offers **4 ms**, a custom-order variant), a lower `V_SHORT` variant, or a
   series PTC. Say that now rather than discovering it during a campaign.

**One genuinely favourable interaction, stated because this file should record
what is right and not only what is wrong.** §4.3 Step 3 already mandates
**protected cells only**. A protected cell brings its own PCM FET pair in
series with ours: it raises `R_s` (improving the transient), and it provides a
**second, independent over-current cut-off** with no coordination problem —
whichever threshold is tighter trips first, as §4.3 notes. The existing
requirement was written for over-discharge; it happens also to be the best
available mitigation for the one weakness this calculation found.

#### 4.7.6 Consequences for parts substitution

`Q5` and `U9` are now **PS-classification-critical**, not merely
protection-critical. Add to `production/README.md` §5.1 alongside the existing
range-limited annotations:

- **`Q5` substitution rule: round-trip R_DS(on) must be ≥ 17 mΩ *and* ≤ 64 mΩ.**
  Two-sided, and both sides are real. Too high and the over-current trip falls
  toward the board's own 249 mA charge current (the `DMG1024UV` failure,
  §4.3). **Too low and the trip current rises until the output leaves PS1.**
  The lower bound is new and was not previously written anywhere. `DMG9926UDM`
  at 44 mΩ typical / 56 mΩ max sits inside both, but note it is **closer to
  the upper bound than the lower** — a "better", lower-R_DS(on) FET is the
  substitution that breaks this, and it is exactly the kind that looks like an
  upgrade.
- **`U9` substitution: `V_DIOV` must not be raised.** A variant with
  `V_DIOV` 0.200 V (`ACS`, `ACT`, `AGJ`) would put `I_trip` at ~4.8 A and
  ~21 W steady state — **out of PS1 outright**. This adds a third reason to
  the §4.3 do-not-substitute list, which previously ruled out `ADZ`/`AEA`/`AEH`
  on `V_CU` grounds only.
- **`R53` must not be reduced** — see §4.7.2.

#### 4.7.7 Scope — what this section does *not* clear

The fire-enclosure question is about the **product**, so PS1 must hold for
every source in it, not just the cell. Two others exist:

- **The +18 V avalanche rail.** 7-stage Dickson, 68 pF flying caps at
  648.15 kHz. Available current is bounded by `C·f·ΔV` ≈ **150 µA**, so
  ≈ **2.7 mW** at 18 V. **PS1 by three orders of magnitude, and it is the
  highest voltage on the board** — worth stating explicitly, because a
  reviewer will look at "18 V" first. **[DEFENSIBLE — arithmetic from the
  schematic, not measured.]**
- **USB `VBUS`, and this one is open.** `J2` presents 5.1 kΩ `Rd` on both CC
  lines (`R41`, `R42`) with **no PD controller**, so the product advertises as
  a plain sink and an attached source may offer up to **5 V / 3 A = 15.0 W —
  exactly on the PS1 boundary, with zero margin.** This is an *input* from a
  separate product rather than a source we build, and how 62368-1 treats that
  is precisely the kind of thing the unread clause decides. **[UNRESOLVED —
  do not present the product as all-PS1 until this is settled.]** It is
  plausibly the harder half of the question, and it is not affected by
  anything in §4.7.1–4.7.6. **§4.7.9 sizes the fix.**

#### 4.7.9 The `VBUS` limiter — what to fit, and why it is worth fitting either way

Written 2026-08-29, in answer to §4.7.7's second bullet. **The short version:
fit a `TPS259531DSGR` eFuse in series with `VBUS` immediately after `J2`, set
to ~1.2 A. It bounds the USB input to ≤ 7.1 W where today it is 15.0 W,
it costs about €0.70, and it fixes three board-level exposures that have
nothing to do with the standard.**

**a) What the board actually draws on `VBUS`.** Worst realistic concurrent
case — charging at the full programmed rate, BLE transmitting, all five pips
at maximum current — measured against primary documents rather than habit:

| load | current from `VBUS` | source |
|---|---|---|
| `U3` MCP73833 fast-charge current, `R43` = 4.02 kΩ on `PROG`, **worst case** | **276.4 mA** | Microchip **DS22005B** Eq. 5-1 and DC Characteristics **[VERIFIED — see below]** |
| `U3` own supply, `ISS` max while charging | **3.0 mA** | Microchip DS22005B, DC Characteristics **[VERIFIED]** |
| `U1` ESP32-C6-MINI-1, BLE TX peak at the firmware's own +9 dBm setting (`CONFIG_BT_LE_DFT_TX_POWER_LEVEL_P9`) | **189 mA** | Espressif *ESP32-C6-MINI-1 & MINI-1U Datasheet v1.5*, **Table 6-5** **[VERIFIED]** |
| `U10` PCA9955B `VDD` | **21 mA** max | NXP *PCA9955B* Rev 2.3, **Table 33** **[VERIFIED]** |
| five pips, `R54` = 3.0 kΩ, `IREFx` = FFh → `I_O = 255 × (0.9/4)/3.0` = **19.13 mA** each = 95.6 mA at 5 V, through `U11` (a 2× charge pump, so ≈ 2 × I_out + I_Q) | **~196 mA** | NXP §"maximum I_O(LEDn)" + TI *LM2775* **[VERIFIED]** |
| analogue front end, pump drive, piezo | ~10 mA | estimate |
| **total** | **≈ 695 mA** | |

Two peaks sit above that and are worth naming rather than burying: an
802.11b Wi-Fi TX burst would be **382 mA** instead of 189 (Espressif Table 6-4
— the product does not use Wi-Fi, and enabling it would need a new RED
assessment anyway), and `U11`'s own **600 mA typical input current limit**
(TI LM2775, `ICL`) can be reached briefly while it charges its output
capacitance at start-up. The pathological sum of every peak at once is
**~1.29 A**; the shipped configuration's worst case is **695 mA**.

✅ **The charge current is now VERIFIED, and it is not 249 mA in a worst-case
sum.** `docs/datasheets/MCP73833-4_Microchip_2009.pdf` (Microchip
*MCP73833/4*, **DS22005B**, © 2009, SHA-256
`e047b54a135360a95396e2f303a610ef761aea4c48b51e32de67b9c5a5071a75`) gives
**Equation 5-1: `I_REG = 1000 V / R_PROG(kΩ)` in mA**, and the DC
Characteristics table brackets it at **±10 %** (90 / 100 / 110 mA at
`PROG` = 10 kΩ; 900 / 1000 / 1100 mA at `PROG` = 1.0 kΩ). `R43` = 4.02 kΩ 1 %
therefore gives **248.8 mA nominal** — the repo's long-standing figure is
right — and **276.4 mA worst case** (`1000 / 3.9798 × 1.10`), which is the
number a worst-case sum has to use and the one in the table above.

Three caveats on the document itself, stated rather than assumed. It is a
**2009 printing of DS22005B**, so a later revision may differ — Microchip
returns 403 to `curl` on every direct URL and this copy came from a
third-party mirror. It was verified by **content and not by filename**: the
title block reads *"MCP73833/4 Stand-Alone Linear Li-Ion / Li-Polymer Charge
Management Controller"*, 32 pages, and it contains the electrical
characteristics, Equation 5-1 and the Product Identification System, which is
everything cited here. That check is not ceremony: an earlier attempt at this
document "succeeded" and returned **a LEM LV 25-P voltage transducer** from a
distributor mirror, and a fetch that returns the wrong part with a 200 is
indistinguishable from one that works until somebody reads it. **Anything not
in those pages is still unverified and must say so.** Note also that
**DS20001984G is MCP73831/2 — a different part** — and must not be used for
this one; it was deleted from `docs/datasheets/` for that reason.

**b) The limit to set.** `TPS259531` with `R_ILM` = **1.78 kΩ** gives
`I_LIMIT` = **1.09 / 1.17 / 1.24 A** min/typ/max (TI *TPS2595* SLVSE57C,
Electrical Characteristics — tabulated at that exact resistor value, not
interpolated off the equation) — **1.57× above the shipped worst case of
695 mA**, so it
cannot throttle charging-plus-radio-plus-pips. The delivered power is then
bounded in **both** variables, which is what a PS classification wants: the
`x3` option **clamps its own output at `V_CLAMP` ≤ 5.7 V** whatever the input
does, so

```
P(max) = I_LIMIT(max) × V_CLAMP(max) = 1.24 A × 5.7 V = 7.1 W
```

against the assumed 15 W line — **a 2.1× margin, from zero.** At the normal
5.0 V it is 6.2 W.

*The engineer's original advice of "~1 A / 5 W" is too tight and is
withdrawn:* 1 A minus tolerance is ~0.9 A against a 695 mA worst case and a
1.29 A absolute peak, and the margin the extra 0.24 A buys on the compliance
side is not worth a rail sag during a radio burst. If first-article
measurement shows sustained draw above 0.9 A, `R_ILM` → **1.50 kΩ**
(≈1.38 A typ, 8.5 W) is a single 0603 value change with no layout impact.
**That measurement is the acceptance criterion; write it into bring-up.**

**c) eFuse or PTC.** **eFuse, and it is not close.** A PTC does not limit
current — it passes several amps for 0.1–10 s before it trips, and its hold
current derates ~25 % at 40 °C, so a PTC sized to hold 665 mA of normal load
would trip at ~2.5 A and would not bound the *available* power at all during
the window that matters. It is a wire-and-connector protector, not a power
limiter. **On §4.7.0's item 2 — whether an electronic protective device may
be credited — the TPS2595 is the strongest evidence obtainable without
buying the standard: TI state UL 2367 recognition (Solid State Overcurrent
Protectors, file E169910), "IEC 62368-1 Certified", and "Safe During Single
Point Failure Test (IEC 62368-1)", and the datasheet specifies the device's
behaviour with `R_ILM` open and `R_ILM` shorted to ground under exactly that
single-point-failure test.** A part characterised against 62368-1's own
failure test is far more creditable than a PTC, whose trip time is a curve
and not a limit. If item 2 nonetheless resolves against active devices, the
answer is **both** (a 1206 PTC is €0.15 and one more pad), not the PTC alone.

**One arithmetic consequence of that single-point-failure characterisation,
which this section cited as evidence without ever computing.** TI tabulate
both outcomes: `R_ILM` **open** gives `I_LIMIT` = **0 A** — the safe failure,
the input simply shuts down. `R_ILM` **shorted to ground** raises the device to
its circuit-breaker threshold `I_CB` = **3 A**, and

```
I_CB x V_CLAMP(max) = 3.0 A x 5.7 V = 17.1 W  -  ABOVE the 15 W PS1 line
```

So a single solder defect on `R64` — a bridge to the adjacent ground pad — puts
the USB input back outside PS1, at about 2.3x the fused figure. **This does not
change the determination**, because 62368-1's single-fault reasoning asks what
the fault *does*, and a 3 A breaker still bounds the current where an unfused
input does not: the pre-eFuse exposure was 15.0 W **with no limit of any kind**,
and the faulted exposure is 17.1 W **with one**. It is recorded because it is
the one way the eFuse's own protection is undone, because it is cheap to guard
in layout (keep `R64`'s ILM pad away from the ground pour and do not neck the
clearance there), and because a number cited as evidence should have been
multiplied out the first time. `test_thresholds.py` now computes and prints it
on every run, and asserts that this paragraph still exists.


**d) Where it went, and the one thing that did not go to plan.**
`TPS259531DSG` is **WSON-8 2 × 2 mm — the same `Texas_DSG0008A` footprint the
board already carries for `U11`**, so no new footprint and no new assembly
process. The block is `U12` plus five 0603s: `R64` 1.78 kΩ (ILM), `R65`
100 kΩ / `R67` 43.2 kΩ (the EN/UVLO divider), `C48` 100 nF (IN bypass) and
`C49` 1 µF (OUT).

**It is NOT in the pocket east of `U8` that this section first named, and the
correction is worth recording because the reasoning that picked that pocket
was wrong in an instructive way.** A free-space scan over component
*courtyards* showed 5.7 × 10.1 mm of clear board at x 59.7–65.4, y 7.1–17.2,
and courtyards are not what a via has to clear. That pocket is crossed by the
**`+3V3` F.Cu diagonal and its via stub** (x 63.4–63.8, y 13.1–14.2) on the
north-west and the **`VSYS` F.Cu diagonal** on the south-east, leaving a band
2–3 mm wide; `U12`'s pad columns have **no via escape through either, in any
of the four rotations**, and two of the four put a pad on the `VSYS` diagonal
outright. A courtyard scan cannot see any of that.

The block sits at **board (45.2, 17.0)**, in the pocket west of `U3`, with the
0603s **rotated 90°** in two columns flanking it — which is what makes them
fit (a 0603 courtyard is 3.05 × 1.55 mm, so upright they are 1.55 mm wide and
1.55 + 3.09 + 1.55 = 6.19 mm fits the 6.5 mm available, where three 3.05 mm
parts would need 9.19). The flanking arrangement is TI's requirement, not
tidiness: SLVSE57C §11.1 asks for `R_ILM` and the EN divider at their pins
because the routing to `R_ILM` has *"parasitic effects on the current limit"*.

**The cost, stated plainly: the unprotected `VBUS` copper between `J2` and the
eFuse is now about 16 mm rather than the 3 mm the original site would have
given.** It is all internal and none of it is accessible, but a short on that
16 mm is still a short on an unlimited source, and this section previously
said the distance "must be millimetres, not centimetres". That sentence is
withdrawn and replaced by the measurement. Everything downstream — the
charger, the system diode, the power-path gate and its pull-down — is behind
the limiter.

⚠ **One schematic detail that is easy to get wrong and would be silent.**
`Q1`'s **gate** currently sits on raw `VBUS` (`Q1.1 = VBUS`, `Q1.2 = VSYS`,
`Q1.3 = VBAT_PROT`). The gate must move to the **switched** node, downstream
of the eFuse. Left on the raw node, an eFuse trip collapses `VSYS` while
`VBUS` is still present and still holding the p-FET off — so the battery
cannot take over and **the product dies on a protection event that it was
designed to survive**. On the switched node it hands over to the cell, which
is the behaviour the power path exists for.

**e) Is it worth doing if the standard turns out not to care?** **Yes, on
three grounds that are all about this board and none about the standard.**

1. **There is no over-voltage protection on `VBUS` at all today.** `U4`
   (TLV75533P) and `U11` (LM2775) are both **6 V absolute-maximum** parts
   sitting on `VSYS`, one Schottky drop below `VBUS`. A non-compliant
   charger, a broken A-to-C adapter or a car charger that puts 9 V or 12 V on
   `VBUS` destroys both. The `x3` clamp holds the downstream rail at
   ≤ 5.7 V within **5 µs** (TI, `t_OVC`) up to a 20 V absolute-maximum input.
   This is the "protects the board against a bad cable or charger" claim, and
   with this part it is **true rather than merely persuasive** — the clamp is
   a specified parameter with a number and a response time.
2. **3 A is outside this board's own copper — and so, at ΔT 10 °C, is the
   limiter's own worst case.** *(Corrected 2026-08-29. The original wording
   said "the limiter's 1.24 A worst case lands inside the copper's own
   rating". For the copper the same commit laid, that is not true, and the
   next reader would have sized something against it.)*

   Measured off `qreg.kicad_pcb` rather than assumed, by total length at each
   width: `VBUS` is **25.48 mm at 0.35 mm, 19.29 mm at 0.25 mm**, plus a
   0.58 mm neck at 0.21 mm on the `U7` stub, which carries no current.
   `VBUS_SW` is **7.83 mm at 0.35 mm and 23.02 mm at 0.25 mm**. The eFuse
   feed itself — the tap to `U12`'s IN pins, ≈11.7 mm — is **0.25 mm**, not
   0.35 mm. The 0.35 mm figure quoted before belongs to the pre-existing
   `J2` trunk.

   Eurocircuits build `04-1550-018-035-STD-FR4`: 18 µm outer **start** foil
   plated to ~35 µm finished (`production/ORDER-REMARKS.md` item 8).
   IPC-2221 external-layer at 35 µm gives:

   | width | ΔT 10 °C | ΔT 30 °C |
   |---|---|---|
   | 0.35 mm (trunk, `D3`/`R27` branch) | ≈1.12 A | ≈1.8 A |
   | **0.25 mm (the eFuse feed, and `U12` OUT → `C49` → `U3`)** | **≈0.88 A** | ≈1.4 A |

   So the eFuse's **1.09 A minimum** current limit is already above the
   0.25 mm run's ΔT 10 °C rating, and at the 1.24 A maximum that run sits at
   **ΔT ≈ 22 °C**. 3 A on the same copper implies a ≈94 °C rise, which is the
   point that stands unchanged.

   **This is not a defect, and it is worth being exact about why.** 22 °C on
   an 11.7 mm internal run, reached only during a fault the eFuse is actively
   regulating and that its 157 °C thermal shutdown truncates within
   milliseconds, is fine. What was wrong was the *sentence*, not the copper:
   an acceptance criterion stated as "inside the rating" when it is really
   "outside the ΔT 10 °C rating and acceptable for a stated reason" is the
   kind of claim that gets reused.
3. **Inrush, partially.** `dVdt` is left floating, which gives
   `SR_ON` = 21.9 V/ms at 5 V (TI SLVSE57C, Switching Characteristics); the
   only capacitance the eFuse has to charge is `C49`'s 1 µF, so turn-on
   inrush is **22 mA**. ⚠ **This does NOT soft-start `C15`.** Its 10 µF sits
   *upstream*, on the connector node, which is where a USB sink's bulk
   belongs — so the hot-plug spike into `C15` is unchanged. An earlier draft
   of this section said the eFuse "removes" the inrush; it removes the
   downstream half only.

**Cost:** `TPS259531DSGR` €0.69 in singles (LCSC `C2155674`, 2005 in stock at
the time of writing) plus five 0603 passives — **about €0.75 a unit**.
**LANDED on `qreg.kicad_pcb` 2026-08-29** by `schematics/add_vbus_efuse.py`;
ERC 0, DRC unchanged at the documented 17, netlist matches, both sanctuary
audits clean, `just fab` at its documented exit 2. **[DEFENSIBLE — the part
and every figure quoted for it come from TI *TPS2595* SLVSE57C,
`docs/datasheets/TPS2595_TI.pdf`, SHA-256
`c640231b3bf5a5d9ff577c068b57360e6df4eed0186664ab5a0aeeb6f66bb2c1`. It has
NOT been prototyped, and the current limit has NOT been measured — the
first-article measurement in (b) is the acceptance criterion.]**

#### 4.7.8 Bottom line for the enclosure decision

| | |
|---|---|
| Steady-state power at the protected cell output, worst case | **≤ 8.5 W** |
| Against the assumed PS1 limit | **15 W — passes, 43 % headroom** |
| Cell-dependent? | **No**, for the steady-state result |
| Transient, ≤ 16 ms | **up to ~25 W — exceeds 15 W** |
| Confidence in the arithmetic | **High.** Both datasheets in `docs/datasheets/`, circuit verified against `qreg.net` |
| Confidence in the criterion | **Low.** EN IEC 62368-1 unread; three specific unknowns in §4.7.0 |

**Recommendation: do not commit enclosure material spend on this yet.** The
sum has been done and it points the right way, but it converts a
€1,000-scale materials decision into a bet on an unread clause. **Buy
EN IEC 62368-1 first** and check the three items in §4.7.0 — the settling
time, whether an electronic protective device may be credited, and the USB
input in §4.7.7. That is a ~CHF 400 purchase gating a larger and less
reversible one, and it is the same shape of mistake this file has recorded
four times already: a number that was right, in a context that was never
checked.

#### 4.7.10 The three unknowns, answered — and the fourth one that was not asked

Written 2026-08-29, immediately after §4.7.8. **§4.7.8 says "buy the standard
before committing enclosure spend". That advice stands, but it is now cheap:
30 minutes of lawful read-only access costs €2.48, not CHF 400.** More
importantly, three of the four questions can be answered *now* from free
first-party and CB-scheme sources, and the answers change the conclusion.

##### The access question first

- **EVS (Estonian standards body) sells timed browse access per document**:
  €2 ex-VAT for 30 minutes, €3 ex-VAT for 24 hours, read-only in a browser,
  no printing or saving. <https://www.evs.ee/en/browsing-a-standard>.
  Registration is email+password; the Estonian eID options are alternatives,
  not requirements. **[VERIFIED — page text.]** One caveat: the product page
  carries an IP-gating error string, and it was not possible to test whether
  a Spanish IP trips it. **[UNVERIFIED.]**
- **Permanent PDF, cheapest lawful sources**: EVS-EN 62368-1:2014 **€57.04
  incl. VAT**; EVS-EN IEC 62368-1:2020+A11 consolidated **€66.96**; LVS
  (Latvia) EN IEC 62368-1:2024 **€43.72** + A11 €23.52. Compare IEC webstore
  **CHF 475** (Ed. 3.0, 775 pp — verified directly) and NEN **€538.46**.
  Same CENELEC text, same English. **The ~8–10× arbitrage is real and
  legitimate.** **[VERIFIED — prices read on the vendors' pages.]** The EVS
  PDF is FileOpen DRM, one device, two printouts, **no Linux support** —
  check before paying.
- **UNE (Spain) has no online reading room.** Free access is limited to the
  index/scope online, plus full-text consultation *in person* at the UNE
  library, C/ Génova 6, **Madrid**. No Barcelona consultation point found.
  UNE's own price for this standard could not be read (headless commerce API
  returns 404 unauthenticated) — **not estimated**. English only; there is no
  castellano adoption. **[VERIFIED for the terms; price UNVERIFIED.]**
- **The CJEU route is real but almost certainly shut for this document.**
  *Public.Resource.Org and Right to Know v Commission*, C-588/21 P (Grand
  Chamber, 5 Mar 2024): the operative part only **sets aside** the General
  Court judgment and **annuls one Commission refusal decision** — it creates
  no general publication duty. Its ratio (paras 70, 80–81, 85, 89) is that a
  hEN *whose reference has been published in the OJEU* forms part of EU law,
  so the Art. 4(2) commercial-interest exception is overridden. A
  Reg. 1049/2001 request is free, electronic delivery is free (Art. 10(1)),
  the deadline is 15 working days (Art. 7(1)), and any person with a
  registered office in a Member State qualifies (Art. 2(1)) — portal:
  <https://www.ec.europa.eu/transparency/documents-request>. **But** ISO and
  IEC sued over exactly this practice (**T-631/24**, Dec 2024), and no
  IEC-derived standard has been proposed for OJ citation since. NEN's free
  harmonised-standards portal (~162–400 docs, open registration, read-only)
  contains **zero EN IEC entries**; the CEN-CENELEC/DS/CEI portals still
  carry only the four toy-safety standards from the case. **Fire the request
  off in parallel — it costs nothing — but do not plan on it.**
  **[VERIFIED — judgment text, Reg. 1049/2001, portal contents.]**

##### Correction: which edition is actually harmonised

Parsed directly from EUR-Lex, Annex I item 555 of Commission Implementing
Decision (EU) 2023/2723, and every amendment through 2025/1488:

- **Under the LVD, the only cited version is `EN 62368-1:2014` +
  `EN 62368-1:2014/AC:2015`.** `A11:2017` is **not** cited — the widely
  repeated "2014 + AC:2015 + A11:2017" (including in the ZVEI guideline) is
  wrong against the current OJ list. It sits in Annex I, not Annex II/III,
  so it still confers presumption of conformity. **[VERIFIED.]**
- **`EN IEC 62368-1:2020` and `:2024` are not cited under the LVD at all**,
  and will not be: the amendment work was suspended because the HAS
  consultant's comments could not all be accommodated (SIQ, a notified body,
  2021-10-11). **[VERIFIED.]**
- **No 62368 standard is cited under the RED (2014/53/EU) at any point** —
  checked against Implementing Decision (EU) 2022/2191 and all six
  amendments to 2025/2499. **[VERIFIED.]**

**Consequence for this product.** §1 and §6 of this file cite
"EN IEC 62368-1:2020+A11" against RED Art. 3(1)(a). **There is no OJ route to
presumption of conformity for safety under the RED — with or without that
standard.** Using 62368-1 here is a *voluntary state-of-the-art* choice
documented in the technical file, not a presumption. That is a defensible and
normal position (see the ZVEI guideline's Option 2/3 and its "delta analysis"
framing, free at zvei.org), but the file should stop implying otherwise. It
also means **the exact edition matters much less than assumed** — nothing is
lost by reading the cheaper 2014 text, which is where clause 6.2.2 and
Annex M were introduced.

##### Unknown 1 — the settling time. **Answered: 3 s. §4.7.0's assumption was right.**

The IECEE CB-scheme Test Report Form for 62368-1 (forms `IEC62368_1B` and
`IEC62368_1E`) contains an appended table 6.2.2 whose column headings are the
answer. Verified verbatim in four independently published CB reports:

> "6.2.2 Table: Electrical power sources (PS) measurements for classification
> | … | **Max Power after 3 s** | **Max Power after 5 s\*)** | PS Classification
> … Supplementary Information: **(\*) Measurement taken only when limits at
> 3 seconds exceed PS1 limits**"

and, in the `IEC62368_1E` variant, as a footnote: "**Measured after 3 s for
PS1 and measured after 5 s for PS2 and PS3.**" UL Solutions' own Q&A quotes
6.2.2.4 directly: "*power source measured according to 6.2.2 does not exceed
15 W measured after 3 seconds*". **[VERIFIED — TRF text in
manufacturer-published CB reports, plus an archived UL publication.]**

**The ~25 W for 16 ms in §4.7.4 is irrelevant to the classification.** It is
three orders of magnitude inside the measurement window. §4.7.4 can be
downgraded from a live risk to a footnote.

One conflict worth recording: a TÜV Rheinland report writes the class
boundary as "**PS2: ≥15 W, <100 W**", i.e. PS1 strictly *below* 15 W, while
UL quotes the clause as "does not exceed 15 W", i.e. PS1 *at or below*. At
8.5 W the difference does not matter to us. **It matters enormously to the
USB question below**, where the number is exactly 15.0 W.

##### Unknown 2 — crediting the protective device. **Answered, and it is more work than assumed.**

An electronic protective device **can** be credited — "only fuses and PTCs
count" is false; Annex Q.1.1 lists four routes to a limited output, of which
(d) is "IC current limiter complying with G.9". **But the route depends on
the topology, and ours takes the harder one.** UL Solutions, answering this
exact configuration:

> "Sub-clause G.9, Integrated circuit (IC) current limiters, is **only
> suitable for single semiconductor devices** … and **not for discrete
> electronic components that may comprise of a circuit that also provides
> current limiting**. … However, for other circuits consisting of discrete
> electronic components, the reliability of whole circuit to perform a
> safeguard function can be determined by **single fault testing**. …
> compliance with sub-clause Q.1 in Annex Q is appropriate and not
> sub-clause G.9."

**`U9` (S-8240A) + `Q5` (DMG9926UDM) is a protection IC driving an external
FET pair. That is a *regulating network*, not an IC current limiter.** We
cannot point at a G.9 certificate. The route is Annex Q.1 with **simulated
single faults inside the regulating network** — each component shorted and
opened in turn, output re-measured. And 6.2.2.3 ("worst-case power source
fault") shorts components in the source circuit one at a time, which means
**`Q5` gets shorted** and the power available with `Q5` shorted is what
classifies the source, unless another safeguard holds.

**This is a test campaign, not a paper exercise, and §4.7.3's cell-independent
result depends on a credit we have not yet earned.** Corroborating evidence
against us: a published CB report for a 10 000 mAh power bank *with* a
protection circuit (Annex M.3 marked Pass) records its **battery cell
classified PS2 at 52.65 W / 26.0 A**, measured at 5 s. The protection did not
pull the cell into PS1 there. Whether that is topology-specific or general,
we do not know. **[VERIFIED for the UL statement and the CB report figures;
the read-across to our board is INFERRED.]**

##### Unknown 3 — does PS1 discharge the fire enclosure? **Answered: for Clause 6.4, largely yes. But Annex M.4.3 reaches the enclosure independently, and we contain a LiPo.**

Two separate findings, and the second is the one that matters.

**(a) Clause 6.4 — PS1 really is close to free.** Free evidence is strong:
the HARDWARIO CHESTER (a battery-powered LoRaWAN device, the closest
published analogue to this product) was certified with "All internal
circuits/components — **PS1**", all of 6.4.2, 6.4.4, 6.4.5, 6.4.6, 6.4.7 and
**every row of 6.4.8 marked N/A**, and no fire enclosure. A UL 62368-1 report
records 6.4.2 with the remark "**No safeguards required**". UL's Ed. 4 impact
analysis states "**a resistive PIS is considered not to exist in a PS1**
because of the limits of the power source", flagged "reflects present
practice" — i.e. already true in Ed. 3. And UL's answer on exactly our
scenario: "**If the proper PIS separation distances are maintained, an HB
rated casing may be fine.**" **[VERIFIED.]**

Note the clause numbering §4.7.0 did not have: it is **6.4.4** that governs
fire spread in PS1 circuits, **6.4.5** PS2, **6.4.6** PS3; **6.4.8** is the
fire-enclosure *material and construction* clause. Anyone citing 6.4.8 as the
PS-exemption clause has it wrong.

**(b) Annex M.4.3 — this is the finding that should change the enclosure
decision.** UL Solutions quotes M.4.3 verbatim:

> "**Secondary lithium batteries shall be provided with a fire enclosure
> according to 6.4.8.** The fire enclosure may be that of the secondary
> lithium battery itself, of the cell or of a combination of cells or that of
> the equipment containing the secondary lithium battery. **Equipment with
> batteries are exempt from the above requirement if the equipment uses a
> cell that complies with PS1.**"

and rules out the obvious workaround — asked whether an HB enclosure plus a
fire barrier satisfies M.4.3, UL's answer was "**We agree, the answer to your
question is 'No'**", because a fire barrier blocks propagation in one
direction, not all. Elsewhere UL states: "**Unless the cell is PS1, a fire
enclosure, V-1 or better, is required for the cell or combination of cells.
The product enclosure also can serve as the fire enclosure required by
M.4.3.**" A published power-bank CB report records **"M.4.3 Fire Enclosure —
V-0 plastic enclosure provided."** **[VERIFIED.]**

**So the PS1 arithmetic in §4.7.3 is not sufficient on its own.** M.4.3 turns
on whether **the cell** complies with PS1 — not whether the protected output
does, and not whether the board's circuits do. The 52.65 W power-bank
measurement above is precisely the shape of the risk: a bare 18650/LiPo cell
into a short delivers far more than 15 W, and if the classification is taken
at the cell rather than downstream of `U9`/`Q5`, **the exemption fails and we
need a fire enclosure of at least V-1.**

This is not decided here — it is exactly the question §4.7.0(2) flagged,
re-appearing at the point where it costs money. But it inverts the burden:
§4.7.8 assumed PS1 probably clears the enclosure, and the honest position is
now **assume a V-1-or-better enclosure is required until the cell-level PS1
argument is tested.** Also note that M.2 (a cell certified to IEC 62133) does
**not** discharge Annex M: M.3 (protection circuits), M.4.4 (drop test), M.5,
M.6 and M.10 are all host-product obligations.

##### Unknown 4 (§4.7.7's USB question) — **Answered, and badly for us.**

Power arriving from a separate product **does** count. A published Intertek CB
report for a bus-powered product classifies the device on the external
supply: "PS1: Power Circuit – **from the output of the** certified external
Class II power supply or POE". Another lab measured an RJ45 PoE *inlet* at
14.5 W after 3 s and classified it PS1. **[VERIFIED.]**

Worse, UL addressed the generic-USB case directly:

> "USB specifications are beginning to allow for power transfer up to 100 W …
> and there is USB power sourcing equipment on the market that is not
> designed per the USB.org specification protocol or are counterfeit.
> Therefore, full confidence that all PSE with USB ports have PS2 outputs is
> less assured. … IEC TC108 attempted to develop a formal Interpretation …
> but were not able to achieve consensus. … **To our knowledge, at this time
> most certifiers currently will continue to assume USB is a PS2 class
> source.**"

**`J2` with plain 5.1 kΩ `Rd` and no PD controller should be assumed PS2, not
PS1.** 15.0 W is exactly on the boundary, and one lab's TRF writes PS2 as
"≥15 W". §4.7.7's "zero margin" reading was right, and the resolution is
adverse. The fix is architectural, not documentary: **put a current- or
power-limiting element behind `J2` and classify downstream of it.** PS2 at
the inlet does not by itself force a fire enclosure ("circuits / devices
supplied by PS2 or LPS do not require a fire enclosure" — UL), but it
re-opens the PIS-separation and 6.4.5.2 component questions that PS1 closed.

##### Revised recommendation

1. **Spend €2.48 at EVS and read it.** Specifically: 6.2.2.4, 6.4.4, 6.4.8,
   Annex M.3 and **M.4.3**, and Annex Q.1. Read the **2014** text — it is the
   LVD-harmonised one and it contains all of the above.
   <https://www.evs.ee/en/evs-en-62368-1-2014>
2. **Do not commit enclosure material on a PS1 argument that has not been
   tested at the cell.** M.4.3 is the binding constraint for a product with a
   LiPo in it, and V-1 is the floor if the cell-level PS1 exemption fails.
3. **Fix `J2` in silicon, not in prose.** A limiting element behind the USB
   connector converts an unresolvable classification argument into a
   measurable one.
4. **Correct §1 and §6**: 62368-1 confers no presumption of conformity under
   the RED. Frame it as state of the art in the technical file.
5. Optionally file the free Reg. 1049/2001 request for EN 62368-1:2014. It
   costs nothing, and a grant would be useful precedent — but T-631/24 makes
   a refusal likely for an IEC-derived standard.

**Sources for this subsection.** Judgment: <https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=celex:62021CJ0588>.
OJ lists: <https://eur-lex.europa.eu/eli/dec_impl/2023/2723/oj> (LVD, Annex I
item 555), <https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32022D2191> (RED).
Reg. 1049/2001: <https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32001R1049>.
IEC free preview (TOC + full Scope, 89 pp, no clause 6 body):
<https://webstore.iec.ch/en/publication/27412>. CB reports quoted:
HARDWARIO CHESTER <https://docs.hardwario.com/download/hio-chester-cert-chtse22060159-iec-en-62368-1.pdf>;
Airtame/Northamber <https://www.northamber.com/storage/uploads/Product%20Safety/Airtame/EU%20Safety%20Test%20Report%20(LVD)%20PoE%20_P18-0060-1_IEC62368-1.pdf>;
Inventus/DigiKey (TÜV Rheinland, "PS2: ≥15 W, <100 W");
power bank <https://www.pfconcept.com/pub/media/complianceDocument/valid/12415090_Kano%2010000%20mAh%20wireless%20power%20bank%20with%203-in-1%20cable%20LVD%20Report_EN.pdf>;
Advanced Energy <https://www.advancedenergy.com/getmedia/cd966910-186e-4c1f-9e62-d3682b175225/gb130q_ite_cb_report.pdf>.
UL Solutions "Ask the Engineers" — **site is dead**, all quotations are from
Internet Archive captures of `62368-ul-solutions.com` (2019–2022); cite with
the wayback URL and capture date. UL Ed. 4 impact analysis:
<https://collateral-library-production.s3.amazonaws.com/uploads/asset_file/attachment/61872/62368-1_Ed4_Impact_Analysis_Update_2024_05_10.pdf>.
SIQ on harmonisation: <https://www.siq.si/en/news/harmonisation-of-en-iec-62368-12020/>.
ZVEI DoC guideline: <https://www.zvei.org/fileadmin/user_upload/Presse_und_Medien/Publikationen/2021/Mai/Guideline_EN_IEC_62368-1_2020/Guideline-Declaration-with-62368-1-3rd-Edition.pdf>.

**Standing caveat.** Everything above is from CB test report forms, archived
test-house Q&A, and free previews — **not from the standard's normative text,
which none of this replaces.** The TRF headings and the UL clause quotations
are strong enough to plan against and weak enough that a notified body may
read a clause differently. Nothing here is a substitute for a licensed
attorney or an accredited lab on the M.4.3 determination.

---

## 5. Country strategy — the biggest cost driver

### 5.1 The shape of the problem

**WEEE and packaging registrations are fixed costs per country per year, entirely independent of volume.** They do not scale down. One unit shipped to Germany costs the same in registrations as ten thousand.

**The ratio that decides the business model.** At ~300 units/year we generate roughly **120 kg of packaging and ~15 kg of EEE**, whose genuine environmental contribution is **under €35/year**. Full EU direct coverage costs **€8,000–25,000/year** in fixed overhead. That is a ratio of roughly **150:1** — arithmetic, not rhetoric.

Lectronz's founder reaches the same conclusion from his own data: *"The weight-based environmental contribution associated with half a kilogram of packaging should be measured in cents. The bureaucracy required to account for it is measured in thousands of euros."* And, tellingly for our forecasting: *"half of our registered sellers got fewer than 10 orders."*

### 5.2 The lever exists as a product feature

**Lectronz supports per-product country restriction.** Implemented April 2024 (issue #18, "Country restriction by product") — *"This is now implemented in beta. Go to the shipping tab in the seller dashboard."* The requesting seller's stated motivation was verbatim our problem: *"Not all products/devices can legally be sold in every country you ship to… This is crucial for compliancy with current CE and Waste management regulation."*

**This is per-product, not per-store.** So a future radio-free SKU and a BLE SKU can be opened to different country sets independently. **The whole strategy below rests on a dashboard setting, not a promise.**

### 5.3 The hidden second cost: language

Every country added is not only registrations. **GPSR Art. 19(d) requires warnings and safety information in a language easily understood by consumers as determined by the destination member state.** For a product with a user-fitted lithium cell, the "usable safely without instructions" carve-out plainly fails. **Each new country therefore adds a translated instruction set and warning set, reviewed for accuracy on a safety-critical text.** Budget this as real money, not a machine-translation pass.

### 5.4 Recommended phasing

**Phase 1 — Spain only. Launch here.**

Cheapest legal position, one language, one set of quarterly reports, and it lets us find out whether there is a market before spending on registrations.

- RII-AEE + RAEE SCRAP + RD 1055/2022 packaging registration + packaging SCRAP
- **~€250–650/year fixed**, plus the unquoted RAEE SCRAP tariff
- Spanish instructions only
- Courier bears the outer-carton packaging EPR (art. 17.5)

**Phase 2 — add Germany and Italy, if volume justifies.**

The two cheapest per-country additions, and Germany is the largest EU maker market by a wide margin.

- **Germany.** LUCID packaging registration is free **and must be done by us** — VerpackDG § 5(2) requires an AR "vor dem erstmaligen Bereitstellen" but explicitly "**mit Ausnahme der Registrierung nach § 6**", so the AR is a legal-accountability shell that cannot lift the paperwork. Stiftung EAR: **€131.20/yr recurring + €50.60 one-off**; packaging AR ~€170/yr; dual-system licence from €39/yr. German instruction set required. *(Note: **VerpackG was repealed effective end of 11.08.2026** and replaced by **VerpackDG** from 12.08.2026 — any guidance written before August 2026 is out of date.)*
- **Italy.** CONAI joining fee **€5.16**; CAC under €300/yr means no payment. Cheapest packaging regime in the EU. Italian instruction set required.

**Estimated Phase 2 addition: €500–900/year.**

**Phase 3 — France, Netherlands, Belgium, Austria: only at sustained volume.**

- **France** is the expensive one: Ecologic **€200 HT/yr minimum** regardless of volume, Citeo €80 HT/yr, AR €190–300/yr, **plus Triman/Info-tri artwork** which is mandatory today and is a real design change.
- **Belgium** is the most expensive per Lectronz's figures: €50–100 fees + €250–450 AR.
- **Austria**: €250 fees + ~€100 AR; Kleinmengen packaging licence €150/yr under 1,500 kg.
- **Netherlands**: the 50-tonne packaging threshold is the only real de-minimis in the EU, and **probably does not survive PPWR Art. 44(2) for registration purposes** **[DEFENSIBLE]**.

**Realistic all-in: €250–500 per country per year.** Lectronz's own published €100–450 figure is accurate **for the authorised-representative line item alone**; bundled one-stop packages price at ~€299/country/year *on top of* scheme fees and registration.

### 5.5 Two alternative shapes worth serious consideration

**Distributors.** **WEEE Art. 3(1)(f)(iii)** makes a person "established in a Member State [who] places on the market of that Member State, on a professional basis, EEE from … another Member State" **the producer there**. Appointing a distributor in each target market is the classic, entirely legitimate way a micro-manufacturer sheds twenty-six registrations: **the distributor becomes the producer and carries the EPR.** It costs margin instead of fixed fees — **and margin scales with volume where AR fees do not.** For a specialist instrument with a defined audience, one or two friendly distributors may beat both geo-restriction and direct registration.

**Marketplace mandate.** **PPWR Art. 45(4)** permits the online platform to meet the producer obligations on written mandate. See §2.2 — ask Lectronz. If it happens, Phase 3 becomes affordable.

### 5.6 What not to do

**Do not simply ship everywhere and hope.** RD 110/2015 art. 3(j) makes the destination-country AR appointment a duty enforceable **by Spanish authorities against us**, not only by the destination regulator. Lectronz's own posture — *"For now, Lectronz sellers should not expect any immediate disruption. It remains unclear how national authorities will enforce these rules against makers and micro-enterprises"* — is an accurate observation about enforcement probability. **It is not cover, and it does not change who bears the obligation.**

---

## 6. Sequenced action checklist

**★ = blocking (do not sell without it) · ⟳ = recurring annual cost · ① = one-time**

### Immediately (this week)

| | Action | Cost | Type |
|---|---|---|---|
| 1 | **Confirm the radio decision.** Keep BLE, or take the RF silicon off the BOM. Everything downstream depends on it | — | ① |
| 2 | **Email Lectronz re: PPWR Art. 45(4) written mandate.** Highest leverage available; the founder has already proposed the mechanism | €0 | ① |
| 3 | **Rewrite `README.md` §Safety** ("Contains a rechargeable lithium cell") and **`enclosure/SPEC.md` §8.1** ("non-user-serviceable") | €0 | ① |
| 4 | **Kill or supersede `archive/docs/battery-rfq.md` and `archive/docs/battery-jauch-enquiry.md`** | €0 | ① |
| 5 | **Request quotes from Ecolec / Ecotic / ERP España** for RAEE SCRAP membership — the largest unpriced item here | €0 to ask | ① |
| 6 | **Note 11 Sep 2026** — CRA Art. 14 reporting obligations begin | — | — |

### Design phase — before any tooling or fabrication

| | Action | Cost | Type |
|---|---|---|---|
| 7 ★ | **Fit reverse-polarity P-FET + BQ29700 over-discharge protection.** Layout-critical: FET upstream of *everything* | ~€1.50 BOM + a board revision | ① |
| 8 ★ | **Design BLE access control and authentication properly, and settle the update architecture.** Applying EN 18031-1 **in full** keeps us on Annex II Module A self-declaration; **partial application triggers RED Art. 17(3) and a mandatory notified body**. Recommended: LE Secure Connections, no default or blank credential, **no BLE OTA**, USB-CDC signed updates only, Secure Boot v2 + flash encryption + anti-rollback, and a documented take-ownership path. See §3.11 | **€0 if decided now, several thousand euros if discovered during the campaign** | ① |
| 9 | **Add a power switch** so attaching a cell does not energise the device | Minimal | ① |
| 10 | **Fix the ESP32-C6-MINI-1 antenna keep-out violation** carried by rev A — see §7.1 | Board revision (already scheduled) | ① |
| 11 | **Use BLE Resolvable Private Addresses; keep the serial out of the advertisement; no telemetry** — the three conditions supporting the Art. 3(3)(e) exclusion | €0 | ① |
| 12 | **Specify EU-sourced stock packaging** (PPWR Art. 15(12) shifts manufacturer duties to the supplier). Moulded pulp or corrugated, never foam chips | €0 net | ① |
| 13 | **Build the parallel distributor BOM** (Mouser/Farnell/TME/RS) with RoHS/REACH declarations | Engineering time — unbudgeted | ① |
| 14 | **Verify the Birth Byte plate fits** a ≥5 mm CE mark, manufacturer name, postal address and serial | Layout time | ① |

### Pre-certification

| | Action | Cost | Type |
|---|---|---|---|
| 15 | **One pre-compliance EMC chamber day.** Highest-ROI euro in the budget | **€700–1,500** | ① |
| 16 ★ | **RED conformity campaign**: EN 301 489-1/-17, EN 62368-1, EN 62311/EN 50665, EN 18031-1, reusing module EN 300 328 data. **On rev B hardware only** | **€5,000–12,000** (€25k worst case) | ① |
| 17 | **Post-housing range verification** of the antenna, per Espressif's integration instruction (§3.11.6) | Part of the campaign | ① |
| 18 | **EN 62311 / EN 50665 low-power exclusion calculation** — displaces the module's 20 cm separation condition | €0 | ① |
| 19 ★ | **RoHS technical file** (EN IEC 63000:2018) + supplier declarations. Buy the standard first | ~€100 + collection time | ① |
| 20 ★ | **REACH SVHC screening per component article**; SCIP notification on any hit | €0 fees, real effort | ①⟳ |
| 21 ★ | **GPSR Chapter II risk assessment** for the user-fitted cell (§4) | Writing time | ① |
| 22 ★ | **EN 18031-1 mechanism analysis** and Art. 3(3) scoping document (§3.11) | Writing time | ① |
| 23 ★ | **Signing-key management procedure**, before the first signed build | Process | ① |
| 24 | **SBOM generation, `SECURITY.md` disclosure policy, published support period** — CRA Annex I Part II groundwork | Days | ①⟳ |
| 25 ★ | **Spanish user manual** incl. cell fitting, opening, polarity measurement, and the take-ownership procedure | Writing time | ① |
| 26 ★ | **Draw up and sign the EU Declaration of Conformity.** *The DoC scope statement itself is on the attorney list* | Attorney time | ① |

### Registration — note the sequencing

| | Action | Cost | Type |
|---|---|---|---|
| 27 ★ | **Join a RAEE SCRAP** — *precondition of registration* | **Unquoted** | ⟳ |
| 28 ★ | **Register in RII-AEE** (RD 110/2015 art. 8) | Low/nil **[UNVERIFIED]** | ① |
| 29 ★ | **Join a packaging SCRAP** (Ecoembes / Ecotic Envases / Cartón Circular / Procircular) — *precondition of registration* | **≈€5/yr** at 120 kg | ⟳ |
| 30 ★ | **Register in the packaging section** of the Registro de Productores (RD 1055/2022 arts. 14–15) | Low | ① |
| 31 ★ | **Register on the Safety Business Gateway** (GPSR Art. 20) | €0 | ① |
| 32 | Set up **modelo 303** IVA filing with a gestor | Gestor fees | ⟳ |

### Listing setup — before publishing

| | Action | Cost | Type |
|---|---|---|---|
| 33 ★ | **Paste the GPSR Art. 19 block** into the Lectronz listing body — manufacturer name, **postal AND electronic address**, product identification, warnings, Spanish + English | €0 | ① |
| 34 ★ | **Add the RII-AEE number to the product page** (RD 110/2015 art. 9 — distance sales, not just invoices) | €0 | ① |
| 35 ★ | **Add the packaging registration number to invoices** (RD 1055/2022 art. 15.3) | €0 | ① |
| 36 ★ | **Set per-product country restriction** in the Lectronz shipping tab to exactly the countries we have registered in | €0 | ① |
| 37 | **Enter VAT rates** per allowed country; enable B2B VAT-ID validation | €0 | ⟳ |
| 38 | **Supply TIN/VAT to Lectronz** (DAC7) | €0 | ① |
| 39 | **"No lithium cell supplied"** prominent on box and listing; compatible-cell spec; safety warnings | €0 | ① |
| 40 | Verify listing copy carries **no** "certified random", "cryptographic", **crypto-wallet/blockchain**, medical, or "guaranteed" claims (§6.1) | €0 | ① |

### Ongoing

| | Action | Cadence |
|---|---|---|
| 41 ⟳ | **RII-AEE quarterly electronic reporting** (art. 8(4), Anexo VI ap. 2) | Quarterly |
| 42 ⟳ | Packaging EPR reporting (simplified under 15 t — **not exempt**) | By 31 March |
| 43 ⟳ | IVA **modelo 303**; **modelo 349** for B2B | Quarterly |
| 44 ⟳ | Maintain the VAT rate table as member states change rates | Continuous |
| 45 ⟳ | DoC + technical file maintenance on every revision; SCIP re-check on every BOM change; **Art. 3(3) re-assessment if BLE OTA is ever added** | Per change |
| 46 ⟳ | Complaints register; Art. 20 accident monitoring; **CRA Art. 14 vulnerability/incident reporting** | Continuous |
| 47 ⟳ | Export customer and order data from Lectronz (platform-risk insurance) | Monthly |

### Growth triggers

| Trigger | Obligation | Cost |
|---|---|---|
| **Pan-EU B2C > €10,000/yr** | OSS: **modelo 035** then quarterly **modelo 369**; switch Lectronz to destination rates | Gestor time. **File modelo 035 early** — effective only from the following quarter |
| **First unit to a new member state** | WEEE + packaging registration there (or an AR), **plus a translated instruction and warning set** | **€250–500/country/yr** + translation |
| **11 Dec 2027** | CRA Annex I + CE | Unknown — **attorney** |
| **Any cell in any box** | Battery producer registration + EPR per country, Art. 11, battery DoC, UN 3480/3481 | Substantial — treat as a strategy change |

### 6.1 Claims discipline — applies to every surface, permanently

- **Never "certified random", never "cryptographically certified".** The instrument has not been evaluated to SP 800-90B or AIS 20/31. Claims stay evidence-framed and point at `docs/VALIDATION.md`.
- **Never present the QREG-2000 as a cryptocurrency, wallet-seed, blockchain or payment-key generator.** Beyond the prohibition on cryptographic claims, such a claim risks bringing the product within RED Art. 3(3)(f) ("enables the holder or user to transfer money, monetary value or virtual currency"), which pulls **EN 18031-3** into scope and with it **Restriction 4 and a mandatory notified body**. **This is the most expensive sentence anyone could put on the shop page.**
- **No medical, diagnostic or therapeutic framing**, in any language, on any surface, including the shop page.
- **No "guaranteed"** — of randomness or anything else.
- **The CE mark means conformity, not quality.** It must not be presented as an endorsement.
- **Export control:** RNGs as such are fine. The thing that would create an issue is claiming a cryptographic function or certification — which we do not.
- **Origin claim: "Designed and assembled in Spain"**, not "Made in Spain" or "Made in EU". Under the Union Customs Code's last-substantial-transformation test (Reg. (EU) 952/2013 Art. 60(2), with list rules in Del. Reg. 2015/2446 Annex 22-01), reflowing Asian parts onto an Asian board may not confer Spanish origin. **The Annex 22-01 rule for the relevant HS heading has not been checked** **[UNVERIFIED]**. The qualified claim describes what we do without asserting customs origin, is true either way, and costs nothing.

---

## 7. Watch items

| Item | Status | Why it matters | When |
|---|---|---|---|
| **PPWR Art. 45(3) AR suspension** — COM(2025) 982 final, 10.12.2025, procedure 2025/0395(COD) ("Omnibus VIII") | Proposal 10/12/2025; ENVI draft report 22/05/2026; amendments 01/07/2026; **"Awaiting committee decision" — NOT adopted**. Indicative plenary **5 October 2026**. [SECONDARY] Council reportedly discontinued negotiations 24 June 2026; ENVI drafts would narrow relief to ≤49 employees / ≤€10m turnover — which would still cover us | Would suspend the AR requirement for **EU-established producers until 1 January 2035**. Recital (6) keeps third-country producers in scope. Would substantially cheapen Phase 2/3 | **Do not sign any multi-year packaging-AR contract before 5 Oct 2026** |
| **Lectronz Art. 45(4) mandate scheme** | Founder has proposed it publicly; nothing built | Would make EU-wide selling viable | Ask now |
| **Spain transposing Directive (EU) 2020/285** (SME VAT) | Not transposed; **referred to the CJEU March 2026** with penalty request. Government has said it intends to legislate during 2026 | Would beat OSS for us — **but Lectronz has no EX-number field**, so the tooling gap persists | Review at year-end |
| **CRA Art. 14** | Applies **11 Sep 2026** | Seventeen days away | Now |
| **CRA Annex I + CE** | Applies 11 Dec 2027 | Open-source firmware interaction untested | 2027 |
| **Expected repeal of Del. Reg. 2022/30** | Signalled, not adopted **[INFERRED]** | Would fold RED Art. 3(3) into the CRA. **Do not assume it lapses on its own** | 2027 |
| **PLD (EU) 2024/2853** | Applies 9 Dec 2026 | Changes the defect analysis for user-fitted cells | Dec 2026 |
| **Battery Reg. Art. 11 removability** | Applies 18 Feb 2027 | Not engaged while no cell ships | Watch only |
| **PPWR Art. 67(5)** plastic-chip ban | 12 Feb 2029 | Foam void-fill prohibited — specify pulp now | Design now |
| **PPWR Art. 12(1)** harmonised sorting label | 12 Aug 2028 | Implementing act still pending; **not operative yet** | 2028 |
| **PPWR Art. 24(1)** ≤50% empty space | 1 Jan 2030 | Box design | Design now |
| **EN 301 489-1/-17 OJ citation status** | **[UNVERIFIED]** | Determines whether we get presumption of conformity | Before the RED campaign |
| **Lectronz going-concern** | One-person business, ~one salary, founder publicly flags EPR as existential | Keep data exported | Continuous |

### 7.1 Explicitly unresolved

- **A quoted Spanish RAEE SCRAP tariff.** None of Ecolec, Ecotic or ERP publishes one. **The largest unpriced item in this document.**
- Whether RII-AEE registration carries any *tasa*.
- Whether Lectronz offers an OSS-shaped tax report behind the seller login.
- Whether the Netherlands' 50-tonne packaging threshold survives PPWR Art. 44(2) for registration purposes.
- Poland / Czechia / Sweden packaging thresholds from statute rather than register guidance.
- **Whether a BLE-only device is "internet-connected radio equipment" under Delegated Reg. (EU) 2022/30** — the one point where a notified body's written opinion is worth more than any reading in this document. **We are proceeding on the assumption that it is**, because the cost of being wrong in that direction is a notified body, and the cost of being wrong in the other direction is a modest amount of firmware work we would want regardless.

**Not an open question, but recorded here because it constrains §3.1 and §3.11.6:**

- **Rev A violates the ESP32-C6-MINI-1 antenna keep-out.** The hardware review found that the ground pour fills **1.40 mm inside the keep-out boundary on both copper layers**, and **the fabricated gerbers carry it**. This is a **known hardware defect, already identified and scheduled for correction in rev B** — it is not an unresolved question.
  **Its compliance consequence must be stated plainly: rev A as built is not "integrated per the module's documented conditions", so Espressif's EN 300 328 data does not describe rev A.** The spectrum inheritance in §3.11.6 is conditional on honouring the module's integration conditions, and rev A does not. **No RED claim of any kind may rest on rev A hardware** — not the spectrum reuse, not a DoC, not a test report. The RED campaign (checklist item 16) must be run on **rev B boards with the keep-out corrected**, and any pre-compliance measurements taken on rev A are indicative engineering data only, with no evidential value for conformity.

### 7.2 What needs a licensed attorney or compliance consultant before first sale

1. **The DoC scope statement itself.**
2. **The GPSR / harmonisation-legislation interaction in §3.8** — this is the subtlest analysis here and the easiest to get wrong in a technical file. The conclusion (Arts. 9 and 16 out, Arts. 19–21 and Chapter II in) is well-supported, but it should be confirmed by someone who carries insurance.
3. **The Art. 3(3)(d) scoping question** in §3.11.1 — a notified body's written opinion, if we ever want to argue the narrow reading.
4. **The CRA conformity route for open-source hardware with community firmware contributions.**
5. **The §4 residual-risk assessment** for the user-fitted lithium cell.
6. **Spanish VAT mechanics with a gestor** — particularly modelo 035 timing and whether the SME scheme lands in 2026.

---

## 8. Sources

### Primary EU law

- **RED 2014/53/EU** — <https://eur-lex.europa.eu/eli/dir/2014/53/oj>. Art. 2(1)(1) definition of radio equipment; Art. 1(4) (LVD objectives with no voltage limit); Art. 3(1)(a)/(b), 3(2), 3(3); Art. 10(8) (declared frequency bands and power); Art. 12 (modification); **Art. 17(1)** ("in all possible configurations"); **Art. 17(2)** (Module A available where harmonised standards applied); **Art. 17(3)** (Annex III or IV mandatory for Art. 3(2) and 3(3) where standards "not applied or applied only in part"); Annex II (Module A).
- **RED Guide, 19 Dec 2018** — <https://single-market-economy.ec.europa.eu/document/download/a0c7e4c5-27db-4c59-9c43-a380ed21563f_en?filename=20181219%20RED%20guide.pdf>. §1.6.3.9 and fn. 21 (firmware-completed RF silicon is radio equipment: "Includes also integrated circuits that need to be completed only with an accessory, e.g. an antenna **or software**, in order to receive or transmit signals"); §2.6(f): *"If the radio equipment is subject to other pieces of EU legislation which do not allow the CE marking to be smaller than 5 mm, then the possibility of using a smaller CE mark cannot be used by the manufacturer (e.g. RoHS)."*
- **Delegated Regulation (EU) 2022/30**, Art. 1(1)–(3) — activation of RED Art. 3(3)(d), (e), (f); definition of "internet-connected radio equipment" ("can communicate itself over the internet, whether directly or **via any other equipment**"); Art. 1(2)(a) cross-references to GDPR Art. 4(1) and Directive 2002/58/EC Art. 2(b),(c); Art. 1(3) ("**if that equipment enables the holder or user to transfer money, monetary value or virtual currency**").
- **Delegated Regulation (EU) 2023/2444** — deferral of application to **1 August 2025**.
- **Commission DG GROW guidance on EN 18031:2024** — mirror: <https://www.vdma.eu/documents/d/group-34568/com-red-hs-cyber-guidance_v1>. **Restriction 1**: "Does the manufacturer need to undertake a third-party conformity assessment as regards this restriction? **No.**" **Restriction 2**: "**No** if the manufacturer disregards the possibility of clauses 6.2.5.1 and 6.2.5.2 of allowing a user not to set any password." **Restriction 3**: "**No**, if the manufacturer disregards the possibility…" **Restriction 4** (EN 18031-3 cl. 6.3.2.4): "A manufacturer of products covered by harmonised standard EN 18031-3:2024 to which clause 6.3.2.4 applies **does not benefit from presumption of conformity regardless of the design of the product. A third-party conformity assessment is mandatory.**" Overall: "**Self-assessment is allowed only if the relevant harmonised standards of the EN 18031:2024 family is applied to the product and is not affected by the restrictions applied and described above.**"
- **EN 18031-1:2024** — mechanism set (ACM, AUM, SUM, SSM, SCM, RLM, NMM, TCM, CCK, GEC, CRY) and decision-tree structure. **Paywalled — not read verbatim. [DEFENSIBLE]** Buy it before writing the mechanism analysis into the technical file, the same discipline applied to EN IEC 63000.
- **REDCA TGN 01** §5.1 — **"CE + CE ≠ CE"**.
- **ETSI EG 203 367** cl. 5.1.1.3 — re-assessment against Art. 3.1(b) required "if during normal operation … the constituent radio product and the constituent non-radio product **operate at the same time**"; cl. 5.1.1.2 — "Assessment of the **non-radio function** of the combined equipment … would still need to be carried out."
- **Sporton certificate SN23C0148 Rev. A**, NB 2907, 28 Sep 2023, Note 1: *"The transmitter antennas must be installed to provide a **separation distance of at least 20cm from all persons**."*
- **EMC Directive 2014/30/EU** — <https://eur-lex.europa.eu/eli/dir/2014/30/oj>. Art. 2(2)(a) (RED equipment excluded); Art. 2(2)(e) (R&D exclusion: "custom built evaluation kits destined for professionals to be used solely at research and development facilities"); Art. 14 (*"either of the following … (a) internal production control set out in Annex II; (b) EU type examination"*); Annex II point 2. Harmonised standards list: **Commission Implementing Decision (EU) 2019/1326** consolidated 10 June 2022 — <https://eur-lex.europa.eu/eli/dec_impl/2019/1326/2022-06-10>.
- **RoHS 2011/65/EU** — <https://eur-lex.europa.eu/eli/dir/2011/65/oj>. Art. 7(b). **Commission Implementing Decision (EU) 2020/659** — <https://eur-lex.europa.eu/eli/dec_impl/2020/659/oj> (cites EN IEC 63000:2018, withdraws EN 50581:2012).
- **REACH** Art. 33(1)–(2), Art. 3(33). **CJEU C-106/14** ("once an article, always an article"). **WFD 2008/98/EC** Art. 9(1)(i) → Spain **Ley 7/2022 art. 20**.
- **WEEE 2012/19/EU** — <https://eur-lex.europa.eu/eli/dir/2012/19/oj>. Art. 3(1)(f)(iii) (a person placing EEE from another MS on the market of their MS is the producer there); Art. 16(1)–(2) (register includes "producers supplying EEE by means of distance communication"); Art. 17(2) (authorised representative).
- **PPWR (EU) 2025/40** — <https://eur-lex.europa.eu/eli/reg/2025/40/oj>. Art. 3(1)(13)(b), 3(1)(15)(d); **Art. 15(12)** (micro-enterprise manufacturer shift, quoted in §3.6); Art. 24(1); Art. 29(13); Art. 44(2), 44(8); Art. 45(3); **Art. 45(4)** final subparagraph (*"may, on the basis of written mandate, be met by the provider of the online platform, on behalf of the producer"*); Art. 12(1); Art. 67(5) (*"**Chips of polystyrene and other plastics** that are used to protect packed goods during transport and handling"*); Art. 70(1); Art. 71 (*"It shall apply from 12 August 2026"*).
- **COM(2025) 982 final**, 10.12.2025, Art. 2: *"**Suspension of Article 45(3) of Regulation (EU) 2025/40.** The application of Article 45(3) … shall be suspended until **1 January 2035**."* Procedure status: <https://oeil.europarl.europa.eu/oeil/en/procedure-file?reference=2025%2F0395%28COD%29>.
- **Battery Regulation (EU) 2023/1542** — <https://eur-lex.europa.eu/eli/reg/2023/1542/oj>. Art. 3(2), 3(4), **3(47)** (four producer limbs, all battery-anchored); **Art. 11(1)** (*"places on the market products **incorporating** portable batteries"*); Art. 11(7); Arts. 55–56; Art. 96(2)(a) (18 Feb 2027).
- **GPSR (EU) 2023/988** — <https://eur-lex.europa.eu/eli/reg/2023/988/oj>. **Art. 2(1)**: *"(a) Chapter II does not apply insofar as the risks or categories of risks covered by Union harmonisation legislation are concerned; (b) **Chapter III, Section 1**, Chapters V and VII and Chapters IX to XI do not apply."* Arts. 5–8 (Chapter II); Art. 6 (safety assessment aspects); Art. 9(7) language formula, Art. 9(12) complaints register; **Art. 13** ("Cases in which obligations of manufacturers apply to other persons" — substantial modification); Art. 16 (Ch. III **Section 1**); **Art. 19** (Ch. III **Section 2**, distance sales — *"the offer of those products shall clearly and visibly indicate at least the following information"*); Art. 20 (accident reporting, Safety Business Gateway, "without undue delay"); Art. 21; **Art. 22(1), 22(9), 22(10)** (marketplace duties — *"shall design and organise their online interface in a way that enables traders offering the product to provide at least the following information"*); Art. 52 (13 Dec 2024).
  Article/section mapping verified at <https://gpsr-online.com/general-product-safety-regulation/chapter-3/section-2/article-19/>, <https://gpsr-online.com/general-product-safety-regulation/chapter-3/section-1/article-16/>, <https://gpsr-online.com/general-product-safety-regulation/chapter-3/section-2/article-20/>, <https://gpsr-online.com/general-product-safety-regulation/chapter-4/article-22/>.
- **Regulation (EU) 2019/1020** Art. 4 (economic operator established in the Union) and Annex I (list of harmonisation legislation).
- **CRA (EU) 2024/2847** — Annex I Part I (product security properties) and Part II (vulnerability handling: SBOM, coordinated disclosure, free and timely updates); **Art. 13(8)** (support period, at least 5 years or expected product lifetime); **Art. 14** (reporting to ENISA/CSIRT, 24h / 72h / 14 days or one month). Applies 11 Dec 2027; Art. 14 from 11 Sep 2026.
- **PLD (EU) 2024/2853** — <https://eur-lex.europa.eu/eli/dir/2024/2853/oj>. Art. 2(1) (*"placed on the market **or put into service** after 9 December 2026"*); Art. 7(2)(a)/(b)/(d); recital 30; Art. 21; Art. 22(1).
- **VAT Directive 2006/112/EC** — **Art. 14a(1)** (imports ≤€150) and **Art. 14a(2)** (*"the supply of goods within the Community by a taxable person **not established within the Community**"*); **Art. 59c** (€10,000 threshold; place of supply where dispatch begins below it). **Council Directive (EU) 2020/285** (SME scheme). **Council Directive (EU) 2021/514** (DAC7) — <https://taxation-customs.ec.europa.eu/taxation/tax-transparency-cooperation/administrative-co-operation-and-mutual-assistance/dac7_en>.
- **Directive 2008/68/EC** — <https://eur-lex.europa.eu/eli/dir/2008/68/oj> (ADR). SP 188; UN Manual of Tests and Criteria Part III §38.3; UN 3090/3091/3480/3481. **Not read verbatim** — <https://unece.org/transport/dangerous-goods/adr-2025-files>.
- **Union Customs Code** Reg. (EU) 952/2013 Art. 60(2); Del. Reg. 2015/2446 Annex 22-01.

### Spanish law

- **RD 110/2015** (RAEE) — <https://www.boe.es/buscar/act.php?id=BOE-A-2015-1762>. Art. 3(j): *"establecido en España [que] venda AEE en otro estado miembro … **nombrará a un representante autorizado** en dicho estado miembro … mediante **apoderamiento por escrito**."* Art. 8 (RII-AEE registration); art. 8(4) + Anexo VI ap. 2 (quarterly reporting); **art. 9**: *"en el caso de ventas a distancia … **tanto en la página o instrumento que dé soporte a la venta a distancia**, como en la factura emitida al usuario."* Art. 38(2) (duties met through EPR schemes).
- **MINTUR official RII-AEE guide, rev. 07/2024**: *"**Para que tu empresa pueda inscribirse en el RII-AEE, previamente se deberá haber implantado un Sistema de Responsabilidad Ampliada del Productor.**"* <https://industria.gob.es/registros-industriales/RAEE/Paginas/Index.aspx>
- **RD 1055/2022** (envases) — <https://www.boe.es/buscar/act.php?id=BOE-A-2022-22690>. **Art. 15.2**: *"se deberá aportar **en el momento de la inscripción, un certificado de pertenencia a un sistema individual o colectivo** de responsabilidad ampliada del productor."* Art. 15.3 (*"deberá figurar en las facturas"*); art. 16.1 (simplified reporting under 15 t); **art. 17.5**: *"Para los envases de transporte empleados en la venta a distancia facilitados por las empresas de mensajería o paquetería, **serán estas empresas las que, en nombre de los productores de producto, cumplan con las obligaciones financieras y de información**"*; art. 28.
- **AEAT** — ventanilla única / ventas a distancia, modelos 035 and 369: <https://sede.agenciatributaria.gob.es/Sede/no-residentes/iva-empresarios-profesionales-no-establecidos/ventas-distancia.html>
- **SME scheme transposition status**: Spain not transposed; referred to CJEU March 2026 — <https://espacioasesoria.com/noticia/la-directiva-del-iva-que-espana-no-aplico-sanciones-europeas-y-que-cambia-para-los-asesores>. Contrast the Commission's Spain page, which reads as though available: <https://sme-vat-rules.ec.europa.eu/national-vat-rules/spain-sme-rules_en>

### German law

- **VerpackG repealed** effective end of 11.08.2026 (Art. 7, Act of 13.07.2026, BGBl. 2026 I Nr. 207). **VerpackDG** in force 12.08.2026. **§ 5(2)**: *"Hersteller nach **Artikel 45 Absatz 3 Satz 1** der Verordnung (EU) 2025/40, die keine Niederlassung im Bundesgebiet haben, **haben ihren Bevollmächtigten für die erweiterte Herstellerverantwortung vor dem erstmaligen Bereitstellen** einer Verpackung … zu beauftragen … **mit Ausnahme der Registrierung nach § 6**."*
- **ElektroG § 8(5)** (mirror of WEEE Art. 17(2)).

### Vendor documentation

- **Espressif ESP-IDF security documentation** — Secure Boot v2, flash encryption, `CONFIG_BOOTLOADER_APP_ANTI_ROLLBACK`, secure download mode, `esp_https_ota`, eFuse key digest slots. **[SECONDARY — vendor documentation; verify the exact ESP-IDF configuration against the version we ship.]**
- **Espressif ESP32-C6-MINI-1 integration guidance** — antenna keep-out requirements and the instruction to range-test final products after housing integration. **[SECONDARY]**
- **ABLIC Inc., *S-8240A Series — Battery Protection IC for 1-Cell Pack*, Rev.3.3_00** (© 2015-2024). Archived at `docs/datasheets/S-8240A_ABLIC_Rev3.3_00.pdf`, SHA-256 `1ff76972…d205f0452`, fetched from `ablic.com` with `curl` and read with `pdftotext` on 2026-08-29. Load-bearing for §4.3 (V_CU, absolute maxima) and §4.7 (V_DIOV, V_SHORT, delay Tables 2, 5, 12, 13). **[VERIFIED — primary document, in-tree]**
- **Diodes Incorporated, *DMG9926UDM*, DS31770 Rev. 4-2.** Archived at `docs/datasheets/DMG9926UDM_Diodes.pdf`, SHA-256 `6d56a90e…c2d503b8`, fetched 2026-08-29. Load-bearing for §4.7 (R_DS(on), and therefore the over-current trip current). **[VERIFIED — primary document, in-tree]**

### Lectronz (fetched directly 2026-08-25)

- **Terms and conditions** — <https://lectronz.com/pages/terms_and_conditions>. Fees: *"Our commission is calculated based on the product's price **excluding taxes**, plus the shipping cost."* / *"For European businesses, fees start at **1.5% + €0.25 for European cards and reach 3.25% + €0.25 for non-European cards**."* / *"**Payment fees are not recoverable** in case of a refund. We will refund our commission to the seller, however."* Seller duties: *"Ensure products comply with all applicable laws and regulations, including **safety, certification, and export requirements**."* / *"Own the products they sell. **Dropshipping is not permitted.**"* Platform status: *"Lectronz acts as an **intermediary platform**…"* / *"**does not guarantee, endorse, or warrant the quality, safety, or fitness for purpose of any product.**"* Consumer rights: 14-day withdrawal, *"**Sellers cannot refuse such a request**"*. **Disclaimer added between 2026-04-18 and 2026-05-06** (Wayback): *"Products listed on Lectronz are **intended exclusively for professional users, businesses, or technically skilled individuals** … **Products are not intended for general consumer use** … Such products may: Not comply with consumer product regulations, **Not be certified (e.g., CE marking)**…"*
- **Taxes** — <https://lectronz.com/pages/taxes>. *"**The seller is responsible for collecting and declaring taxes/VAT in both approaches.**"* / *"This is allowed if your total revenue in the EU was less than 10K EUR in the past year."* / *"sellers will declare the collected taxes for each foreign country every quarter through their national OSS"* / *"In this scenario, Lectronz (Omzlo IKE) is considered the '**deemed supplier**' … **This is the only case where Lectronz (Omzlo IKE) is responsible of collecting and filing taxes on behalf of the seller.**"* / *"**Lectronz does not yet handle taxes for sales to UK customers.**"*
- **FAQ** — <https://lectronz.com/pages/faq>. *"Sellers are responsible for reporting all collected taxes to their local tax authorities."*
- **Sell** (stale on fees) — <https://lectronz.com/pages/sell>
- **"How Europe is killing makers and micro-entrepreneurs"**, Alain Pannetrat, **2026-08-24** — <https://lectronz.com/u/lectronz/articles/how-europe-is-killing-makers-and-micro-entrepreneurs>. *"For makers, this means taking responsibility for the boxes, envelopes, plastic bags and other packaging used to deliver their products."* / *"**A business selling directly to customers across the EU must register and fulfil its obligations separately in every Member State where its packaging becomes waste.**"* / France *"€110 in fees per year"* + *"€190 to €300"* AR; Belgium *"€50 to €100 … plus … (approx. €250 to €450)"*; Germany *"registration is free, but packaging-scheme participation starts at approximately €10 per year, plus an authorised representative costing around €190 per year"*; Austria *"€250 … plus … (approx. €100)"*. *"**In short, the barrier to entry for these four countries totals €1150 per year in an optimistic scenario.**"* / *"The weight-based environmental contribution associated with half a kilogram of packaging should be measured in cents. The bureaucracy required to account for it is measured in thousands of euros."* / *"**For now, Lectronz sellers should not expect any immediate disruption.**"* / *"**Allow marketplaces to represent and manage micro-enterprises collectively as if it were a single producer**… **it might be achievable under the right conditions**."* / *"**If these rules force many of our sellers to withdraw from the European market, they could also make Lectronz itself unviable.**"* / *"half of our registered sellers got fewer than 10 orders."* / *"Lectronz now generates roughly the equivalent of **one modest salary**."*
- **Country restriction feature** — issue #18, `github.com/omzlo/lektronz-marketplace`: *"This is now implemented in beta. Go to the shipping tab in the seller dashboard."* Requester's rationale: *"Not all products/devices can legally be sold in every country you ship to… This is crucial for compliancy with current CE and Waste management regulation."*
- **GPSR absence** — verified by search across /pages/sell, /pages/faq, /pages/taxes, /pages/terms_and_conditions, /pages/about, /api_docs (zero occurrences of "GPSR", "General Product Safety", "responsible person"); by the full blog index (<https://lectronz.com/u/lectronz/articles>, no post between Oct 2024 and Mar 2025, none on GPSR ever); and by direct inspection of live listings and store pages (<https://lectronz.com/products/rp2350-stamp>, <https://lectronz.com/products/anavi-handle>, <https://lectronz.com/stores/revk>) — trade name and city only, no postal address, no electronic address, no warnings, no CE statement, no WEEE mark.
- **Migration data** — <https://lectronz.com/u/lectronz/articles/129-stores-migrated-from-tindie-to-lectronz-the-numbers>, 2026-07-02.
- **Practitioner account** — RevK, <https://www.revk.uk/2026/05/lectronz-and-ioss.html> (UK seller; IOSS experience does **not** transfer to an EU-established seller).

### Comparison sources

- **Tindie**: acquisition by EETree LLC — <https://blog.adafruit.com/2026/04/29/tindie-is-back-online-and-now-owned-by-eetree-llc-a-suzhou-fpga-tutor/>. Payout failure post-mortem, 2026-07-01: *"For more than two months, we worked continuously with PayPal to restore the automated Payouts function… we made more than one hundred calls."* VAT status, 2026-06-23: *"**VAT/OSS support remains on our roadmap, but it requires legal and technical review.**"* Seller, 2026-05-07: *"**As far as I can tell, Tindie does not currently let sellers define VAT at all.**"*
- **Crowd Supply**: *"**all Crowd Supply orders must be shipped through Crowd Supply's shipping and logistics system provided by Mouser**"*; *"typically 12% of the total pledged"* + 3.75% processing; *"**Orders that contain items which have lithium content … cannot be shipped to some countries with VAT prepaid or with customs pre-cleared.**"*; *"you will still need to **provide Crowd Supply (the exporter) with documentation of why you (the manufacturer) believe the product falls outside the CE requirements**."*

### Repository cross-references

`archive/docs/QREG-2000-USB.md` — **superseded by this file for all compliance purposes**; retained for its reasoning and citations. Its §3.3 (RED Art. 3(3) "falls away") is **wrong for rev B** — see §3.11. Its §3.4 CRA dates carry over unchanged.
`archive/docs/sourcing.md` §1 and "The polarity trap" — the four-reversed-cells finding, and the named cell.
`docs/HEALTH-TESTS.md` — extraction belongs on the host; the basis for the "do not use our own entropy for security functions" rule in §3.11.2.
`docs/VALIDATION.md` — the measurement record that claims must point at.
`README.md` §Safety — needs rewriting (§3.7).
`enclosure/SPEC.md` §8.1 — needs rewriting (§4.4).
`archive/docs/battery-rfq.md`, `archive/docs/battery-jauch-enquiry.md` — supersede (§3.7).
`production/qreg_bom.csv` — LCSC-only; needs a distributor twin (§3.4).
`docs/DESIGN.md` §2.4 and `brand/kybos-birthbyte.svg` — serial plate; check a ≥5 mm CE mark fits.

### Method note

EUR-Lex's web front end is bot-blocked (HTTP 202, empty body). The working route to verbatim EU legal text is the Publications Office Cellar: `curl -H "Accept: application/xhtml+xml" -H "Accept-Language: eng" http://publications.europa.eu/resource/celex/<CELEX>` — **the Accept media type must carry no parameters**. BOE, gesetze-im-internet.de and buzer.de serve normally. Légifrance and UNECE are Cloudflare-blocked.

---

**None of this is legal advice.** It is primary-source verification current at 2026-08-25, and should be treated as a well-researched starting point for professional review rather than a substitute for one.
