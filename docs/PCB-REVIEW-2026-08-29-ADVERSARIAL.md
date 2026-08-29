# Adversarial pre-fab review — `qreg.kicad_pcb`, branch `keycap-tight`

**Date:** 2026-08-29 · **Scope:** the `66d3f4d` VBUS eFuse block, the `A1′`/`A4`/`FID3`
moves, the `U7` ground fix, and everything a soldering iron finds that DRC cannot.
**Method:** cold. Every number below was re-derived from the primary datasheet or
measured out of the board file. Nothing was taken from a previous report.

---

## 1. Verdict, in plain language

**Yes — this board is safe to order, now that one defect is fixed.**

I found **one thing that would have stopped the order**, and it was invisible to
every gate in the repo. It is fixed, in this commit, and described in §2.

Nothing else I found rises to "do not order". The eFuse block is correct: the net
split is right and complete, `Q1`'s gate move genuinely fixes the failure it was
meant to fix, `R27` leaves the gate floating in no state I can construct, and
`R64`/`R65`/`R67` all check out against TI's own tables rather than against the
equation. The `SW3`/`H4` exception is geometrically sound and I would keep it —
with one cheap addition (§6).

The things I would *regret* are not faults, they are **omissions**: this board has
no test point on any power rail, no pad on the serial console, and no connection to
the eFuse's own fault output. Every one of those is free today and needs a new
board tomorrow. §7 argues for them.

---

## 2. THE BLOCKER — found, and fixed in this commit

> ### Two `VBUS_SW` vias were 0.018 mm apart. The drill would have broken through.

`add_vbus_efuse.py` placed a new via at **(104.600, 58.250)** to carry `Q1`'s gate
down to `B.Cu`. There was already an autorouter via at **(104.816, 58.0161)**.

- centre-to-centre **0.3184 mm**, both drills **0.30 mm**
- **laminate between the two holes: 0.0184 mm**
- the board's own declared `min_hole_to_hole` is **0.25 mm** — this is 13× inside it

Two 0.3 mm holes at 0.318 mm pitch cannot be drilled as two holes. The bit breaks
into the open neighbour, deflects, and you get a torn or unplated barrel — or a
DFM query from Eurocircuits that stalls the order.

**Why nothing caught it — and this is the ninth instance of the project's own
failure mode.** The two vias are *on the same net*. Every clearance test on this
board is net-scoped and is therefore **correctly satisfied at zero separation** —
including `add_vbus_efuse.py`'s own "exact geometry, layer-aware" free-space test,
which is the check that was supposed to make hand-verification unnecessary.
Hole-to-hole is the one constraint that is **not** net-scoped, and KiCad 10 files
it as a **warning**. `just pcb-verify` counts errors. So:

```
just pcb-verify  ->  BAR GREEN          (with the defect on the board)
kicad-cli drc --severity-error  ->  17  (the documented shape, defect invisible)
kicad-cli drc --severity-warning ->  hole_to_hole: actual 0.0184 mm
```

**A gate that reads only errors cannot see a defect the fab will reject.**

### The fix

`schematics/fix_vbus_sw_hole_pair.py`. It deletes the new via and the two `F.Cu`
stubs that reached it — both stubs lie *inside* the surviving via's own 0.6 mm land
and carry nothing — and walks the `B.Cu` run onto the surviving via instead. The
replacement copper (a 0.234 mm link at x = 104.816) lies entirely within the union
of the two vias' existing lands, so **no clearance anywhere on the board can get
worse**, which is why this needed no re-route.

**Fault-injected before it was trusted**, three ways — a `DROP` coordinate matching
nothing, a `RUN` matching nothing, a stub matching nothing. All three **refused with
exit 2 and left the board byte-identical** (md5 confirmed). The script refuses
unless every one of its four targets matches exactly; a half-applied edit here
would have left `VBUS_SW` broken.

### Result, asserted rather than compared

| | before | after |
|---|---|---|
| `hole_to_hole` warnings | **1** | **0** |
| every other DRC violation, by type and count | — | **identical** |
| my own independent 188-hole sweep, pairs under 0.25 mm | 1 | **0** |
| `VBUS` pad set | 11 pads | **identical** |
| `VBUS_SW` pad set | 7 pads | **identical** |
| track+via count | 1138 | 1136 |

`just pcb-verify` **BAR GREEN**; `just fab` at its documented **exit 2**; ERC **0**;
netclasses survived the `SaveBoard` and `restore_qreg_pro.py --check` passes.

### Recommended follow-up (not done here)

Set `"hole_to_hole": "error"` in `qreg.kicad_pro`'s `rule_severities`. It is
`"warning"` because that is what KiCad 10 wrote when it opened the project
(`9a60914`), not because anyone decided it. As a warning it is outside the bar,
and this defect proves the bar has a blind spot exactly the width of that setting.
I have left it alone because changing DRC severities is a decision about the gate,
not about the board, and the parallel manufacturability reviewer may be in the same
file.

