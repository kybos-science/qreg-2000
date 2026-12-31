# Sourcing — everything that isn't the PCB

> ## ⛔ SUPERSEDED — THIS IS A **REV A** DOCUMENT. DO NOT ORDER FROM IT.
>
> Written for **enclosure rev A and board rev G (= rev A)**. Rev B is a
> different board and a different case, and three things here are now actively
> wrong:
>
> - **It picks a production battery cell.** *"The chosen production cell
>   (Jauch, 8.8 × 20.5 × 38) fits comfortably"* / *"Buy protected 25 × 40 cells
>   for the actual units."* **Rev B ships no cell at all** — the JST-PH socket
>   is fitted and the owner supplies their own. That is what keeps EU battery
>   regulation, IEC 62133-2 and UN 38.3 off the product. See
>   `docs/EU-COMPLIANCE.md` §3.7.
> - **Every enclosure dimension is rev A.** The 40 × 25 mm pocket and the
>   63.5 × 30.6 × 10.4 bay belong to a 76.6 × 57.4 × 20.7 mm case. Rev B is
>   107.4 × 79.4 × 24.60 mm — `enclosure/SPEC.md`.
> - **Its `SPEC §8` references point into rev A's numbering**, which now lives
>   in `archive/enclosure/SPEC-revA.md`. The section numbers do not line up with the
>   current `enclosure/SPEC.md`.
>
> **Board parts are not in this file** — the BOM of record is generated:
> `production/qreg_bom_distributor.csv`. What stays useful here is the
> judgement: telling JST connector families apart, why every cell must be
> metered before first plug-in, and what conductive-tape claims mean.

For 5 units — enclosure rev A, board rev G. Quantities include sensible
spares. The enclosure BOM comes from `enclosure/SPEC.md` and
`enclosure/README.md`; check there first if a number here looks stale.

LCSC and JLCPCB are sister companies but **separate checkouts** — the
carts don't merge. Same origin and customs treatment though, so parts
ordered from LCSC land within a few days of the boards.

Prices below were seen in **August 2026** and will drift. ASINs are
Amazon.es. Where a listing left something unproven, this doc says so
instead of smoothing it over — an unproven detail is a risk you get to
decide about, not a detail I get to assume.

## Order today (long lead, or gates everything else)

1. **LiPo cells** — cannot ship with the boards, and nothing assembles
   without one. EU seller only; lithium doesn't fly from marketplaces.
2. **Conductive foam gasket** — days from Amazon.es, 2–3 days from
   DigiKey ES (which is where the Würth part actually is), 3–5 weeks from
   AliExpress. Avoid AliExpress foam for shipped units: no published
   resistance, and plated fabric with no passivation drifts upward over
   months in humidity — a silent failure you'd blame on the *data* long
   before you blamed the gasket.
3. **50 mm conductive copper tape** — cheap and fast, but if the adhesive
   turns out to be insulating (see the trap below) you need a second
   lead time.
4. **The LCSC cart** — send it alongside the JLCPCB order.

---

# The connector question

This is the section to read twice. Everything else on the list is
recoverable; getting the battery connector wrong destroys a chip.

## What is actually on the board

Verified against `schematics/qreg.net` and `qreg_components.json`:

| Ref | What plugs in | Board part | Family | Pitch | Mating half |
|---|---|---|---|---|---|
| **J3** | the LiPo cell | S2B-PH-K-S (LCSC C173752) | JST **PH** | **2.00 mm** | **PHR-2** housing + **SPH-002T-P0.5S** contacts |
| **J4** | the rocker switch lead | S2B-PH-K-S (LCSC C173752) | JST **PH** | **2.00 mm** | same as J3 |
| **J5** | fallback button carrier (dormant) | SM02B-SRSS-TB (LCSC C160402) | JST **SH** | **1.00 mm** | SHR-02V-S + SSH-003T-P0.2 |

J3 and J4 are **side-entry (right-angle) through-hole** parts — the plug
goes in parallel to the board, not down onto it. J5 is a surface-mount
side-entry part.

**J3 and J5 are different families and are not interchangeable.** PH is
2.00 mm, SH is 1.00 mm. An SH plug will fall into a PH shroud; a PH plug
will not enter an SH header at all. If you are buying "a JST cable" for
the fallback button, you want **SH 1.0**, not PH. Berrybase sells an
Elecrow JST-SH 1.0, 2-pin, 28 AWG, 150 mm cable which is the right shape
for J5.

## J3 polarity — which pin is plus

From the netlist:

- **J3 pin 1 → net `VBAT`** — this is the **positive** terminal, the cell's
  **red** wire.
