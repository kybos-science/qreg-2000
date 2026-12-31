# Manufacturing the QREG-2000

**Written 2026-08-30.**

> **Read §B first.** The owner cannot solder, which means three "consigned"
> positions are not a caveat — they are a board that never works. **§B
> supersedes §A's recommendation.** §A's engineering stands (the part
> corrections, the silkscreen fix, the new gate); its conclusion that the
> package was "ready" does not.

| section | what it is |
|---|---|
| **§B** | **the recommendation.** Which routes deliver a board he can plug in |
| §A | what changed in the design data for JLCPCB, and what it costs |
| §0–10 | the fabricator comparison that preceded the decision, kept as background |

---

# §B. The owner cannot solder — so "consigned" means unfinished

**Added 2026-08-30, after the owner said: _"how can you say it's ready when
there are 3 components that they won't fit? i only order assembled pcbs. i
can't do smd at home"_.**

He is right and §A was wrong to call the package ready. §A optimised for price
and treated three consigned positions as a footnote. For someone who cannot
solder, three consigned positions is not a footnote — **it is a board that
never works.** This section supersedes §A's recommendation. §A's engineering
(the part corrections, the silkscreen fix, the new gate) all still stands.

## B.0 The recommendation

**Do not send this to JLCPCB as it stands. Place the job with an assembler
that buys parts by manufacturer part number instead of from its own warehouse.**

**Ask PCBWay first, and ask specifically about their European factory** — they
state in writing that they buy from the distributors *you* name and will not
substitute a part without your approval, which is precisely what `U9` needs.
**Then re-quote Eurocircuits with the BOM fixed, because we broke that quote
ourselves** (B.1). Price both as finished boards and pick on total, not on the
assembly line item.

The three parts are not rare. They are ordinary catalogue items that any
Western distributor stocks. They are only hard **at LCSC**, and JLCPCB can only
fit what is in LCSC's warehouse. An assembler that sources by MPN has no such
problem — it just buys them.

## B.1 The thing I got wrong, and it is embarrassing

We marked `SW3` **`BLOCKED`** in the BOM we uploaded to Eurocircuits. Straight
from `production/qreg_bom_distributor.csv`:

```
SW3,1,COLLAPSE,SW_Kailh_Choc_V1_1.00u,BLOCKED,BLOCKED,BLOCKED,BLOCKED,BLOCKED,...
U9,1,S-8240ADQ,SOT-23-6,S-8240ADQ-M6T1U,ABLIC,Digi-Key,1662-S-8240ADQ-M6T1UCT-ND,MPN
BZ1,1,PIEZO,Buzzer_CUI_...,CPT-9019S-SMT-TR,Same Sky (CUI Devices),Digi-Key,102-3761-2-ND,MPN
```

**`U9` and `BZ1` went to Eurocircuits with real Digi-Key order codes.** They
were never a problem there. Only `SW3` was blocked, and it was blocked *by us*,
as a deliberate note about the cleaning sequence — not because anyone could not
buy it.