---

## 3. The VBUS limiter — verified line by line

### 3.1 The part is the right variant

`TPS259531DSGR`, SLVSE57C (SHA-256 `c640231b…6bb2c1`, matches the hash in
EU-COMPLIANCE §4.7.9 — I re-computed it). **Device Comparison Table, row 6:**
5.7 V clamp / **auto-retry** / **active-high** enable / no QOD. ✔

This mattered more than it looks. The same datasheet documents a **`TPS2595x3`
variant whose pin 2 is `EN/OVLO` and is ACTIVE LOW** — on that part the same
divider would hold the eFuse *off* at normal USB voltage and *on* during an
over-voltage, i.e. exactly inverted. Our part is `x1`. Pin map checked against the
`TPS2595x0/1` package drawing and it matches `gen_qreg_sch.py` pin for pin:
1 dVdt (NC), 2 EN/UVLO, 3+4 IN, 5 OUT, 6 FLT (NC), 7 ILM, 8 GND, PAD GND. ✔

### 3.2 The net split is correct AND complete

I enumerated every pad on `VBUS` before `66d3f4d` and every pad on `VBUS` ∪
`VBUS_SW` after. **Nothing was lost; six pads were added, all of them the new
parts.**

| upstream (`VBUS`, unprotected) | why it belongs there |
|---|---|
| `J2.A4/A9/B4/B9` | the source |
| `C15` 10 µF | a USB sink's bulk belongs at the connector (and the ≤10 µF inrush rule applies to the port, not to the fuse) |
| `U7.5`, **`U8.5`** | **both** USBLC6 arrays' VBUS rails |
| `C48` 100 nF | the eFuse's own IN bypass — must be at the IN pin |
| `R65` | the UVLO divider must sense the *raw* input |
| `U12.3/4` | IN |

| downstream (`VBUS_SW`, protected) | |
|---|---|
| `U3.1/2` charger, `D3.2` → VSYS, `Q1.1` gate, `R27.1`, `C49.1`, `U12.5` | |

**The author's reasoning — "an ESD clamp behind a series switch protects nothing" —
holds, and I want to be specific about why, because the reasoning is better than
the slogan.** In the USBLC6-2SC6 the VBUS pin is not a bystander: it is the rail the
D+/D− steering diodes dump surge *into*. If it sat downstream of the eFuse, an ESD
strike on a data line would have to drive its return current back through the
eFuse's FET. Keeping pin 5 at the connector on **both** `U7` and `U8` is not merely
"in front of the switch", it keeps the clamp's own return local. ✔

I also checked the two USBLC6 pin assignments against the part's internal
structure (pins 1/6 are one protected line, 3/4 the other): `U7` takes DM in on 1
and out on 6, DP in on 3 and out on 4 — correct pass-through. `U8` puts CC1 on 1
and CC2 on 3 with 4 and 6 declared NC, which is legal because they are internally
the same nodes. ✔

### 3.3 `Q1`'s gate move — it works, in both directions, and here is the timing

`Q1` is a **DMP2045U** (I fetched and content-verified the Diodes datasheet:
P-channel SOT23, −20 V, R_DS(on) 45 mΩ @ V_GS −4.5 V, **V_GSS ±8 V**, V_GS(th)
−0.3…−1.0 V, body-diode I_S 1.2 A). Note the doctrine file still says "Si2301";
the board says DMP2045U and the board is right.

The gate node **is** `VBUS_SW` — there is no series gate resistor — so `R27` is a
DC discharge on that node, not a gate-drive element.

| state | `VBUS_SW` | V_GS | `Q1` | correct? |
|---|---|---|---|---|
| no USB | 0 via `R27` | −V_BAT | **on**, cell runs the system | ✔ |
| eFuse startup (dVdt ramp) | 0 → 5 V, actively driven | rises through 0 | hands over to USB | ✔ |
| USB normal | 5 V | +V_f(D3) ≈ +0.3 V | off | ✔ |
| 5.7 V clamp (12 V charger) | 5.45–5.7 V | +0.3 V | off, USB still runs it | ✔ |
| eFuse current-limiting | sags with the overload | goes negative as it sags | **cell assists the rail** | ✔ emergent, and good |
| thermal-shutdown hiccup (93 ms retry) | chops | chops | power path chatters USB↔cell at ~10 Hz | ✔ survives |
| eFuse trip / UVLO | falls via `R27` | goes negative | **on**, cell takes over | ✔ **this is the fix** |

