# Bring-up — first power-on of a rev B board

**What this is.** Five rev B boards are coming back from Eurocircuits. This
document is what you do between opening the box and running
[`docs/VALIDATION.md`](VALIDATION.md). It stops at the point where the board is
alive, its rails are right, and the two first-article measurements are taken.
Entropy testing is a different activity and lives in `VALIDATION.md`.

**Assume the first board is wrong somewhere.** The rev A fit test found six
defects in one evening. The order of the steps below is chosen so that a defect
costs you a diagnosis rather than a board.

**Every number here is cited.** Where the repository does not have a number, it
says so instead of guessing. Two figures in this document are judgement calls
made while writing it and are labelled **[JUDGEMENT]**. Two contradictions
between existing documents are flagged **[OPEN]** — resolve them before you
rely on either side.

> **This is a rev B document, and the firmware is not ready for rev B.** Read
> §8 before you flash anything. There is no rev B build profile, and the rev A
> profile drives four pins that do different jobs on this board — one of them
> switches off the analogue supply. §8 says what happens and what to do.

---

## 1. What arrives, and what does not

### On the board when it arrives

Everything in `production/qreg_bom_assembly.csv` except one part.

### Not on the board

- **`SW3`, the Kailh Choc v1 keyswitch** (the collapse button under the face
  cap). It is bought separately from splitkb.com in the Netherlands and
  consigned to Eurocircuits, and it is fitted **last, after the board is
  washed** — see §7. Whether Eurocircuits selective-solders it or ships it
  loose for you to fit is a line on the order; check the order acknowledgement
  rather than assuming. Source: [`docs/SW3-SOURCING.md`](SW3-SOURCING.md) §0
  and §4.
- **A cell.** The product ships no battery — the JST-PH socket `J3` is fitted
  and the cell is the owner's. `docs/EU-COMPLIANCE.md` §3.7 and the README's
  Safety section.

### What you must have on the bench before you start

| | Why |
|---|---|
| A USB-C cable and a host computer | This is the only supply used in §3–§6 |
| **A bench supply with an adjustable current limit** — strongly preferred | First power-up. If you do not have one, §3 tells you what to do instead |
| A multimeter | Every rail check in §5, and the `TP1` bracket in §6 |
| An oscilloscope with a ×10 probe | The `TP2` amplitude measurement in §6. A low-capacitance probe is better; see §6.2 |
| A magnifier or a USB microscope | §2. The parts that matter are 2 × 2 mm with 0.5 mm pitch |
| A spring-tip ground clip for the scope probe | `TP2`'s nearest ground is 10.6 mm away, which is a long ground lead for a 1 MHz measurement (`docs/PRE-FAB-REVIEW.md` §5.1) |

**Not needed yet, and deliberately kept off the bench:** a lithium cell. Do not
fit one until §5 has passed. Nothing in §2–§8 requires it.

**If and when you do fit a cell:** it must be a **protected** pouch cell, and
you must **meter its polarity before plugging it in**. Four cells have arrived
on this bench with mirrored pin assignments in identical PH 2.0 housings,
including two from the one listing that named its mating housing explicitly
(`docs/EU-COMPLIANCE.md` §4.3, quoting `docs/sourcing.md`). Rev B has a
reverse-polarity FET (`Q4`) and an on-board protector (`U9`), so a reversed
cell should now be survivable rather than destructive — but `U9` itself sits on
the connector side of `Q4` and is protected only by `R52` and the `D14` clamp,
and **none of that has ever been tested on hardware**.

---

## 2. Inspect before you apply power

Ten minutes here. Everything in this section was flagged by a review of the
board or the gerbers, so these are not generic inspection steps — they are the
specific things this board is known to be able to get wrong.

### 2.1 Is it the right board?

The board is legended **`rev G`** while every document calls it **rev B**. That
is a known naming leftover, not a wrong board (`docs/PRE-FAB-REVIEW.md` §1 item
4, and the README). Check the silkscreen against whatever the fab actually
built, then move on.

### 2.2 The vias that sit inside solder pads

**Sixteen vias sit inside SMD pads**, and Eurocircuits opens the solder mask
over every via hole whatever your tenting asks for — so unless you ordered
resin via filling, each of those is an open barrel under solder paste, and
solder can wick down it at reflow. Source: `docs/PRE-FAB-REVIEW.md` §3.1.

Look hardest at these, in this order:

1. **`U11` and `U12` exposed pads.** `U11` is the LM2775, the switched-capacitor
   charge pump that makes the 5 V UI rail; `U12` is the TPS259531 eFuse on the
   USB input. Both are 2 × 2 mm WSON packages whose exposed pad is the part's
   **ground return, not just a heatsink**, and each has a drain hole in the
   middle of it. A starved joint here looks perfect from above.
2. **`U7` pad 2.** `U7` is the USB ESD protection array, and pad 2 is its only
   ground pin. A starved joint here reproduces exactly the defect that this
   via was added to fix (`docs/PCB-REVIEW-2026-08-29-ADVERSARIAL.md` §4).
3. **`C49` pad 1 and `Q1` pad 1.** These two are on `VBUS_SW` — a power net, not
   ground — which is a departure from the project's own rule that via-in-pad is
   only acceptable on ground pads. `C49` is the eFuse's output capacitor in an
   0603, with no pour to feed it: wicking gives you a weak joint or a
   tombstone, **and its loss would be silent**. `Q1` is the power-path P-FET and
   pad 1 is its gate. Same source, §4.