- **J3 pin 2 → net `GND`** — this is the **negative** terminal, the cell's
  **black** wire.

Two ways to identify pin 1 on the physical board:

1. **By eye**: on the fabricated board, **J3 pin 1's pad is square /
   rectangular; pin 2's pad is round.** That is the KiCad footprint's
   pin-1 marker and it survives into the copper. (There is no `+`/`−`
   silkscreen next to J3 — don't go looking for one.)
2. **By meter, which is the one to trust**: with nothing plugged in, put
   the multimeter on continuity and probe from a **J3 pad to TP8 or TP9**
   (both are GND — the lid silkscreen says so: `FOIL LID · TP8+TP9 = GND`).
   The pad that beeps is **pin 2, the negative**. The other one is **pin 1,
   the positive**.

Do this once, on the first board, and mark it on the board with a pen.

**J4 has no polarity.** Pin 1 is `VBAT`, pin 2 is `VBAT_SW`, and the
rocker between them is a plain SPST switch — it works either way round.
Only J3 can bite you.

## The lookalike trap: telling the JST families apart

Sellers on Amazon and AliExpress use "JST" as a generic word for
"small white connector". A listing photo is frequently of a different
product than what ships. Here is the whole family you will run into:

| Family | Pitch | How listings name it | Where you meet it |
|---|---|---|---|
| **SH** | **1.00 mm** | "JST SH 1.0", "SH1.0", **"Qwiic" / "STEMMA QT"** | Qwiic/STEMMA I²C cables. **This is our J5.** |
| **GH** | **1.25 mm** | "JST 1.25", "GH1.25", sometimes "Molex 1.25" | small drones/FPV, tiny displays |
| **ZH** | **1.50 mm** | "JST 1.5", "ZH1.5" | small modules, some sensors |
| **PH** | **2.00 mm** | "JST PH 2.0", "PH2.0", "2P 2.0mm" | **single-cell LiPo pouches, Adafruit/SparkFun/Feather battery ports. This is our J3 and J4.** |
| **XH** | **2.50 mm** | "JST XH 2.54", "XH2.54", "2.54mm" (wrong, it's 2.50) | RC pack balance leads, 18650 holders, many battery packs |

Practical identification, easiest test first:

- **Use a reference sample.** If you own a Qwiic/STEMMA cable, that plug
  *is* SH 1.0. If you own an RC LiPo with a balance lead, that plug *is*
  XH 2.5. Lay the unknown plug next to it.
- **Dry-fit against the board.** This is decisive. A PH plug slides into
  the S2B-PH-K-S shroud and seats with a small click. An XH plug is
  visibly too wide and **will not enter** — if you find yourself pushing
  hard, stop, it's the wrong family. ZH/GH/SH plugs are obviously too
  small and rattle without engaging.
- **Measure the housing, not one gap.** A ruler across a single 2.0 vs
  2.5 mm gap is a coin flip. Measure the **overall length of the plug body
  across the row of contacts** instead. From the JST catalogue, 2-circuit
  wire-side housings:
  - **PHR-2 (PH 2.0) — 5.8 mm**
  - **XHP-2 (XH 2.5) — 7.3 mm**
  That 1.5 mm difference is easy to see with cheap calipers, and PH/XH is
  the only pair you realistically have to separate.
- **If the connector is on a multi-pin cable**, span the *whole* row:
  6 pins of PH = 10.0 mm between the outer contact centres, 6 pins of XH
  = 12.5 mm. Multiplying the error by five is how you make a ruler
  reliable.
- **Wire gauge is a hint, not proof.** PH pigtails are usually 24–26 AWG,
  SH is 28 AWG and ribbon-thin.

### Listing red flags

- **"JST 2.0" with a photo of a chunky balance-lead plug.** Copy-paste.
- **"JST XH 2.54"** — XH is 2.50 mm, not 2.54. Whoever wrote it is
  reciting, not measuring. That doesn't make it the wrong part, but it
  tells you the seller is not a source of truth.
- **"Kapton EMI" appearing in a copper-tape or connector title** — Kapton
  is polyimide film, nothing to do with either. Marker of a machine-
  translated bulk listing.
- **Bullets that contradict the title.** Real example, live on Amazon.es:
  ASIN **B01MTAD2RP** is titled *"10 Sets Mini Micro Jst 2.0 Ph Conector
  de 2 contactos… 150 mm"* and its own bullets say *"JST SH 1,0-3 pines
  conector hembra… 101 mm"*. Two different families, three different
  numbers, one listing. Read the bullets, not just the title.
- **Silence.** A listing that never states a pitch anywhere is telling you
  it doesn't know.

### On arrival

Before soldering, crimping or charging anything: take one plug, dry-fit
it into J3 on a board, confirm it seats and the latch engages, and confirm
it does not wobble side to side. Do this **before** you open the other 19.

## The polarity trap

**Four cells on this bench have now arrived with mirrored pin assignments
in identical PH 2.0 housings.** Same connector, same wire colours,
opposite pinout. This is not rare and it is not a defect the seller will
acknowledge.

**Including the EEMB 562438 recommended below.** Two arrived 2026-08-20
and both were mirrored, despite the listing naming the exact mating
housing ("JST-PHR-02") — which was the whole reason this doc preferred it
over a dozen near-identical listings. Naming the connector correctly says
nothing about which cavity is positive. Both were re-pinned by swapping
the contacts in the housing (below) and re-measured before first plug-in.

Treat this as settled: **there is no listing you can trust on polarity,
including the good ones. Measure every cell, every time.**

**Reversed polarity destroys U3, the TP4056 charger** (and possibly Q1
and the cell). There is no reverse-protection diode in the battery path.

Almost no vendor documents their polarity convention. The exceptions:

- **Adafruit** documents it, in these words: *"Polarity matches all
  Adafruit LiPoly/LiIon chargers and boards, other brands may have reverse
  polarity and can destroy your battery."* They will not tell you which
  physical cavity that is, only that they are self-consistent.
- **EEMB** puts it in the listing bullets — their cells lead with *"Antes
  de la compra, DEBEN confirmarse 4 factores… (4) la polaridad del conector
  (+/-): compare los colores de los cables (rojo/negro) con los de su
  dispositivo."* Which is honest, and is also an admission that they do
  not guarantee it.
- A few no-name Amazon.es listings put it in the **title** — e.g.
  B0C66F9QTH, *"polos: Izquierda rojo/derecha negro"*. Nice, but those
  same listings have no dimensions and no protection statement, so you
  trade one unknown for another.

Assume nobody documented it. Measure.

### Measuring a cell before its first plug-in

Multimeter on **DC volts, 20 V range**. Nothing plugged into the board.

1. Look into the plug's two contact cavities. Note which cavity the
   **red** wire enters and which takes the **black**.
2. Touch the **red probe** to the metal contact inside the red wire's
   cavity, **black probe** to the other. Use thin probes or a straightened
   paperclip — do **not** jam a fat probe in, you will splay the contact
   and ruin the plug.
3. You should read a **positive** 3.5–4.2 V. If you read a *negative*
   voltage, the red wire is on the negative terminal — a factory
   miswire, rare but it happens. Reject the cell.
4. Now hold the plug **exactly as it will go into J3** and see which cavity
   lands on **pin 1** (the square pad / the one that does *not* beep to
   TP8). **The red wire's cavity must land on pin 1.**
5. If it lands on pin 2, the cell is mirrored relative to the board.

### If a cell is mirrored

**Do not cut and re-solder, and do not "just plug it in and watch".** The
right fix is to swap the contacts in the housing:

- The PH housing has a small flexible lance over each cavity. Lift it
  gently with a fine pick or a sharpened 0.5 mm wire while pulling the
  wire straight back; the crimp slides out.
- Swap the two, push each back in until it clicks, tug-test both.
- Re-measure with the meter before plugging in. Every time.

If you mangle the contacts, that is exactly what the **PHR-2 housings
(C157955) and SPH-002T-P0.5S contacts (C111515)** on the LCSC order are
for — re-crimp fresh rather than reuse a bent one. Crimping PH contacts
without the proper tool is fiddly but survivable with a fine
ratchet crimper; a bad crimp is a fire risk on a battery lead, so if in
doubt use a pre-made pigtail and swap the *housing*, not the crimp.

---

## Add to the LCSC order

| Part | LCSC | For | Qty | ~Total |
|---|---|---|---|---|
| RS601HL-1010011BB rocker, SPST black, 15 × 10.5 bezel | C2885782 | the power switch in the south wall | 10 | €2.70 |
| PHR-2 2-pin JST-PH housing | C157955 | the plug on the rocker pigtail; re-pinning a mirrored cell | 20 | €0.30 |
| SPH-002T-P0.5S crimp contacts | C111515 | only if crimping your own pigtails | 50 | €0.45 |
| *Optional:* S2B-PH-K-S | C173752 | spare board-side headers if you damage one | 5 | €0.20 |

**Before clicking buy**, open the rocker datasheet and confirm three
numbers against SPEC §6.2: perforate ≈ 13.5 × 9.0 mm, panel thickness
range includes 2.0 mm, body depth ≤ 14 mm. Then snap one into the first
printed base *before* printing the other four.

---

## 1. The LiPo cell

**Requirements, all mandatory:**

- **Protected** — integral PCM/protection circuit. The board has **no
  over-discharge cut-off of its own**. A bare pouch will be walked flat
  and killed, or worse.
- **JST-PH 2.0, 2-pin.**
- **Body ≤ 40 × ≤ 25 × ≤ 10.4 mm.** 602540 (6.0 × 25 × 40) is the shape
  the pocket ribs were cut for. Smaller fits but rattles; thicker up to
  10.4 mm is fine — the bay is 10.8 mm tall because the rocker demanded it,
  and that headroom is a free capacity dividend.

### Recommended: EEMB 562438, 500 mAh — ASIN **B09DPPMX14**, ~€10.99

*"EEMB Batería Lipo 3,7V 500mAh 562438 con Conector JST2.0, 1 Unidad"*

The listing states, in its own bullets:

- Dimensions **25 × 40 × 6.2 mm** — the pocket envelope almost exactly.
  The bay is 0.4 mm oversize per axis, so this drops in the way a 602540
  would, no rattle, no compression.
- Connector: **"JST-PHR-02 (paso de 2 mm)"** — it names the actual mating
  housing. This is the only listing I found that identifies the connector
  by part number rather than by vibe.
- **"Protección PCM integrada contra sobretensión, sobredescarga,
  sobrecorriente y cortocircuito"**, plus UL (file MH20555) and UN38.3.

Everything we require is stated explicitly. Buy this one. Buy six.

**Still verify on arrival:** the polarity (§ above — EEMB's own bullets
tell you to), and that the plug seats in J3.

### Second choice: EEMB 602030, 300 mAh — ASIN **B09DPPP8ZV**, ~€10.59

Same bullet quality: **20.5 × 32 × 6.7 mm**, **JST-PHR-02 2 mm**, **PCM
protection**, UL/UN38.3. Fits the bay but is well inside the ribs, so it
**rattles** — it needs the anti-rattle shim below, and it's 40 % of the
runtime. Fine for bring-up, not what you want in a shipped unit. Same
price as the 500 mAh, so there is no reason to prefer it.

### Flagged — do not buy without more information

- **ASIN B0CRKYX1ZM**, *"3.7V 600mAh 802540 Lipo… con Conector JST"*,
  ~€19.77. **Two problems.** (a) It says **"2p pH 2.0mm paso"** in the
  bullets — probably PH 2.0, but "pH" lowercase in a machine-translated
  listing is not a specification. (b) Its own size bullet says **42 × 25 ×
  7.7 mm** while the model number 802540 implies 8.0 × 25 × 40. **42 mm is
  2 mm too long for the pocket.** One of those two numbers is wrong and I
  can't tell which. It also **never mentions protection**. Higher capacity,
  twice the price, three unknowns.
- **ASIN B0C66HSYS9 / B0C66C63FM**, *"Batería de 3,7 V, 600 mAh, polos:
  izquierda/derecha… conector JST-PH 2.0"*. The title documents polarity,
  which is more than most do. But the entire feature-bullet list is
  **"Gran calidad"** — no dimensions, no protection statement, nothing.
  Unbuyable blind, however good the polarity note is.
- **Berrybase LP-552035 (350 mAh) / LP-503035 (500 mAh)** — reputable EU
  shop, and the LP-552035's 5.5 × 20 × 35 body fits. But their product
  pages **state neither the JST pitch nor whether a protection circuit is
  fitted**; the title says only "2 pin JST connector". The LP-503035 is
  30 mm wide and **does not fit** regardless. If you prefer buying from
  Berrybase, email them first and get the pitch and PCM in writing.

**Alternatives to Amazon.es for cells:** Tinytronics NL and Sertronics DE
both carry protected PH-2.0 cells and are inside the EU for lithium
shipping. Do **not** order cells from AliExpress — lithium either doesn't
ship or arrives by a route nobody wants to think about.

## 2. Pre-made JST-PH 2.0 pigtails (for the rocker lead)

### ASIN **B09LQD8B2N**, ~€8.99 — 20 sets

*"20 juegos Mini Micro JST 2.0mm Ph 2-Pin Conector Macho con 150mm Cable
y Hembra"*

- **2-pin, 150 mm**, and the bullets state **"el tono es de 2 mm"** — pitch
  2.0 mm, i.e. PH, not XH. That sentence is the whole reason to pick this
  listing over the dozens of near-identical ones.
- You get 20 pre-crimped wired plugs **plus** 20 board headers you don't
  need. Fine — the wired half is what the rocker wants, at ~€0.45 a set.
- Alternative: **B08JV8ZH72** (YIXISI, 20 pairs, ~€6.99) — same idea but
  **10 cm** leads, and its bullets never state a pitch. Cheaper, less
  proven, and 100 mm may be tight for the raceway route.

**Verify on arrival:** dry-fit one against J4 before you solder 5 rockers.
These are clone housings, not genuine JST — they normally mate fine, but
"normally" is why you dry-fit.

**Note on "macho/hembra":** hobby listings call the wired plug "macho" and
the PCB header "hembra", which is backwards from JST's own naming (the
*contacts* in the wired housing are female). Ignore the words; look at the
photo — you want **the one with wires already crimped into a white
housing.**

**These are not colour-coded to anything.** For the rocker it doesn't
matter (§ J4 has no polarity). Don't reuse one for a battery without
re-reading the polarity section.

## 3. Copper foil tape, 50 mm, conductive adhesive

The patch is 44 × 28 mm, so 50 mm covers it in one strip.

### ASIN **B07CSN49DD** — Eco-Fused, 50 mm × 20 m, ~€14.99

Bullets: *"A diferencia de otras láminas de cobre, **ambos lados** de la
cinta… **son conductoras**. Esto permite que cualquier componente eléctrico
que conecte al lado superior o inferior…"* — that is the correct claim,
stated in the right terms.

### ASIN **B09DY6G6PM** — CHANZON, 50 mm × 20 m, ~€20.99

*"adhesivo conductor de doble cara"*, foil 0.06 mm, 99.95 % Cu. Same claim,
known brand, €6 more. Either is fine; buy the Eco-Fused.

### How to read the listing

The phrase to hunt for is **doble cara / double conductive / double-sided
conductive / leitfähiger Kleber** — in this product category "conductive
on both sides" is the trade phrase meaning *the adhesive conducts too*.

Phrases that mean the opposite, or mean nothing:

- **"Adhesivo conductor único" / "single conductive" / 单导电** — a real,
  standard term, and it means **only the foil conducts; the adhesive is an
  insulator**. Current can flow *along* the tape but cannot cross into
  whatever it's stuck to. Live example: ASIN B0G2RV4M6H says exactly this.
  Hard reject — it is not a cheaper grade of the same thing, it is an
  explicit statement that it won't work here. ("Double conductive" / 双导电
  is its opposite and is what you want.)
