# Pre-fab review — Kybos QREG-2000, board rev G, Eurocircuits PCB proto ×5

Reviewed cold on **2026-08-29**, branch `keycap-tight`, against the board as it
stood at 17:41 that day (172 vias, after the `VBUS_SW` hole-pair fix landed).
Deliberately **not** deferring to any earlier report in this repo: every figure
below was re-derived from `schematics/qreg.kicad_pcb`, from
`production/gerbers/*`, or from a Eurocircuits page fetched with `curl` in this
session and quoted verbatim.

**Out of scope by instruction:** the USB limiter's reroute and the recent
component moves, which a separate reviewer is auditing. Where a finding lands
on `VBUS`/`VBUS_SW` I say so and hand it over rather than analysing it.

---

## 1. Verdict, in plain language

**No — do not send it today. But nothing I found will destroy the boards.**

That distinction is the whole point of this section, so take it literally.
There is no defect here that produces a wrong board which then ships silently.
What there is:

- **two things that will stop the order on Eurocircuits' engineering desk** and
  cost you days while somebody emails you a question;
- **one decision you have not made**, which is a paid option on the order form,
  and which is the single biggest yield risk on the assembled boards;
- **a package that contradicts itself** about one part, which an operator will
  either query or guess at;
- **documents that a human will act on and that are wrong in about twenty
  places**, including the number of vias in the sentence you paste into the
  order form.

Fixing all of it is roughly a day of desk work. **None of it needs the PCB
redrawn.** That matters given "this should be the last rev we make": the
board's geometry is, as far as I can measure it, buildable at Eurocircuits
as drawn.

### What would stop me, in order

| # | What | Why it stops the order | Cost to fix |
|---|---|---|---|
| **1** | **Via filling with resin has not been decided or costed** | 16 vias sit inside SMD pads, including the thermal fields under three exposed-pad ICs. Eurocircuits **opens the solder mask over every via hole regardless of your tenting** (quoted in §2.3), so these are open barrels under solder paste. Resin fill is a proto extra option and is the documented remedy. | A decision + a line item. No artwork change. |
| **2** | **The 15 `U1` edge pads are not marked the way Eurocircuits' process needs** | Their published rule clips pads near the edge unless marked *"up to the board edge" in a separate mechanical layer*. The clip here would be **37–43 % of each pad**, over their 25 % threshold, so their stated action is to **raise an exception and email you**. `ORDER-REMARKS.md` item 1 answers the question in prose, but there is no mechanical layer in the zip. | Add one gerber file to the set. |
| **3** | **`SW3` is in the CPL and "DO NOT POPULATE" in the BOM at the same time** | The pick-and-place file tells the machine to place a part the BOM forbids. Worse, the *real* reason it must not go through the line — Kailh's datasheet forbids solvent cleaning, and the board must be washed — is written in `docs/SW3-SOURCING.md` as a **proposal, not done**, and appears nowhere an assembler reads. | Two text edits. |
| **4** | **The board is legended `rev G`; every document calls it `rev B`; the job file says `rev?`** | Three names for one article, one of them printed in ink on the thing that arrives. This is an incoming-inspection "is this the right board?" moment. | One text edit, or set the revision field. |

Items 1–4 are all cheap. My recommendation is: do all four, regenerate, and
send. I would not hold the order for anything else in this document.

---

## 2. Manufacturability against Eurocircuits

Every figure in this section was fetched in-session with `curl` and is quoted
verbatim. Where I could not confirm something from their published material I
say **UNVERIFIED** and put the question in §8 rather than assuming a typical
value.

### 2.1 The board clears their published limits, with two exceptions

Fetched from `https://www.eurocircuits.com/services/pcb-proto/`, PCB proto Bare
Board Service Parameters, verbatim:

> "Min. Track Width/Spacing 0.150mm Min. Finished Hole Size PTH – 0.250mm
> NPTH – 0.350mm Minimum Outer Layer Pad Diameter PTH is Finished Hole Size +
> 0.350mm NPTH is Finished Hole Size + 0.250mm … Minimum Copper to Board-edge
> Clearance – Outer Layers Routed – 0.250mm Minimum Copper to Board-edge –
> Inner Layers Routed 0.400mm Slots and Cut-outs Tool Sizes – 0.5mm, 1.2mm and
> 2.0mm"

| Requirement | Their limit | This board | |
|---|---|---|---|
| Track width / spacing | 0.150 mm | **0.200 mm** min (8 segments; bulk is 0.25–0.35) | pass, 33 % margin |
| Finished hole, PTH | 0.250 mm | 0.300 mm vias, 1.20 mm `SW3`, 0.60 mm `J2` slots | pass |
| Finished hole, NPTH | 0.350 mm | 0.65 / 1.90 / 2.20 / 3.45 mm | pass |
| Copper→edge, **outer** | 0.250 mm | zone fill **0.500 mm**; nearest track 1.669 mm | pass — *except `U1`, §2.2* |
| Copper→edge, **inner** | 0.400 mm | In1.Cu fill **0.500 mm** | pass by 0.1 mm — see note |
| Aspect ratio | 1:8, on TOOLSIZE | 1.55 / 0.40 = **3.9 : 1** | pass, comfortable |
| Board size | ≥ 20 × 20 mm | 96 × 68 mm | pass |
| Blind/buried vias | not offered on proto | **none** — all 172 vias are F.Cu→B.Cu through | pass |

**The inner-plane clearance is worth calling out as a pass, not a footnote.**
Their `copper-and-the-board-edge` page says, verbatim: *"We will always cut
inner layer planes back by 0.40 mm to avoid any risk of shorting."* The In1.Cu
GND reference already stands off 0.500 mm, so **they will not trim your
reference plane** and the antenna keep-out reasoning survives contact with
their CAM. Had it been drawn at 0.25 mm like the outer layers, the plane would
have come back different from the one that was audited.

**Two things do not clear.**

**(a) Via pads are 0.05 mm under their stated minimum.** Their rule is pad ≥
finished hole + 0.350 mm. At a 0.300 mm finished hole that is **0.650 mm**;
every via on this board is **0.600 mm**. This is not a rejection, because their
own automatic remedy covers it — from their `drilled-holes` page, verbatim:

> "By default , Finished Hole sizes (ENDSIZES) equal to or smaller (≤ or <=)
> 0.45mm are defined as VIA holes. … All Via Holes may be reduced by up to
> 0.30mm to solve annular rings issues."

So they will silently shrink your vias from 0.30 mm to 0.25 mm finished, at
which point 0.600 = 0.250 + 0.350 exactly. That is electrically fine and the
aspect ratio only improves. **But it is a silent modification to your board**,
and it lands on the nine vias that form the thermal fields under `U10`, `U11`
and `U12`, where the barrel is doing a thermal job. Know it is happening; it is
question Q1 in §8. Nothing else on the board is caught by the 0.45 mm rule —
the smallest component hole is 0.60 mm — so only vias are affected.

**(b) `J2`'s plated slots are 0.60 mm wide and their proto slot tools are
0.5 / 1.2 / 2.0 mm.** Their general guideline says *"The smallest slot width is
0.50mm finished size (ENDSIZE)"*, so 0.60 mm should be producible with the
0.5 mm tool and compensation — but the proto tool list does not contain a
0.7 mm tool, which is what `TOOLSIZE = ENDSIZE + 0.100mm` implies for a plated
slot. **UNVERIFIED.** These four slots are the mechanical anchor of the USB-C
receptacle; if they cannot be made, the connector has no through-hole
retention. Question Q2 in §8.

### 2.2 The 15 `U1` pads — measured, not taken on trust

DRC reports 15 `copper_edge_clearance` errors, all on `U1`, all with *actual
0.0000 mm*. "0.0000" in KiCad means "at or past", so I measured the real
overlap by sampling each pad polygon against the board outline polygon on an
80 × 80 grid:

| Pads | Size | Outside the outline | Clipped if they restore 0.25 mm |
|---|---|---|---|
| 36–48 (13 pads) | 0.80 × 0.40 mm | **6.6 %** of pad area (≈ 0.05 mm overhang) | **37.4 %** |
| 50, 53 | 0.70 × 0.70 mm | 6.3–6.4 % | **42.6–42.7 %** |

All 15 are `GND` pads of the ESP32-C6-MINI-1, so copper smear along the routed
edge between them is electrically harmless — they are the same net. Good.

The problem is procedural. From `https://www.eurocircuits.com/copper-and-the-board-edge/`, verbatim:

> "If we find pads within the minimum distance of the board edge, we will clip
> them back to restore the minimum copper-free space unless: the pads are part
> of an edge connector (usually with a bevelled edge) — the pads are marked as
> "up to the board edge" in a separate mechanical layer — the clipping is more
> than 25% of the pad surface in which case we will send an exception to the
> customer."

At 37–43 % you are in the third branch: **they will not silently ruin the
pads — they will stop and ask.** That is the safe failure, and it is worth
saying plainly because the risk here is *delay*, not damage.

`ORDER-REMARKS.md` item 1 already asks them to build as supplied, which is the
right instruction. What is missing is the artefact their process actually keys
off: **a separate mechanical layer marking those pads.** The zip contains no
mechanical or user layer at all. Adding one costs nothing and converts a
stop-and-ask into a tick-box.

The same page also warns: *"Tracks must not be placed within the minimum
distance of the board edge… Our engineers will raise an exception whenever they
find tracks within the exclusion zone."* Checked: **no tracks anywhere near the
edge** — the closest is `BIT_A` at 1.669 mm. Clean.

### 2.3 Solder mask — and the tenting that will not happen

From `https://www.eurocircuits.com/technical-guidelines/pcb-design-guidelines/soldermask/`, verbatim, for DI green (which is what proto is):

> "Green 0.030mm 0.075mm 0.060mm" — MAR / MSM / MOC
> "MAR (Mask Annular Ring) – The clearance from the edge of SM to the edge of
> the copper pad. MSM (Mask SegMent) – The bridge/web of SM between adjacent
> pads."
> "Soldermask segments less than he minimum MSM value will be removed"
> "The minimum SM opening is 0.40mm"

The board is drawn with `(pad_to_mask_clearance 0)` — mask openings exactly 1:1
with copper. That is normal KiCad practice and Eurocircuits will apply their own
0.030 mm MAR. I checked what that does to the tightest webs, using true pad
polygons rather than bounding boxes:

| Part | Package | Min pad-to-pad | Web after a 0.030 mm MAR each side | vs 0.075 mm MSM |
|---|---|---|---|---|
| `U3` MCP73833 | MSOP-10, 0.5 mm | **0.150 mm** | 0.090 mm | pass by 15 µm — **tightest on the board** |
| `U11`, `U12` | WSON-8 2×2, 0.5 mm | 0.200 mm | 0.140 mm | pass |
| `U10` PCA9955B | HTSSOP-28, 0.65 mm | 0.250 mm | 0.190 mm | pass |
| `U7`/`U8`/`U9`/`Q5` | SOT-23-6 | 0.350 mm | 0.290 mm | pass |

So **the mask webs hold everywhere**, with `U3` the one to watch. Their
required copper rule to *get* a web at all on DI green is 0.135 mm pad-to-pad;
`U3`'s 0.150 mm clears it by 15 µm.

The smallest mask opening dimension on the board is **0.250 mm** (the WSON pad
width), against their *"minimum SM opening is 0.40mm"*. I read that as applying
to isolated openings rather than to fine-pitch pad rows — 0.5 mm-pitch parts are
routine for them — but I could not confirm it. Question Q3 in §8.

**The one that actually changes your board.** Verbatim, same page:

> "To avoid to these potential issues, we always open all holes (NPTH, PTH and
> Via Holes) to be free of SM. In case a hole has no defined Soldermask opening
> we will define one to be equal to the TOOSIZE used to drill the hole."

and

> "Tented Via Holes This where the copper pad and hole of the Via is to be
> covered with SM. This is ONLY possible in conjunction with Via Filling."

`qreg.kicad_pcb` carries `(tenting (front yes) (back yes))`. **That instruction
will be discarded.** All 172 vias arrive with open mask on both faces. For the
156 vias in open copper this is cosmetic. For the 16 that sit inside SMD pads,
it is §3.1.

### 2.4 Silkscreen

From their `legend-print` page, verbatim:

> "Minimum Legend Line Width: 0.10mm (4mil) Minimum Text Height (for good
> readability) : 1.00mm"
> "PCB edge: 0.250mm for routing … Exposed copper (or surface finished copper) :
> 0.100mm Holes and cutouts: 0.100mm"
> "Any legend that does not meet the Minimum Clearances above will be clipped or
> completely removed to ensure these minimum clearance values are met."

| | Their limit | This board |
|---|---|---|
| Line width | ≥ 0.10 mm | **0.12 mm** minimum (411 of 425 segments); rest 0.15/0.217/0.583 | pass |
| Text height | ≥ 1.00 mm | **exactly 1.00 mm** for every reference designator | pass, with nothing to spare |

But the full DRC (see §3.4) reports **199 `silk_over_copper` and 199
`silk_overlap`**, suppressed from the green bar because they are warnings.
Almost all are footprint outline segments touching their own pads, which is
normal in the KiCad library and which Eurocircuits will clip. The practical
result: **component outlines arrive with bites out of them.** Cosmetic.

Two are not cosmetic:

- `silk_edge_clearance` catches the free text **`SHIELD ZONE - FIT FOIL LID
  TP8+TP9 = GND`** against the board outline, *and* `silk_overlap` catches the
  same string against `FID1`'s reference. That is an instruction to whoever
  builds the unit, and by their published policy part of it **will be clipped
  or removed**. If that text matters, move it.
- `H1`'s reference designator is within the edge clearance and will go the same
  way.

Text height at exactly the 1.00 mm minimum plus automatic clipping is a
combination worth a look on the first article, not a reason to hold the order.

### 2.5 Drill files, layer mapping, and how the data is read

Confirmed correct against their stated requirements:

- **PTH and NPTH are separate programmes**, which is what they ask for
  (*"Please provide separate drill files for plated (PTH) and non-plated (NPTH)
  holes if possible"*), and both declare their `TF.FileFunction` internally.
  This is the single most consequential thing in the package — their fallback
  rule is that unmarked holes on a multilayer board are treated as plated, and
  a plated 3.45 mm `SW3` centre boss would short In1.Cu (GND) to In2.Cu (PWR)
  through a hole that carries no net and appears in no netlist check.
  `verify_fab_package.py` asserts this by coordinate, in both directions, and I
  fault-injected it (§4.2). It holds.
- **Excellon 2 is accepted** (*"XNC / Excellon 2 or 1 / Sieb&Meyer"*), though
  they state a preference for XNC.
- **Tool sizes are read as finished sizes** — *"Tool lists for drill files are
  ALWAYS set as as the finished hole sizes ( ENDSIZE )"* — which is what
  `ORDER-REMARKS` item 2 already says. Correct.
- **They read Gerber X2 attributes and the job file**, and the set uses clear
  layer-function filenames, which is what they ask for.

**One recommendation that removes several ambiguities at once.** Verbatim:

> "Native CAD-formats (Preferred) We prefer the native CAD-formats as we can
> read these directly into our CAM-system without the need to output the data
> from the CAD-system into an intermediate format such as Gerber"

and, on via identification:

> "If you can supply KiCAD or Eagle native CAD files or Gerber X2 and have
> identified and output the Via Holes correctly then these will automatically be
> identified in our Visualizer."

Sending the KiCad project alongside the gerbers would let their CAM identify
the via holes itself — which is precisely the distinction that decides §3.1.
Note their packaging rule though: *"To have only 1 (one) version of your design
in the compressed file, without using any folder or folder structure"*, so this
is a second upload or an emailed attachment, not extra files in the same zip.

---

## 3. The fab package

### 3.1 The decision nobody has made: via filling

**16 of the 172 vias sit inside an SMD pad**, across 10 pads on 10 components.
Found by testing every via centre against every SMD pad polygon:

| Where | Vias | What it is |
|---|---|---|
| `U10` exposed pad (2.2 × 3.4 mm) | 6 | thermal field, 3 × 2 matrix |
| `U11` exposed pad (0.9 × 1.6 mm) | 2 | thermal / ground return, LM2775 charge pump |
| `U12` exposed pad (0.9 × 1.6 mm) | 1 | thermal / ground return, TPS259531 eFuse |
| `U7` pad 2 | 1 | the documented one — USB ESD array's only ground pin |
| `C13.2` `C48.2` `D1.2` `R67.2` | 4 | GND, in 0603 / SOD-123 pads |
| `C49.1` `Q1.1` | 2 | **`VBUS_SW`** — in 0603 and SOT-23 pads |

Two things follow.

**First, the project's own doctrine only covers part of this.** The ratified
rule is *"via-in-pad on a GND pad is the legal fallback for slivers"*. `C49.1`
and `Q1.1` are on `VBUS_SW`, not GND, so they sit outside it. (Both are in the
limiter's net neighbourhood — flagged for the other reviewer, not analysed
here.) Separately, `gen_qreg_pcb.py`'s comment still names the old set
"`U5.2, U8.2, C25.2`", none of which is in the current list; the comment is
stale.

**Second, and this is the yield question.** Eurocircuits will open the mask over
every one of these (§2.3), so at reflow each is an open 0.25–0.30 mm barrel
under solder paste. `U11` and `U12` are the sharp cases: a 2 × 2 mm WSON whose
1.44 mm² exposed pad carries only 0.93 mm² of paste in two apertures, with a
drain hole in the middle of it. That pad is the part's ground return, not just
its heatsink.

Their own assembly guidance treats a pad with an unfilled hole as unpasteable —
from the solder-paste page, verbatim: *"No Solder Paste data will be generated
for any flashed SMD pad which has a hole in it except, resin filled holes."*
(That rule governs paste they generate; you supply your own. But it tells you
what their process thinks of the geometry.)

**The remedy is published, is on this service, and is explicitly sanctioned for
this use.** From `https://www.eurocircuits.com/technical-guidelines/pcb-design-guidelines/via-filling/`, verbatim:

> "IMPORTANT The type Resin we use is suitable for Via-in-Pad application."
> "TOOLSIZE / ENDSIZE (mm) Min 0.20 / 0.10 Max 0.60 / 0.50"
> "Material Thickness (mm) Min 1.00 Max 2.40"
> "Outer Start Copper Thickness (µm) Min 12"
> "IPC-4761 Via Protection type VII – Filled and Capped"

This board is inside every one of those bounds: 0.40 / 0.30 mm, 1.55 mm,
18 µm outer start foil. And it is listed on the proto page under *"Extra
options: Via Filling with resin"*. To apply it to a subset they ask for
*"a specific data file that contains only the vias holes that are to be filled"*.

**Recommendation:** order via filling. Either all 172 (simplest, and it also
restores the tenting the board asks for) or a 16-hole subset file. Get the
price before you decide — it is question Q4 in §8. This is the one item on the
list where doing nothing has a real chance of costing you a board out of five.

### 3.2 The package contradicts itself about `SW3`

- `production/qreg_cpl.csv` contains `SW3,126.5900,-100.0000,0.0000,Top` — a
  normal placement row.
- `production/qreg_bom_assembly.csv` contains
  `SW3,…,BLOCKED,BLOCKED,,Top,"BLOCKED - DO NOT POPULATE"`.

Both files are uploaded. An operator gets one instruction from each.

Underneath that is a worse problem. `docs/SW3-SOURCING.md` §4 quotes the Kailh
datasheet — *"After switches were soldered, please be careful not to clean
switches with solvent"* — and correctly identifies that this collides head-on
with `ORDER-REMARKS` item 6 (item 6 since 2026-08-29; the wash was item 5 until the chamfered-outline remark was inserted ahead of it), which asks for a post-assembly wash because the
front end runs 1 MΩ-class bias nodes. Its resolution is right and free: **fit
`SW3` after the wash.** But that section sits under a heading that reads
**"What to change (proposed — not done)"**, and the instruction appears
nowhere in `production/`.

Today the switch is protected by accident: it happens to be blocked for an
unrelated sourcing reason, and `qreg_components.json`'s `_BLOCKED` string for it
(*"not carried by Digi-Key, Mouser or Farnell, and returns nothing on LCSC"*) is
one that `SW3-SOURCING.md` itself calls "factually wrong on two counts" — and
commit `762303e` is titled *"SW3 is not blocked: it is stocked in the EU and
machine-solderable"*. **The moment anyone acts on that commit title and unblocks
`SW3`, the switch goes through the wash and the failure is a *feel* problem that
no electrical test catches.**

**Fix before ordering:** put the sequencing instruction in `ORDER-REMARKS.md` as
its own numbered item, in the words `SW3-SOURCING.md` already drafted, and
decide whether `SW3` belongs in the CPL at all. Note also that the Kailh
datasheet is **not archived in `docs/datasheets/`** — the quote cannot be
checked from inside the repo, and given this project's history with citations
that is worth closing.

### 3.3 `just fab` verification: real, and it had two blind spots

`verify_fab_package.py` is a genuinely good gate — it re-derives from the board
rather than comparing two artefacts to each other, and its header says so. I
fault-injected six faults on an isolated copy of the tree (never the live one):

| Injection | Caught? |
|---|---|
| Move `SW3`'s 3.45 mm centre boss 0.5 mm in the NPTH programme | **yes** — by coordinate |
| Add `SW3`'s centre boss to the **plated** programme as well | **yes**, with the right explanation |
| Swap the *contents* of `In1_Cu` and `In2_Cu`, names unchanged | **yes** — internal `TF.FileFunction` |
| Change one CPL rotation (`U10` 0° → 90°) | **yes** |
| **Delete `qreg-F_Cu.gbr` from the ZIP only** | **NO — passed green** |
| **Edit a gerber on disk and do not re-zip** | **NO — passed green** |

The last two are the same shape the file exists to prevent. The zip is the
artefact that actually gets uploaded, and nothing asserted its completeness —
only that four specific inner-layer names were present or absent. A truncated
zip would have shipped, and a board with no top-copper gerber is not a board.

**I fixed this** (the only code change I made; see §7). The zip is now asserted
against `production/gerbers/` in both directions, by name *and* by content, and
I re-ran both injections against the patched file: both now fail with a clear
message, and the clean tree still passes.

### 3.4 The green bar cannot see two-thirds of the rule set

`just pcb-verify` runs DRC with `--severity-error`. `qreg.kicad_pro` demotes
**29 rule classes below error**, including `hole_to_hole`, `copper_sliver`,
`isolated_copper`, `connection_width`, `via_dangling`, `track_dangling`,
`padstack` and all three silk classes.

The DRC shape assertion in the Justfile is otherwise excellent — it asserts
shape rather than count, parses all three item-description forms, and returns
`'?'` for an unparsed one so it fails rather than vanishing. But its final
clause, `('no other violation type', not other)`, is **structurally incapable of
seeing any of those 29 classes**, because they never enter the JSON it reads.
The gate makes a claim it cannot check.

This is not hypothetical. Running the full DRC without the severity filter, on
the board as it stood this morning:

- **`hole_to_hole`: two `VBUS_SW` vias 0.3184 mm centre-to-centre — 0.0184 mm of
  laminate between two 0.30 mm drills**, against the board's own declared
  0.25 mm minimum. The drill breaks through into the neighbouring hole. This was
  invisible to the green bar because hole-to-hole is the one constraint that is
  not net-scoped, and both vias were the same net so every clearance test was
  correctly satisfied.

  **This has since been fixed** by another worker (`schematics/fix_vbus_sw_hole_pair.py`,
  landed 17:41), whose docstring reaches the same diagnosis independently. Two
  independent paths to the same conclusion; I am recording it because **the
  structural hole in the gate is still there** even though this instance is gone.

Still open on the current board, all warning-severity and all invisible to
`just pcb-verify`:

- **8 `via_dangling`** — vias connected on only one layer, on `+3V3`,
  `N_CFLY_P`, `LED_SE`, `LED_NW`, `N_RST9955`, `N_PROT_DO`, `N_PROT_VM`,
  `USB_DM_C`.
- **2 `track_dangling`** — a 3.658 mm `VBUS` stub on B.Cu and a 2.036 mm
  `VBUS_SW` stub on F.Cu.

None is electrically dangerous. All ten are unexplained leftover copper, most of
it in the `VBUS`/`VBUS_SW` neighbourhood where the eFuse was inserted — **handed
to the limiter reviewer**, not analysed here. Each is a drilled hole or a copper
feature that does nothing, and removing them is free.

**Recommendation, and it is the cheapest thing in this document:** run
`just pcb-verify`'s DRC step a second time without `--severity-error`, and
assert the warning-class shape too. A rule that is a warning because KiCad's
default says so is not a rule this board can afford to stop reading.

---

## 4. Assembly readiness

### 4.1 Footprints and geometry — checked, and right

- **Exposed pads are properly aperture-split.** `U10`'s 2.2 × 3.4 mm pad carries
  12 sub-apertures of 0.6 × 0.7 mm (67 % paste coverage); `U11` and `U12` carry
  2 of 0.73 × 0.64 mm on a 0.9 × 1.6 mm pad (65 %). Both are in the right band,
  and both are matrices, which is what Eurocircuits asks for on QFN thermal
  pads. Good work — a single full-area aperture here is the usual mistake and it
  was not made.
- **`Q5`'s SOT-23-6 mapping is correct.** This project has been burnt by SOT-23
  pin order before, so I checked it against the archived Diodes datasheet rather
  than assuming. Pin configuration is `1=S1, 2=D1/D2, 3=S2, 4=G2, 5=D1/D2,
  6=G1`. The board has `1=BATT_NEG, 2=N_PROT_D, 3=GND, 4=N_PROT_CO,
  5=N_PROT_D, 6=N_PROT_DO`. That is the correct common-drain back-to-back
  arrangement with S1 on the cell negative and S2 on the pack negative, and the
  protector's `VM` (via `R53` = 470 Ω) sensing across the pair from `VSS` on
  `BATT_NEG`. Verified pin by pin.
- **Two-sided assembly, but only just** — `RT1` and `BZ1` on the bottom, `G1`
  (the copper logo) is not populated. Proto assembly supports *"Number of
  Component Layers 1 or 2"*. Fine.
- **0.5 mm pitch is not marginal for them:** *"Minimum pitch for QFP and related
  components: 0.35 mm"*. Comfortable.
- **Fiducials:** three, all on F.Cu, at (43, 85), (86, 43), (133, 90.5) — spread
  across the board, good triangle.
- **Non-cardinal rotation:** `U1` at 315°, the only one, and `ORDER-REMARKS`
  item 3 already asks for a first-article photograph of it. That is the right
  mitigation and it is in place.

### 4.2 The CPL rotation claim is stated more strongly than the evidence

`ORDER-REMARKS` item 3 says: *"ours is written per IEC 61188-7, positive
counter-clockwise, zero point at the component centroid."*

Eurocircuits does state that convention — from their
`defining-pin-1-zero-point-rotation` page, that they follow IEC 61188-7 with
pin 1 lower-left and 90° CCW, which is **not** the IPC-7351A convention KiCad
library footprints generally follow. So the question is real. But
`gen_production.py` scrapes each footprint's raw `(at x y rot)` and writes it
through with, in its own words, *no delta*. Nothing in the repo establishes the
equivalence; and *"zero point at the component centroid"* is affirmatively wrong
— the emitted X/Y is the KiCad footprint **anchor**, which coincides with the
centroid only on symmetric parts.

That matters more than it looks. **Telling the fab your datum is the centroid
tells them not to check the one thing the remark exists to guard.** Restate it
as what it is — "rotations are KiCad's raw footprint values, origin is the
footprint anchor; please confirm against your IEC 61188-7 convention" — and keep
the first-article photo. An honest "please check" is stronger than a confident
claim that is half wrong.

### 4.3 Rework and legibility

Reference designators are 1.00 mm high — exactly Eurocircuits' minimum for good
readability — and 199 silk features will be clipped where they touch copper.
Combined, expect a board that is legible but not generous. For a five-board run
you will be reworking with the schematic open anyway, so this is a note, not a
defect.

---

## 5. Bring-up and diagnosis

### 5.1 The two first-article measurements are both genuinely reachable

**TP1, zener voltage at ~8 µA bias — reachable, but the measurement loads the
thing it measures, and that is quantifiable.**

`TP1` is on `N_AV`, whose only members are `D1.1` (the MMSZ5240B), `R2.2`
(1.24 MΩ from `+18V`), `C3.1` and the test pad. `TP8` (GND) sits **3.0 mm
away** — the best ground return of any test point on the board, and exactly what
this measurement needs.

The catch: a 10 MΩ DMM across a node fed through 1.24 MΩ steals roughly
0.8 µA of a ~6 µA bias — about **13 % of the current** — and the zener is far
below its knee, where its dynamic resistance is large, so the voltage error is
not small and is not predictable from the datasheet.

**The board already supports the right procedure, at zero cost, because both
ends of `R2` are exposed.** Take two readings:

1. DMM from `TP1` to `TP8` — the 10 MΩ shunts to ground, pulling the node
   **down**.
2. DMM from `TP6` (`+18V`) to `TP1` — the same 10 MΩ now shunts `R2`, pushing
   bias current **up**.

The true value is bracketed between them, and the bracket width tells you the
dynamic resistance directly. Write that into the bring-up sheet rather than
taking a single reading and believing it.

**TP2, signal amplitude — reachable, and probe-friendly.** I initially expected
this to be a problem and it is not. `N_CMP` is biased by `R10`∥`R11` = 50 kΩ,
but at signal frequencies `C6` (100 nF) is a short back to `N_COLL`, so the AC
source impedance is `R7` ∥ 50 kΩ ≈ **4.6 kΩ**. A standard ×10 probe's 10 pF
adds to the 22 pF of `C5` that sets the collector pole, moving it from about
**1.4 MHz to about 1.0 MHz**. You will read the fastest edges a little low; the
amplitude measurement itself is sound. Use a low-capacitance probe if you have
one, and note the correction if you do not.

Nearest ground to `TP2` is `TP9` at **10.6 mm** — workable with a scope ground
lead, tight for a clean 1 MHz measurement. A spring ground on a nearby GND via
is better.

### 5.2 The asymmetry nobody has written down

The two noise channels are exact mirrors — `D1`/`D2`, `R2`/`R14` both 1.24 MΩ,
`C3`/`C9`, `Q2`/`Q3`, `R7`/`R17`, `R10`/`R20`, `R11`/`R21`, `R12`/`R22` — with
**one difference**:

| | channel A | channel B (at review) | channel B (now) |
|---|---|---|---|
| avalanche node | `N_AV` + **`TP1`** | `N_AV2`, no pad | **`TP10`** |
| comparator − | `N_CMP` + **`TP2`** | `N_CMP2`, no pad | **`TP11`** |
| comparator + | `N_REF` + **`TP3`** | `N_REF2`, no pad | **`TP12`** |

**RESOLVED.** The three pads landed (`schematics/add_prefab_pads.py`,
`docs/CHANNEL-SYMMETRY.md`); the "now" column is the board that ships. The
rest of this section is the argument that got them added and is left as
written.

Channel A's three sensitive nodes each carry a 1.5 mm exposed ENIG test pad.
Channel B's do not. On the megohm node that is not nothing: roughly 0.2 pF of
extra capacitance to the plane 0.36 mm below, and — the one that matters — an
**exposed surface that collects contamination on a node biased at ~6 µA**,
present on one channel and absent on the other.

That is the same physics `ORDER-REMARKS` item 6 invokes to demand a wash: an
8 V drop across a 100 MΩ residue film is 80 nA, about 4 % of the bias. Here it
is applied to one channel only. For an instrument whose output is built from
two channels that are supposed to be statistically equivalent, **a systematic
difference between them is exactly the defect class that presents as channel
bias rather than as a failure.**

I am not asserting this is measurable — that needs a bench measurement, and I
have not done one. I am asserting that nothing in the repo has noticed it, and
that on a board with no rev C it should be a recorded, deliberate choice rather
than an accident of which channel got the test points.

### 5.3 What is missing, and what is honestly not worth it

**Worth adding now** (in priority order):

1. **`TP` on `N_AV2`, `N_CMP2`, `N_REF2` — DONE, these are `TP10`/`TP11`/`TP12`.**
   Two arguments in one: it makes channel B diagnosable at all, and it removes
   §5.2's asymmetry. At review, if channel B was dead you could see it at `TP5`
   (`BIT_B`) and could not localise it anywhere. Three 1.5 mm pads, now placed.
2. **`TP` on `N_COLL` and `N_COLL2`.** `TP2` sits *after* the AC coupling, so it
   shows you the signal but not the transistor's DC operating point. If `Q2` is
   saturated or cut off, `TP2` is silent and you cannot tell which. `N_COLL` is
   a 5.1 kΩ node — the most probe-tolerant point in the whole front end.
3. **`TP` on `+3V3` and `VSYS`.** "The board is dead" currently has to be
   diagnosed by probing `U4`'s pins or `C21`'s pads. Two pads turn that into
   thirty seconds.
4. **`TP` on `PUMP_A`.** If `TP6` reads 0 V, the next question is "is the pump
   clock running?" — currently answered by probing an 0603 pad.

**Honestly not worth it, and I want to be as clear about this as about the
additions:**

- **A test point on `+HV_RAW`.** Tempting, because `R1` (1 kΩ) separates it from
  `+18V` and a drop across `R1` would give you the rail current. But `+18V`'s
  only DC load is `R2` + `R14` in parallel — about 14 µA — so the drop across
  `R1` is **14 µV**. Unmeasurable. Skip it.
- **A sense resistor in the cell's negative leg.** VALIDATION.md already
  identifies the peak-cell-current measurement as needed (§5.4), and it says to
  do it with a current probe in series with the cell. A permanent on-board sense
  resistor would sit *inside* the S-8240A's over-current sense loop and shift
  every trip threshold — it would corrupt the very margin it exists to measure.
  Do it off-board, once, on the first article.
- **Anything on the I²C bus.** `U10` is the only device; if it does not answer,
  the MCU tells you.

### 5.4 Two protection margins, derived from the primary datasheets

Both are load-bearing values, so per this project's own rule 5 I derived them
rather than accepting them. Both use `S-8240ADQ-M6T1U` (ABLIC Rev 3.3, archived
in `docs/datasheets/`) and `DMG9926UDM` (Diodes, archived), and I read the ADQ
row directly: `VCU 4.280 V, VCL 4.080 V, VDL 2.800 V, VDU 3.200 V, VDIOV
0.050 V, VSHORT 0.300 V, VCIOV −0.050 V`.

**Charge over-current — comfortable. The `Q5` fix is confirmed good.**
`R43` = 4.02 kΩ gives the MCP73833 a 249 mA charge current. `DMG9926UDM` is
25 mΩ typ / 32 mΩ max at V_GS = 2.5 V, so two in series is at most 64 mΩ and the
drop is **15.9 mV** against a worst-case |VCIOV| of 45 mV — **2.8× margin**, and
still about 2× with a hot-junction R_DS(on) rise. This is the derivation the
original `DMG1024UV` defect lacked, and it now passes cleanly. Worth stating out
loud: **that repair is correct, not merely different.**

**Discharge over-current — thin, already known, and recoverable without a new
board.** Worst-case trip is 45 mV / 64 mΩ = **703 mA**. My figure agrees exactly
with `docs/VALIDATION.md`, which reaches 0.703 A independently and against an
estimated 465–500 mA peak calls 1.4–1.5× "not a margin". I concur. The reason it
belongs in *this* review is the "no rev C" question: **if the first article
measures peak cell current above ~470 mA, the remedy is a different S-8240A
option code in the same SOT-23-6 footprint.** That is a part swap, not a board
spin. Make the measurement early.

**Overcharge — thin, and I did not find it recorded anywhere.** MCP73833's
regulated output is 4.168 / 4.20 / **4.232 V** over temperature (Microchip, in
the archived datasheet). The protector's VCU is 4.280 V with ±20 mV accuracy at
25 °C and **±25 mV over −10 to +60 °C**, so its worst-case-low detection point
is **4.255 V**. Margin: **23 mV**, about 0.55 %. `R52`'s ~6 mV IR drop moves it
slightly in your favour. It is positive, so the specified worst case does not
trip — but if it ever went negative the symptom would be a pack that
oscillates at the end of charge and a charge LED that never settles, on a
fraction of units, with no obvious cause. Same remedy as above: a different
option code, same footprint. **Not a reason to hold the order; a reason to write
it down and watch for it on the first five.**

---

## 6. Documentation that is stale or contradictory

`production/README.md` is what a human will act on, and it is wrong in about
twenty places. The Status line is the one already known; it is not the only one.
The full claim-by-claim audit is below; the load-bearing corrections first.

| Doc | Claim | Correct |
|---|---|---|
| `ORDER-REMARKS` item 2 **(pasted into the order form)** | "144 x 0.30 mm vias" | **172** on the current board (173 before the hole-pair fix) |
| README §3 | "144 × 0.30 mm vias" | same |
| README header | "**130 designators**" populated | **137** (`qreg_cpl.csv` has 137 rows) |
| `ORDER-REMARKS` item 9 | "2 of the **130** populated" | 2 of **137**. `RT1`/`BZ1` themselves are right. **FIXED** — the remark now says 137. (This row cited "item 8"; the remark is item 9. Every remark from 5 on shifted by one when the chamfered-outline remark was inserted, and this review shifted with it in one place only.) |
| README header | "**430 solder joints**" | **453** pads excluding NPTH |
| README header | "61.90 cm² **copper**" | 61.90 cm² is the **outline area**; filled copper is ~157 cm² across four layers. Right number, wrong label |
| README header + §6 | "0 ERC, **15 DRC all on U1**" / "the **only** DRC error class" | 0 ERC is right. DRC at error severity is **17**: 15 on `U1` **plus** `courtyards_overlap` and `npth_inside_courtyard` on {`SW3`,`H4`}. The Justfile's own header already says this |
| README Status + §5.1 | "BLOCKED on **2** designators (Q5, SW3)" | **1** — `SW3`. `Q5` is resolved to `DMG9926UDM-7` and is on the board |
| README Status | "**4** distributor part numbers unresolved" / "exit **1** … this is the current state" | **0** unresolved; no `TBD` anywhere. Current state is **exit 2** |
| README §5.1a | "**Nothing below is in the artwork yet**" | False for 5 of 7 items — `R52` = 1 k, `D14`, the `Q5` pin order, symbol values and item 6 have all landed |
| README §5.2 | "the Q1/Q4 line reads Value `SI2301/DMP2035U`" | No such line; Value is `DMP2045U` |
| README §5.1a item 6 | the TPS259531 "**x3**" option | The ordered part is `TPS259531DSGR` = **x1**. The justification names the wrong variant |
| README §5 | "**Sixteen** designators … pulled back by `CRITICAL`" | **19**, and the table below it lists **14** |
| README §1 | zip = "**11 gerbers** + 2 drill + gbrjob" | **16 files**: 13 `.gbr` (11 layers + 2 drill maps), 2 `.drl`, 1 `.gbrjob` |
| README §2, §6 | "question 2" / "question 3" in §7 | question **1** / question **2** — renumbering fallout |

**Unsupported claims** (confident, nothing behind them):

- `ORDER-REMARKS` item 3's IEC 61188-7 / centroid statement — see §4.2.
- README §4's "5.55 mm" cantilever and §9's "1.10 mm" nearest copper: both trace
  only to `docs/REVB-INTERFACE.md`, not to a measurement, and no script in the
  repo reproduces either. An independent measurement of `U1`'s `F.Fab` body
  against the outline gives **5.75 mm**, which may or may not be the same
  feature.
- README §5.1c "The via is not filled or plugged" — true of the data as sent,
  but stated as an established fab condition when it is an absence. §3.1 turns
  it into a decision.

**The revision, which is its own problem.** Three names are in play:
`production/*` says **rev B**; the schematic title block says **rev G**; and
`qreg.kicad_pcb:30492` puts `(gr_text "Kybos QREG rev G")` **on the silkscreen**,
so *"rev G"* is what is printed on the article that arrives. `qreg-job.gbrjob`
declares `"Revision": "rev?"`. Nothing warns anyone about this. Pick one, or at
minimum add a line to `ORDER-REMARKS` saying the boards are legended rev G, and
set the gbrjob revision field.

**One accepted exception that a no-rev-C board should reconsider.**
`audit_gnd_continuity.py`'s `DECLARED_ORPHANS` accepts two floating GND islands
— `U10.24` and `U1.51` — and both entries say **"REMEDY AT THE NEXT REVISION"**.
There is not going to be a next revision. Both remedies are cheap and neither is
a copper problem: `U1.51` needs *"shift the `I2C_SDA` run at y 25.223 south by
0.15 mm"*, and `U10.24` needs a pin reassignment — *"move the `LED_NW` channel
off `U10` pin 23 to a west-row output and the channel empties"*, which is
exactly this project's rule 6 (check which pin before drawing copper). Both are
redundant ground pads on parts grounded several other ways, so neither is a
functional defect. But an exception whose stated remedy is "next revision"
should not be left standing on the last revision. At minimum, rewrite the
declarations to say the exception is permanent and why.

---

## 7. The one change I made

`schematics/verify_fab_package.py` — closed the two blind spots demonstrated in
§3.3. The zip is now asserted against `production/gerbers/` in both directions,
by name and by content. Both injections fail with the patch and pass without it,
and the clean tree still verifies. **No board file, gerber, BOM or CPL was
touched by me.**

---

## 8. Questions to put to Eurocircuits before ordering

These are things I could not settle from their published material. Each is
phrased so it can be pasted into an email.

> **Q1 — via reduction.** Our data has 172 through vias at 0.300 mm finished
> hole with 0.600 mm pads. Your proto spec asks for finished hole + 0.350 mm, so
> we expect your "Holes ≤ may be reduced" default to shrink these to 0.250 mm.
> Please confirm that is what will happen. Nine of these vias form the thermal
> fields under `U10`, `U11` and `U12`'s exposed pads — if the reduction is
> applied there too, we would rather know than discover it.
>
> **Q2 — plated slots.** `J2`'s USB-C shield legs are four plated slots, 0.60 mm
> finished width. Your proto slot tools are listed as 0.5, 1.2 and 2.0 mm, and
> plated TOOLSIZE = ENDSIZE + 0.100 mm implies 0.70 mm. Can you produce a
> 0.60 mm finished plated slot on this service, and if not, what is the nearest
> width you can?
>
> **Q3 — minimum mask opening.** Your soldermask guideline gives a minimum SM
> opening of 0.40 mm. Our 0.5 mm-pitch WSON pads are 0.25 mm wide. We read that
> minimum as applying to isolated openings rather than fine-pitch pad rows —
> please confirm, and tell us what your CAM will do to those openings.
>
> **Q4 — via filling price and scope.** What does "Via Filling with resin" add
> to a 4-layer proto at quantity 5, (a) for all 172 vias and (b) for a 16-hole
> subset supplied as a separate drill file? We need it for the vias that sit
> inside SMD pads.
>
> **Q5 — pads at the board edge.** 15 GND pads of `U1` overhang the routed
> outline by 0.05 mm. We are selecting "Copper to board edge". Your guideline
> says pads inside the exclusion zone are clipped unless marked "up to the board
> edge" in a separate mechanical layer. **What exactly do you need in that
> layer** — an outline around each pad, a flashed pad, a note? We will supply it
> in whatever form you prefer.
>
> **Q6 — surface finish.** Your proto page lists "Surface Finish: Any Lead-free
> (our choice of ENIG or HAL)". We require **ENIG** and cannot accept HAL —
> `U10` is 0.65 mm pitch and `U11`/`U12` are 2 × 2 mm WSON with exposed pads.
> Is ENIG selectable, and at what cost?
>
> **Q7 — post-assembly clean.** Is an aqueous post-assembly wash available on
> the proto assembly service, and what does it cost? Our analogue front end has
> 1 MΩ-class bias nodes at ~6 µA and no-clean residue is not acceptable on them.
> Separately: `SW3` must be fitted **after** any wash — its datasheet forbids
> solvent cleaning. Can you sequence that, or should we fit it ourselves?
>
> **Q8 — CPL convention.** Our placement file carries KiCad's raw footprint
> rotations, with the origin at the footprint anchor. You state IEC 61188-7
> (pin 1 lower-left, 90° CCW). `U1` is placed at 315°, the only non-cardinal
> rotation on the board. Please confirm how you will read it, and send us a
> first-article photograph of `U1` before releasing the run.

Q6 deserves a note: **their proto page really does say the finish is their
choice** — *"Surface Finish Any Lead-free (our choice of ENIG or HAL)"* — while
also listing ENIG separately. `ORDER-REMARKS` item **7** already demands ENIG with
two good reasons. Make sure it is an ordered line item and not only a remark.

---

## 9. What I checked and found right

A file that records only defects teaches the next reader that nothing was ever
right. These were checked properly and hold:

- **All 172 vias are through vias, F.Cu to B.Cu.** No blind, no buried, no
  microvias — which matters given this project's history with an autorouter that
  emitted 148 blind/buried vias into a via class the fab does not sell.
- **The inner GND plane stands off 0.500 mm from the edge**, clear of the
  0.400 mm at which Eurocircuits trims inner planes unconditionally. The
  reference plane you audited is the reference plane you will get.
- **`In1.Cu` is a solid GND reference with no foreign copper**, and GND
  continuity is proven region by region with two declared, reasoned orphans.
- **The NPTH programme is exact** — 10 hits, and `SW3`'s three unplated holes
  are asserted by coordinate in both directions. I fault-injected both halves
  and both fail correctly. This is the most consequential single check in the
  package and it is sound.
- **Solder mask webs hold on every fine-pitch part**, with `U3`'s MSOP-10 the
  tightest at 0.090 mm against a 0.075 mm minimum.
- **Exposed-pad paste is aperture-split into matrices** at 65–67 % coverage on
  all three exposed-pad parts.
- **`Q5`'s SOT-23-6 pin mapping is correct**, verified pin by pin against the
  Diodes datasheet, and the `DMG9926UDM` selection is confirmed good by a fresh
  derivation of the charge-over-current trip: **2.8× margin** where the
  superseded part had none.
- **The Eurocircuits build-up read in `ORDER-REMARKS` is right.** Their proto
  page states in plain HTML *"Base Copper Foil– Outer Layers 18µm Base Copper
  Foil– inner Layers 35µm"*, which independently confirms the 018-outer /
  035-inner reading taken from the configurator's compiled build-up table. The
  gbrjob's stackup matches and sums to 1.550 mm.
- **The board outline is right**: 5 segments, vertices (0,0) (70,0) (96,26)
  (96,68) (0,68) relative to origin, both chamfer vertices convex at 135°, so
  the 1.00 mm internal-radius rule genuinely does not apply anywhere.
- **`ORDER-REMARKS` item 6 (the wash) is the best thing in the package.** It
  identifies a failure mode that shows up as product drift rather than as a
  functional failure, quantifies it, and says so. That is exactly the right
  instinct.
- **The `.dru` sanctuary audit, the netlist audit, the placement-table check and
  ERC are all genuinely clean**, and the DRC shape assertion is well built
  within the severity band it can see.

---

## 10. What I could not check

- **Anything requiring a bench.** The §5.2 channel asymmetry, the peak cell
  current behind the discharge-trip margin, and the actual zener voltage at
  ~6 µA are all measurements, not calculations. I have derived what can be
  derived and flagged the rest.
- **The Kailh Choc datasheet.** Not archived in `docs/datasheets/`. The
  no-solvent quote in `SW3-SOURCING.md` cannot be verified from inside the repo.
- **Stock, price and lifecycle for anything.** No distributor page was fetched.
- **Whether Eurocircuits' proto really ships as singles at quantity 5.** Panels
  are an explicitly ordered format on their site, so it follows — but no page I
  fetched says it in words, and I am not going to assert it.
- **The dielectric split of the 1.55 mm build-up from a public page.** Only the
  1.55 mm total is published; the 0.360/0.710/0.360 figures come from the
  configurator read recorded in `ORDER-REMARKS`, which I did not repeat.
- **The `04-1550-018-035-STD-FR4` code format itself.** The *physical* values
  are confirmed from their proto page. The dash-delimited code string does not
  appear anywhere in Eurocircuits' public documentation that I could reach.
- **A board-wide minimum mask web.** My first attempt used axis-aligned bounding
  boxes and produced false positives; I discarded it and measured the four
  fine-pitch parts with true polygons instead. Those are sound; a whole-board
  figure is not established.