You cannot see solder that went down a barrel. What you can see is a tombstoned
or tilted 0603 and a package that sits high. If either `U11` or `U12` looks
lifted, stop and reflow before applying power.

### 2.3 The module's edge pads

`U1` is the ESP32-C6-MINI-1 radio module, and **15 of its pads sit at the board
edge** — the module deliberately overhangs so its antenna radiates into free
air. Eurocircuits' process clips pads near the edge unless they are marked in a
separate mechanical layer, and the clip here would be 37–43 % of each pad
(`docs/PRE-FAB-REVIEW.md` §1 item 2, §2.2). Check under magnification that
those 15 pads are full width and that none is short or bridged to its
neighbour. If they are clipped, the boards are still probably usable but you
should photograph them and tell Eurocircuits before ordering the next batch.

### 2.4 The switch position

`SW3` is not fitted (§1). Its through-holes and its three mounting holes should
be **unplated** — they are in a separate drill programme on purpose, because
plating them fouls the keyswitch's plastic bosses
(`schematics/gen_qreg_sch.py`, `SW3` entry). Check they came back bare.

**`H4`, the south-east corner Ø2.2 mounting hole, must never take a screw.** The
keyswitch body sits over it. Four corner holes look identical and three of them
work; the fourth has a switch on it. There should be a `NO SCREW` legend beside
it — if the boards came back without one, mark them by hand now, before anyone
holds a screwdriver near them. Source:
`docs/PCB-REVIEW-2026-08-29-ADVERSARIAL.md` §4 and §7 item 1.

### 2.5 Solder bridges on the fine-pitch parts

Check under magnification, in this order — these are the parts where a bridge is
both most likely and most expensive:

- **`U12`** (TPS259531 eFuse, WSON-8, 2 × 2 mm). A bridge from `R64`'s ILM pad to
  ground is the specific one to hunt: `R64` is the 1.78 kΩ resistor that sets
  the eFuse's current limit, and shorting it to ground raises the device from
  its 1.24 A limit to its 3 A circuit-breaker threshold. The board's own layout
  rule is to keep that pad away from the ground pour for exactly this reason.
  `docs/EU-COMPLIANCE.md` §4.7.9(c).
- **`U11`** (LM2775, WSON-8, 2 × 2 mm).
- **`U10`** (PCA9955B LED driver, HTSSOP-28).
- **`U1`**'s 15 edge pads, per §2.3.
- **`U9`** (S-8240A cell protector, SOT-23-6) and **`Q5`** (DMG9926UDM dual
  N-FET, SOT-23-6) — small, and they sit in the cell's negative leg.

**Reading the designators will be harder than you expect.** 49 of about 155
reference designators are partly erased where the silkscreen crosses a pad
opening, including `U12`, `R64`, `C49`, `Q1`, `U8`, `J2` and `C15`. Rework on
this board means counting parts against the schematic rather than reading ink.
`docs/PCB-REVIEW-2026-08-29-ADVERSARIAL.md` §5 item 4.

---

## 3. First power-up

**USB only. No cell. Nothing fitted at `J3` or `J4`.**

### 3.1 With a bench supply (preferred)

Feed 5.0 V into the USB connector `J2` through a sacrificial cable, with the
supply in **constant-current** mode and the limit set low.

**Set the limit to 150 mA. [JUDGEMENT]** The repository has no measured idle
current for this board, so this figure is not from the repo. Here is the
reasoning, which is: the derived worst-case concurrent draw on `VBUS` is
**695.6 mA** (`schematics/test_thresholds.py`, printed on every run), and of
that, **276.4 mA is charging a cell** (not fitted) and **196.2 mA is five pips
at full current** (dark at power-on). What remains is the radio module, the LED
driver's own supply, and about 10 mA of analogue front end and pump. 150 mA
leaves room for that and still trips long before anything is destroyed. If it
turns out the board legitimately wants more, raise the limit deliberately and
write down what you found.

Bring the voltage up from 0 V while watching the current.

- **The eFuse turns on at about 4.0 V.** Below that, expect almost nothing
  downstream. `THR-EN-UVLO` in `schematics/test_thresholds.py` computes the
  turn-on at **3.978 V** from the `R65`/`R67` divider, and the design intent is
  "above a dead USB port, below a working one".
- **If the supply goes into current limit before 4 V**, you have a short
  upstream of the eFuse. Stop.
- **If it goes into limit just after 4 V**, the short is downstream. Stop.

### 3.2 Without a bench supply

Use a USB cable with an inline current meter, and plug into a port or charger
you do not mind losing. Watch the meter as you plug in.

### 3.3 What the current should be, and what to do if it is not

**The repository has no expected idle-current figure for this board, on any
revision.** That is a genuine gap, not an omission here. What it has:

| Figure | Value | Source |
|---|---|---|
| Worst-case concurrent `VBUS` draw, all loads at once | **695.6 mA** | `test_thresholds.py`, derived from `R43` and `R54` on every run |
| …of which charging a cell | 276.4 mA | Microchip DS22005B Eq. 5-1 with `R43` = 4.02 kΩ, worst case |
| …of which five pips at full current | 196.2 mA | NXP PCA9955B with `R54` = 3.0 kΩ, through the LM2775 doubler |
| eFuse current limit, `R64` = 1.78 kΩ | **1.09 / 1.17 / 1.24 A** min/typ/max | TI SLVSE57C, tabulated at that exact resistor value |
| `+5VA` analogue rail draw | ~1 mA typical, 3.2 mA worst case | `production/README.md` §5.1 |
| `+18V` avalanche rail load | ~16 µA | `schematics/gen_qreg_sch.py`, HV rail comment |