- **"una sola cara con adhesivo conductor"** — contradictory, unreadable,
  skip it.
- **Framed as guitar shielding / vidrieras (stained glass) / repelente de
  babosas (slug repellent) / manualidades** with no adhesive claim at all.
  Most 50 mm copper tape on Amazon is sold to gardeners and guitarists,
  and theirs is insulating acrylic.
- Any listing where "Kapton" appears in the title. See red flags above.
- **Total silence about the adhesive.** If the bullets give copper
  thickness, width, length and "strong adhesion" but never say the word
  *conductive* about the **adhesive**, it is insulating acrylic. This is
  the single most reliable tell: a seller with conductive adhesive always
  says so, because it costs about 5× more. "Conductive copper foil" is
  trivially true of every copper tape ever made and is the standard weasel
  phrasing.

### The proper tape, and why we're not buying a roll of it

3M **1181** is the reference: conductive acrylic adhesive with
silver-coated glass beads bridging foil to substrate, **through-resistance
0.005 Ω/in² max** (MIL-STD-202 M307), 66 dB average shielding, solderable,
UL510A. It is exactly right and it is priced for aerospace.

At DigiKey ES, `1181 50MMX16,5MMC4` (50 mm × 16.5 m) is **€179.62** and
was showing a 4-week factory lead. There is no small-quantity 3M SKU — the
minimum buy is a whole 16.5 m roll. €180 to shield one small enclosure is
not a real option.