**The failure the move fixes is real and I confirmed it.** On the raw node, an
eFuse trip collapses `VBUS_SW` (and so `VSYS`) while `VBUS` stays up holding the
p-FET off. The product would have died on its own protection event. On the switched
node it does not. ✔

**V_GS is bounded at 5.7 V by the clamp, against a ±8 V V_GSS.** The eFuse's clamp
therefore also protects `Q1`'s gate oxide. That is an unclaimed benefit and it is
real.

#### The slow brown-out, which the brief asked about specifically

This is the one behaviour worth writing into bring-up.

The eFuse's UVLO (falling) is V_EN 1.03/1.1/1.17 V over a divider ratio of
43.2/143.2 = 0.30168, i.e. **V_BUS ≈ 3.65 V typical (3.38–3.92 V over the
threshold band and 1 % resistors)**. `Q1`'s body diode starts conducting when
`VSYS` < V_BAT − 0.7 V, i.e. at `VBUS_SW` ≈ V_BAT − 0.45 V.

- **Full cell (4.2 V):** the body diode picks up at 3.75 V, *before* the eFuse
  opens at 3.65 V. `VSYS` never falls below **3.5 V**. The 3.3 V LDO holds
  (≈ 80 mV of margin). Clean.
- **Cell at 3.6 V or below:** the eFuse opens **first**, at 3.65 V. `VBUS_SW` then
  decays only through `R27` (10 kΩ) into `C49` (1 µF), τ ≈ 10 ms, and `Q1` does not
  enhance until `VBUS_SW` < `VSYS` − |V_th|. That is **≈ 3 ms** during which `VSYS`
  is clamped by the *body diode* at V_BAT − 0.7 V ≈ **2.9 V**, and `+3V3` follows it
  down through the LDO in dropout to about 2.85 V — **below the ESP32-C6's 3.0 V
  minimum recommended supply**, though above the typical brownout threshold.

So: **on USB unplug or brown-out with a cell below roughly 4.05 V, the 3.3 V rail
dips out of spec for about 3 ms.** Most likely outcome is a glitch or a reset at
unplug; worst case is a corrupted flash write if one is in flight.

**This is not new and the commit made it ~10× better** — with `R27` previously on
raw `VBUS`, `C15`'s 10 µF was in that time constant and the dip lasted ~30 ms.
Stranding `C15` upstream shortened it. But it did not remove it.

**Cheap improvement, BOM-only, no layout impact: `R27` 10 kΩ → 1 kΩ.** τ falls to
~1 ms and the dip to ~0.3 ms. Cost is 5.7 mA of extra draw from `VBUS_SW`, and only
while USB is plugged in. This does not need a new board, so it is not urgent — but
it is the single highest-value value-change on the board and it should be measured
at first article either way.

### 3.4 `R27` — nothing floats

`R27` = 10 kΩ, `VBUS_SW` → GND. Walking every state in the table above, the gate is
either **actively driven by the eFuse's FET** (whenever the eFuse conducts) or
**pulled to GND by `R27`** (whenever it does not). There is no state, including the
dVdt ramp and the clamp event, in which it is high-impedance. ✔

One residual, pre-existing and worth naming: **`R27` is the only discharge path**.
If it were fitted wrong or cracked open, the gate would sit high after unplug and
the product would silently never run on battery. There is no test point on
`VBUS_SW` to catch that at bring-up (§7).

### 3.5 The values

All three re-derived from SLVSE57C directly, not from the repo.

- **`R64` = 1.78 kΩ.** Electrical Characteristics, `ILIMIT` row: at **R_ILM = 1780 Ω**
  TI tabulate **1.09 / 1.17 / 1.24 A**. ✔ Exactly as claimed, and correctly taken
  from the *table* rather than interpolated off Equation 6. 1.78 kΩ is inside the
  recommended `R_ILM` range of 487 Ω–5 kΩ. ✔ Against a derived worst case of
  695.6 mA that is **1.57×**, so it cannot throttle charging + BLE + pips.
- **`R65`/`R67` = 100 k/43.2 k → 0.30168.** Turn-on at V_EN(R) 1.13/1.2/1.27 V gives
  **V_BUS(on) = 3.71 / 3.98 / 4.25 V** once 1 % resistors are included (the repo
  quotes 3.75–4.21, which omits resistor tolerance — the difference is immaterial;
  both sit below USB's 4.75 V minimum and above `U3`'s 3.55 V start). ✔
- **EN at the voltage extremes.** At the 20 V IN absolute maximum, V_EN = **6.03 V**
  against a **7 V absolute maximum** — safe. Worth one caveat the repo does not
  state: TI's *recommended operating* V_EN maximum is **6 V**, so at a 20 V input
  the pin is 0.03 V outside recommended operating (still inside abs-max). At the
  18 V recommended input maximum it is 5.43 V and entirely clean. Not a defect.