**So: with no cell and the pips dark, a draw of a few tens of milliamps is
consistent with the design, and anything approaching half an amp is not.**

**Stop and diagnose, rather than pressing on, if:**

- the supply hits its limit at any point — go to §9.1;
- the board gets warm anywhere you can feel it in the first ten seconds;
- `U11` or `U12` gets hot. They are the two parts whose ground return runs
  through an exposed pad with a hole in it (§2.2), and heat there means a
  bad joint, not a busy part.

**Record the number you actually see.** It becomes the reference for boards
2–5, and there is nothing else to compare against.

---

## 4. Where the test points are

There are **fourteen** test points — `TP1`–`TP12`, `TP14`, `TP15`. **There is
no `TP13`**; it was planned for `N_EFUSE_ILM` and never placed (§6.3 tells you
to measure across `R64` instead). Every one of the fourteen is on the analogue
chain or the console — there are still none on any power rail
(`docs/PCB-REVIEW-2026-08-29-ADVERSARIAL.md` §7 item 5, which recommends adding
them).

| Pad | Net | What it is |
|---|---|---|
| `TP1` | `N_AV` | Channel A avalanche node — the zener `D1`'s cathode |
| `TP2` | `N_CMP` | Channel A comparator − input, after the AC coupling |
| `TP3` | `N_REF` | Channel A comparator + input, the self-tracking reference |
| `TP4` | `BIT_A` | Channel A raw comparator output |
| `TP5` | `BIT_B` | Channel B raw comparator output |
| `TP6` | `+18V` | The avalanche rail |
| `TP7` | `+5VA` | The filtered analogue supply |
| `TP8`, `TP9` | `GND` | Ground |
| `TP10` | `N_AV2` | **Channel B** avalanche node — `D2`'s cathode |
| `TP11` | `N_CMP2` | **Channel B** comparator − input, after the AC coupling |
| `TP12` | `N_REF2` | **Channel B** comparator + input, its tracking reference |
| `TP14` | `UART0_RX` | Console receive (module pad 30) |
| `TP15` | `UART0_TX` | Console transmit (module pad 31) |

Source: the board itself — the `Reference` fields of `schematics/qreg.kicad_pcb`,
cross-checked against `schematics/qreg.net`. `TP10`–`TP12` and `TP14`/`TP15` are
placed by `schematics/add_prefab_pads.py`, not by `gen_qreg_sch.py`, which is
why reading the schematic generator alone undercounts them.

**This section said "nine" and listed `TP1`–`TP9` until 2026-08-29**, and it
was wrong in the way that costs bench time: it told you channel B had no pads
when it has three, and §9.4 was written around a channel B that could not be
localised when it can. (The rail fallbacks below are unaffected — `C49`, `R64`
and the rest really do have no pads.) `README.md`'s "Nine test points bring out
every stage" and `docs/QREG-2000-USB.md`'s "the nine test points" carried the
same count and are corrected too.

**`TP2` and `TP3` are no longer on the north edge.** They moved next to their own
nodes. Any older instruction that says "the probe row along the top" is stale
(`docs/VALIDATION.md`, final section).

**Channel B is now fully instrumented.** `N_AV2`, `N_CMP2` and `N_REF2` were bare
nets and are not any more — `TP10`, `TP11` and `TP12` bring out exactly the three
nodes channel A had and channel B did not, which is the symmetry repair
`docs/CHANNEL-SYMMETRY.md` describes. If channel B is dead you can localise it
the same way you localise channel A: `TP10` for the avalanche node, `TP11`/`TP12`
for the comparator's two inputs, `TP5` for its output. The old warning here —
that a dead channel B could be seen at `TP5` and nowhere else
(`docs/PRE-FAB-REVIEW.md` §5.2, §5.3) — no longer applies to this board.

For the rails with no test point, probe here instead:

- `+3V3` — `C21` or `C17`, the module's decoupling
- `VSYS` — `U4` pin 1 or 3 (both are `VSYS`)
- `VBUS_SW` — `C49`, or `Q1` pin 1
- `VBUS` — `C15`, or `J2`
- `N_EFUSE_ILM` — across `R64` (§6.3)

---

## 5. The rail checks, in order

Do these in the order given. Each one is the supply for the next.

### 5.1 `VBUS` — at `J2` or `C15`

**Expect ≈ 5 V.** `J2` is a USB-C receptacle wired as a plain Rd-only sink with
no PD controller, so the source offers 5 V and nothing negotiates
(`docs/EU-COMPLIANCE.md` §4.7.10). The repository states no tolerance for this
rail; USB's own is ±5 %.

### 5.2 `VBUS_SW` — at `C49` or `Q1` pin 1

**This is the new node**, downstream of `U12`, the TPS259531 eFuse. Everything
that draws power on this board is behind it.

- **Expect very slightly below `VBUS`.** The eFuse is a pass FET. **The
  repository does not give its on-resistance**, so no drop figure is stated
  here — measure the difference and record it as your first-article number.
- **Expect 0 V if `VBUS` is below about 4.0 V** — that is the EN/UVLO divider
  doing its job (§3.1).
- **Never expect above 5.7 V.** The `x3` option clamps its own output at
  `V_CLAMP` ≤ 5.7 V whatever the input does, within 5 µs, up to a 20 V input.
  That clamp is the only over-voltage protection this board has; `U4` and `U11`
  downstream are both 6.0 V absolute-maximum parts, so the margin in a clamp
  event is **0.3 V**. `docs/EU-COMPLIANCE.md` §4.7.9(e) and
  `docs/PCB-REVIEW-2026-08-29-ADVERSARIAL.md` §5 item 7.