**If the Amazon tape fails the sandwich test twice, the sane hybrid is:**
buy `1181 6MMX16,5MMC36` (6 mm × 16.5 m, **€16.39**, DigiKey ES) and use
the good tape only where current actually has to cross adhesive — the two
6 mm pillar strips and the pad interfaces — while a cheap non-conductive
foil makes up the bulk of the 44 × 28 mm lid patch, tied in by the 6 mm
conductive strips. That puts the €16 exactly where it earns its keep.

Also: **3M 1245 is not this product.** Its DigiKey record lists the
adhesive as plain "acrílico", not conductive. Don't substitute it.
3M 1182 and 1183 *are* conductive-adhesive siblings if you find them
cheap. 3M 1194 and 3202 aren't in the DigiKey ES catalogue at all — I
couldn't verify they're orderable from Spain.

## 4. Conductive foam gasket, ~3 mm

### ASIN **B0D4QNMYBR** — QUARKZMAN, 150 pcs of **10 × 10 × 3 mm**, ~€9.19

*"150 Piezas de Espuma de **Tela** Conductora Faraday 10x10x3mm, con Tira
Adhesiva en la Parte Trasera"*

Pre-cut at 10 × 10 × 3 mm with adhesive backing — two pads per unit, so
150 pieces is a lifetime supply and no cutting. The **title** says fabric-
over-foam ("espuma de tela conductora"); the **material bullet** says only
"Espuma Conductora". That inconsistency is unresolved — treat "fabric-
over-foam" as probable, not certain, and settle it with the meter on
arrival (below).