- **Can it be held off or oscillate at marginal input?** Typical hysteresis is
  0.1 V at EN = **0.33 V at V_BUS**, which is generous. But **TI specifies no
  *minimum* hysteresis** — the R and F rows are independent min/typ/max columns —
  so a guaranteed-worst-case analysis cannot claim any. The realistic scenario is a
  weak source: the board's worst case is **695 mA from a USB-C port that, with
  `R41`/`R42` Rd-only and no PD controller, is only *obliged* to supply 500 mA**. A
  source that folds back will sag, trip the UVLO, unload, recover, and hiccup at a
  few hundred Hz. **Consequence is benign** — the cell covers the system every
  cycle via the gate move — but the charge LEDs will flicker and charging will be
  erratic. This is a real field behaviour on a weak charger and belongs in the
  manual, not in a redesign.

### 3.6 The routing — one honest correction to the documentation

Track widths on the new copper, all measured:

| run | width | IPC-2221 external @ 35 µm |
|---|---|---|
| `J2` trunk → tap | 0.35 mm | 1.12 A @ ΔT 10 °C |
| **tap → `U12` IN (the whole eFuse feed, ≈11.7 mm)** | **0.25 mm** | **0.88 A @ ΔT 10 °C** |
| `U12` OUT → `C49` → `U3` | 0.25 mm | 0.88 A |
| `D3`/`R27` branch | 0.35 mm | 1.12 A |
| the 0.21 mm neck | 0.21 mm | 0.77 A — **but it is on the `U7` stub, which carries no current** |

**EU-COMPLIANCE §4.7.9(e)(2) says "the limiter's 1.24 A worst case lands inside the
copper's own rating". For the copper that same commit laid, that is not true.** The
0.35 mm figure it quotes is right for the pre-existing trunk; the new feed is
0.25 mm, rated 0.88 A at ΔT 10 °C, which is *below* the eFuse's 1.09 A minimum
limit. At 1.24 A the run sits at **ΔT ≈ 22 °C**.

**This is not a defect.** 22 °C on an 11.7 mm internal run, only ever reached
during a fault that the eFuse is actively regulating and that thermal shutdown
truncates within milliseconds, is fine. But the sentence in the compliance file
should be corrected rather than carried, because the *next* reader will size
something against it.

**Vias:** the whole eFuse path has **one 0.3 mm via in series in each direction**
(IN side at (90.700, 53.850); OUT side at (87.600, 59.750)). A 0.3 mm barrel at
25 µm plating is ≈1.8 A at ΔT 10 °C, so one is adequate for 1.24 A — but there is
no redundancy, and a single voided barrel on the input side takes the product out.
**Doubling those two vias would cost nothing and is the cheapest reliability buy on
the board.**

**Return path:** clean. `In1.Cu` is a solid unbroken GND reference (`audit_plane.py`
re-run: no foreign copper), so every one of these runs has an uninterrupted image
plane directly beneath it. ✔

**Pours:** `just pcb-verify` re-run after my edit — GND continuity **PROVEN**, one
fill region per layer, 0 orphans beyond the two declared. The new copper disturbed
nothing. ✔

**The 16 mm of unprotected VBUS — assessed honestly, and the figure is understated.**
I measured the `J2` → `U12` path: **16.4 mm**. The claim is accurate. But the
*exposure* is not 16 mm of track — the unprotected `VBUS` net is **50.4 mm of
copper spanning a 19 × 13 mm region** (x 82.0–101.2, y 46.4–59.8), because `C15`,
both USBLC6 rails and the divider legitimately live there too. On the three
hazards asked about:

- **ESD** — fully covered. `U7` and `U8` clamp at the connector, which is where the
  strike arrives. Nothing downstream depends on the eFuse for ESD.
- **Over-voltage** — fully covered. The eFuse itself survives 20 V on IN, and the
  16 mm in front of it is just copper.
- **Fault energy** — this is the real residual, and it is honestly stated in the
  file. A short anywhere on that 50 mm is on an unlimited source. It is all
  internal and inaccessible; the plausible causes are an assembly bridge (caught by
  test) or debris. I would accept it. I would **not** accept it if any of that
  copper ran near a mounting hole or the board edge — it does not.

### 3.7 Exposed pad, grounding and thermal

`U12` shares the `Texas_DSG0008A` footprint with `U11`, and I verified this is
legitimate rather than convenient: **both TI datasheets carry the same package
drawing, `DSG0008A` (4218900/E)**, and its land pattern (8 × 0.5 × 0.25 pads,
1.9 mm span, EP 0.9 × 1.6) matches the KiCad footprint. ✔ No new footprint, no new
process.

