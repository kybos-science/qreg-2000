# Rotation & polarity checklist — Kybos QREG-2000 rev A

Open this beside JLCPCB's parts-placement preview. Tick every row before paying.

## Why this file exists

JLCPCB's zero-degree datum is **the orientation the part has on its tape/reel**,
which JLC defines **per LCSC part number**, not per footprint. That is JLC's own
wording ("Zero orientation for PCB library should match the component
orientation in the packaging"). Consequences:

- There is no authoritative footprint→rotation table and there cannot be one.
- The community tables disagree. The widely-copied `matthewlai/JLCKicadTools`
  CSV says `^SOT-23 → -90`; that entry is a single unreviewed 2024 commit, its
  regex wrongly also swallows SOT-23-5/-6, and the repo's own maintainer
  responded by saying the footprint-keyed approach "is fundamentally broken".
  The maintained tables (`bennymeg/Fabrication-Toolkit`, which JLCPCB's own
  KiCad 10 guide tells you to use, and KiBot) both say **180** for bare SOT-23.
  This package follows the maintained tables.
- **Two parts in the same physical package can differ by exactly 180°.** EasyEDA
  encodes this in the footprint name as `-FD` (forward) vs `-RD` (reverse). This
  is why LEDs and diodes cannot be resolved from a table at all.

So: 11 parts carry a table-derived correction, and the rest are at 0 and must be
confirmed by eye. **The preview is the authority, not this file.**

Note: the red dot JLC draws on a part in the preview marks **component
orientation, not pin 1**. Correct placement is when the dot on the part matches
the dot/marker on the PCB silkscreen.

---

## A. Corrections applied — verify they look right

These 11 have a correction baked into `qreg_cpl.csv`. Confidence is how well the
maintained sources agree.

| Ref | Part | Package | KiCad | Δ | **CPL** | Confidence | Check in preview |
|---|---|---|---|---|---|---|---|
| Q1 | SI2301 P-MOS | SOT-23 | 0 | +180 | **180** | reliable | 3-pin body; G-S-D. Single pin faces the same way as the silk single pad |
| Q2 | MMBT2222A | SOT-23 | 0 | +180 | **180** | reliable | **B-E-C on SOT-23** — not the TO-92 E-B-C |
| Q3 | MMBT2222A | SOT-23 | 0 | +180 | **180** | reliable | as Q2 |
| U2 | LM393 | SOIC-8 | 0 | +270 | **270** | reliable | pin-1 dot vs silk pin-1 marker |
| U3 | TP4056 | SOIC-8-1EP | 0 | +270 | **270** | good | pin-1 dot; thermal pad centred on its land |
| U4 | ME6211C33 | SOT-23-5 | 0 | +270 | **270** | reliable | 5-pin — a different Δ from the 3-pin SOT-23 above |
| U5 | TPS61040 | SOT-23-5 | 180 | +270 | **90** | reliable | as U4 |
| U6 | 78L05 | SOT-89-3 | 0 | +180 | **180** | good | large tab pad must sit on the large silk pad |
| U7 | USBLC6-2SC6 | SOT-23-6 | 0 | +270 | **270** | reliable | pin-1 marker |
| U8 | USBLC6-2SC6 | SOT-23-6 | 0 | +270 | **270** | reliable | pin-1 marker |
| J2 | USB-C receptacle | HRO TYPE-C-31-M-12 | -90 | +180 | **90** | good, **placement-sensitive** | **mouth must face the west board edge cutout.** If it faces inward, the connector is unusable — this is the highest-consequence single check on the board |

---

## B. No table entry — confirm by eye, all left at 0 Δ

### Diodes — pin 1 is the CATHODE on every diode in this design

Verified from the symbol library (`Device:LED` pin 1 = K, pin 2 = A) and
corroborated by the netlist. In the preview, the **cathode band on the part must
line up with the band on the silkscreen**.

| Ref | Part | Pkg | CPL rot | Cathode (pin 1) goes to | Anode (pin 2) |
|---|---|---|---|---|---|
| D1 | MMSZ5240B 10 V zener | SOD-123 | 90 | `N_AV` (avalanche node) | `GND` |
| D2 | MMSZ5240B 10 V zener | SOD-123 | 90 | `N_AV2` | `GND` |
| D3 | B5819W schottky | SOD-123 | 0 | `VSYS` | `VBUS` |
| D4 | B5819W schottky (boost rectifier) | SOD-123 | 90 | `+HV_RAW` (output) | `N_SW` (switch node) |
| D5 | PESD3V3L1BA TVS | SOD-323 | 0 | `BTN` | `GND` |

Backwards D4 = no +18 V rail at all (the boost cannot rectify) — you would see
this immediately at bring-up on TP6. Backwards D1/D2 = the avalanche source
never breaks down and you get no entropy, which is the *quiet* failure and the
one worth being most careful about.

### LEDs — pin 1 is the CATHODE, driven active-low from a GPIO

All five are anode→+3V3, cathode→GPIO. Same check: cathode mark vs silk mark.

| Ref | Colour / role | LCSC | CPL rot | Cathode net |
|---|---|---|---|---|
| LED2 | red, pip SW ("0/NO") | C2286 | 270 | `N_LED2` |
| LED3 | emerald, pip NE ("1/YES") | C965804 | 270 | `N_LED3` |
| LED4 | blue, STATUS | C965807 | 270 | `N_LED4` |
| LED5 | white, pip NW | C2290 | 270 | `N_LED5` |
| LED6 | white, pip SE | C2290 | 270 | `N_LED6` |

A backwards LED simply never lights. Cosmetic at bring-up, but all five failing
identically is the signature of a systematic 180° error rather than five faults.

### Connectors, module, switches

| Ref | Part | CPL rot | What to check |
|---|---|---|---|
| U1 | ESP32-C6-MINI-1 | 270 | **The antenna end must point EAST, hanging off the board edge.** The module body deliberately overhangs by 3.5 mm. If the preview shows it rotated inward over the ground pour, the rotation is wrong |
| J3 | JST-PH, LiPo | 270 | Through-hole, hand-placed. Keying/latch faces outward so a cell can be plugged in. Pin 1 = `VBAT`, pin 2 = `GND` |
| J4 | JST-PH, rocker | 90 | Through-hole. Pin 1 = `VBAT`, pin 2 = `VBAT_SW` |
| J5 | JST-SH, button | 0 | No table entry anywhere. Check latch direction |
| SW1 | PTS645 tact, RESET | 0 | No table entry; 4-pad part, near-symmetric — low risk but confirm the body sits square on the pads |
| SW2 | PTS645 tact, BOOT | 0 | as SW1 |
| SW3 | PTS645 tact, COLLAPSE | 0 | as SW1 |

### Not orientation-sensitive

The 46 resistors, 25 non-polarised capacitors, `L1` (4.7 µH inductor) and `FB1`
(ferrite bead) are two-terminal symmetric parts. Rotation is cosmetic; a 180°
error changes nothing electrically. No check needed.

---

## C. If you find an error

1. Edit the `Rotation` column for that designator in `qreg_cpl.csv`.
2. Re-upload the CPL. The preview refreshes.
3. Record what you changed — feed it back into `ROTATION` in
   `schematics/gen_production.py` so rev B starts from verified values.

Because JLC's datum is per part number, **a correction you verify here is
permanently true for that LCSC part** and worth writing down.