### Better: Würth WE-LT `3020503` — 5 × 3 mm × 1 m, ~€9.64 at DigiKey ES

If you want it *specified* rather than *probable*, this is barely more
expensive and comes with a datasheet:

- **5.0 × 3.0 mm square profile, 1 m length** — cut into ~5 mm lengths and
  you get neat 5 × 5 × 3 mm pads, hundreds of them.
- **Surface resistance 0.08 Ω**; 80 dB at 100 MHz, 86 dB at 1 GHz.
- Metallized fibre over polyether urethane foam. **UL94 V-0**, file
  E474708 — which is the sort of thing you want in a CE technical file
  later.
- 394 in stock at DigiKey ES at the time of writing, 48 h to Spain.
  Sibling widths `3020303` (3 × 3), `3020603` (6 × 3), `3021303` (13 × 3)
  all around €9–12.
- **Würth runs a free-sample programme** — page 3 of the datasheet has an
  "order free samples" link. For two pads per unit it is worth asking.

### ⚠ The gasket's adhesive is NOT conductive — design around it

This applies to the Würth part **and probably to the QUARKZMAN pads too**.
Würth's WE-LT stack is metallized fabric / foam / **rayon paper with
acrylic adhesive**, and DigiKey's parametric attribute for the whole line
reads "Non-conductive adhesive". The sticky face is an insulating layer.