Grounding is genuinely effective, not merely present: pin 8 and the EP are both on
GND, and the EP has a via that I confirmed lands inside **filled** GND copper on
`F.Cu`, `B.Cu` **and the `GND` plane layer**.

**But the EP has only ONE via. `U11`, the same package, has two.** Under a sustained
fault (a 12 V charger clamping at 5.45 V into 0.7 A is 4.6 W; a hard output short at
the 1.17 A limit is 5.9 W) the part **will** reach the 157 °C thermal shutdown and
auto-retry every 93 ms — which is correct, designed behaviour and is not a safety
problem. One via versus three changes only how fast it hiccups, not whether it is
safe. **Two more EP vias would cost nothing on this order.**

One caveat that applies to `U11` equally and is pre-existing: the EP via is
**tented, which does nothing here** — I confirmed against the generated `F.Mask`
gerber that the pad's own aperture is full-size and no mask island is produced, so
the barrel is open under the paste. TI's own note 5 asks for vias under paste to be
"filled, plugged or tented". Expect some EP voiding.

---

## 4. The recent moves, each re-verified independently

**Coordinate note:** the documents use a board origin offset by exactly (+40, +40)
from pcbnew's. Every doc coordinate I checked reconciles exactly. No discrepancy.

### `U7`'s ground fix — genuinely effective ✔

`U7` pad 2 is the array's only ground. The via at **(96.3625, 50.500)** sits dead
centre in the pad, and I verified — independently of DRC, by polygon containment —
that it lands inside **filled GND copper on `F.Cu`, `B.Cu` and the `GND` plane
layer**. It is a through via reaching the solid reference. The fix is real. ✔

**But the fix introduced an assembly risk on the very pin whose absence was the
bug.** It is an **unplugged via-in-pad**: a 0.3 mm open barrel inside a
1.325 × 0.600 mm SOT-23-6 land, with the full pad aperture in the mask (confirmed
in the gerber). Solder wicks down that barrel at reflow. A starved joint on `U7`
pin 2 reproduces the original defect and looks fine from the top.

This is mitigated by being **the project's established practice** — I swept the
whole board and found via-in-pad on `U10` (13), `U11` (2), `D1`, `C13`, and now
`R67.2` and `C48.2` — all on **GND** pads, where a large pour supplies solder and
thermal mass and a partly-starved joint is tolerant. `U7.2` is GND too, so it is
consistent.

**Two of the new ones are NOT on GND, and that is a departure:**

- **`C49.1` (`VBUS_SW`)** — via-in-pad on a **0603** power pad. An 0603 has two
  small pads and no pour to feed it; wicking here means a weak joint or a tombstone.
  `C49` is the eFuse's output capacitor and its loss would be silent.
- **`Q1.1` (`VBUS_SW`)** — via-in-pad on the gate pad of a SOT-23. Carries no
  current, but it is still a joint.

Neither is a blocker. **Remedy if you want it before ordering:** ask Eurocircuits
for via plugging/filling on those two (a cost adder), or move each via ~0.5 mm
off-pad with a stub. I have not done this — it is a judgement call about assembly
cost, not a defect.

### `SW3` at (86.59, 60.00) and the `H4` exception — I would keep it, with one addition

I re-measured rather than re-read. `SW3`'s courtyard is 15.59 mm square; `H4`'s
Ø2.2 NPTH at board (93, 65) is 6.41 mm east and 5.00 mm south of the switch centre,
inside the Choc's 15 × 15 mm body. Both DRC errors are real and both are correctly
asserted **by shape** — `{SW3, H4}`, the pair, not the count — in `just pcb-verify`
and in `audit_floorplan.py`. That shape assertion is the right design and it is why
this pair is visible at all.

**The geometry is safe.** `case.scad` has `holes3 = [H1,H2,H3]` — the south-east
closure screw came off the board entirely — and `holes4`'s bosses run to model
z 12.70, which is exactly `z_board_bot`. The boss top is the board's underside; it
does not enter the hole and cannot reach the switch. Below the board the nearest
`SW3` feature is the east locating hole 5.082 mm away, leaving 0.832 mm to the
Ø6.6 boss. **Confirmed. ACCEPTED.**

**Where I differ: it is safe as *geometry* and a trap as an *affordance*.** The
board carries four corner Ø2.2 M2 clearance holes and one of them can never take an
M2 screw. A future assembler, a repair tech, or the owner in two years will look at
four identical corner holes and fit four identical screws. Three work. The fourth
has a keyswitch sitting on it. The existing mitigation is a paragraph in
`REVB-INTERFACE.md`, which is not present at the moment someone is holding a
screwdriver.

> **Cheapest possible insurance, and it must happen on this order: put silkscreen
> next to `H4` that says `NO SCREW` (or `SUPPORT ONLY`).** It costs nothing, it
> cannot be added later, and it converts a documented invariant into a physical one.