So the *"Components (Incomplete)"* on that quote is **at least partly our own
doing**, and the €232.40 was for a board that would have arrived with, at
worst, one empty position — and Eurocircuits publish both
[THT Mounting](https://www.eurocircuits.com/technical-guidelines/assembly-manufacturing-technology/tht-mounting/)
and
[Selective Soldering](https://www.eurocircuits.com/technical-guidelines/assembly-manufacturing-technology/selective-soldering/)
as normal parts of the service (both fetched, HTTP 200, 2026-08-30), so even
that one was solvable **by asking instead of by declaring it blocked.**

**Before doing anything else, re-quote Eurocircuits with `SW3` carrying its
real part number and a remark asking them to selective-solder it after the
wash.** It costs an email. It may well move the €232.40 and it removes the
word "Incomplete" from the conversation.

## B.2 Which routes leave him with a working board

This is the distinction that now outranks price.

| route | what arrives | homework |
|---|---|---|
| **JLCPCB as packaged in §A** | board with **3 empty positions** | **he must solder SOT-23-6, a 9 mm piezo and a keyswitch. He cannot. Dead end.** |
| **JLCPCB + consign the 3** | **complete board** | buy 3 parts + spares, ship Spain→China, label to their spec, wait |
| **Assembler that sources by MPN** (Eurocircuits, PCBWay, and others) | **complete board** | **none** |

Only the bottom two produce something he can plug in. The middle one produces
it eventually, at the cost of an international parts shipment and a process
whose terms I could not read — see B.4.

## B.3 Can the consignment be designed away? Mostly no, and one is a firm no.

### `U9` — no. Not a judgement call; the datasheet settles it.

`S-8240ADQ` is not a part number, it is a **factory-programmed threshold set**.
From ABLIC's own datasheet, Rev 3.3, Table 2 (`docs/datasheets/S-8240A_ABLIC_Rev3.3_00.pdf`,
read locally with `pdftotext`), the `-DQ` row:

| | S-8240A**DQ** |
|---|---|
| Overcharge detection | 4.280 V |
| Overdischarge detection | **2.800 V** |
| Discharge overcurrent detection | **0.050 V** |
| Charge overcurrent detection | **−0.050 V** |
| 0 V battery charge | **Inhibited** |

Sibling suffixes in the same table run from 0.050 V to 0.200 V of overcurrent
threshold and from 2.400 V to 2.800 V of overdischarge. **The suffix is the
specification.**

Working the trip current with `Q5` = `DMG9926UDM` at 32 mΩ per FET, 64 mΩ round
trip: 0.050 V / 0.064 Ω = **0.78 A**, against the board's 249 mA charge
current — a **3.1× margin**, which independently corroborates the 2.8× the repo
derived by another route.

What JLCPCB's library actually offers in SOT-23-6 is the `DW01A` family
(`C351410`, `C2927799`, stock 65k and 29k) and relatives like `FM2113`. Those
are **fixed-threshold** parts. Three things break at once:

1. **Overcurrent trip moves ~3×.** The DW01A class detects at ~150 mV, giving
   0.150/0.064 = **2.34 A** instead of 0.78 A.
2. **Charge overcurrent protection disappears entirely.** The DW01A class has
   no VCIOV function. The `−0.050 V` line above has no counterpart.
3. **The 0 V-charge decision reverses.** `-DQ` *inhibits* charging a
   deeply-discharged cell; the common alternatives *enable* it.

Every one of those is a safety property of a lithium cell in a product
intended for sale. Pin compatibility is beside the point and I did not manage
to verify it either — LCSC's datasheet CDN returned an HTML bot page, not a
PDF, so **the DW01A pinout is UNVERIFIED here** and it does not change the
answer.

**Cost to prove a substitute, if anyone ever wants to:** obtain the candidate's
datasheet as a primary document, re-derive the discharge and charge trip
currents against `Q5`'s actual R_DS(on) at the real gate drive, re-derive
`R52`'s value for the new VDD pin current, confirm the overdischarge threshold
against the cell vendor's spec, and re-run `just design-tests`. That is
half a day of careful work to save roughly **€0.50 a board**, on the one part
whose job is to stop a lithium cell catching fire. **Not worth it. Buy the
ABLIC part.**

### `BZ1` — plausible, but nobody has seen the drawing, so no.

Measured off the board: the land is **two 2.0 × 4.2 mm rectangular pads on an
8.00 mm centre pitch** (pads at x = ±4.0 mm).

Murata **`PKMCS0909E4000-R1`** (`C910763`, stock 3,821) matches the CUI part on
every published headline figure — 9 × 9 mm body, 1.9 mm high, 4 kHz, 65 dB —
and is the obvious candidate. **I could not get its land pattern.** Murata's
own product-data URLs returned 500 and 404; Mouser and Farnell both returned
HTML bot pages instead of the PDF. Three sources, three failures, **recorded as
a blank rather than assumed to match.**

This one is genuinely worth ten minutes of someone with a browser: open the
Murata drawing, compare "two 2.0 × 4.2 mm pads at 8.00 mm pitch". **If it
matches, one consignment disappears.** But note what that buys — see B.5.

### `SW3` — not a sourcing problem, and changing it is not mine to do.

Zero stock at LCSC; **in stock at splitkb.com (Netherlands) at €0.82**. Any
MPN-sourcing assembler buys it without blinking. Swapping it for a different
switch is not a BOM edit: the keycap, the lid bore, the plug, the travel and
the reaction post are all designed around the Choc, and `enclosure/case.scad`
is another agent's file this week — and is already being reworked for the
thickness defect in §A.3.1. **Do not touch it.**

## B.4 Route 1 costed honestly: consign to JLCPCB

Per board this is nearly free. Taking parts plus an international shipment at a
charitable €40 for the whole order:

| | 5 | 25 | 50 |
|---|---|---|---|
| JLCPCB as costed in §A | €88.83 | €40.54 | €34.21 |
| **+ consignment, €40/order** | **€96.83** | **€42.14** | **€35.01** |

**The cost is not the money. It is everything I could not find out.**

I could not read JLCPCB's consignment terms. Their FAQ says plainly *"Yes.
Customers have the option to consign their own parts to our stock"* — that much
is verified — but the "Overseas Component Consignment User Guide" behind it is
client-rendered JavaScript and **every route I tried returned the page
furniture and no article body** (the article URL, an alternate slug, two
guessed API endpoints, and their help search, which 404s). So all of the
following are **BLANK, not estimated**:

- whether there is a **per-line or per-order handling fee**
- how many **spares** they require (most houses want extras for machine setup,
  and a reel-fed line wants more than three loose parts)
- the **labelling and packing** their receiving process demands
- **how much lead time** check-in adds before the job can even start
- what happens if the parts arrive **after** the boards are made

For an experienced buyer that is a 20-minute chat with their support desk. For
a beginner ordering five boards, it is an international shipment into an
undocumented process where **getting it wrong stalls the whole job** — and he
would not find out until the boards did not ship.

**Verdict: viable, and genuinely cheap at 25+, but only if he is willing to
have that conversation with JLCPCB support first.** It should not be the
default recommendation for someone who has told us he wants boards that arrive
working.

## B.5 The point that decides it

**Eliminating `BZ1` does not solve his problem.** Even with the Murata part
verified and adopted, `U9` and `SW3` remain, and `U9` provably cannot be
substituted. So route 3 can reduce three consignments to two — it can never
reach zero.

**JLCPCB turnkey cannot finish this board at any quantity.** That is not a
sourcing gap to be closed with more searching; it is a structural property of
buying assembly from a house that only fits its own warehouse.

So the real choice is: **do the consignment dance (B.4), or buy assembly from
someone who buys parts by part number.** For a person who cannot solder and is
ordering 5–25 boards, the second is worth paying for.

## B.6 PCBWay, checked against their own systems

PCBWay is the answer to the question as asked, and the capability claims are
verified verbatim from their own pages, not from marketing summary.

### What they say, quoted from `pcbway.com/pcb_prototype/Electronic_Components.html` (fetched 2026-08-30)

> *"We supply all the components which will be purchased from authorized and
> reliable distributors. **Attention: No substitutes will be used without
> getting your approval.** … **We purchase all components from distributors you
> recommend.**"*

> *"We have very good cooperative relationship with some authorized and famous
> distributors, such as **Digi-key Electronics, Mouser Electronics, Farnell
> element14, Arrow Electronics, Avnet**, etc… Only when components are not
> available locally will we arrange purchasing from above international
> distributors. It will take about **5-7 business days** to obtain the
> components… **7-10 business days if customs clearance take too much time.**"*

Those two sentences are the whole answer to his problem. **"We purchase all
components from distributors you recommend"** means he can name the sources
outright — `U9` from Digi-Key (`1662-S-8240ADQ-M6T1UCT-ND`), `BZ1` from
Digi-Key (`102-3761-2-ND`), `SW3` from splitkb — and **"no substitutes without
your approval"** is exactly the protection `U9` needs, because a well-meaning
substitution of a DW01A is the one thing that would quietly wreck the cell
protection (B.3).

Their quote form offers **Turnkey / Kitted or Consigned / Combo**, with a field
*"Do you accept alternatives/substitutes made in China?"* — **set that to No.**

### Prices — and here the report splits in two

**REPRODUCED. I re-ran these myself** against PCBWay's own quote endpoint
(`POST /Quote/GetDeliveryDays/`, which their `online.js` calls with the whole
serialised order form), for this exact board — 96 × 68 mm, 4 layers, 1.6 mm,
immersion gold:

| qty | bare PCB | lead time |
|---|---|---|
| 5 | **$92.81** | 4-5 days |
| 25 | **$154.58** | 4-5 days |
| 50 | **$192.61** | 4-5 days |

Two controls prove the endpoint is really pricing *this* board rather than
returning a constant: the same call with **HASL** returns **$25.97**, and with
**2 layers** returns **$80.09**. ENIG on a 4-layer proto is the dominant cost.
With assembly selected the returned lead time becomes **5-6 days**.

**NOT REPRODUCED — recorded as UNVERIFIED, not repeated as fact.** The
research that preceded this section reported a PCBWay *assembly* cost of
$128.06 / $382.14 / $425.50, a through-hole price delta, and DHL freight to
Spain of $31.59 / $40.05 / $46.92. **None of those survived re-derivation
here.** My assembly call returns a multi-row response whose mapping to a single
"assembly service cost" I could not establish; varying the through-hole count
changed nothing; and the shipping endpoint ignored my weight parameter and
returned `price: 0`. The bare-board numbers reproduced to the cent, so the
method was sound — these particular figures did not.

**This is the second time on this project that a delegated researcher's
specific figures failed re-derivation while its citations held.** The pattern
is worth naming: the *prose* quotes above were all confirmed verbatim on the
live pages; the *numbers* were not. Treat a subagent's citation as a lead and
its arithmetic as unverified until you have re-run it.

So: **PCBWay's assembly price for this board is BLANK.** Get it from their
"Quick BOM Pricing in 24 hours" desk (service@pcbway.com), which is free.

### Shipping and VAT into Spain — verified structurally

`GET /Order/GetShipType?cid=59` (59 = Spain) returns 16 carriers, and the ones
that matter are there: **`DHL(DTP)` (id 18)** — Duty-Tax-Paid, where DHL pays
the import duty and VAT and bills PCBWay rather than ambushing him on the
doorstep — plus `DHL(IOSS)` (19) and two FedEx IOSS services. **The freight
figures are blank** (see above), and checkout carries the standing notice that
*"Customs duties and VAT are not included"*, so Spanish import VAT is a real
line on top unless DTP is chosen.

### The finding that may matter most

PCBWay has a **European SMT factory**, and
`GET /Common/GetEuropeCountryList` returns a country list that **includes
`{"CountryCode":"ES","CountryName":"SPAIN","lblCaption":"VAT/TAX ID"}`** —
verified directly. Assembling in the EU would make this an **intra-EU purchase:
no import, no customs, no disbursement fee, reverse-charge VAT on his Spanish
VAT number.** **EU-factory pricing is not exposed** — the same quote call
against that factory returns `Price: 0` — so it is a sales enquiry, not a
configurator number. **For an EU seller who cannot solder, this is the single
most promising thing in this document and it costs one email to find out.**

### The other EU option worth pricing in parallel

**AISLER** (Germany/Netherlands): MOQ 1, THT allowed, free worldwide shipping,
no import into Spain, and *"Smart Part Sourcing — Dealing with hard-to-source
components? … we can source from the world's largest part catalogues."* Their
bare-board formula is published and checkable by hand (4-layer 1.6 mm ENIG
Budget: €14.00 job fee + €0.13/cm², so **€64.92 / €243.14 / €446.81** at their
MOQ-rounded 6 / 27 / 51). **Their assembly fee is not published — blank.**

One caution, read from their own forum: AISLER staff advise customers to
**hand-solder THT parts on small runs** because THT assembly is expensive
there. For this owner, decline that advice explicitly when ordering.

**Eurocircuits** remains viable but with a specific risk: their published
policy is *"All components sourced by Eurocircuits. Components not sourceable
by Eurocircuits can be supplied by the customer"* — i.e. if a part is not on
their preferred-supplier list they hand the problem **back to him**, which is
the exact failure mode he cannot absorb. Their list does include Digi-Key,
Mouser, Farnell, RS and TME, so `U9` and `BZ1` should be fine; `SW3` is the one
to name explicitly.

## B.7 What I would actually do, in order

1. **Email PCBWay (service@pcbway.com) today**, two questions in one message:
   a turnkey BOM quote naming `U9` (Digi-Key `1662-S-8240ADQ-M6T1UCT-ND`),
   `BZ1` (Digi-Key `102-3761-2-ND`) and `SW3` (splitkb) as the sources to buy
   from, with substitutes set to **No**; and **what their European factory
   would charge for the same job**, since that removes import, customs and the
   disbursement fee entirely. Their BOM desk quotes in 24 hours, free.
2. **Email Eurocircuits today too.** Re-quote with `SW3` carrying its real part
   number and a remark asking for selective soldering after the wash; and ask
   which build-up the 50-unit quote used. **This costs nothing and it repairs a
   quote we broke.**
3. **Compare finished-board prices only.** A JLCPCB number that leaves three
   holes in the board is not a competing price; it is a different product.
4. **Fix the enclosure thickness defect** (§A.3.1) before any boards are
   ordered anywhere. Half of any real tolerance band currently cocks the
   keycap, and that is independent of who builds the board.
5. If he still wants JLCPCB's price, **ask their support the five questions in
   B.4 before ordering**, not after.

---

# §A. What changed, and what it now costs

## A.1 The answer to the question actually asked

> *"can we update the parts so that jlcpcb can supply them? or should i upload
> the zip and see if it complains?"*

**Update the parts first — and it was not a labelling exercise, it was a
repair.** Uploading the old zip would have produced a quote for a board that
could not work, because JLCPCB's matcher checks that a part number *exists*,
not that it is the *right* part. Three faults were in the shipped data and
none of them would have raised a single complaint at upload:

| what | how many | consequence if built |
|---|---|---|
| **`R66` carried `C25190`** = `0603WAF270JT5E`, a **27 Ω** part, in a **47 Ω** position | 1 | `R66` is the series element of the +5VA rail's RC filter — the thing chosen *instead of* an LDO because its PSRR at 2 MHz is 75.8 dB against an LDO's 20–30. A one-character slip in `gen_qreg_sch.py` (`470J` → `270J`) De-tunes the analogue supply of a noise-measuring instrument. |
| **All five LEDs carried 0603 parts in 1206 lands** — `C2286`, `C2290` ×2, `C965804`, `C965807` | 5 | A 1.6 mm chip cannot bridge a 3.2 mm land. Five unlit or tombstoned LEDs, i.e. every pip and the status indicator. |
| **All thirteen 10 kΩ positions carried `C25804`**, which no longer exists in JLCPCB's assembly library | 13 | The single most-used part on the board, unquotable. |

**Why nothing caught them.** `just design-tests` reads component **values** out
of the netlist and simulates those. The value of `R66` was `47` in every
artefact the tests read; only the *order code* was wrong. DRC checks geometry,
ERC checks connectivity, the netlist audit checks correspondence — none of them
ever looks at what the part number actually is. This is the ninth instance of
this project's standing failure mode, and it is the purest one yet: **a check
that was green because it was reading a different artefact from the one that
gets built.**

## A.2 What was done

**Sourcing.** All 160 footprints now resolve. 137 are placeable parts; the
other 23 are test points, mounting holes, fiducials and the copper logo.

- **134 positions carry a verified LCSC code**, 48 unique parts.
- **41 positions had no part at all** and were sourced.
- **18 positions carried a wrong part** and were corrected (the table above).
- **3 positions are consigned**, with the reason recorded in
  `production/jlcpcb/CONSIGNED.md`:
  - **`U9`** ABLIC `S-8240ADQ-M6T1U`, the cell protector — **absent from the
    JLCPCB assembly library entirely**, not merely out of stock. Not
    substituted: `R52` and `Q5` are derived against this exact part.
  - **`BZ1`** CUI `CPT-9019S-SMT-TR` — present (`C95163`) but stock was **6**.
    A 9 × 9 mm alternate exists; **its land pattern was not verified against
    this footprint and so it was not adopted.** An unverified footprint is how
    you get boards back that do not work.
  - **`SW3`** Kailh Choc v1 — zero stock at LCSC, and fitted after the wash
    regardless. Unchanged from the existing plan.

**No load-bearing value was changed.** `Q5`, `U9`, `R64`, `R65`, `R67`, `R52`
and `R43` keep their exact values; all that was attached was a correct order
code, asserted against the catalogue description. `Q5` stays `DMG9926UDM-7`
(`C156289`), so the 17–64 mΩ round-trip bound is untouched. The one value that
moved is **`R66`, 27 Ω → 47 Ω, which is a correction back to the specified
design**, not a change to it.

Two deliberate part choices worth naming:
- **`C33`** kept its stated `10uF/16V` X7R (`C95841`, Samsung
  `CL21B106KOQNNNE`) rather than being folded into the 25 V X5R used elsewhere.
  Consolidating would have saved a feeder line but would have quietly re-spec'd
  a dielectric somebody chose on purpose.
- **`C28`** moved from a 100 V part to a 50 V X7R (`C5137477`). Its nodes are
  `VBAT_GATE`/`VBAT_SW`, under 5 V; 100 V was over-specification, not a
  requirement.

**The silkscreen.** All 96 `LCSC` properties sat on `F.SilkS` with no
`(hide yes)`, so KiCad **plotted the supplier order codes onto the front of the
board** at 1.27 mm — on a product intended for sale. Measured, not inferred:
the silkscreen gerber was plotted with them shown and hidden and the aperture
flashes counted.

```
front silkscreen, LCSC properties visible : 29,050 draw ops   728,173 bytes
front silkscreen, LCSC properties hidden  : 11,348 draw ops   298,762 bytes
```

**61 % of the front silkscreen was supplier part numbers**, and they were
**304 of the 402 silkscreen DRC warnings** (402 → 98). They are now hidden, and
`MPN` properties were added to all 137 placed footprints, also hidden, so the
board file carries its own bill of materials.

**New gate — `schematics/gen_jlcpcb_package.py`.** It reads the **board**,
because the board is what gets built, and then makes three assertions that
would each have caught something that shipped:

1. **Value-against-part.** For every placed R and C it parses the resistance or
   capacitance out of the frozen catalogue text and asserts it equals the
   value on the board; for every part in a metric-coded land it asserts the
   package matches. **189 assertions.** Re-injecting the two real defects:
   ```
   LED2: land is 1206 but C2286 (KT-0603R) is a 0603 part
   R66:  value 47 but C25190 (0603WAF270JT5E) is 27 ohm
   ```
2. **Cross-check against `qreg_components.json`** — two independent statements
   of the same intent. This one proved itself live: it reported all 18
   disagreements before the component table was regenerated, and none after.
3. **CPL datum.** Every placement must fall inside the Edge.Cuts outline. Moving
   one part to x = 999 fails it by name. A wrong datum otherwise looks exactly
   like a correct file until the boards arrive.

The catalogue text is frozen in `schematics/lcsc_verified.json` so the gate is
offline and repeatable. **Stock and price are deliberately not frozen there**
— see §A.5.

## A.3 The stackup, re-verified against JLCPCB

**1.55 mm does not exist at JLCPCB.** From their capabilities page, verbatim:
*"Thickness for FR4 are: 0.4/0.6/0.8/1.0/1.2/1.6/2.0 mm"*, with
*"± 10%"* tolerance above 1.0 mm. The board becomes **1.6 mm nominal, 1.44–1.76
mm delivered**.

That is a smaller change than it sounds, and one part of it is genuinely good:

- **Nothing on this board is impedance-controlled** — `production/ORDER-REMARKS.md`
  says so in as many words — so the dielectric split is not electrically
  load-bearing.
- **1.55 mm was never a design requirement.** It is the only 4-layer thickness
  Eurocircuits' proto service offers. Their own STANDARD pool page lists
  4-layer pooling as *"1.00mm (4 layers only)"*, so the 50-unit Eurocircuits
  quote may already not have been a 1.55 mm board either.
- **JLCPCB's default 4-layer stack puts the reference plane *closer*.** Their
  published build is Top 0.035 / prepreg 7628 **0.2104** / L2 / core 1.065 /
  L3 / prepreg 0.2104 / Bottom, summing to 1.586 mm. The F.Cu-to-GND-plane
  spacing drops from 0.36 mm to 0.21 mm, which tightens every return path on
  the analogue front end rather than loosening it.
- **The one thing that must be ordered explicitly: inner copper.** JLCPCB's
  *"Finished copper weight of inner layer is 0.5oz by default"* would halve
  both the `In1` GND reference and the `In2` PWR plane. **Order 1 oz inner** —
  it is a listed option (*"Finished Inner Layer Copper 0.5 oz / 1 oz / 2 oz"*),
  and it restores the 35 µm the design was audited with.

### A.3.1 A latent enclosure defect the tolerance exposed — and it is not JLCPCB's

Running the mechanical gates at the tolerance extremes rather than at nominal
turned up something that belongs to the enclosure and predates this decision:

```
board_t  1.40  FAIL  guide engagement 1.25 mm
board_t  1.45  FAIL  1.30
board_t  1.50  FAIL  1.35
board_t  1.54  FAIL  1.39
board_t  1.55  PASS  1.40   <- exactly the minimum, zero margin
board_t  1.60  PASS        fitcheck 1, internal 1
board_t  1.76  PASS        fitcheck 1, internal 1
```

`case.scad`'s own assertion: *"THE PLUG COCKS. Guide engagement at full press
is 1.29 mm, under 1.40."* The keycap plug's engagement in the lid bore tracks
board thickness 1:1, and **the design sits exactly on its own minimum at
nominal.** Any board delivered thinner than 1.550 mm cocks the collapse key.

**No fabricator delivers a board at exactly nominal.** JLCPCB publishes ±10 %;
Beta LAYOUT publishes ±0.13 mm on 1.55 mm material. On either tolerance,
**roughly half of all boards would be below nominal and would fail this
assertion.** This is a pre-existing enclosure defect that the 1.55 mm figure
was hiding, not a cost of moving fab.

**The fix is in `enclosure/case.scad`, and it was not made here** — another
worker is in that file. It needs about **+0.15 mm** of engagement (lower
`cap_guide_z0` or raise `cap_bot`, as the assertion itself says) to hold 1.40
at 1.44 mm board thickness. **This should be fixed before boards are ordered.**

**FIXED 2026-08-30 in `enclosure/case.scad`, and the sweep above was 0.05 mm
optimistic.** Sweeping `board_t` moved the *case* along with the board, so the
lid's bore grew as the board thinned; at the case's real nominal of 1.60 mm a
1.44 mm board gives **1.24 mm**, not 1.29. The enclosure now separates the
thickness the case is *cut for* (`board_t`, nominal) from the thickness the
board *is* (`board_t_as`), and:

- the guide collar drops 20.60 → **20.20**, giving **1.80 mm** nominal and
  **1.64 mm at 1.44** against a 1.40 mm minimum — 0.24 mm of margin, where
  before there was none;
- the engagement is asserted over the **whole range on every run**, nominal
  ones included, plus a separate margin assertion, so a midpoint pass cannot
  hide this class of defect again;
- `just gates` now runs `fitcheck` and `internal` at **1.44 and 1.76** as
  well as nominal, and **fault-injects both new checks** — the old
  `cap_guide_z0 = 20.60` must be rejected, and a clamp pillar set 0.08 mm too
  low must pass at 1.60 and fail at 1.76.

Two other things moved with the thickness and are recorded in
`enclosure/SPEC.md` §3.1: the clamp pillars and board capture hooks were
referenced to the *nominal* board top and were **0.01 – 0.16 mm inside a
+10 % board**; they now reference the thickest board. `head_h` went 8.75 →
8.70 so the outside of the case does not move at all — `H` stays 24.60 and
the seam stays exactly half of it.

## A.4 What it costs, delivered to Spain

Against the owner's two verified Eurocircuits quotes: **€263.86/board at 5** and
**€78.06/board at 50**, both gross.

| | 5 | 25 | 50 |
|---|---|---|---|
| bare PCB, 4L ENIG 96×68 | $87.90 | $136.87 | $171.75 |
| assembly labour | $201.31 | $259.64 | $346.95 |
| parts (LCSC) | $98.75 | $493.75 | $987.50 |
| shipping to ES | $11.04 | $20.17 | $30.44 |
| **net** | **$399.00** | **$910.43** | **$1,536.64** |
| **≈ € net** | €367 | €838 | €1,414 |
| **€ incl. 21 % VAT** | **€444** | **€1,013** | **€1,711** |
| **€/board** | **€88.83** | **€40.54** | **€34.21** |
| **vs Eurocircuits** | €263.86 → **−66 %** | — | €78.06 → **−56 %** |

**Where each number comes from, honestly:**

- **Assembly labour is the solid one.** Computed from JLCPCB's own published
  fee table (`jlcpcb.com/help/article/pcb-assembly-price`, *"Last updated on
  Aug 20, 2026"*) against this board's real geometry: **445 SMT joints, 48
  unique parts, 3 exposed-pad packages.** Standard PCBA: setup $51.12
  double-side, stencil $16.42, panel $8.21, handling $14.93, feeder loading
  **$1.53 × 48 = $73.44**, SMT $0.0016/joint, X-ray by exposed-pad count,
  fixtures, surcharge and packing. Note the 2026 change: on Standard PCBA the
  feeder fee applies to **every** unique part, basic or extended, so chasing
  Basic-library parts buys nothing on this board.
- **The bare board and shipping are Elecrow's, not JLCPCB's.** JLCPCB's and
  PCBWay's prices are **behind JavaScript quote engines and could not be
  fetched — recorded blank, not estimated.** Elecrow's quote API is open and
  was queried for *this exact board* (96 × 68, 4L, 1.6 mm, ENIG, green, 1 oz
  outer / 0.5 oz inner), which makes it the only *verified* Chinese 4-layer
  ENIG price for this geometry. Treat it as a proxy of the right order, not as
  JLCPCB's number.
- **Parts are indicative only.** See §A.5.
- **Not included:** EU import duty and the carrier disbursement fee. Since
  1 July 2026 the low-value exemption is gone and B2B shipments *"pay duties
  based on the standard applicable tariff rates"*; Spanish disbursement fees
  have a floor (DHL *"2% … Minimum 15.00 EUR"*, FedEx *"2.5% … Minimum 15.00
  EUR"*). Add roughly **€15–25 per shipment**. At 5 boards that is real money;
  at 25 it is noise. **The exact tariff rate for HS 8534.00 is UNVERIFIED** —
  the TARIC consultation redirected and was not followed.
- **Not included:** the three consigned parts, bought in the EU.

**The shape of it:** the cliff is entirely between 5 and 25. Going 5 → 25
removes 54 % of the per-board cost; going 25 → 50 removes another 16 %; beyond
that the curve flattens onto the bill of materials, which is about
**€18–20/board and does not compress**, of which four chips are most of it —
the ESP32 module, the PCA9955B, the piezo and the MCP73833. **If €35–45 all-in
is not a viable cost, no fabricator fixes that; the BOM does.** A 16-channel
constant-current LED driver is lighting five LEDs.

## A.5 The thing that surprised me, and it is a warning

**`jlcsearch` returned two different stock and price snapshots for the same
query during this session.** `USB4105-GF-A` came back once as stock 11,505 at
$1.0319 and once as stock 295 at $0.9629, with the results in a different order
and prices carried to seven significant figures. Repeated direct queries on the
LCSC code were stable; the fuzzy search was not.

Package, manufacturer and description were stable across every call and are
what the new gate relies on. **Stock and price were not, and are therefore
deliberately absent from `schematics/lcsc_verified.json`.** Any stock figure in
this document is indicative. **The authority is JLCPCB's own BOM upload, which
prices and stock-checks every line for free before payment** — which is also
the second half of the answer to the owner's question: update the parts, *then*
upload, and let their engine be the last word on availability.

Three lines to watch when he does: **`U10` PCA9955B (stock read as 13)**,
**`U3` MCP73833-FCI/UN (50)** and **`R58` 249 Ω (90)**. All three are fine at
5 and 25; none is comfortable at 100.

**Also worth knowing, because it contradicts a standing assumption in this
repo:** JLCPCB **do** accept consigned parts — *"Yes. Customers have the option
to consign their own parts to our stock and use them when placing PCBA
orders."* So `U9`, `BZ1` and `SW3` can go to them rather than being fitted here.

## A.6 One blocker that is a decision, not a bug

**This board is 2 mm too narrow for JLCPCB's Standard PCBA line.** Read from
their assembly capabilities page and verified directly:

- **Standard PCBA**: *"Single PCB Size: 70x70mm - 460x500mm"*, double-sided
  placement, *"Edge Rails: Necessary"*.
- **Economic PCBA**: single PCB 10 × 10 mm and up — but *"Single sided
  placement"* only, and 2–50 pcs.

The board is **96 × 68 mm** (68 < 70), and `BZ1` and `RT1` are on the bottom,
which rules out Economic. So assembly requires **panelising it** — a 2-up panel
with edge rails and tab routing around the chamfered outline. That is new fab
output, and it is a choice with three doors:

1. **Panelise.** Costs one $8.21 panel fee and some fab-package work. Keeps
   everything else as designed.
2. **Move `BZ1` and `RT1` to the top face.** Puts the board on Economic PCBA
   ($8.18 setup instead of $51.12, no size floor, no edge rails) — but it is a
   layout change and a reroute, and Economic caps at 50 pcs.
3. **Ask them.** 68 against 70 is 2 mm on a published minimum, and it is worth
   one email before spending effort on either of the above.

**Recommendation: ask first, then panelise.** This was not done here because it
changes the deliverable rather than repairing it.

## A.7 Verification — every gate, with its exit state

Run after all the changes above, on the changed board:

| gate | exit | result |
|---|---|---|
| `just design-tests` | **0** | 38 PASS, 0 FAIL |
| `just design-tests-inject` | **0** | 30 injections + 2 meta, **all rows behaved as declared** |
| `just pcb-verify` | **0** | **BAR GREEN** |
| ERC, all severities | — | 15 violations, **0 at error severity**, all `endpoint_off_grid` on the C40–C46 / D6–D13 ladder, exactly as documented |
| DRC, all severities | — | **115 → the documented set only.** 15 `copper_edge_clearance` all on `U1`; 1 `courtyards_overlap` and 1 `npth_inside_courtyard`, both exactly {`SW3`,`H4`}; all 38 must-be-zero classes empty; silk now **49 + 45 + 4** (was 199 + 199 + 4) |
| netlist vs `qreg.net` | — | **NETLIST MATCHES (0 findings)** |
| AnalogCore / HVPump hostile-net audit | — | **AUDIT CLEAN (0 findings)**, all four layers, both zones |
| GND continuity | — | **PROVEN (0 findings, 2 declared orphans)** |
| `In1.Cu` solid reference | — | **PASS** — no foreign copper in tracks, zones or pads |
| floorplan geometry | — | 0 faults, 0 overlaps |
| `just fab` | **2** | built and verified; exit 2 is the documented "declared blocker" state (`SW3`) |
| `just fab-verify` | — | all 12 plotted layers re-derived from the board and identical; fiducial clearances unchanged |
| `gen_jlcpcb_package.py` | **2** | 189 value-vs-part assertions hold; cross-check agrees; exit 2 = 3 consigned positions |

**Nothing regressed.** The only gate that had to be re-baselined was the
silkscreen count in `Justfile`, which fell because the defect it was measuring
was fixed; it is pinned at the new numbers with the reason recorded inline, so
it still cannot grow unnoticed.

**Fault injection on everything new**, because this repo has had checks that
passed while not checking:

| injected | caught by | exit |
|---|---|---|
| `R66` back to `C25190` (27 Ω) | value-vs-part, by name | 1 |
| `LED2` back to `C2286` (0603) | value-vs-part, by name | 1 |
| `U4`'s LCSC property deleted | undeclared-position check | 1 |
| `C1` moved to x = 999 | CPL datum check | 1 |
| component table left stale | cross-check, 18 named disagreements | 1 |

## A.8 Files

- `schematics/gen_jlcpcb_package.py` — **new.** Reads the board, asserts, emits.
- `schematics/lcsc_verified.json` — **new.** 48 frozen catalogue facts.
- `production/jlcpcb/qreg_bom_jlcpcb.csv` — 52 lines, JLCPCB column format.
- `production/jlcpcb/qreg_cpl_jlcpcb.csv` — 134 placements, board-relative,
  Y north.
- `production/jlcpcb/CONSIGNED.md` — the three positions and why.
- `schematics/qreg.kicad_pcb` — 18 corrections, 38 codes added, 96 properties
  hidden, 137 MPNs added. **No placement, track, via or zone was touched.**
- `production/gerbers/` + `qreg_gerbers.zip` — regenerated; the front
  silkscreen no longer carries supplier codes.

**One file is deliberately left uncommitted: `schematics/gen_qreg_sch.py`.** It
carries my 50 `COMPONENTS` LCSC corrections *and* another worker's in-progress
prose rewrite, and staging it would commit their unfinished work. The
corrections are in the working tree and are what `qreg_components.json` was
regenerated from. **They must be committed with that worker's pass** — until
then a clean checkout that reruns the generator will lose them, and the
cross-check in `gen_jlcpcb_package.py` will say so loudly rather than quietly.

---

<details>
<summary>Background: the fabricator comparison that preceded the decision</summary>

# Where to build the QREG-2000, and what it actually costs

**Written 2026-08-30, out of two real Eurocircuits quotes.**
Research and recommendation only. **Nothing in `production/`, the board, the
schematic or the BOM was changed by this document.**

Two prices in this file are real quotes the owner holds. Everything else is
either read from a vendor's own page (quoted verbatim, with the URL) or
derived by arithmetic from those two anchors (marked **MODEL**). Where a price
exists only inside a JavaScript configurator, this file says so and leaves a
blank. It does not contain a single recalled or estimated figure.

---

## 0. The recommendation, in plain language

**Do not order 5 assembled boards from Eurocircuits. Order 25, and split the
job.** Concretely:

1. **Reclaim the VAT.** €228.97 of the €1,319.32 is Spanish input VAT. If he
   is VAT-registered — and he must be, to sell — that is not a cost. The
   5-unit quote is **€1,090.35**, and the 50-unit quote is **€3,225.62**, not
   €3,903. His real per-board figure at 50 is **€64.51, not €78**. Confirm
   with his gestor before relying on it, but this is the cheapest 17 % anyone
   will ever save him.

2. **Stop buying the parts from Eurocircuits.** This is the biggest single
   lever and it is invisible in the quote's presentation. Eurocircuits charges
   **€46.48/board** for components at qty 5. The identical or equivalent parts
   at LCSC come to **€18.17/board** for the 47 of 53 lines LCSC carries
   (§4). That gap does not close at volume, and it applies *whoever assembles
   the board* — Eurocircuits themselves accept consigned parts and say so in
   writing.

3. **Stop buying the assembly at quantity 5.** €137.51/board of the 5-unit
   quote is assembly, and **MODEL** puts roughly **€600 of that as one-time
   setup** (§3). Paying a €600 setup to build five boards is the whole
   problem. It is not a Eurocircuits problem; every assembler has one.

4. **The quantity answer: 25, not 5 and not 100.** The cliff is entirely
   between 5 and 25. Past 25 the curve flattens hard, because what is left is
   the bill of materials and volume barely moves it at these numbers (§8).

5. **If he wants the cheapest credible route and will accept 1.6 mm:** bare
   boards from **AISLER** (Netherlands, EU, 4-layer ENIG, **€10.82/board at
   6, €9.00 at 27** — from their own published formula), parts from LCSC, and
   assembly quoted from **PCBWay** (which sources by MPN from Digi-Key/Mouser/
   Arrow/Avnet and accepts consigned parts) or from Eurocircuits with the
   parts consigned. **JLCPCB cannot assemble this board as it stands** — the
   board is 68 mm on its short edge against their 70 mm floor, and it has two
   bottom-side parts (§5).

6. **Do not hand-assemble it.** Three exposed-pad packages and 0.5 mm pitch.
   §7 gives the honest reckoning.

**The uncomfortable part.** At 100 units the floor is about **€20–25/board of
components alone**, and **€12.22 of that is four chips** — the ESP32 module
($4.04), the PCA9955B LED driver ($3.20), the CUI piezo ($2.90) and the
MCP73833 charger ($2.08). Unit cost does not keep falling. If €35–45 all-in
does not work as a business, **no fabricator fixes that; the BOM does.** A
16-channel constant-current LED driver is lighting five LEDs.

---

## 1. What the "(Incomplete)" means, and what it does not

The word matters: it makes both quotes a **floor**.

**What is established:**

- `production/README.md` states, and `qreg_bom_distributor.csv` bears out,
  that **every populated line carries a verified distributor part number and
  there are zero `TBD`s.** The incompleteness is not a hole in our BOM.
- **`SW3` cannot resolve at any house.** Its MPN field is the literal string
  `BLOCKED`. That is deliberate (Kailh forbids solvent cleaning; ORDER-REMARKS
  item 6 asks for a wash) and it is already consigned. One line, guaranteed
  unresolved.
- **75 of the 137 placements cost nothing.** Eurocircuits' own component
  sourcing page says of their `GPR`/`GPC` generics: *"The advantage for the
  customer is that we offer most of these components for free."*
  (`https://www.eurocircuits.com/technical-guidelines/assembly-manufacturing-technology/component-sourcing/`,
  fetched 2026-08-30.) So the **€232.40 is essentially the 61 MPN'd
  placements**, and the €46.48/board is being paid for about a third of the
  parts on the board.

**The most likely other unresolved lines — a hypothesis, not a finding.**
`production/README.md` §7 question 6 already asks Eurocircuits whether the
generic ranges stock the **E96 values** we need — `R58` 249 Ω, `R43` 4.02 kΩ,
`R64` 1.78 kΩ, `R67` 43.2 kΩ — and whether they cover **C0G/NP0**. Their
generic-parts documentation gives only X5R and X7R examples and no E96 ones.
If the answer is no, those are exactly the lines that would come back
unpriced. **`R64` and `R67` are both flagged CIRCUIT-CRITICAL** — `R64` *is*
the eFuse current limit and `R67` is the UVLO divider leg that clamps `VEN`
inside its 7 V absolute maximum.

**What could not be established from here:** which lines Eurocircuits actually
failed to resolve. That is in the itemised quote, which the owner has and this
environment does not. **Ask them for the line-item breakdown.** It is a
five-minute email and it closes the question definitively; no amount of
inference from outside replaces it.

---

## 2. What was evaluated before, and whether it was the right comparison

`archive/docs/REV-B-BRIEF.md` §4.1 records the comparison, in one sentence:

> "52.8 and 54.0 cm² both sit inside the 50.5–80 cm² window that is
> simultaneously optimal at Beta LAYOUT, Eurocircuits and AISLER."

**That comparison was sound for what it was asked, and wrong for this
question.** It was a *board-size* optimisation — which panel-area bracket to
land in — made while choosing enclosure dimensions. It was never a fabricator
selection, it never priced assembly, and it silently scoped itself to three
EU houses.

**The EU-only scoping was never a requirement.** CE marking concerns the
product meeting the applicable directives and the manufacturer holding the
technical file. It does not care where the board was fabricated. Building in
China changes lead time, import VAT and duty handling, shipping, and whatever
commercial value the owner places on "made in EU" — it does not touch CE, RED
or the right to sell in the EU. `docs/EU-COMPLIANCE.md` already assumes an
LCSC-numbered BOM in places, so the tree was never consistent about this
anyway.

What the EU *does* buy, and it is not nothing: **RoHS and REACH/SVHC paperwork
per line item.** `docs/EU-COMPLIANCE.md` says it plainly — *"Mouser, Farnell,
TME and RS supply RoHS certificates and often full REACH/SVHC declarations per
line item; LCSC generics mostly do not."* That is a real cost of the LCSC
route and it is **unbudgeted engineering work**, not a rounding error. It is
an argument about *distributor paperwork*, though, not about *where the
laminate is pressed*.

---

## 3. The two quotes, decomposed

### Verified

| | qty 5 | qty 50 |
|---|---|---|
| PCB | €170.40 (€34.08/board) | not itemised |
| Components (incomplete) | €232.40 (€46.48/board) | not itemised |
| Assembly (incomplete) | €687.55 (€137.51/board) | not itemised |
| **Net** | **€1,090.35** | **€3,225.62** |
| VAT 21 % | €228.97 | €677.38 |
| **Gross** | **€1,319.32** | **€3,903.00** |
| **Net per board** | **€218.07** | **€64.51** |

The 5-unit arithmetic closes exactly: 170.40 + 232.40 + 687.55 = 1090.35, and
21 % of that is 228.97 to the cent. So **the quote contains no shipping**, and
the reading of €3,903 as a gross figure is the one consistent with how he read
the first quote (€3,903 ÷ 50 = €78.06, his "78 per board").

### MODEL — the split at 50

Only the totals are known at 50, so this is a solve, not a reading. Write
assembly as `S + n·v` (one-time setup plus per-board labour). The 5-unit quote
fixes `S + 5v = 687.55`. Then for each guess at the PCB and component prices
at 50, the remainder determines `S` and `v`:

| PCB/board | parts/board | ⇒ assembly/board | ⇒ setup S | ⇒ per-board v | ⇒ per joint (137) |
|---|---|---|---|---|---|
| €6 | €26 | €32.51 | €583 | €20.85 | €0.152 |
| **€9** | **€30** | **€25.51** | **€622** | **€13.07** | **€0.095** |
| €12 | €34 | €18.51 | €661 | €5.29 | €0.039 |
| €15 | €38 | €11.51 | €700 | **−€2.49** | impossible |

The bottom row goes negative, which rules it out: **components at 50 cannot be
as high as €38/board.** The middle rows give a per-joint labour rate of
€0.04–0.15, which is a plausible European SMT number, and they converge on the
same answer for the thing that matters:

> **Eurocircuits' one-time assembly setup is about €600.** It is roughly
> **55 % of the entire 5-board net quote**, and it is paid once whether you
> build 5 or 500.

**Correcting the working hypothesis.** The suggestion was that components are
now €35–40/board, €1,750–2,000 of €3,903. The direction is right; the
magnitude is a little high and the base is wrong. Against the **net** €3,225.62
the model puts components at **€26–34/board, i.e. €1,300–1,700, or 40–53 % of
the real cost.** The headline conclusion survives intact and is worth stating
without hedging:

> **At 50 units, changing fabricator no longer fixes most of the cost, because
> the largest single line is the bill of materials.**

---

## 4. The BOM, part by part, against LCSC

Checked 2026-08-30 against `jlcsearch.tscircuit.com` — the community index of
**JLCPCB assembly-available** stock. Absence there means *not fittable by
JLCPCB's line*; it does **not** mean absent from the LCSC catalogue, a
distinction `docs/SW3-SOURCING.md` had to learn the hard way about the Choc.
**LCSC's own catalogue API returned HTTP 403 to this environment and TME
returned a Cloudflare interstitial**, so catalogue-level presence for the
missing parts is a **blank**, not a negative.

### Cost

| | per board |
|---|---|
| 47 resolvable MPN lines at LCSC | **$18.72** |
| generic passives (8×10 µF, 15×100 nF, 6×1 µF, 49 resistors) at LCSC basic | **$1.03** |
| **total, parts found** | **$19.75 ≈ €18.17** |
| **Eurocircuits, same job, qty 5** | **€46.48** |

A **2.7× ratio**, derived from a real quote on one side and real listed prices
on the other. It corroborates the "LCSC is about a third of Digi-Key" rule of
thumb without having to rely on it — and note that part of the €46.48 is
supplier MOQ overage that Eurocircuits' own page describes buying, which is
why the figure falls to €26–34 at 50.

### The six lines JLCPCB's assembly library does not carry

| line | what it is | qty | why it matters |
|---|---|---|---|
| **`U9` S-8240ADQ-M6T1U** | ABLIC cell protector | 1 | **The safety part.** Not substitutable on price — the whole `R52`/`Q5` operating-point derivation is built around this device. Consign it. |
| **`FB1`,`FB2` 742792040** | Würth ferrite, 600 Ω @ 100 MHz | 2 | The BOM already says the impedance-vs-frequency curve *is* the component. A generic "600R 0805" is not the same part. |
| **`LED3` 150120GS75000** | Würth green 1206 | 1 | Its siblings (`RS`, `BS`) are stocked; the green one is not. |
| **`LED5`,`LED6` QBLP650-IW** | QT Brightek white 1206 | 2 | Driven by a constant-current driver; V<sub>f</sub> binning is a real parameter. |
| **`C33` KGM21AR71C106KU** | Kyocera AVX 10 µF 16 V 0805 | 1 | The one genuinely easy substitution on this list. |
| **`SW1`,`SW2` 430182050816** | Würth tact switch | 2 | Exact-footprint substitute exists: **C&K `PTS645SK43SMTR92LFS`, LCSC C221871, $0.4816, stock 2152** — the footprint is literally named after this family. |

Plus `SW3`, already consigned.

### Stock — the part nobody checks until it bites

| part | LCSC stock | need at qty 5 | 25 | 50 | 100 |
|---|---|---|---|---|---|
| `C1`,`C19` CL31B475KBHNFNE | **2** | 10 ✗ | ✗ | ✗ | ✗ |
| `R2`,`R14` RC0603FR-071M24L | **5** | 10 ✗ | ✗ | ✗ | ✗ |
| `PCA9955BTW/Q900J` | **13** | 5 ✓ | ✗ | ✗ | ✗ |
| `MCP73833-FCI/UN` | **50** | ✓ | ✓ | ✓ | ✗ |
| `CPT-9019S-SMT-TR` | **6** | ✓ | ✗ | ✗ | ✗ |

`R2`/`R14` is the **avalanche bias resistor** — CIRCUIT-CRITICAL, and the
thing that sets the noise source's operating point. `C1`/`C19` are the 50 V
HV-rail caps whose dielectric choice was a deliberate decision.

### Verdict on question 3

**JLCPCB turnkey does not cover this BOM.** Not because 80 % is missing — 47
of 53 lines are there — but because the missing and stock-blocked lines are
**the protector, the bias resistor, the HV-rail caps and the LED driver**.
This is precisely the "80 % available is not viable if the missing 20 % are
the parts that matter" case. Realistically **ten lines** need consigning or
substituting at any quantity worth building.

The good news, and it corrects a standing assumption in this project:
**JLCPCB does accept consigned parts.** Their own FAQ, verbatim
(`https://jlcpcb.com/help/article/pcb-assembly-faqs`, fetched 2026-08-30):

> *"Do you accept the components supplied by customers themselves? **Yes.**
> Customers have the option to consign their own parts to our stock and use
> them when placing PCBA orders."*

---

## 5. JLCPCB assembly — the numbers, and the blocker

### The blocker (READ, verified independently)

`https://jlcpcb.com/capabilities/pcb-assembly-capabilities`, fetched
2026-08-30:

- **Economic PCBA**: Single PCB Size 10×10 – 470×500 mm, **"Single sided
  placement (SMT/Thru-hole)"**, Order Volume 2–50 pcs.
- **Standard PCBA**: **Single PCB Size 70×70 – 460×500 mm**, "Single & double
  sided placement", Order Volume 2–80000 pcs, **Edge Rails: Necessary**,
  **Fiducials: Necessary**.

The board is **96 × 68 mm**. Its short edge is **2 mm under Standard PCBA's
70 mm floor**, and `BZ1` and `RT1` are on the bottom, which rules out
Economic. So **JLCPCB assembly of this board requires panelising it** — a
2-up panel with edge rails, tab-routed around a chamfered outline. That is new
fab-package engineering on a package that is currently frozen and verified.
It is not a blocker forever; it is a blocker today.

*(Aside, for whoever owns the next revision: those two bottom-side parts are
what cost the cheap assembly tier. Moving `BZ1` and `RT1` to the top face
would put the board on Economic PCBA, where the size floor is 10 × 10 mm and
the setup fee is $8.18 instead of $51.12. Noted, not proposed.)*

### The fee structure (READ, verified independently)

`https://jlcpcb.com/help/article/pcb-assembly-price`, *"Last updated on Aug
20, 2026"*. This **supersedes** the older FAQ page's $8.00/$1.50/$0.0017
figures, which are still live and still wrong.

Standard PCBA: setup **$51.12** double-side · stencil **$16.42** double-side ·
panel **$8.21** · handling **≥ $14.93** · SMT **$0.0016/joint** ·
**Feeder Loading $1.53 per part, Basic *and* Extended** ·
X-ray by component quantity (1–10 pcs $1.64, 11–50 $0.82, 51–200 $0.49,
201–500 $0.33) · fixtures $16.42 (1–29 pcs) / $24.63 (30–99) / $41.04
(100–199) · single-board surcharge $0.48 · packing $0.50 + $0.00003 × cm².

Note the 2026 change: on **Standard** PCBA the feeder fee is **$1.53 on every
unique part, basic or extended** — the basic/extended distinction no longer
buys an exemption there. With 52 unique parts that is **$79.56**, once.

X-ray is not optional here: *"For packages with hidden or inaccessible solder
joints—such as BGA, QFN, and LGA—JLCPCB performs X-ray inspection as a
required quality control step."* This board has three (`U10` HTSSOP-28-EP,
`U11` and `U12` WSON-8-EP).

### MODEL — JLCPCB assembly labour, this board

470 solderable SMT pads, 52 unique parts, 3 exposed-pad packages per board.
Setup/stencil/panel/handling/feeder taken as per-order, everything else per
board:

| qty | assembly labour, total | per board | ≈ EUR/board @ 0.92 |
|---|---|---|---|
| 5 | $207.63 | $41.53 | **€38.20** |
| 25 | $266.76 | $10.67 | **€9.82** |
| 50 | $355.07 | $7.10 | **€6.53** |
| 100 | $483.68 | $4.84 | **€4.45** |

**Against Eurocircuits' €137.51/board at qty 5.** Even at five units, and even
before the parts saving, that is the largest single number in this document.

**Bare board price at JLCPCB and PCBWay: BLANK.** Both are behind JavaScript
quote engines that price off the uploaded Gerbers; neither publishes a
4-layer ENIG table. This does not change the recommendation — at €34.08 the
bare board is already only 16 % of the 5-unit quote, and every alternative is
cheaper — but it is a blank and it is recorded as one. **Getting it is a
ten-minute job for the owner in a browser** and is worth doing before ordering.

---

## 6. The other houses, and what is actually published

**Nobody except AISLER publishes a price you can compute.** That is the
headline finding of the price research, and it is why so much of the table
below is blank.

| house | 4L @ 1.55 mm? | bare-board price | assembly | consigned parts |
|---|---|---|---|---|
| **Eurocircuits** | **yes** on PCB proto (qty ≤ 5) — and see §7 | **BLANK** — GWT configurator, not fetchable | yes | **yes**, explicitly |
| **AISLER** | **no** — 4L is 1.6 or 0.8 mm only | **READ — published formula** | task-based, **unit prices BLANK** | yes, **€15 per consigned part** |
| **Beta LAYOUT / PCB-POOL** | **no** at 4L — pooled 4L is **1.68 mm** | **BLANK** — configurator only | yes, but **≤ 50 pcs** | yes, explicitly |
| **Multi-CB** | **yes** — 1.55 mm is their *default* 4L variable buildup | **BLANK** for this board | **no assembly service** | n/a |
| **JLCPCB** | no — 0.4/0.6/0.8/1.0/1.2/**1.6**/2.0 | **BLANK** — configurator | yes, but see §5 | **yes** |
| **PCBWay** | no — 1.55 not in the form's option list | **BLANK** — configurator | yes, min 5 pcs | **yes — turnkey / kitted / combo** |

### AISLER — the only computable EU price

`https://community.aisler.net/t/our-simple-pricing`, fetched 2026-08-30,
verbatim:

> *"PCB Price = Job Fee + Area x Area-usage Fee x Quantity"*
> *"4 Layer 1.6mm ENIG Budget​ | € 14.00 | € 0.13 per cm 2"*
> *"Minimum order quantity is always 3, you can order any Beautiful Board in
> sets of 3."*

At the 65.28 cm² bounding box (AISLER does not state whether it bills the box
or the true 64.8 cm² outline, so this is the worse case), **€8.49/board plus a
€14 job fee**:

| qty (rounded up to a multiple of 3) | total | per board |
|---|---|---|
| 6 | €64.92 | **€10.82** |
| 27 | €243.13 | **€9.00** |
| 51 | €447.06 | **€8.77** |
| 102 | €879.61 | **€8.62** |

Net of VAT, shipping free. **EU-manufactured, ENIG, 4-layer, at a quarter of
what the proto boards cost.**

⚠ **Two integrity flags on that page, recorded rather than smoothed over.**
Its own worked example uses €0.051/cm² for a service whose table row says
€0.067 — one of the two is stale. And the 4L 0.8 mm rows look transposed
(Blitz has a €60 job fee but a *lower* area fee than Budget). The 4L 1.6 mm
row is the one used above and it is internally consistent, but treat the table
as indicative and confirm in their basket.

AISLER's 4-layer design rules (`https://community.aisler.net/t/4-layer-35-m-enig-design-rules/3733`)
are min track 125 µm, min spacing 125 µm, min via drill 0.25 mm, min copper to
edge 300 µm, **35 µm on all layers**. This board's 0.15 mm/0.30 mm passes
comfortably, and the 35 µm inner copper *matches Eurocircuits* — see §7.

**AISLER assembly is not usable here at any price**: €15 × ~10 consigned parts
is €150 flat before a single placement, and the task unit prices are not
published at all.

### Multi-CB — the one that matches the stackup exactly

`https://www.multi-circuit-boards.eu/en/pcb-design-aid/layer-buildup/standard-buildup.html`,
verbatim: *"Variable layer buildup (Standard) … Final thickness (**1,55mm**) /
Cu outer layers - final (35µm) / Cu inner layers - final (**18µm or 35µm**)"*.
So Multi-CB's default 4-layer board is **exactly this build-up**, in Germany.
Their published anchor — *"PCB, 80 x 100 mm … 4 layers **chem. Gold 39,80 €**
in 9 WD"* — is a **larger** board than ours at what reads as single-piece
pricing, so it is a crude upper bound and nothing more. **No qty 5/25/100
price is published. Blank.** They do **not** do assembly.

Multi-CB is the right answer to one specific question: *if the 1.55 mm build
must be preserved exactly and Eurocircuits is too expensive, who else makes
it?* Them. Get a quote.

### PCBWay — structurally the best fit for this BOM

No prices at all are published — setup fee, per-joint rate and ENIG surcharge
are all **blank**. But the capability text answers the question that matters
for a Digi-Key-sourced BOM
(`https://www.pcbway.com/pcb-assembly.html`, verbatim):

> *"Our years of experience in circuit assembly allows us to build a strong
> relationship with authorized component distributors including **Digi-Key,
> Mouser Electronics, Arrow Electronics, Avnet**, etc."*

and their quote form offers *"Turnkey — PCBWay supply parts / Kitted or
Consigned — Customer supply parts / Combo — You supply some parts we do the
rest"*, with a minimum order of **5 pieces** and no 70 mm size floor. For a
BOM whose awkward parts are Würth and ABLIC rather than LCSC catalogue items,
**sourcing by MPN beats sourcing from one library**. They also state an **EU
assembly factory** exists, which would sidestep import entirely — unpriced,
worth an email.

### On the "famously cheap and fast" list

**ALLPCB, Seeed Fusion, NextPCB, Elecrow: not yet verified** at the time of
writing. **Multi-CB is confirmed to exist and to publish the right build-up**,
but the claim that it is "usually cheaper than the other EU three" **could not
be verified — no comparable price is published.** Record that as unproven
rather than repeating it.

---

## 7. The stackup question, honestly — and it deflates

This was presented as the hidden cost of switching. Having gone through it, it
is **much smaller than advertised, and one part of the argument is backwards.**

**1. Nothing on this board is impedance-controlled.**
`production/ORDER-REMARKS.md`, line 122: *"No controlled impedance is
specified anywhere on this board."* So the 0.36/0.71/0.36 dielectric split is
not electrically load-bearing. It was never ordered as a spec; it was recorded
as an observation.

**2. 1.55 mm is not a design requirement. It is an artefact of Eurocircuits'
proto service.** Their PCB proto page lists *"Board Thickness 1.55mm"* as the
*only* option, and `production/README.md` §2 says so in as many words: *"At
quantity 5 the question is moot: PCB proto's 4-layer build is 1.55 mm by
definition."*

**3. And this inverts the argument for staying.** Eurocircuits' STANDARD pool
page — the service he is *already on* at 50 units — says, verbatim: *"Board
Thickness for Multilayers — Pooling – **1.00mm (4 layers only)** — Pooling –
1.55mm (6, 8,10, 12, 14 & 16 Layers)."* That is open question 1 in
`production/README.md` §7 and it is still open. Read literally:

> **The 50-unit Eurocircuits quote may already not be the 1.55 mm board.**
> Moving to a 1.6 mm build elsewhere is a *smaller* stackup change than
> staying at Eurocircuits and going to 50.

Ask them which build-up the 50-unit quote used. That is the single most
important question in this document.

**4. The enclosure at 1.6 mm — checked, not assumed.** `board_t` is one
parameter in `enclosure/case.scad` and everything above it derives from it.
Rather than reason about that, the mechanical gates were **run** against a
clean checkout of `HEAD` with `-D board_t=1.60`, shipping configuration,
shipping seat:

```
board_t=1.55  fitcheck -> Volumes: 1     board_t=1.55  internal -> Volumes: 1
board_t=1.60  fitcheck -> Volumes: 1     board_t=1.60  internal -> Volumes: 1
```

**Both gates pass at 1.6 mm.** The only consequence is cosmetic: `H` grows
0.05 mm, so the seam/height ratio moves from exactly 50.00 % to 49.90 % —
recoverable by taking 0.05 off `bay_h` if the brand horizon is worth it.

**5. What genuinely does have to be re-derived — one thing, and it is real.**
JLCPCB's capabilities page: *"Finished copper weight of inner layer is
**0.5oz** by default."* That is ~17.5 µm against Eurocircuits' 35 µm — the
**`In2` PWR plane's sheet resistance doubles**. `In1` is a GND *reference* and
is largely indifferent; `In2` carries current and is not. JLCPCB's impedance
page lists 1 oz and 2 oz inner as selectable options, so this is specifiable
rather than fatal, but it must be **specified and paid for, or re-derived at
0.5 oz.** Note that **AISLER is 35 µm on all four layers** and Multi-CB offers
35 µm inner, so on the EU routes this issue does not arise at all.

**6. The plane standoff.** The inner plane's 0.500 mm edge standoff was chosen
against Eurocircuits' 0.400 mm unconditional-trim rule. Another fab has a
different number. `schematics/audit_plane.py` already exists and already walks
the geometry; re-running it against the new fab's published figure is minutes,
not a redesign.

**7. The antenna is not affected.** The RED assessment inherits from the
ESP32-C6-MINI-1 module, which carries its own antenna and overhangs the board
edge so that no board material sits under the radiator. That property is in
the outline, not the stackup.

**Honest total cost of switching fab:** one PWR-plane current re-derivation,
one plane-standoff audit re-run against a new number, a panelisation if the
destination is JLCPCB, and re-running gates that are already automated. **Days
of engineering, not weeks — and less than the risk of not asking which
build-up the 50-unit quote used.**

---

## 8. The hybrid, self-assembly, and where the cliff is

### Should he buy assembly at all at five units?

**Yes. Buy it. Do not hand-build this board.**

The argument for hand assembly is €600 of setup against five boards. The
argument against is the board:

- **Three exposed-pad packages** — `U10` HTSSOP-28 with a 2.2 × 3.4 mm thermal
  pad, `U11` and `U12` WSON-8 at 2 × 2 mm with a 0.9 × 1.6 mm pad. An exposed
  pad cannot be soldered with an iron. It needs paste, a stencil and reflow,
  and when it goes wrong the defect is **under** the part where nothing but
  X-ray can see it.
- **0.5 mm pitch** on `U3` (MSOP-10) and 0.65 mm on `U10`, with `U3`'s solder
  mask web at 0.090 mm against a 0.075 mm minimum — the tightest thing on the
  board.
- **137 placements**, of which 16 vias sit inside SMD pads.
- The owner is a self-described beginner at hardware.

The real cost is not the tooling (a hotplate or a small reflow oven, an
AISLER stencil at €5.00 + 65.28 × €0.095 = **€11.20**, flux, tweezers, a
microscope — call it a few hundred euro, and it is reusable). It is that a
board which fails on a WSON thermal pad is **indistinguishable from a board
with a design fault**, and the entire point of these five boards is to find
out whether the design works. Hand assembly at this stage contaminates the
experiment.

**The exception is already in the plan and stays:** `SW3`, one through-hole
keyswitch, fitted by hand after the wash.

### The hybrid that is worth doing

Bare boards and assembly do not have to come from the same house, and parts do
not have to come from the assembler. **All three assemblers examined here
accept consigned parts in writing.** The split worth quoting:

- **Bare boards:** AISLER (verified €10.82/board at 6, €9.00 at 27) or
  Multi-CB (matches 1.55 mm exactly, price blank) or JLCPCB/PCBWay (price
  blank, certainly lower).
- **Parts:** LCSC for the ~43 lines it stocks in depth (€18.17/board), plus a
  consignment kit for the ten awkward ones — the ABLIC protector, the Würth
  ferrites and LEDs, the QT Brightek whites, the two low-stock criticals, and
  `SW3`.
- **Assembly:** PCBWay (min 5, sources by MPN, EU factory exists) or
  Eurocircuits with parts consigned — which keeps everything already verified
  about their process and attacks only the €46.48 component line.

**The cheapest thing he can do that changes nothing else:** go back to
Eurocircuits with the *same* order and consign the parts. Their own page says
they take them. On the model that is roughly **€28/board off** at qty 5, with
zero re-verification of anything.

### Where the cliff is

**MODEL**, net € per board, ex-VAT, ex-shipping.

| qty | Eurocircuits turnkey | JLCPCB assembly + LCSC parts (ex bare board) |
|---|---|---|
| 5 | **€218.07** *(verified)* | €56.37 |
| 25 | ~€85 | €27.99 |
| 50 | **€64.51** *(verified)* | €24.70 |
| 100 | ~€53 | €22.62 |

Add a bare board — €8.62–10.82 verified at AISLER, unknown but lower in China
— to the right-hand column.

**The cliff is entirely between 5 and 25.** Going from 5 to 25 removes about
60 % of the per-board cost on either route. Going from 50 to 100 removes about
€11 on the Eurocircuits route and about €2 on the other. There is no third
cliff waiting at 500.

### The business question underneath

**At 100 units the floor is the BOM, and the BOM does not compress.** Parts
alone are €18–25/board, and **$12.22 of the $19.75 is four chips**:

| part | LCSC | note |
|---|---|---|
| `U1` ESP32-C6-MINI-1-N4 | $4.04 | the certification strategy depends on it; untouchable |
| `U10` PCA9955B | $3.20 | **a 16-channel constant-current LED driver, driving five LEDs**, stock 13 |
| `BZ1` CPT-9019S-SMT-TR | $2.90 | stock 6 |
| `U3` MCP73833 | $2.08 | stock 50 |

So the honest all-in floor for this design is roughly **€35–45/board at 100
units**, and it barely improves after that. **If that does not support the
price he wants to sell at, the fabricator is not the problem — the BOM is.**
That is a design conversation, not a sourcing one, and it should happen before
he commits to a quantity. Three of those four lines are also stock-constrained
at the quantities he cares about, which is the same conversation from a
different direction.

**What I would actually do:**

1. Email Eurocircuits today: *which lines were unpriced*, and *which build-up
   was used for the 50-unit quote*. Two questions, no cost, and the second one
   may invalidate the comparison everyone is making.
2. Ask his gestor to confirm the VAT is recoverable. €228.97 / €677.38.
3. Re-quote Eurocircuits at **25**, with the parts **consigned** from LCSC plus
   a small kit. That is the lowest-risk large saving available and it
   re-verifies nothing.
4. In parallel, get a PCBWay turnkey quote (they will price the whole BOM by
   MPN in 24 h, by their own claim) and an AISLER bare-board basket, so there
   are three real numbers instead of one.
5. Only if PCBWay/JLCPCB win by a wide margin, spend the days in §7 on the
   stackup work.

---

## 9. What could not be checked, and is a blank rather than a guess

- **Any Eurocircuits price**, at any quantity, beyond the owner's two quotes —
  GWT configurator, not fetchable.
- **Any bare-board price at JLCPCB, PCBWay, Beta LAYOUT or Multi-CB** for this
  board — all configurator-only.
- **Any assembly price at PCBWay, AISLER or Beta LAYOUT** — AISLER publishes
  the task *structure* with no unit prices; the others publish nothing.
- **ENIG surcharge** at JLCPCB or PCBWay.
- **LCSC catalogue presence** for the six missing parts — LCSC's API returned
  **HTTP 403** and TME returned a Cloudflare interstitial. Absence from
  `jlcsearch` proves only that JLCPCB's *line* cannot fit them.
- **Digi-Key, Mouser and Farnell prices** — the page class that produced a
  fabricated part report on this project on 2026-08-28. Not attempted, not
  guessed. The €46.48/board from the real quote is a better anchor anyway.
- **The EU third-country tariff rate for HS 8534.00** (bare PCBs). The TARIC
  consultation redirected and was not followed. **Unverified.** What *is* read
  from JLCPCB's own customs page: from 1 July 2026 the EU's low-value duty
  exemption is gone, B2B shipments *"must go through formal customs clearance
  and pay duties based on the standard applicable tariff rates"*, and Spanish
  disbursement fees have a floor (DHL *"2% … Minimum 15.00 EUR"*, UPS *"4.5%
  … Minimum 18.45 EUR"*, FedEx *"2.5% … Minimum 15.00 EUR"*). On a 5-board
  order those fixed floors are a material fraction of the saving; at 25 they
  are noise.
- **ALLPCB, Seeed Fusion, NextPCB, Elecrow** — not verified.
- **Whether the €3,903 is gross or net.** Read as gross for consistency with
  how the first quote was read. If it is net, every 50-unit figure here is
  21 % optimistic and the model's component estimate rises accordingly.

## 10. What was checked and found sound

- **The generic-parts strategy is right and is already saving real money.**
  75 of 137 placements are Eurocircuits `GPR`/`GPC` house generics, which
  their own page says are *"free"* for most parts. Whoever wrote that BOM made
  the correct call and it is why the component line is €46.48 and not €120.
- **`SW3` is correctly handled.** `docs/SW3-SOURCING.md` reached the right
  answer for the right reason, refused to guess at the distributors that
  blocked it, and its `BLOCKED` marker is exactly why that line cannot resolve
  at any fab. That is a feature working as designed.
- **Every populated line carries a real distributor part number, zero `TBD`s.**
  The "(Incomplete)" in the quote is not a hole in our data.
- **`production/README.md` §7 question 6 already anticipated the most likely
  unresolved lines** — the E96 and C0G generics — before anyone had a quote to
  test it against.
- **The enclosure survives a 1.6 mm board**, verified by running the gates
  rather than by reasoning about the parameter.
- **The board's design rules pass at every house examined**: 0.15 mm
  track/gap and 0.30 mm drill clear AISLER (125 µm/250 µm), Beta LAYOUT
  (125 µm std), Multi-CB (100 µm/200 µm included), JLCPCB (90 µm/150 µm) and
  PCBWay (100 µm/150 µm). Nothing about this layout limits where it can be
  built.

</details>