So **do not put the adhesive face in the current path.** Either:

1. Bond the adhesive face **to the plastic pillar**, where it is doing
   nothing but mechanical retention, and let the **fabric faces and sides**
   make the compression contact against the lid copper and the PCB ground
   pad — both electrical interfaces then go fabric-to-metal with nothing in
   between; or
2. Trim the adhesive/rayon layer off entirely and retain the pad with the
   pillar geometry.

Würth also warns that the tape "is not recommended… as a long-term
fixation solution", which points the same way.

**One number to re-check against SPEC before you print:** SPEC calls for
**50 % compression**. Würth publishes no deflection-vs-force curve, but
warns against over-compression, and the part carries a ±0.5 mm thickness
tolerance on a 3.0 mm nominal. Ordinary practice for fabric-over-foam is
30–50 % working deflection with 50 % at the aggressive end. A gap of
**1.8–2.0 mm (33–40 %)** would still give well under an ohm and would not
take permanent compression set over many lid cycles. **This is a question
for the enclosure spec, not a change to make quietly** — raise it before
the next print run.

### Verify on arrival — both the tape and the foam

The bar is **under 1 Ω** through the whole stack. Same instrument, same
afternoon:

- **Tape:** stick two small squares together *overlapping, foil to
  backing*, and measure across the sandwich. A few ohms or less is right.
  **Open circuit means the wrong tape** — the adhesive is insulating and
  the shield will silently not work, because current has to cross the
  adhesive at every overlap: patch → strip → down the pillar → across the
  pillar face → foam → test point.
- **Foam:** squash one pad about a third of its thickness between the
  meter probes, **fabric face to fabric face — not through the adhesive
  backing**, which is insulating by design (above). Under an ohm is right.
  Kilohms means you bought *dissipative* antistatic foam, not conductive
  gasket.

The black antistatic foam ICs ship in is dissipative (kilohms to megohms)
and fails this bar. Pink antistatic foam is worse. If the real gasket is
delayed, the workable bodge is black foam with a folded scrap of
conductive copper tape over its face, so the contact is metal-on-metal and
the foam is only a spring.

## 5. M2 countersunk screws

4 per unit, entering from underneath, into brass inserts.

**M2 × 18 is a real DIN 965 length but a non-preferred one** — the
standard's length series lists it in brackets, alongside (14), (22), (28),
meaning "avoid if possible". Nobody stocks it. I could not find M2 × 18 on
Amazon.es, at Fabory ES, or in any assortment box.

**So use the documented M2 × 16 fallback.** About five threads of
engagement, fine for a lid opened tens of times.

### ASIN **B0BH4GD47C** — AERZETIX C59463, M2 × 16, 50 pcs, ~€8.39