**If `VBUS_SW` is 0 V while `VBUS` is 5 V:** the eFuse is off or faulted. Check
`R65`/`R67` (the EN divider) and `R64` (the current-limit resistor) for a solder
defect; an **open** `R64` gives a current limit of 0 A, which is the safe
failure and looks exactly like a dead board (TI's single-point-failure
characterisation, quoted in `docs/EU-COMPLIANCE.md` §4.7.9(c)).

### 5.3 `VSYS` — at `U4` pin 1 or 3

**Expect roughly a Schottky drop below `VBUS_SW`.** `VSYS` is the system rail,
fed from `VBUS_SW` through the power path. **The repository gives no `VSYS`
figure and no forward-drop figure at this current**, so nothing more precise is
stated here. What it does say is that `U4` (a TLV75533P 3.3 V LDO) and `U11` (an
LM2775 charge pump) both sit on `VSYS` "one Schottky drop below `VBUS`"
(`docs/EU-COMPLIANCE.md` §4.7.9(e)).

### 5.4 `+3V3` — at `C21` or `C17`

**Expect 3.3 V.** `U4` is a TLV75533P, a fixed 3.3 V low-dropout regulator
(`schematics/gen_qreg_sch.py`, `U4` entry). This is the MCU's supply. If it is
absent, nothing else in this document will work.

### 5.5 `+5VA` — at `TP7`, ground on `TP8` or `TP9`

**Expect a little under 5 V — roughly 4.85 to 4.95 V.**

The chain is: `U11` (LM2775, a fixed 5 V switched-capacitor doubler) produces
`+5V0_UI`, which passes through `R66` (47 Ω) and `FB1` (a ferrite bead) into
`C2`, giving `+5VA`. That RC is a 2 MHz filter and it is there **instead of** a
second regulator. The stated cost is **56 mV of rail at 1.2 mA**
(`schematics/gen_qreg_sch.py`, `+5VA` comment); `production/README.md` §5.1
gives the range across load as **47–150 mV**.

**`+5VA` will read 0 V unless firmware has enabled `U11`.** The LM2775's enable
pin is net `UI_PUMP_EN`, which is module pin 27 = **IO21**
(`schematics/gen_qreg_sch.py`, `U11` pin 5 and `U1` pin 27). Nothing pulls it
up. **This is the single most confusing thing about bringing this board up on
rev A firmware — read §8 before concluding the rail is broken.**

`+5VA` is also the supply for `U2`, the LM393 dual comparator that turns the
noise into bits, and the comparator's own supply noise is its decision
threshold. If this rail is wrong, every entropy result downstream is wrong.

### 5.6 `+18V`, the avalanche rail — at `TP6`, ground on `TP8`

**Expect 19.87 V, not 18 V.** The net is *named* `+18V` and it is a leftover
name: on rev B the rail is made by a **7-stage Dickson charge pump** — eight
1N4148W diodes and seven 68 pF C0G capacitors, clocked by the MCU — and it
settles at **19.87 V**. The derivation is in `schematics/gen_qreg_sch.py`:
open-circuit 8 × (3.3 − 0.5) = 22.4 V, less 159 kΩ of Dickson output impedance
into the load. The README's board section says the same: "18 V on rev A, 19.87 V
on rev B".

**Expect 0 V until firmware clocks the pump.** There is no enable pin and no
hardware default. The pump runs only while the MCU's MCPWM peripheral is driving
`PUMP_A` (IO7) and `PUMP_B` (IO14) at `RC_FAST_CLK ÷ 27` = **648.15 kHz**;
stopping that output is the pump's only off switch. `docs/REVB-INTERFACE.md`
requirements **F3** and **F4**. **No firmware in this repository does this
today** — see §8.

The rail's only DC load is `R2` and `R14` in parallel, about 16 µA, so it will
also take a moment to come up and a long time to decay through `C1`.

⚠ **19.87 V is the highest voltage on this board.** It is not dangerous to you,
but it will destroy 6 V parts if you slip with a probe. `TP6` is a 1.5 mm pad
with `TP8` (ground) nearby; `TP2` and `TP3` sit between `TP1` and `TP6` on the
rev A layout and the same care applies here — do not bridge them.

---

## 6. The two first-article measurements

**These two are the reason bring-up exists as a step at all.** The design-test
suite prints both as `BRING-UP 1` and `BRING-UP 2` notes on every single run
(`schematics/test_thresholds.py`, `bringup_notes()`), because they are numbers
the repository **cannot derive** and has therefore refused to invent.

Both need the pump running, so both wait until §8 is resolved.

### 6.1 `TP1` — the zener voltage at its real bias

**What to do: take two readings, not one.**

1. Multimeter from **`TP1` to `TP8`** (ground). Record it.
2. Multimeter from **`TP6`** (`+18V`) **to `TP1`**. Record it.

**The true zener voltage is bracketed between the two, and the width of the
bracket tells you the diode's dynamic resistance directly.**

**Why two readings.** `D1` is an MMSZ5240B, a 10 V zener, and it is the noise
source. It is specified at `I_ZT` = 20 mA and it is biased here at about 8 µA —
**2500× lower** — where nothing on file gives its voltage. `TP1` sits on a node
fed through `R2`, 1.24 MΩ, so a 10 MΩ meter across it steals roughly 0.8 µA,
about **13 % of the bias current**, and pulls the node down. Reading 2 puts the
same 10 MΩ across `R2` instead, which pushes the bias *up*. One reading on its
own is simply wrong by an amount you cannot predict, because the diode is far
below its knee where its dynamic resistance is large. Source:
`docs/PRE-FAB-REVIEW.md` §5.1, which is also where the "both ends of `R2` are
exposed, so this costs nothing" observation comes from.