What invalidates the exception (I concur with all four already recorded, and add
none): a screw/pillar/insert at `H4`; the `holes4` boss top rising above
`z_board_bot`; `boss_od` beyond 8.26 mm; `SW3` moving or the Choc gaining an
underside feature within 3.30 mm + its own radius.

### `RT1` at (45, 37) — the open finding, now bounded

`RT1` is the charger's JEITA thermistor, on `B.Cu`, pressing the cell face through
a 10 × 10 gap pad. It sits **directly under `U10`** (PCA9955B, HTSSOP-28), and its
GND pad is **0.275 mm** from one of `U10`'s exposed-pad thermal vias — i.e. tied
into the same pour those vias dump `U10`'s junction heat into.

`REVB-INTERFACE.md` raises this and correctly marks the magnitude **UNVERIFIED**,
saying NXP's θ figures had not been read and "a plausible number invented here
would be worse than a blank". **That was the right call, and I can now close it
with primary numbers.**

- NXP PCA9955B (`docs/datasheets/PCA9955B_NXP.pdf`): **R_th(j-a) = 39 °C/W**,
  HTSSOP28, per JEDEC 51 multilayer.
- `U10`'s VDD (pin 28) is **`+3V3`**, not 5 V: 21 mA max (NXP Table 33) = **69 mW**.
- The LED channels sink from `+5V0_UI` through the LED into `U10`, so `U10` drops
  (5.0 V − V_f) at 19.13 mA per channel.

**An absolute upper bound that does not depend on any LED forward voltage:** if
every one of the five channels dropped the *entire* 5 V rail (physically
impossible, since the LED must drop something), `P_total` ≤ 5 × 19.13 mA × 5 V +
69 mW = **0.55 W**, giving a **junction rise ≤ 21 °C**. The realistic figure, using
nominal forward voltages, is ≈ **0.28 W → ≈ 11 °C junction rise**; the local *copper*
rise is a fraction of the junction rise, and `RT1`'s dominant thermal path is the
10 × 10 gap pad onto the cell, not in-plane copper.

**Conclusion: the coupling error is single-digit °C, not tens.** It does not
invalidate the JEITA window. But note the size of what it eats: the hot trip's
worst corner is **43.1 °C** against a declared **40 °C** ceiling — **3.1 °C of
margin, which is the same order as the coupling error.**