DIN 965, **A2 stainless**, **PH1** drive, head Ø 3.8 mm. 50 pieces covers
5 units plus 30 spares. This is the pick.

### ASIN **B0CKTFNFLJ** — SECCARO M2 × 16, 20 pcs, ~€8.68

DIN 965, A2, Phillips/PZ, full thread. Half the screws for the same money;
buy it only if AERZETIX is out.

**What to check in any listing:**

- **Countersunk head, 90°** (DIN 965 / ISO 7046). 100° is the imperial/
  aerospace angle and will not sit flush in the printed dish.
- **A2 / AISI 304 / "inox"** — not "acero al carbono galvanizado". Cheap
  assortment boxes are usually zinc-plated carbon steel wearing a stainless
  photo.
- **Drive**: DIN 965 is cross-recess **PH1**. A Torx version of the same
  size is ISO 14581, a *different head height* — it will not sit at the
  same depth.
- **Length includes the head** on countersunk screws. An M2 × 16 sits
  16 mm into the stack in total, not 16 mm below the surface. If your
  numbers came off a drawing measured under-head, you want one size up.

**Do not substitute M2 × 20.** The insert pocket is a blind hole 4.2 mm
deep; a 20 mm screw bottoms out on solid plastic and jacks the lid open
instead of closing it.

## 6. M2 heat-set inserts, OD 3.6 × L 4.0

The lid is drawn for a **3.2 mm hole**, which is exactly Ruthex's
recommended pilot for their M2 × 4.0 (OD 3.6 knurl, 0.4 mm interference).
That pairing is right.

**One caveat worth ten seconds of your time:** Reichelt's catalogue lists
the same Ruthex part with "outer diameter 3.2 mm", which is almost
certainly their shop database putting the *recommended hole size* in the
OD field — but I could not read the OD off Ruthex's own page (it lives in
a dimension image). **Open the dimension drawing on ruthex.de and confirm
3.6 before you commit five printed lids.** A 0.4 mm error here splits
bosses.

### Buy: **ruthex RX-M2×4**, brass, 70 pcs

- **3DJake ES — ~€9.09.** Easiest Spanish-facing option.
- **ruthex.de direct — €8.99.** Ships from Germany.
- **Reichelt DE — €8.99.**

**Skip Amazon.es for this one.** Searching "ruthex M2" on Amazon.es returns
mostly repackaged M2/M3 mixed bundles (e.g. B0FY6FKV87, 200 pcs, €16.99)
whose length mix is unclear — you want **M2 × 4.0** specifically. And
**do not substitute CNC Kitchen's M2**: theirs is **M2 × 3.0**, a
millimetre short for a 4.2 mm pocket.

### Optional: the installation tip — ASIN **B0DP51DDF7**, ~€16.90

*"ruthex Juego de 7 puntas de soldadura para fundición"* (LOE-SET-012),
M2 through M8. Twenty inserts by hand is where crooked ones come from.

**Check it fits your iron before ordering.** Its bullets say the adapters
suit **900M and T18** shanks — i.e. the common Hakko-clone stations. If you
own a **TS100 / Pinecil / TS101** or a **Hakko T12**, those use integrated
cartridges with proprietary shanks and this set will **not** fit; you need
a cartridge-specific insert tip instead.

## 7. Clear 1.75 mm filament (light guides)

**PETG, not PLA.** PETG's glass transition is ~80 °C against PLA's ~55–60;
inside a closed enclosure next to an LED in a Spanish summer, a PLA guide
creeps. PLA also whitens and goes brittle when you warm-bend or sand it.

**A 1 kg spool is effectively the minimum unit for clear PETG in the EU.**
I could not confirm any 250/500 g clear PETG in stock. Filament2Print (ES)
genuinely sells 25–50 g samples across ~141 filaments, and their PETG Basic
lists a *"Translúcido"* colour — but whether "Translúcido + Muestra" is a
buyable combination didn't render for me. Worth thirty seconds on their
site before buying a kilo.

- **eSUN PETG Clear, 1.75 mm, 1 kg — €16.19 at 3DJake ES.** Cheapest true
  clear; their page claims high transparency and light transmission. The
  pick.
- **Polymaker PolyLite PETG Transparente, 1 kg — €20.49 at 3DJake ES.**
  Slightly tighter diameter tolerance.
- **Prusament PETG Clear — €32.99 / €23.49 refill.** Buys you QC, not
  optics, on a 5 g part.

**"Natural" ≠ "transparente" — usually.** For most materials "natural"
means uncoloured and milky. **PETG is the exception**: its base resin is
water-clear, so the two words often name the same SKU — 3DJake sells
"eSUN PETG Clear" under the URL slug `petg-natural-1`. Trust a listing
only if it shows a *printed* part you can read text through, or says
"light transmission" / "optical clarity" outright.