**What the bias current is.** `schematics/gen_qreg_sch.py` derives **7.96 µA per
chain** by solving the loop with the zener at 10 V, and says `R2` was changed
from 1 MΩ to 1.24 MΩ specifically to land back on the bench-validated bias when
the rail moved from 18 V to 19.87 V. `test_thresholds.py` says "~8 µA".
`docs/PRE-FAB-REVIEW.md` §5.1 says "a ~6 µA bias". **[OPEN]** — the repo carries
both figures. Your two readings settle it: `(TP6 − TP1) / 1.24 MΩ` is the actual
bias current, and that is worth writing down as its own result.

**What this unblocks.** The entire front-end bias derivation rests on this
voltage. The suite states the sensitivity: **dI/dV_Z = −0.81 µA/V, so a 1.5 V
error in the assumed zener voltage is a 19 % bias error** — and the 2026-08-22
bench experiment showed entropy moving from 0.59 to 0.84 bits on bias current
alone (`docs/VALIDATION.md`, "The charge pump landed"). This is not a formality.

**Where to stop.** If `TP1` reads near 0 V, or near the full rail, the zener is
not conducting or is shorted — go to §9.4 before doing anything else.

*(For scale only: a rev A bench rework note expected ~9.5 V at `TP1`, but that
was rev A, a different rail, and a 4.7 MΩ bias resistor —
`docs/rework-bias-resistor.md`. Do not treat it as a target.)*

### 6.2 `TP2` — the signal amplitude

**What to do: measure the RMS signal at `TP2` on a scope**, ground on `TP9`
(10.6 mm away — use a spring ground on a nearby ground via if you have one).

**What to expect: the repository does not say.** There is no expected amplitude
on file — that is precisely why this measurement is needed. Record what you get.

**The probe does perturb it, slightly and predictably.** `N_CMP` is biased by
`R10` ∥ `R11` = 50 kΩ, but at signal frequencies `C6` (100 nF) is a short back
to the collector node, so the AC source impedance is `R7` ∥ 50 kΩ ≈ **4.6 kΩ**.
A standard ×10 probe's 10 pF adds to the 22 pF of `C5` that sets the collector
pole, moving it from about **1.4 MHz to about 1.0 MHz**. So you read the fastest
edges a little low; the amplitude measurement itself is sound. Use a
low-capacitance probe if you have one and note the correction if you do not.
Source: `docs/PRE-FAB-REVIEW.md` §5.1.

**What this unblocks.** A bias figure that was **withdrawn from the repository
for lack of exactly this reading**. `U2` is an LM393 comparator with a ±5 mV
input offset specification, and the raw-bit bias sensitivity to that offset is
**0.399 per sigma per volt** — a closed form, no simulation. One RMS reading at
`TP2` gives you sigma, and sigma converts the LM393's offset spec into an actual
bias number. Until this reading exists, **that sensitivity is UNKNOWN and must
not be quoted** (`schematics/test_thresholds.py`, `BRING-UP 2`; the withdrawal
itself is in `docs/DESIGN-TESTS-REVIEW.md`).

**`TP2` cannot tell you everything.** It sits *after* the AC coupling, so it
shows you the signal but not `Q2`'s DC operating point. If `Q2` is saturated or
cut off, `TP2` is silent and you cannot tell which from this pad alone
(`docs/PRE-FAB-REVIEW.md` §5.3).

### 6.3 The eFuse acceptance measurement, at `N_EFUSE_ILM`

**This is the acceptance criterion for the whole USB limiter block**, and it is
stated as such: the part and every figure quoted for it come from TI's
datasheet, but "it has NOT been prototyped, and the current limit has NOT been
measured — the first-article measurement is the acceptance criterion"
(`docs/EU-COMPLIANCE.md` §4.7.9(b) and (e)).

**Where to probe.** As this was written there is **no test pad on
`N_EFUSE_ILM`** — it was recommended as the highest-value single pad on the
board and did not land (`docs/PCB-REVIEW-2026-08-29-ADVERSARIAL.md` §7 item 4).
**There is no `TP13`.** The board carries `TP1`–`TP12`, `TP14`, `TP15`, and the
five pads that were added are `TP10`/`TP11`/`TP12` (channel B) and
`TP14`/`TP15` (UART0) — the ILM pad was proposed alongside them and was the one
that did not make it. Measure **across `R64`** instead, the 1.78 kΩ 0603 beside
`U12`.

*(This paragraph said the pad list was "confirmed against `schematics/qreg.net`,
which has `TP1`–`TP9` only" until 2026-08-29. `qreg.net` has all fourteen; §4
now reads them off the board.)*

**What it tells you.** The ILM pin is a **current monitor as well as the
limit-setting pin**: the review gives its gain as **276 µA/A**. Measuring the
voltage across `R64` therefore gives you the board's total `VBUS` current, live,
forever — **0.276 mA/A × 1780 Ω ≈ 0.491 V per amp**, so 100 mA of draw is about
49 mV. **[The 276 µA/A figure is taken from
`docs/PCB-REVIEW-2026-08-29-ADVERSARIAL.md` §7; the arithmetic above is done
here. Neither has been checked against TI SLVSE57C directly — do that before
relying on it.]** A 10 MΩ meter across 1.78 kΩ perturbs the setting by about
0.02 %, so this measurement is safe to take.

