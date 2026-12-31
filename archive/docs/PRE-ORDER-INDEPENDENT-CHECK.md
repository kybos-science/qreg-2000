# Independent pre-order check — the last look before the upload

**Date:** 2026-08-29 · **Branch:** `keycap-tight` at `fa32638` · **Scope:** the
whole package, adversarially. (Two commits landed mid-review — `2f59eee` and
`17415f9`, docs/img hygiene; `git diff fa32638..17415f9 -- schematics
production` is empty, so everything below applies unchanged to the branch
head.) Three reviews ran earlier today and were acted
on; this one **checked the fixes rather than the claims**, fault-injected the
gates that vouch for them, and then went looking in the places none of the
three had been — assembly, bring-up, and parts nobody has held.

Every claim below is labelled: **[ran]** I executed it, **[injected]** I made
it fail on an isolated copy and watched it fail, **[derived]** I re-computed it
from a primary source, **[read]** I read it and did not independently verify.

---

## 1. Verdict

**Yes. Send it tonight.**

Every gate is green and — more to the point — every gate I leaned on was made
to fail on demand first. The committed zip is byte-identical to what the
committed board regenerates. The four blockers from this morning are actually
fixed, not just claimed fixed. The two refusals were re-measured and both
stand. What I found beyond that is documentation drift in three places, none
of it in any file Eurocircuits receives, and none of it worth holding a
courier for.

The residual risks that remain are the ones already written down and
un-removable by desk work: the eFuse block has never been prototyped, the
discharge-trip margin is thin until first article measures peak cell current,
and four QUESTION items in the order remarks genuinely need Eurocircuits'
answers. All of those are *first-article* work, and five boards is how you do
that work.

---

## 2. The fixes, verified — not re-read

### 2.1 Gates: all run, all green **[ran]**

| gate | result |
|---|---|
| `just pcb-verify` | exit 0, **BAR GREEN**. 0 ERC errors; DRC at error severity exactly the documented 17 (15 `copper_edge_clearance` all U1, `courtyards_overlap` + `npth_inside_courtyard` both exactly {SW3, H4}); the new warning-severity pass reports **all 38 must-be-zero classes empty** — `hole_to_hole` 0, `via_dangling` 0, `track_dangling` 0 — silk counts held at 199/199/4; netlist matches; AnalogCore/HVPump audits clean on all four layers; GND continuity proven with the two declared orphans; In1.Cu solid; floorplan 0 faults |
| `just design-tests` | exit 0 — thresholds, 5VA filter deck, pump deck all pass |
| `just design-tests-inject` | exit 0 — **all 30 injections went red on their named assertions, and the 2 must-stay-green rows stayed green** |
| `just fab` (fresh, in an isolated worktree) | exit 2, the documented SW3-consigned state |
| ERC at **all** severities **[ran]** — the one pass no gate runs | 15 violations, every one `endpoint_off_grid` (generator grid cosmetics). Nothing electrical hides below error level |
| `just gates` (enclosure) | exit 0, **PASS** — fitcheck and internal clean on both seats (`e`, `c`), 13/13 liveness probes present, keycap clears the shell at rest and at full travel |

### 2.2 The zip is the board **[ran]**

The single most important check tonight, because the zip is what gets
uploaded: **I regenerated the entire package from the committed board in an
isolated worktree and diffed it against the committed artifacts. Every gerber,
both drill programmes, the via-fill subset, the gbrjob, the CPL and both BOMs
are byte-identical except for timestamps.** The package on disk is not stale;
it is exactly what `qreg.kicad_pcb` at `fa32638` produces.

### 2.3 `verify_fab_package.py`: nine fault injections, nine catches **[injected]**

All on the worktree copy, each restored after, clean baseline re-verified
green at the end:

| injection | caught? |
|---|---|
| delete `qreg-F_Cu.gbr` from the zip only (today's original blind spot) | **yes** — "zip is missing 1 file(s)" |
| edit `qreg-B_Cu.gbr` on disk, don't re-zip (the other blind spot) | **yes** — "zip disagrees with production/gerbers" |
| delete `qreg-EdgePads.gbr` from the zip only | **yes** |
| remove one hole from `qreg-ViaFilling.drl` | **yes** — "names 15 holes, expected 16" |
| add a bogus hole not present in `qreg-PTH.drl` | **yes**, twice — count and stray-coordinate |
| put SW3 back into the CPL | **yes**, twice — designator diff and the CPL/BOM split assertion |
| revert the gbrjob revision to `rev?` | **yes** |
| shift one `User.1` pad polygon 1 mm in the board file | **yes** — "none of them is centred on U1 pad(s) ['53']" |
| strip all drawing from `qreg-EdgePads.gbr`, keep the header | **yes** — "only 0 pen-up moves" |

### 2.4 The repaired DRC gate catches its own history **[injected]**

I planted a via **0.31 mm from an existing via on the same net** in the
worktree board — the exact defect class that went green this morning — and ran
the full bar. **BAR RED**, exit 1, `hole_to_hole: 1` named explicitly. The
gate that could not see this defect now demonstrably can.

### 2.5 The four blockers, each confirmed in the artifact itself **[ran]**

1. **Via filling**: `qreg-ViaFilling.drl` exists, is in the zip, names exactly
   16 holes, and I recounted **each coordinate appears verbatim in
   `qreg-PTH.drl`**. ORDER-REMARKS item 3 requests it and asks the price
   rather than assuming one.
2. **Edge pads**: `qreg-EdgePads.gbr` in the zip and the gbrjob
   (`Other,User`), 15 polygons whose centroids the verifier pins to U1's 15
   named pads — an assertion I broke on purpose and watched fail.
3. **SW3**: absent from the CPL (136 rows), present in both BOMs with the
   process-order reason, ORDER-REMARKS item 11 carries the fit-after-wash
   instruction, and the `_BLOCKED` string now states the true reason (the
   old "no distributor path" claim is gone).
4. **Revision**: board silk `Kybos QREG rev B`, PCB title block `rev B`,
   gbrjob `"Revision": "rev B"` — all three verified in the files, and the
   gbrjob one injection-tested.

Also confirmed on the board: `NO SCREW` silk on **both** faces beside H4;
TP10–TP15 present, routed (0 unrouted signal nets), excluded from the CPL,
and — because they are library `TestPoint_Pad_D1.5mm` footprints — carrying
no paste aperture. R27 is 1 k in the BOM (the brown-out fix). The 8 dangling
vias and 2 dangling tracks are gone (`via_dangling`/`track_dangling` both 0).

---

## 3. The zip through an operator's eyes **[ran]**

18 files: 12 layer gerbers (11 standard + `qreg-EdgePads.gbr`), 2 drill
maps, `qreg-PTH.drl`, `qreg-NPTH.drl`, `qreg-ViaFilling.drl`, and the gbrjob.
Checked against what a CAM operator needs:

- **Layer naming and the gbrjob agree**, inner layers renamed to
  `In1_Cu`/`In2_Cu` with correct internal `TF.FileFunction` (`Copper,L2,Inr`
  etc.), no stale `GND.gbr`/`PWR.gbr` anywhere. Board size 96.1 × 68.1,
  4 layers, 1.55 mm, ENIG, rev B — all declared in `GeneralSpecs`.
- **Drill counts reconcile to the digit** against ORDER-REMARKS item 2:
  NPTH = 10 (2 × 0.65 J2 pegs, 2 × 1.9 + 1 × 3.45 SW3, 5 × 2.2 H1–H5);
  PTH = 164 × 0.30 vias + 2 × 1.2 SW3 contacts + 4 routed 0.60 slots.
- **The one thing an operator could puzzle over** is a third `.drl` in the
  zip. Mitigated three ways: the filename says `ViaFilling`, the file's own
  comment block says "This file adds no holes", and item 3 of the remarks —
  repeated in the covering email — explains it. This is also Eurocircuits'
  *own published* preferred format for a fill subset. Acceptable.
- **The CPL and the drills share one coordinate frame** (KiCad absolute,
  Y negated), and ORDER-REMARKS item 4 now states the convention honestly —
  raw KiCad rotations, anchor not centroid, please check — plus the U1
  first-article photo. That is the fixed version of the half-wrong claim the
  pre-fab review caught, and it landed verbatim.

---

## 4. The class nobody had looked at: assembly and bring-up **[derived]**

Things that only bite when boards exist, checked cold:

- **ESP32-C6 strapping pins.** IO9 (BOOT) pulled to +3V3 via R33 with SW2 to
  GND; IO8 pulled up via R34; EN has the R32/C20 RC plus SW1. IO4/IO5
  unconnected — consistent with the /FLT refusal's reasoning. IO15 is a
  strapping pin and carries `PIEZO_A`: **benign, and I checked why** — BZ1 is
  a CUI **CPT-9019S-SMT piezo** (capacitive, no DC path), not a magnetic
  buzzer whose coil would couple IO15 to IO18 at reset. The board boots.
- **SW1/SW2: the footprint says C&K PTS645, the BOM says Würth 430182050816.**
  This is the classic 6×6-tact trap, so I pulled Würth's datasheet: its
  recommended land pattern (1.55 × 1.3 pads at ±3.975/±2.25 mm) is
  dimensionally identical to the KiCad footprint's (±3.98/±2.25), and its
  internal pairing — 1-3 common on one row, 2-4 on the other — matches the
  footprint's paired 1/1-north, 2/2-south numbering. **Correct substitution,
  now with evidence.**
- **U9 (S-8240ADQ-M6T1U) pin map verified pin-for-pin** against the archived
  ABLIC datasheet Table 7: 1=DO, 2=VM, 3=CO, 4=NC, 5=VDD, 6=VSS — exactly what
  the netlist carries. The M6T1U suffix is confirmed in the SOT-23-6 product
  list, with the exact thresholds the earlier review quoted (VCU 4.280,
  VDIOV 0.050, etc.).
- **LED5/LED6 (QBLP650-IW)**: QT-Brightek's own datasheet titles the QBLP650
  series "SMD 1206" — matches the `LED_1206` footprint.
- **RT1** is a genuine 0603 NTC (Murata NCU18XH103F60RB, B3380) on an 0603
  land; **J2**'s footprint name literally encodes its MPN (GCT USB4105).
- **U10 (PCA9955B)** AD0/AD1/AD2 all tied to GND, /OE grounded — one
  deterministic I²C address, output enabled. Nothing for firmware to guess.
- **Battery polarity** (J3, JST-PH — the pigtail convention is famously
  unreliable): BRING-UP.md already mandates metering the pack before first
  plug-in, and Q4 plus U9 protect a reversal. Covered.
- **`G_IMON` = 276 µA/A**, the one figure BRING-UP.md flagged as taken on
  trust, **now re-derived from SLVSE57C's Electrical Characteristics table**
  (typ 276 at both 1 A and 4 A; min/max 249–304, so treat the 0.491 V/A
  bring-up arithmetic as ±10 %). The R64.1 = `N_EFUSE_ILM` probe point it
  depends on is confirmed in the netlist.
- **470 solderable pads** (README's headline): re-counted from the board —
  470 exactly, 10 NPTH.

Nothing in this class stops the order.

---

## 5. The two refusals — both verified, both right

**The /FLT-to-GPIO refusal.** `audit_route_corridor.py` passes its own
selftest (it condemns a known-bad segment and blesses a known-clean one — a
checker that can be shown to fail). I re-ran the three decisive sweeps
**[ran]**: `B.Cu` vertical x 44–52 → **0 of 81 clear**; x 66–74 → **0 of
81**; `In2.Cu` horizontal across the span → **0 of 301**. The one usable
horizontal lane cannot be reached from either end. The route exists only as a
multi-via weave through the densest region of a board whose router must not
be re-run. Refusing was correct. The pin-choice reasoning (GPIO3, not the
IO4/IO5 straps) is also right per Espressif's strap table.

**The ILM-pad refusal.** The stated blocker — via-in-pad on C49.2 would hit
`BIT_B` on In2 — re-measures **[ran]**: a `BIT_B` track on In2.Cu passes
**0.141 mm** from C49.2's centre. A 0.30 mm drill there is inside one of the
two random output nets. Meanwhile the substitute is real: R64.1 **is** the
`N_EFUSE_ILM` node **[ran]**, and BRING-UP.md §6.3 documents the measurement
across R64, correctly, including the caveat about the then-unverified gain
(now closed, §4 above). Refusing was correct, and the capability was not
lost — only the convenience.

---

## 6. What is not on this board, given no rev C — my honest reckoning

The adversarial review's Tier-1 items all landed (NO SCREW, UART pads, and
/FLT was refused on measurement, which is a legitimate way to close a Tier-1
ask). Of its Tier-2 list, these were **not** done, and I agree with the
triage on all but one:

- **Power-rail test points (VBUS, VBUS_SW, VSYS, +3V3, VBAT_PROT).** Not
  added. BRING-UP.md §5 instead names a component pad for each rail (C49/Q1.1
  for VBUS_SW, U4 pins for VSYS, …). Adequate for an owner with the document
  open; slower than pads. Liveable.
- **Doubled series vias in the eFuse path, and 2 extra EP vias under U12.**
  Not added. The resin fill order **partially compensates** — filled barrels
  under U11/U12/U7 remove the paste-drain failure that made those joints
  fragile. The single-via redundancy point stands but is a reliability
  optimisation, not a defect. Liveable.
- **Bottom-side fiducials.** Not added, but ORDER-REMARKS item 9 explicitly
  offers to add them if the assembler's process wants them — the decision is
  correctly parked with the party that knows. Fine.
- **CC1/CC2 sensing** (Tier 3). Not added. The graceful degradation through
  Q1 already bounds the failure to "charging is erratic on a weak port", and
  the board cannot learn the source's offer without a redesign it does not
  need. Agree with skipping.

The one I would have argued for is a **`PUMP_A` pad** (the pre-fab review's
item 4): "is the pump clocked?" is the first question when +18 V reads zero,
and the documented substitute is probing U1 pin 16 on a 0.8 mm-pitch module
at 315°. But BRING-UP.md §8.2 does document exactly that procedure, the node
is also reachable at the first flying cap, and it is a diagnosis convenience,
not a capability the board lacks. Not worth tonight.

---

## 7. Residual findings — none in the shipped package

1. **The TP13 ghost — FIXED 2026-08-29.** `add_prefab_pads.py`'s docstring
   ("FIVE TEST PADS … TP13 is EU-COMPLIANCE 4.7.9's own first-article
   acceptance measurement") and `gen_qreg_sch.py`'s NO_CONNECTS comment
   ("TP13 on N_EFUSE_ILM covers the diagnostic case instead") both described
   a pad that was **refused and does not exist** — six pads named under the
   word "five". Both comments now say so and point at the real instruction
   (measure across `R64`, BRING-UP.md §6.3). Nothing Eurocircuits sees.
2. **The schematic title still says "rev G"** (`qreg.kicad_sch` line 5, and
   therefore `qreg.net`'s title block). The fab package is pinned to rev B in
   all three places that matter and injection-tested, so this is prose drift
   in the source tree, not in the order.
3. **The `SHIELD ZONE - FIT FOIL LID TP8+TP9 = GND` silk text will arrive
   clipped** (2 of the 4 asserted `silk_edge_clearance` items are this
   string). The earlier review said "if that text matters, move it"; it was
   instead pinned in the gate as cosmetic. Since the instruction's audience
   is the owner, who knows it, I accept it — but it is a choice, now written
   down here.
4. **BRING-UP.md said the board has nine test points — FIXED 2026-08-29.**
   It was worse than the "TP1–TP9 only" line in §6.3 that this entry noticed:
   §4 stated **nine** outright, tabulated `TP1`–`TP9`, and asserted "Channel
   B has no test pads at all. `N_AV2`, `N_CMP2` and `N_REF2` are bare nets" —
   the three nets `TP10`/`TP11`/`TP12` had already been added to. So the
   fallback list sent the operator to probe `C49` and `R64` for things that
   have their own pads, and §9.4 planned around a channel B that cannot be
   localised when it can. §4 now reads the pad list off the board and lists
   all fourteen; `README.md` and `archive/docs/QREG-2000-USB.md` carried the same
   count and are corrected too.

Items 1 and 4 are fixed. Items 2 and 3 stand as written.

---

## 8. What I could not check

- **Anything requiring a bench** — unchanged from the earlier reviews: the
  eFuse limit, peak cell current against the 703 mA trip, the zener voltage
  at 8 µA, the channel A/B statistical equivalence. Five boards exist to
  answer these.
- **Eurocircuits' answers to the seven QUESTION items** in ORDER-REMARKS.
  Q13 (the 0.60 mm plated slots) is the only one where "no" would hurt —
  J2 would lose through-hole retention — and it is correctly framed as a
  question they must answer, with the covering email repeating it.
- **The Kailh Choc datasheet** is still not archived in `docs/datasheets/`;
  the no-solvent quote that drives item 11 remains verified only outside the
  repo.

---

## 9. Bottom line, restated for the person uploading

Upload `qreg_gerbers.zip`, the two CSVs, paste the ORDER-REMARKS block, tick
**via filling with resin** and **ENIG**, and repeat items 1, 2, 3, 6 and 11
in the covering email — exactly as `production/README.md` §1 says. The
package that is committed is the package the board produces, every gate that
guards it has been made to fail on demand today, and the things that remain
unknown are unknowable without these five boards in hand.
