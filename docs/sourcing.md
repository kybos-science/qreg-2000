# Sourcing — everything that isn't the PCB

For 5 units, rev A. Quantities include sensible spares. The enclosure BOM
comes from `enclosure/SPEC.md` and `enclosure/README.md`; check there
first if a number here looks stale.

LCSC and JLCPCB are sister companies but **separate checkouts** — the
carts don't merge. Same origin and customs treatment though, so parts
ordered from LCSC land within a few days of the boards.

## Order today (long lead, or gates everything else)

1. **LiPo cells** — cannot ship with the boards, and nothing assembles
   without one. EU seller only; lithium doesn't fly from marketplaces.
2. **Conductive foam gasket** — 3–5 weeks from a marketplace, 2–3 days
   from Mouser/Farnell España. Pay the difference.
3. **50 mm conductive copper tape** — cheap and fast, but if the adhesive
   turns out to be insulating (see the trap below) you need a second
   lead time.
4. **The LCSC cart** — send it alongside the JLCPCB order.

## Add to the LCSC order

| Part | LCSC | For | Qty | ~Total |
|---|---|---|---|---|
| RS601HL-1010011BB rocker, SPST black, 15 × 10.5 bezel | C2885782 | the power switch in the south wall | 10 | €2.70 |
| PHR-2 2-pin JST-PH housing | C157955 | the plug on the rocker pigtail | 20 | €0.30 |
| SPH-002T-P0.5S crimp contacts | C111515 | only if crimping your own pigtails | 50 | €0.45 |

**Before clicking buy**, open the rocker datasheet and confirm three
numbers against SPEC §6.2: perforate ≈ 13.5 × 9.0 mm, panel thickness
range includes 2.0 mm, body depth ≤ 14 mm. Then snap one into the first
printed base *before* printing the other four.

## Buy elsewhere

| Item | What matters | Source | ~Price |
|---|---|---|---|
| **Copper foil tape, 50 mm, conductive adhesive** | patch is 44 × 28 mm — 50 mm covers it in one strip | Amazon ES; 3M 1181 via Farnell/RS if you want the good one | €10–16 |
| **Conductive fabric-over-foam gasket, 3.0 mm** | two pads per unit, compressed 50 % onto the ground test points | Würth via Mouser ES / Farnell ES | €8–20 |
| **M2 × 18 countersunk A2 screws** (DIN 965) | 4 per unit, entering from underneath | Amazon ES / Würth ES | €8–12 |
| **M2 heat-set inserts, OD 3.6 × 4.0** | matches the 3.2 mm hole the lid is drawn for | Ruthex M2×4.0, Amazon ES | €10 / 100 |
| Heat-set soldering tip | optional; 20 inserts by hand is where crooked ones come from | Ruthex tip set | €8–13 |
| **Clear 1.75 mm filament** | light guides; PETG bends warm better than PLA | ask the friend first | €0–20 |
| **602540 PROTECTED LiPo cells** | see the battery note below — protected is mandatory | Amazon ES / Tinytronics NL / Sertronics DE | €6–10 ea |
| Pre-made JST-PH 2-pin pigtails, ~150 mm | the rocker lead, without needing a crimp tool | Amazon ES 10-pack | €7–9 |
| Cyan filament (#4FC3E0-ish) | ~1 g per unit, the recessed graphics | any ES filament shop | €18–22/kg |
| Matte black PLA or PETG | ~26 g per unit | same | €18–22/kg |
| Heatshrink 2.4–3 mm, 600–1500 grit paper | rocker joints; polishing light-guide ends | Amazon ES | €5–8 |
| *Optional:* Birth Byte serial labels, 32 × 18 mm | artwork at `brand/kybos-birthbyte.svg` | local print shop, white vinyl | €10–20 |

## The battery note

**The pocket is drawn 40 × 25 mm, up to 10.4 mm thick.**

- The chosen production cell (Jauch, 8.8 × 20.5 × 38) fits comfortably.
- A 602540 (6 × 25 × 40) is the shape the ribs were cut for.
- **The 1200 mAh bench cell (9 × 28 × 42) does not fit** — it is 2 mm
  too long and 3 mm too wide for the pocket as drawn. The *bay* could
  take it (the envelope is 63.5 × 30.6 × 10.4), but that needs the
  pocket parameters changed and a reprint.
- The 300 mAh cell fits the envelope but rattles, since the ribs are cut
  for a 602540.

Both bench cells are fine for bring-up. **Buy 602540 protected cells for
the actual units.** Protected is not optional — the board has no
over-discharge cut-off of its own.

## The conductive-adhesive trap

Most copper tape sold for guitars, crafts and "EMI shielding" uses
**insulating acrylic adhesive**. It looks identical, sticks identically,
and the shield silently does not work — because current has to flow
*through the adhesive* at every overlap: patch → strip → down the pillar
→ across the pillar face → foam → test point.

Listings must say **conductive adhesive** / *double-conductive* /
*leitfähiger Kleber*.

**Verify on arrival, before you commit five lids:** stick two small
squares together overlapping, foil-to-backing, and measure across the
sandwich. A few ohms or less is right. Open circuit means the wrong tape.

Same logic for foam: the black antistatic foam ICs ship in is
*dissipative* (kilohms to megohms) and fails the under-1-ohm bar. Pink
antistatic foam is worse. If the real gasket is delayed, the workable
bodge is black foam with a folded scrap of conductive copper tape over
its face, so the contact is metal-on-metal and the foam is only a spring.

## Screw length

M2×18 is awkward to find. M2×16 is the documented fallback — about five
threads of engagement, fine for a lid opened tens of times.

**Do not substitute M2×20.** The insert pocket is a blind hole 4.2 mm
deep; a 20 mm screw bottoms out on solid plastic and jacks the lid open
instead of closing it.

## Already on the shelf — don't rebuy

- Polyimide tape — useful for masking and strain relief, not the shield.
- The 3 mm copper tape — **cannot make the shield patch** (needs 50 mm),
  but fine for the two 6 mm pillar strips if its adhesive passes the
  sandwich test.
- Multimeter — this is the shield verification tool (SPEC §7.4).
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