**Two things to record:**

1. **The current limit itself.** Load the `VBUS` input until the eFuse limits,
   and record where. Expected: **1.09 / 1.17 / 1.24 A** min/typ/max, from TI
   SLVSE57C tabulated at `R_ILM` = 1.78 kΩ exactly — not interpolated off an
   equation (`schematics/test_thresholds.py`, `TPS2595_ILIM`).
2. **The board's real sustained `VBUS` draw**, at the worst case you can create:
   radio transmitting, all five pips lit, a cell charging.

**The decision this drives.** `docs/EU-COMPLIANCE.md` §4.7.9(b): *"If
first-article measurement shows sustained draw above 0.9 A, `R_ILM` → 1.50 kΩ
(≈1.38 A typ, 8.5 W) is a single 0603 value change with no layout impact. That
measurement is the acceptance criterion; write it into bring-up."* This section
is that writing-down. Below 0.9 A, `R64` stays at 1.78 kΩ.

⚠ **[OPEN] — the two documents disagree about the fallback.**
`schematics/test_thresholds.py` asserts `THR-EFUSE-RILM-TABULATED`: `R64` must
be one of TI's three tabulated points, **487 Ω / 1780 Ω / 4420 Ω**, because
off-table the limit comes from an equation with worse tolerance. **1.50 kΩ is
not one of them**, so making the §4.7.9(b) change as written would fail the
design-test suite. Resolve that before acting on it — do not just change the
resistor.

---

## 7. Fitting `SW3`, after the wash

**Order of operations: assemble → wash → fit `SW3` → solder `SW3`.**

`SW3` is the Kailh Choc v1 keyswitch under the face cap. It is fitted last, and
the reason is a direct conflict between two requirements that are both real:

- **The board must be washed.** The analogue front end has 1 MΩ-class
  impedances. An 8 V drop across a 100 MΩ residue film is 80 nA — **about 4 % of
  the bias current** on a node biased at a few microamps. `production/README.md`
  §5 specifies "post-assembly clean, not no-clean-and-leave" for exactly this.
- **The switch must not be washed.** Kailh's datasheet, §4, precaution 1:
  *"After switches were soldered, please be careful not to clean switches with
  solvent."* Solvent and flux in an open keyswitch mechanism is a
  contact-resistance problem and, worse, a **feel** problem — and the feel of
  that button is what the whole enclosure was rebuilt around.

Soldering it after the wash satisfies both, at no cost, because a consigned,
hand-placed, through-hole part is naturally the last operation anyway. Source:
[`docs/SW3-SOURCING.md`](SW3-SOURCING.md) §4.

**If Eurocircuits selective-soldered it for you**, confirm on the order
acknowledgement that they sequenced it after the clean. If they could not, they
were asked to leave it unpopulated for you to fit. Kailh publish a wave/dip
profile for this part — 260 ± 5 °C, ≤ 5 s immersion, ≤ 110 °C preheat — so
machine soldering is sanctioned, not a concession.

**Then, and only then, the enclosure.** Case assembly is
[`enclosure/README.md`](../enclosure/README.md) §4. Note §2.4: no screw at `H4`.

---

## 8. Firmware — read this before you flash

### 8.1 What there is

Two firmwares, both validated on **rev A** hardware:

- `firmware/kybos_qreg/` — the Arduino sketch, and **the firmware of record**.
  Build and flash with `just flash`.
- `firmware/kybos_qreg_idf/` — a native ESP-IDF port, built in a pinned
  container. `just idf-build`, `just idf-flash`. Validated on rev A on
  2026-08-22, entropy only. See [`docs/FIRMWARE-IDF.md`](FIRMWARE-IDF.md).

To flash, from `docs/FIRMWARE-IDF.md` §1:

```sh
uv run --with esptool python -m esptool --chip esp32c6 -p "$(just port)" erase_flash
just idf-flash reva
```

If esptool cannot reset the board into its loader, hold `BOOT` (`SW2`) while
plugging in. Then `just status` for the status JSON and `just watch` for the
live monitor.

### 8.2 ⚠ There is no rev B build profile

**`just idf-flash reva` is the only option, and `reva` is the wrong profile for
this board.** The Justfile accepts exactly three profiles — `reva`, `bench`,
`benchpins` — and rejects anything else (`Justfile`, `build` and `idf-build`
recipes). The README says the same in its own words: "Its build profiles are
still rev A only."

**Flag this as a blocker to resolve, not a quirk to work around.** Here is
exactly what the rev A profile does on a rev B board, derived by comparing
`firmware/kybos_qreg_idf/main/kybos_pins.h` against the pin assignments in
`schematics/gen_qreg_sch.py`:

| Pin | Rev A firmware uses it as | Rev B board wires it to | Consequence |
|---|---|---|---|
| **IO21** | `LED_SE_PIN`, the white SE pip, active-low | **`UI_PUMP_EN`** — the LM2775's enable pin | At boot the pin is driven **high**, which enables `U11` and the rail comes up. **The moment firmware lights that pip, IO21 goes low and `+5VA` collapses**, taking the comparators with it. An intermittent, baffling failure |
| **IO19** | `LED_ROLL1_PIN`, driven by LEDC PWM | **`I2C_SDA`** to `U10` | The pip driver fights the I²C bus |
| **IO20** | `LED_NW_PIN`, driven by LEDC PWM | **`I2C_SCL`** to `U10` | Same |
| **IO18** | `LED_ROLL0_PIN` | **`PIEZO_B`** | The buzzer gets driven as a pip |
| **IO3** | `HV_EN_PIN`, driven high for the rev A TPS61040 boost | free on rev B (the boost is deleted) | Harmless, but it does nothing |
| **IO7, IO14** | not driven | **`PUMP_A`, `PUMP_B`** — the charge pump clock | **The `+18V` rail never comes up.** No pump clock, no avalanche rail, no noise, no entropy |
| IO0, IO1 | `BIT_PIN_A`, `BIT_PIN_B` | `BIT_A`, `BIT_B` | ✅ correct |
| IO2, IO6, IO22, IO23 | button, `VBAT` ADC, charge senses | same | ✅ correct |