> **Recommendation (owner's call, not a defect):** `REVB-INTERFACE.md` already
> records that moving `RT1` to **(45, 34)** clears `U10`'s south edge, costs nothing
> structural, and improves the pocket margins from 15/9 to 12/12. Given "no rev C",
> this is worth spending a reroute on now (`N_THERM_T` is one via, 22 mm). I have
> **not** done it: it is an optimisation, not a fault, and it is board surgery on a
> frozen row while another worker is in the file. **The measurement that decides it
> is `RT1`'s indicated temperature with the pips at full current versus dark, at a
> known ambient** — and if that is left to first article, the board is already made.

### `FID3` at (93, 50.5) — ratified, with one live question

I re-measured the fiducial set: three fiducials, non-collinear, smallest interior
angle 41.8°, all exactly **3.000 mm** from the outline, Ø2.0 mm mask aperture, and
`FID3` is *not* covered by the `F.Cu` pour so all three image alike against bare
laminate. Sound. ✔

Two things I will not sign off, both already flagged in the repo and both worth
putting in the order remarks rather than assuming:

1. **`FID3`'s courtyard is 0.4 mm from `SW3`'s** and its nearest silkscreen ink is
   **1.420 mm** — which clears a 2× keep-out (r = 1.0 mm) but **not a 3×
   (r = 1.5 mm)**. *(This item said 1.840 mm, "clears a 2× and 3× but not a 4×",
   until 2026-08-29. 1.840 was taken from the designator's text ANCHOR at
   1.95 mm rather than from the plotted glyph; measured off
   `qreg-F_Silkscreen.gbr` the real figures are FID1 **1.000**, FID2 **1.420**,
   FID3 **1.420**, so the conclusion inverts and **`FID1`, not `FID3`, is the
   tightest**. `verify_fab_package.py` now re-measures all three on every run.)* No Eurocircuits assembly spec is checked into this repo. **Ask them for the
   number.** Mitigating: `SW3` is through-hole, so it is not on the board during the
   SMT run that reads the fiducials — but that depends on assembly order, which is
   also worth stating in the order.
2. **There are no bottom-side fiducials, and three parts are on `B.Cu`** (`BZ1`,
   `RT1`, `G1`). If those are machine-placed, the assembler will want them. Adding
   two bottom fiducials is free now and impossible later. See §7.

---

## 5. What only shows up once boards exist

Ordered by how much they will hurt.

1. **Unplugged via-in-pad on `C49.1`, `Q1.1`, `U7.2`** — §4. Discovered by a
   soldering iron, or by a board that half-works.
2. **`U12` exposed pad: one via, open barrel under paste** — expect voiding, and a
   thermal path worse than the datasheet's 65.6 °C/W. Same for `U11`.
3. **EP paste coverage is 65 %** on both `U12` and `U11` (two 0.73 × 0.64 apertures
   over a 0.9 × 1.6 pad) where TI's own stencil example prints **87 %**. This is
   KiCad's standard footprint and 65 % is the conservative, anti-float choice — I am
   **not** calling it wrong, but it compounds item 2, and it is the number to have in
   hand if first-article X-ray shows EP voids.
4. **Silkscreen: 49 reference designators are clipped.** All 199 `silk_over_copper`
   violations are of the form *"silkscreen clipped by solder mask"* — so the ink is
   **removed** where it crosses a pad opening, not printed onto pads. The failure is
   legibility, not solderability. But 49 of ~155 designators come out partially
   erased, including `U12`, `R64`, `C49`, `Q1`, `U8`, `J2`, `C15`. **Rework on this
   board will involve counting parts rather than reading them.** Not a blocker; a
   standing annoyance you cannot fix later.
5. **8 dangling vias and 2 dangling tracks.** The two dangling tracks are the
   severed ends of the old `VBUS`→`Q1` route, left when the net was split: a 3.66 mm
   live `VBUS` stub on `B.Cu` from (97.500, 54.359), and a 2.04 mm live `VBUS_SW`
   stub off `Q1` pad 1. Electrically harmless at DC. They are dead copper and I would
   remove them, but not at the price of another pour change today. The 8 dangling
   vias are pre-existing autorouter leftovers; one is on `USB_DM_C`, i.e. an
   unnecessary stub on a USB data line (harmless at Full Speed).
6. **`J2` overhangs the north board edge by 1.45 mm** — which is correct for a
   top-mount horizontal receptacle and is what lets a plug seat. Verified, not a
   fault. ✔
7. **`VSYS` can reach ~5.7 V during a clamp event**, against `U4` (TLV75533P) and
   `U11` (LM2775) absolute maxima of **6.0 V** — both re-read from their datasheets.
   **0.3 V of margin.** It is a fault condition, not normal operation, and the clamp
   is what creates the margin rather than removing it. Stated because it is thin and
   nobody had written the number down.

---

## 6. `just fab` still says "not orderable for assembly" — on a claim the repo has retracted

`verify_fab_package.py` exits 2 with one blocked designator, `SW3`, and
`qreg_components.json`'s `_BLOCKED` entry reads:

> *"NO DISTRIBUTOR PATH. Kailh CPG135001 (Choc v1) is not carried by Digi-Key,
> Mouser or Farnell, and returns nothing on LCSC."*

Commit **`77185ad`** (two commits ago, on this branch) establishes that **LCSC does
catalogue it** — C400229/30/31, a JLCPCB Extended Part, at zero stock rather than
absent — and that **splitkb has EU stock at €0.82**. That commit was research-only
and changed no data.

**So the assembly half of the order is currently gated by a sentence the repo
itself no longer believes.** This is not an electrical matter and I have not touched
it, but the owner should know that "not orderable for assembly" is, today, a stale
string and not a finding. Deciding `SW3`'s source closes it.

---

## 7. What to add now, because later means a new board

The owner's framing is "this should be the last rev". These are the items where
that framing changes the answer. All are cheap on this order and impossible after
it.

**Tier 1 — I would not order without these.**

1. **`NO SCREW` silkscreen at `H4`.** §4. Free. Turns a documented invariant into a
   physical one.
2. **Test pads on `UART0` — module pins 30 (`RXD0`/GPIO17) and 31 (`TXD0`/GPIO16).**
   Both are **completely unrouted today**, and the *only* console on this board is
   USB-CDC. The repo's own memory says `CDCOnBoot=cdc` is mandatory *"without it
   there is no serial device"* — which is precisely the bring-up failure where you
   need a UART and cannot have one. Two pads.
3. **`U12` pin 6 (`/FLT`) to a spare GPIO, with a 100 kΩ pull-up to `+3V3`.**
   `GPIO3` (pin 6), `GPIO4` (pin 9) and `GPIO5` (pin 10) are all free — verified
   against the ESP32-C6-MINI-1 pin table. The eFuse's fault output is currently a
   declared no-connect described as *"a free fault-report signal if anyone ever wants
   it on a GPIO"*. **It is only free while the board is a file.** The firmware
   already reads `N_CHRG` and `N_STDBY`, so the precedent and the pattern exist. This
   turns "the product mysteriously switched to battery" into "your USB supply
   tripped the protection" — on an instrument whose whole value is knowing its own
   state.

**Tier 2 — strongly recommended.**

4. **A test point on `N_EFUSE_ILM`.** The ILM pin is a **current monitor**
   (276 µA/A), and EU-COMPLIANCE's own acceptance criterion for this whole block is
   *"first-article measurement of the current limit"*. One pad turns that from a
   fine-pitch scope-probe exercise into a multimeter reading, **and gives you live
   total system current for free, forever.** This is the highest-value single pad on
   the board.
5. **Test points on `VBUS`, `VBUS_SW`, `VSYS`, `VBAT_PROT`, `+3V3`.** There are nine
   test points on this board and **every one is on the analogue chain**. Power-path
   bring-up — including verifying the `Q1` handover in §3.3 and catching an open
   `R27` — currently means probing 0603 pads.
6. **A second via on each of the two series vias in the eFuse path**, and **two more
   vias on `U12`'s exposed pad**. §3.6, §3.7. Free, and pure reliability.
7. **Two bottom-side fiducials.** §4. Three parts are on `B.Cu` and there are none.

**Tier 3 — worth a moment's thought.**

8. **`CC1`/`CC2` to spare GPIOs through dividers.** The board's 695 mA worst case
   exceeds the 500 mA a USB-C Default-Power source must supply, and with Rd-only and
   no PD controller **nothing on this board can read what the source is offering**.
   Two resistors and two GPIOs would let firmware dim the pips or defer charging on
   a weak port. This is a genuine functional gap, not just instrumentation — but it
   is also the most speculative item here, and the graceful degradation via `Q1`
   already prevents anything bad from happening.
9. **Widen the fiducial pour keepout 0.60 → 0.75 mm**, closing the 0.100 mm between
   pour edge and mask aperture that a worst-case mask shift could expose. Already
   noted in the repo. Free.

---

## 8. What I checked and found genuinely clean

Stated deliberately, because a review that records only defects teaches the next
reader that nothing was ever right.

- **The eFuse variant, pinout, and all three resistor values check out against TI's
  own tables** — including the trap that a `TPS2595x3` would have inverted the enable
  logic. The decision to read `ILIMIT` off the tabulated 1780 Ω row rather than off
  Equation 6 is the *correct* engineering choice and is better than the datasheet's
  own worked example.
- **The net split lost nothing.** Pad-for-pad, before and after.
- **`Q1`'s gate move fixes a real failure**, and I could not construct a state in
  which the gate floats.
- **The `U7` ground fix reaches the plane** — verified by polygon containment on
  three layers, independently of the DRC that previously lied about it.
- **`In1.Cu` is a solid, unbroken GND reference** with no foreign copper.
- **`U12`'s footprint reuse from `U11` is legitimate** — same TI package drawing,
  `DSG0008A`, verified in both datasheets rather than assumed from "WSON-8 2×2".
- **`design-tests` is the best gate in this repo.** 30 fault injections, every row
  behaving as declared, and its `THR-EFUSE-*` assertions reproduce the same numbers
  I derived independently from SLVSE57C (3.978 V UVLO, 6.034 V EN abs-max,
  7.068 W PS1, 695.6 mA budget). Two independent statements of one intent, which is
  exactly the doctrine.
- **`U12`'s Digi-Key order code (`296-51894-1-ND`) has honest provenance** — refused
  while unverifiable, then closed by the owner reading it off the page, with the
  LCSC number kept as the verified cross-check. That is the right handling of the
  fabricated-citation failure mode, and it should be the template.
- **`J2`'s 1.45 mm edge overhang is correct**, not an error.
- **The `SW3`/`H4` exception's below-board analysis reproduces.** I re-measured the
  boss geometry and the 5.082 mm / 0.832 mm figures and they hold.

## 9. What I could not verify, stated rather than guessed

- **Eurocircuits' actual minimum hole-to-hole for the STD pool.** No assembly or
  drill capability spec is checked into this repo. My blocker in §2 is asserted
  against **the board's own declared 0.25 mm constraint**, which it violates by 13×,
  and against the physics of drilling — not against a Eurocircuits number I do not
  have.
- **Their fiducial keep-out radius.** §4. Ask in the order remarks.
- **LED forward voltages** for the `U10` dissipation estimate. I did not read the
  Würth or QT Brightek datasheets, which is why §4 gives a **bound that does not
  depend on them** (≤ 0.55 W, ≤ 21 °C junction rise) alongside the nominal figure.
- **Whether `RT1`'s gap-pad path to the cell dominates its copper path to `U10`.**
  That is a measurement, not a calculation, and it is the one named in §4.
- **None of this has been prototyped.** The eFuse's current limit has not been
  measured. That remains the acceptance criterion.