Clarity is mostly a settings problem, not a brand problem: hot (245–260 °C),
slow (20–30 mm/s), thick layers, **fan off or very low**, dry filament,
and orient the rod so light travels *along* the print direction rather than
across dozens of layer interfaces. Sand 600 → 1500 and polish the ends.

**Worth one line:** for a handful of straight guides, a €3–5 length of cast
**PMMA/acrylic rod** (3–5 mm, any Spanish plastics supplier) is optically
far better than anything FDM will do, and needs only cutting and polishing.
Print the guides only if the geometry is non-straight.

## 8. Heatshrink, 2.4–3 mm

### ASIN **B0B4JTSYTC** — Eventronic, 900 pcs, 12 sizes, 2:1, ~€13.99

Bullets list inner diameters **1 / 1.5 / 2 / 2.5 / 3 / 3.5 / 4 / 5 / 6 / 7 /
10 / 12.7 mm** — so the 2.5 and 3 mm you need are definitely in the box.
That explicit size list is the reason to pick this one.

**Skip adhesive-lined.** It's for moisture sealing and strain relief on
cable entries; it needs more heat and dwell, and it oozes glue onto the
rocker body. Plain thin-wall 2:1 shrinks fast and tight and stays
inspectable.

**What to check:** ratio **2:1** (3:1 and 4:1 exist and shrink differently),
125 °C / 600 V polyolefin, and — the real trap — that the size list
actually includes the small diameters. Plenty of "assortment" boxes start
at 4 mm and are useless here.

## 9. The rest

| Item | What matters | Source | ~Price |
|---|---|---|---|
| Cyan filament (#4FC3E0-ish) | ~1 g per unit, the recessed graphics | any ES filament shop | €18–22/kg |
| Matte black PLA or PETG | ~26 g per unit | same | €18–22/kg |
| 600–1500 grit paper | polishing light-guide ends | Amazon ES | €5–8 |
| 20 × 20 × 1 mm PU foam | the anti-rattle shim, see below | scrap drawer | €0 |
| *Optional:* Birth Byte serial labels, 32 × 18 mm | artwork at `brand/kybos-birthbyte.svg` | local print shop, white vinyl | €10–20 |

---

## The battery-fit note

**The pocket is drawn 40 × 25 mm, 0.4 mm oversize per axis, in a bay
10.8 mm tall.**

- The chosen production cell (Jauch, 8.8 × 20.5 × 38) fits comfortably.
- A 602540 (6 × 25 × 40) is the shape the ribs were cut for — and the
  **EEMB 562438 (25 × 40 × 6.2)** above is that shape to within 0.2 mm.
- **The 1200 mAh bench cell (9 × 28 × 42) does not fit** — 2 mm too long
  and 3 mm too wide for the pocket as drawn. The *bay* could take it (the
  envelope is 63.5 × 30.6 × 10.4), but that needs the pocket parameters
  changed and a reprint.
- The 300 mAh cell fits the envelope but rattles, since the ribs are cut
  for a 602540.

Both bench cells are fine for bring-up. **Buy protected 25 × 40 cells for
the actual units.** Protected is not optional — the board has no
over-discharge cut-off of its own.

## Already on the shelf — don't rebuy

- Polyimide tape — useful for masking and strain relief, not the shield.
- The 3 mm copper tape — **cannot make the shield patch** (needs 50 mm),
  but fine for the two 6 mm pillar strips if its adhesive passes the
  sandwich test.
- Multimeter — this is the shield verification tool (SPEC §7.4) **and the
  battery-polarity tool**. It is the single most useful item on this page.
- Soldering iron — rocker tabs, and it doubles as the heat-set insert
  tool (~200 °C for PLA, ~230 °C for PETG).
- The bench charger and boost modules — both functions are on the
  product board.

## Two things the docs require that are easy to miss

- **One anti-rattle shim**: a 20 × 20 × 1 mm PU foam square on the
  battery pocket floor. SPEC §8 sanctions exactly this and forbids
  stacking foam to fill the bay — a pouch cell must never be compressed.
- **No cable ties, no thread-lock.** Strain relief is a printed labyrinth;
  the screws go into brass. "Snug, don't crush" — those four screws also
  set the shield foam's compression, and that reaction is what holds the
  board on its bosses.

## The biggest first-unit risk

SPEC §8.2 flags the battery and rocker **wire-exit bends** as the tightest
clearance in the case — about 3 mm of bend radius at each exit — and says
plainly that CAD cannot prove it. Dress both wire pairs, close the lid
dry, and look for witness marks on the inner face **before** torquing
anything down.