**So on rev A firmware, expect: no `+18V`, therefore no bits, and an analogue
rail that switches itself off when a pip lights.** That is not five broken
boards. It is the wrong firmware.

**What a rev B profile has to add** — all of it already specified, none of it
written, in `docs/REVB-INTERFACE.md` §"firmware requirements":

- **F3** — clock the pump from MCPWM as a complementary pair at
  `RC_FAST_CLK ÷ 27` = 648.15 kHz, and never from a crystal-derived clock.
- **F2** — set IO7 and IO14 to the **weakest** GPIO drive strength (5 mA). This
  replaces two series damping resistors that were deleted from the schematic;
  5 mA into the 272 pF a phase presents gives a ~180 ns edge, 12 % of the
  1.54 µs period.
- **F4** — stopping the MCPWM output is the pump's only off. There is no enable
  pin.
- **F1** — ramp the PCA9955B's per-channel current DAC over ≥ 10 ms on every pip
  change, never step it.
- **F5, F7** — pips and piezo must be silent-capable during acquisition.
- **F6** — discard the first battery-voltage ADC reading after any rail change,
  or wait ≥ 250 ms.
- Drive the pips over I²C through `U10` rather than as GPIOs, and hold
  `UI_PUMP_EN` (IO21) high whenever the analogue rail is needed.

### 8.3 The console trap

**The only console on this board is USB-CDC.** Module pins 30 and 31 (`RXD0`
and `TXD0`) are **completely unrouted** as this was written — verified against
`schematics/qreg.net`, where both appear as `unconnected-(U1-...)`. Two UART
test pads were the review's Tier 1 recommendation *because* the failure where
you need a UART is exactly the failure where USB does not enumerate
(`docs/PCB-REVIEW-2026-08-29-ADVERSARIAL.md` §7 item 2). **Check whether those
pads landed on your boards** — if they did, find them before you need them.

---

## 9. What if…

### 9.1 The board draws too much

**Stop immediately.** Do not press on.

1. Disconnect and look for a bridge — §2.5, and `R64` to ground first.
2. **Is `VBUS_SW` up?** If the eFuse is limiting, the fault is downstream and
   the eFuse is doing its job. If `VBUS_SW` is at `VBUS` and the current is
   still high, the fault is between the eFuse and the loads.
3. Feel for heat. `U11` and `U12` first — their exposed pads carry a via with an
   open barrel (§2.2) and a partly-shorted joint there is plausible.
4. If the limit is right at 1.1–1.2 A, that is the eFuse's own limit and
   something downstream is genuinely shorted. If it is at 3 A, suspect `R64`
   shorted to ground — that raises the part to its circuit-breaker threshold
   (`docs/EU-COMPLIANCE.md` §4.7.9(c)).

### 9.2 No USB enumeration

1. **Is `+3V3` present?** (§5.4.) If not, this is a power problem, not a USB
   problem.
2. **Hold `BOOT` (`SW2`) while plugging in.** If it enumerates as a download
   device, the hardware is fine and the firmware is not running.
3. **Check `U7`** — the ESD array — and specifically **pad 2, its only ground
   pin**, which is the via-in-pad from §2.2. A missing ground there is a known,
   already-fixed-once defect on this design.
4. **Check the `U1` edge pads** (§2.3). `USB_DM` and `USB_DP` are module pins
   17 and 18 (IO12/IO13).
5. **The `USB_DM_C` net has a dangling autorouter via**, i.e. an unnecessary
   stub on a data line. Harmless at Full Speed, per
   `docs/PCB-REVIEW-2026-08-29-ADVERSARIAL.md` §5 item 5 — but if you are
   already suspecting USB, know it is there.
6. **You have no serial console to fall back on** (§8.3). This is the failure
   the UART pads exist for.

### 9.3 A rail is missing

Work **upstream**, in the §5 order, and stop at the first rail that is right —
the fault is between that one and the next.

| Missing | Look at |
|---|---|
| `VBUS_SW` | `U12` solder, `R64` (open = 0 A limit, a silent dead board), the `R65`/`R67` EN divider, `VBUS` below 4.0 V |
| `VSYS` | The power path — `Q1` and the system diode |
| `+3V3` | `U4` (TLV75533P) and its joints |
| `+5VA` | **First: is `UI_PUMP_EN` (IO21) high?** (§5.5, §8.2.) Then `U11`, its exposed-pad ground, `R66`, `FB1` |
| `+18V` | **First: is the pump being clocked at all?** (§5.6, §8.2.) There is no test point on `PUMP_A`, so probe `U1` pin 16 or the ladder's first capacitor. Then the 1N4148W chain `D6`–`D13`, and `FB2` feeding `+3V3P` |

### 9.4 One channel is dead

You will see it at `TP4` (`BIT_A`) or `TP5` (`BIT_B`) — one of them stuck.

**If channel A is dead**, you can localise it: `TP1` (avalanche node), `TP2`
(comparator −), `TP3` (comparator +).

**If channel B is dead, localise it the same way**: `TP10` (avalanche node),
`TP11` (comparator −), `TP12` (comparator +). Those three pads landed with the
channel-symmetry repair (`docs/CHANNEL-SYMMETRY.md`), and they are deliberately
the same three nodes channel A exposes, so the two channels are probed
identically.

*(This paragraph said "**If channel B is dead, you cannot**" and sent you to
`D2`, `R14`, `Q3` and `U2`'s second comparator until 2026-08-29. That was true
before `TP10`–`TP12` landed and stopped being true when they did. The
asymmetry it described — three exposed pads on channel A and none on B, itself
a systematic difference between two channels that are supposed to be
statistically equivalent — is the thing the repair removed;
`docs/PRE-FAB-REVIEW.md` §5.2–5.3 records the original gap.)*

**Do not conclude "dead channel" until `+5VA` and `+18V` have been confirmed
present** — both channels share both rails, but a marginal rail will take out
the weaker channel first.

### 9.5 The pips are wrong

The pips are **not** driven as GPIOs on rev B. They run from `U10`, a PCA9955B
constant-current LED driver, over I²C on IO19 (`SDA`) and IO20 (`SCL`), with
per-channel current set by `R54` = 3.0 kΩ.

1. **Are you running rev A firmware?** Then this is expected — §8.2. IO19 and
   IO20 are being driven as PWM LED pins and are fighting the I²C bus.
2. **Does `U10` answer on I²C?** It is the only device on the bus, so if it does
   not answer the MCU will tell you; there is no value in a bus test point
   (`docs/PRE-FAB-REVIEW.md` §5.3).
3. **Is `+5V0_UI` up?** The pips run from the LM2775's 5 V rail, not from 3.3 V.
   Same enable-pin question as §5.5.
4. **Wrong colours, right pips** is a firmware mapping question, not a hardware
   one — the pip-to-LED colour mapping was corrected in a recent commit.

### 9.6 The board reboots in a loop on battery

Not a firmware fault, most likely. If the cell protector `U9` trips on
discharge over-current, the DQ variant releases on load disconnection — and this
board's load is permanently attached. So the board loses power, current falls to
zero, and it releases: **an over-current event presents as a reboot loop, not a
clean shutdown**. Worth knowing before someone debugs it as software.
`docs/VALIDATION.md`, "Peak cell current vs the protector's trip".

That section also flags the underlying margin as **thin and unmeasured**: the
worst-case discharge trip is 0.703 A against an *estimated* 465–500 mA peak,
which is 1.4–1.5×. Measuring true peak cell current with a current probe in
series with the cell is on the list there — it is a `VALIDATION.md` task, not a
bring-up one, but this is the symptom that would make it urgent.

---

## 10. Then hand off

When §5 and §6 pass and the board is running rev B firmware, bring-up is done.
What comes next is a different activity and is documented elsewhere — **do not
run it from here**:

- **[`docs/VALIDATION.md`](VALIDATION.md)** — the measurement record and the
  entropy work: the NIST SP 800-22 battery over USB and BLE, the pre-XOR
  per-channel common-mode check, the sample-rate sweep. Its final section,
  *"What rev B invalidates"*, is the list of what must be re-run on this new
  silicon, and it is the right starting point for a first rev B board.
- **[`docs/HEALTH-TESTS.md`](HEALTH-TESTS.md)** — the on-line health-test
  specification. **No code has been written for it yet.**
- **[`enclosure/README.md`](../enclosure/README.md) §4** — case assembly, after
  `SW3` is fitted (§7).

---

## 11. What this document could not ground

Listed so nobody mistakes silence for confidence.

1. **No expected idle current, on any revision.** The 150 mA bench-supply limit
   in §3.1 is a judgement call made here, reasoned from the derived worst case.
2. **No `VSYS` figure and no forward-drop figure** for the power-path diode at
   this current, so §5.3 gives a shape and not a number.
3. **No on-resistance figure for `U12`**, so §5.2 cannot say how far below
   `VBUS` to expect `VBUS_SW`.
4. **No expected `TP2` amplitude.** That is the whole point of the measurement.
5. **No expected `TP1` voltage.** Also the point — and the repo carries **two
   different bias currents**, 7.96 µA (`gen_qreg_sch.py`) and ~6 µA
   (`PRE-FAB-REVIEW.md` §5.1). **[OPEN]**
6. **The `R64` fallback contradiction** in §6.3: `EU-COMPLIANCE.md` §4.7.9(b)
   proposes 1.50 kΩ; `test_thresholds.py` requires one of TI's three tabulated
   values. **[OPEN]**
7. **`test_thresholds.py`'s `THR-LOGIC-*` messages name GPIO12 and GPIO13** for
   `BIT_A`/`BIT_B`. Those are the **module pin numbers** (12 and 13), and the
   GPIOs are **IO0 and IO1** — `schematics/gen_qreg_sch.py` line 768 and
   `firmware/kybos_qreg_idf/main/kybos_pins.h` both say so. The assertion itself
   is right; only its message is mislabelled. **[OPEN — a one-line fix in the
   test.]**
8. **The 276 µA/A ILM monitor gain** in §6.3 comes from a review, not from TI
   SLVSE57C read directly.
9. **Board state is moving.** Test pads on `N_EFUSE_ILM`, `VBUS_SW`, `+3V3` and
   `VSYS`, UART pads on module pins 30/31, and the `NO SCREW` legend at `H4` were
   all open recommendations when this was written and may have landed since.
   Check the boards in your hand.
