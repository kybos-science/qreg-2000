"""Generate schematics/qreg.kicad_sch — Kybos QREG product board (rev G).

!! WARNING - OVERWRITES THE SCHEMATIC AND THE COMPONENT TABLE, NO GUARD. !!

Unlike gen_qreg_pcb.py, this file has no --force check. It unconditionally
rewrites BOTH schematics/qreg.kicad_sch AND schematics/qreg_components.json,
and qreg_components.json is what generates the production BOM. Any manual
edit to either - including the _BLOCKED sourcing table - is lost silently.

("rev G" is this design's old internal numbering; it means rev A. The board
that ships is rev B.)

Standalone SMT product: USB-C (data + charge), LiPo + MCP73833 charger with
Si2301/Schottky power path, 7-stage Dickson charge pump -> ~19.87V avalanche
rail, LM2775 charge pump -> clean +5VA analog rail, TLV75533P 3V3,
ESP32-C6-MINI-1 (byte-identical firmware to the bench XIAO), and the
battery-validated dual-channel avalanche front-end in SMT (MMBT2222A = B/E/C
on SOT-23 — NOT the TO-92 pin order; MMSZ5240B zeners; LM393 SOIC).

Same construction as gen_bench_sch.py (bench schematic): official library
symbols embedded verbatim (derived symbols auto-flattened), connectivity via
global labels at exact pin coordinates, verified by kicad-cli ERC + netlist
export. LCSC part numbers verified via jlcsearch 2026-08-08 ride along as an
"LCSC" property for JLCPCB assembly.

Run:  python3 schematics/gen_qreg_sch.py
"""

import os
import re
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_bench_sch import LIB_DIR, block, extract_symbol, flatten, pin_map, parse

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'qreg.kicad_sch')

R = 'Resistor_SMD:R_0603_1608Metric'
C0603 = 'Capacitor_SMD:C_0603_1608Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'
LED_FP = 'LED_SMD:LED_0603_1608Metric'
LED1206 = 'LED_SMD:LED_1206_3216Metric'
SOD = 'Diode_SMD:D_SOD-123'
BTN = 'Button_Switch_SMD:SW_SPST_PTS645Sx43SMTR92'

# ref -> (lib, symbol, value, footprint, lcsc)   lcsc '' = fill in BOM pass
COMPONENTS = {
    # --- USB-C, ESD, charger, battery, power path ---
    'J2':   ('Connector', 'USB_C_Receptacle_USB2.0_16P', 'USB-C',
             'Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal', ''),
    'R41':  ('Device', 'R', '5.1k', R, 'C23186'),
    'R42':  ('Device', 'R', '5.1k', R, 'C23186'),
    'U7':   ('Power_Protection', 'USBLC6-2SC6', 'USBLC6-2SC6',
             'Package_TO_SOT_SMD:SOT-23-6', 'C2687116'),
    'C15':  ('Device', 'C', '10uF', C0805, 'C15850'),
    # --- VBUS eFuse, added 2026-08-29, owner-approved -----------------------
    # J2 is an Rd-only sink (R41/R42, no PD controller), so an attached source
    # may offer 5 V / 3 A = 15.0 W. That is EXACTLY the assumed PS1 line with
    # zero margin (docs/EU-COMPLIANCE.md 4.7.7), and it is also well outside
    # this board's own copper: VBUS is 0.35 mm on 35 um finished outer foil,
    # which IPC-2221 puts at ~1.1 A for a 10 C rise.
    #
    # TPS259531 (the x1 suffix: AUTO-RETRY, ACTIVE-HIGH enable, 5.7 V clamp).
    # R64 = 1.78 kohm sets I_LIMIT = 1.09 / 1.17 / 1.24 A (TI SLVSE57C
    # Electrical Characteristics, tabulated at that exact value rather than
    # interpolated off the equation). Worst-case delivered power is bounded in
    # BOTH variables - 1.24 A x 5.7 V clamp = 7.1 W - which is what a PS
    # classification needs and what a PTC cannot give.
    #
    # >>> R64's VALUE IS THE CURRENT LIMIT. Do not "round it to 1.8k" and do
    # >>> not lower it. See production/README.md 5.1a item 6.
    'U12':  ('Kybos', 'TPS259531', 'TPS259531',
             'Package_SON:Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm',
             'C2155674'),
    'C48':  ('Device', 'C', '100nF', C0603, 'C14663'),   # IN, local decoupling
    'C49':  ('Device', 'C', '1uF', C0603, 'C15849'),     # OUT
    'R64':  ('Device', 'R', '1.78k', R, ''),             # ILM -> I_LIMIT
    # EN/UVLO divider. It is NOT optional and it is not only a UVLO setting:
    # VEN absolute maximum is 7 V while the part itself tolerates 20 V on IN,
    # so EN tied straight to VBUS would be destroyed by exactly the
    # over-voltage event the part is fitted to survive. 100k/43.2k gives
    # VEN = 0.3017 x VIN: the eFuse enables at VIN 3.98 V typical (3.75-4.21 V
    # over the threshold's own 1.13-1.27 V band), which is below USB's 4.75 V
    # minimum and above U3's 3.55 V UVLO start, and VEN reaches only 6.03 V at
    # a 20 V input. The divider draws 35 uA and only while USB is plugged in -
    # it hangs off VBUS, not off the cell.
    'R65':  ('Device', 'R', '100k', R, 'C25803'),
    'R67':  ('Device', 'R', '43.2k', R, ''),
    # MCP73833-FCI/UN, NOT -AMI/UN. Both are 4.20 V MSOP-10, but the -AMI
    # option ships with the safety timer set to ZERO HOURS - disabled. On a
    # charger for a user-fitted cell of unknown provenance, a safety timer is
    # exactly the feature you want, so -FCI (6 hours) is the correct order
    # code. [VERIFIED: DS22005B Product Identification System.]
    # Timer headroom: the CC phase is ~70% of capacity, so 6 h at 249 mA
    # covers a cell up to ~2000 mAh. That is a manual-specified limit.
    'U3':   ('Battery_Management', 'MCP73833-xxx-UN', 'MCP73833-FCI',
             'Package_SO:MSOP-10_3x3mm_P0.5mm', ''),
    # PROG sets the fast-charge current. [VERIFIED 2026-08-29 against the
    # PRIMARY document at last: Microchip MCP73833/4, DS22005B, (c) 2009,
    # docs/datasheets/MCP73833-4_Microchip_2009.pdf, SHA-256
    # e047b54a135360a95396e2f303a610ef761aea4c48b51e32de67b9c5a5071a75.
    # Equation 5-1: I_REG = 1000 V / R_PROG(kohm), mA. R43 = 4.02k -> 248.8 mA
    # NOMINAL. The regulation spec is +/-10% (DC Characteristics: 90/100/110
    # at PROG = 10k, 900/1000/1100 at PROG = 1.0k), so the WORST CASE is
    # 273.6 mA, or 276.4 mA with R43 1% low. Any worst-case sum - the VBUS
    # budget in docs/EU-COMPLIANCE.md 4.7.9 is one - must use 276.4, not 249.]
    #
    # The paragraph below was written for the TP4056 this design no longer
    # has, and its formula (1200/R) and its resistor (4.7k) are both from that
    # part. Kept as history, marked as history; the arithmetic that governs is
    # above.
    # TP4056 PROG: I_chg = 1200/R(kohm) mA. 4.7k -> ~255 mA. NOT 2k/600 mA:
    # 600 mA is 2C into the 300 mAh cell a user may fit to J3, and 600 mA of
    # charge plus the system load exceeds the 500 mA USB-C default budget
    # (the CC pulldowns advertise a sink but we cannot read Rp). 255 mA is
    # 0.85C/0.21C on the 300/1200 mAh cells and halves U3 dissipation.
    # I_REG = 1000 V / R_PROG(kohm)  ->  4.02k = 248.8 mA.
    # [VERIFIED: DS22005B Eq. 4-1 and 5-1.] 250 mA is deliberate, not a
    # default: it is what wets the rocker's silver contacts on every charge
    # cycle (>=100 mA is the usual figure for silver), and it keeps the
    # 6 hour safety timer ahead of a full charge.
    'R43':  ('Device', 'R', '4.02k', R, ''),
    # die pips (ROUND 7/8): SW=red 0/NO, NE=emerald 1/YES, C=blue STATUS,
    # NW/SE=white power/link. All GPIO-driven, active-low sink, LED4 pattern.
    'LED2': ('Device', 'LED', 'PIP_SW', LED1206, 'C2286'),
    'LED3': ('Device', 'LED', 'PIP_NE', LED1206, 'C965804'),
    'J3':   ('Connector_Generic', 'Conn_01x02', 'LiPo_JST-PH',
             'Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal', ''),
    # Power-path PMOS. Was drawn 'SI2301' with the SI2301CDS sourced against
    # it; the ordered part is now DMP2045U-7 for BOTH Q1 and Q4 (one line,
    # +/-12 V V_GS abs max vs the CDS's +/-8 V, and in stock - see
    # production/README.md 5.2). The VALUE names the real part so the BOM
    # cannot show a Value/Part contradiction an assembler stops the line over.
    'Q1':   ('Transistor_FET', 'Q_PMOS_GSD', 'DMP2045U', 'Package_TO_SOT_SMD:SOT-23', 'C459541'),
    # VBAT bypass. DS22005B: minimum 1 uF below 250 mA, minimum 4.7 uF above
    # it, and 4.7 uF recommended for constant-voltage loop stability with no
    # battery connected. We sit exactly on the 250 mA boundary, so 10 uF.
    'C25':  ('Device', 'C', '10uF', C0805, 'C15850'),
    'U8':   ('Power_Protection', 'USBLC6-2SC6', 'USBLC6-2SC6',
             'Package_TO_SOT_SMD:SOT-23-6', 'C2687116'),
    'J4':   ('Connector_Generic', 'Conn_01x02', 'PWR_ROCKER',
             'Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal', ''),
    'TP1':  ('Connector', 'TestPoint', 'N_AV', 'TestPoint:TestPoint_Pad_D1.5mm', ''),
    'TP2':  ('Connector', 'TestPoint', 'N_CMP', 'TestPoint:TestPoint_Pad_D1.5mm', ''),
    'TP3':  ('Connector', 'TestPoint', 'N_REF', 'TestPoint:TestPoint_Pad_D1.5mm', ''),
    'TP4':  ('Connector', 'TestPoint', 'BIT_A', 'TestPoint:TestPoint_Pad_D1.5mm', ''),
    'TP5':  ('Connector', 'TestPoint', 'BIT_B', 'TestPoint:TestPoint_Pad_D1.5mm', ''),
    'TP6':  ('Connector', 'TestPoint', '+18V', 'TestPoint:TestPoint_Pad_D1.5mm', ''),
    'TP7':  ('Connector', 'TestPoint', '+5VA', 'TestPoint:TestPoint_Pad_D1.5mm', ''),
    'TP8':  ('Connector', 'TestPoint', 'GND', 'TestPoint:TestPoint_Pad_D1.5mm', ''),
    'TP9':  ('Connector', 'TestPoint', 'GND', 'TestPoint:TestPoint_Pad_D1.5mm', ''),
    # --- added 2026-08-29, pre-fab: "this is the last rev" -----------------
    # TP10/11/12 remove a SYSTEMATIC ASYMMETRY, they are not convenience.
    # Channel A carried an exposed 1.5 mm ENIG pad on all three of its
    # sensitive nodes (N_AV via TP1, N_CMP via TP2, N_REF via TP3) and
    # channel B carried none. The two channels are meant to be statistically
    # equivalent; an exposed pad on a 1.24 MOhm node biased at ~6 uA is a
    # contamination site, and ORDER-REMARKS item 6 quantifies exactly that
    # mechanism (80 nA through a 100 MOhm residue film). (Item SIX: the wash
    # was item 5 until the chamfered-outline remark was inserted ahead of it.) Applied to ONE
    # channel it is a differential error - i.e. channel bias, the defect
    # class that presents as a statistical property rather than a failure.
    # Applied to both it is common mode. See docs/CHANNEL-SYMMETRY.md.
    'TP10': ('Connector', 'TestPoint', 'N_AV2', 'TestPoint:TestPoint_Pad_D1.5mm', ''),
    'TP11': ('Connector', 'TestPoint', 'N_CMP2', 'TestPoint:TestPoint_Pad_D1.5mm', ''),
    'TP12': ('Connector', 'TestPoint', 'N_REF2', 'TestPoint:TestPoint_Pad_D1.5mm', ''),
    # A TEST PAD ON N_EFUSE_ILM WAS ASKED FOR AND IS NOT HERE. Not an
    # oversight - measured, 2026-08-29. The ILM node has exactly four pieces
    # of copper (U12.7, R64.1 and the 1.45 mm of track between them) and it
    # sits in a pocket walled by R64 to the west, U3 to the east, C49 to the
    # south and an In2.Cu BIT_B diagonal running under the whole of it. Every
    # route out of that pocket severs the F.Cu GND pour bridge that carries
    # C49's ground return: with the stub in, audit_gnd_continuity.py reports
    # a 4.25 mm2 orphan "holding C49.2, connected to none" - i.e. the eFuse's
    # output capacitor loses its ground. Verified by removing ONLY that stub
    # and re-running: GND continuity PROVEN, 0 findings.
    # The doctrinal repairs do not apply either. A stitching via inside the
    # orphan cannot do better than 0.169 mm clearance anywhere in the region
    # (swept at 0.05 mm), against a 0.15 mm minimum; and via-in-pad on C49.2
    # would land on In2.Cu's BIT_B at 0.000 mm - it would short a data bit to
    # ground.
    # WHAT TO DO INSTEAD, on the first article: R64 pad 1 IS the ILM node and
    # is a bare 0603 land, 0.9 x 0.95 mm, with a full solder-mask opening. It
    # takes a multimeter probe directly. The EU-COMPLIANCE 4.7.9 acceptance
    # measurement is available; it just does not get its own pad.
    # UART0. Module pads 30/31 were entirely unrouted and USB-CDC was the
    # ONLY console: if the C6 does not enumerate there was no way into the
    # board at all. Two pads.
    'TP14': ('Connector', 'TestPoint', 'UART0_RX', 'TestPoint:TestPoint_Pad_D1.5mm', ''),
    'TP15': ('Connector', 'TestPoint', 'UART0_TX', 'TestPoint:TestPoint_Pad_D1.5mm', ''),
    # Q1 gate pulldown. 1k.
    #
    # This value has been derived TWICE and the second derivation moved it.
    # The original reasoning (10k, not 100k) was written when R27 sat on the
    # raw VBUS node, where C15's 10 uF was inside the discharge time constant
    # and 100k gave ~350 ms. The VBUS eFuse split moved R27 onto VBUS_SW, so
    # the capacitance it now discharges is C49's 1 uF, not C15's 10 uF - a
    # 10x improvement that arrived as a side effect and was never re-derived.
    #
    # The operating point that decides it: on USB unplug with a cell at or
    # below ~4.05 V the eFuse's UVLO (V_BUS ~3.65 V typ) opens BEFORE Q1's
    # body diode picks up, and VBUS_SW then decays only through R27 into C49.
    # At 10k that is tau ~10 ms and ~3 ms during which VSYS is clamped by the
    # body diode at V_BAT-0.7 ~ 2.9 V and +3V3 follows it down through the LDO
    # in dropout to ~2.85 V - BELOW the ESP32-C6's 3.0 V minimum recommended
    # supply (Espressif ESP32-C6-MINI-1 v1.5, Table 6-2). Worst case is a
    # corrupted flash write if one is in flight at unplug.
    # At 1k, tau ~1 ms and the excursion is ~0.3 ms.
    # Price: 5.7 mA from VBUS_SW, and ONLY while USB is plugged in - i.e.
    # never on battery, where the current would have mattered.
    'R27':  ('Device', 'R', '1k', R, 'C21190'),
    'D3':   ('Device', 'D_Schottky', 'PMEG2010AEH', SOD.replace('123', '123F'), ''),
    # --- regulators ---
    'U4':   ('Regulator_Linear', 'TLV75533PDBV', 'TLV75533P', 'Package_TO_SOT_SMD:SOT-23-5', ''),
    'C16':  ('Device', 'C', '1uF', C0603, 'C15849'),
    'C17':  ('Device', 'C', '1uF', C0603, 'C15849'),
    # --- HV rail: 7-stage Dickson charge pump, MCU-clocked ----------------
    # Replaces the TPS61040 boost (U5, L1, D4, R28, R29, R30, C18) and the
    # 78L05 (U6). The point is the INDUCTOR: L1 put a switching magnetic
    # near-field 49 mm from a 1 Mohm avalanche bias node, and rev B's EMC
    # assessment is a whole-product RED Art. 3(1)(b) campaign with the radio
    # and the converter running together.
    #
    # WHY A PUMP CAN DO THIS JOB AND NOT THE OTHER ONE. For an N-stage
    # Dickson the switching loss and the output impedance are locked
    # together:  P_sw = N^2 * Vin^2 / R_out.  Frequency and capacitance drop
    # out, so there is nothing to tune. At N=7 from 3.3 V:
    #     +18V rail, 16 uA  -> R_out 275k is fine -> P_sw 1.9 mW   VIABLE
    #     +5VA rail, 1.2 mA -> R_out 2.4k needed  -> P_sw 222 mW   NOT
    # which is why +5VA is re-sourced from the existing LM2775 below and is
    # NOT hung off this rail. The load was measured off the netlist, not
    # assumed: 2 x 8 uA of zener bias here, against 2 x (350 uA collector +
    # 40 uA base divider) + 50 uA of comparator dividers + ~400 uA of LM393
    # there.
    #
    # Clock: MCPWM complementary pair off RC_FAST_CLK / 27 = 648.15 kHz. The
    # divider is chosen for the largest NOMINAL alias margin against the
    # 100 kHz sampler - 3.70 kHz at the 2nd harmonic. No divider holds all 20
    # harmonics above 3 kHz across the RC's +-5% drift; that is arithmetic,
    # not a design failure, and the drift is the mechanism: a harmonic that
    # sweeps does not accumulate into a DC bias the way a parked one does.
    # 1.000 MHz and 250 kHz both alias to exactly DC - the trap this avoids.
    #
    # 7 x 68 pF at 648 kHz draws 1.0 mA of drive, so the GPIOs drive the
    # ladder DIRECTLY - no buffer, and no series damping resistors either.
    # Edge rate is set in FIRMWARE instead, by selecting the ESP32-C6's
    # WEAKEST GPIO drive strength (5 mA) on IO7/IO14: 5 mA into the 272 pF a
    # phase presents is ~180 ns for the 3.3 V swing, 12% of the 1.54 us
    # period. That is a firmware requirement with a measured reason, not a
    # preference - see docs/REVB-INTERFACE.md. Two discrete resistors would
    # have done the same job and cost two parts and a placement fight.
    'D6':   ('Device', 'D', '1N4148W', SOD, 'C81598'),
    'D7':   ('Device', 'D', '1N4148W', SOD, 'C81598'),
    'D8':   ('Device', 'D', '1N4148W', SOD, 'C81598'),
    'D9':   ('Device', 'D', '1N4148W', SOD, 'C81598'),
    'D10':  ('Device', 'D', '1N4148W', SOD, 'C81598'),
    'D11':  ('Device', 'D', '1N4148W', SOD, 'C81598'),
    'D12':  ('Device', 'D', '1N4148W', SOD, 'C81598'),
    'D13':  ('Device', 'D', '1N4148W', SOD, 'C81598'),
    # C0G, not X7R: an X7R 68 pF would be fine on tolerance but the ladder's
    # output voltage is set by these, and C0G costs nothing at this value.
    'C40':  ('Device', 'C', '68pF/50V', C0603, 'C1680'),
    'C41':  ('Device', 'C', '68pF/50V', C0603, 'C1680'),
    'C42':  ('Device', 'C', '68pF/50V', C0603, 'C1680'),
    'C43':  ('Device', 'C', '68pF/50V', C0603, 'C1680'),
    'C44':  ('Device', 'C', '68pF/50V', C0603, 'C1680'),
    'C45':  ('Device', 'C', '68pF/50V', C0603, 'C1680'),
    'C46':  ('Device', 'C', '68pF/50V', C0603, 'C1680'),
    'C47':  ('Device', 'C', '100nF', C0603, 'C14663'),
    # The pump's 3V3 tap is fenced off the MCU rail. 1.0 mA of switched drive
    # current has to come from somewhere, and it must not come through the
    # module's decoupling.
    'FB2':  ('Device', 'FerriteBead', 'FB_600R@100MHz',
             'Inductor_SMD:L_0805_2012Metric', ''),
    'C19':  ('Device', 'C', '4.7uF/50V', 'Capacitor_SMD:C_1206_3216Metric', 'C29823'),
    # --- +5VA: re-sourced from the LM2775 UI rail, not from the HV rail ----
    # R66 + C2 is the 2 MHz filter, and it is here INSTEAD of an LDO on
    # purpose. Measured at 2 MHz: this RC gives 75.8 dB; a micropower LDO's
    # PSRR is 20-30 dB, because a regulator is a control loop and its loop
    # gain is gone by then. The LM2775's fixed 5 V output leaves no headroom
    # to post-regulate anyway. Cost: 56 mV of rail at 1.2 mA.
    # A SECOND LM2775 was the obvious alternative and is rejected: no
    # regulated 5 V charge pump in the survey has a sync input, so two of
    # them are two free-running ~2 MHz oscillators that BEAT at a difference
    # frequency set by manufacturing spread. KYB-28 is already an
    # intermodulation signature; manufacturing another one by construction
    # is not a trade.
    'R66':  ('Device', 'R', '47', R, 'C25190'),
    'C23':  ('Device', 'C', '100nF/50V', C0603, ''),   # pump output HF decoupling
    'C24':  ('Device', 'C', '1uF', C0603, 'C15849'),
    'FB1':  ('Device', 'FerriteBead', 'FB_600R@100MHz', 'Inductor_SMD:L_0805_2012Metric', 'C1017'),
    'C2':   ('Device', 'C', '10uF', C0805, 'C15850'),
    'C14':  ('Device', 'C', '100nF', C0603, 'C14663'),
    'R1':   ('Device', 'R', '1k', R, 'C21190'),
    'C1':   ('Device', 'C', '4.7uF/50V', 'Capacitor_SMD:C_1206_3216Metric', 'C29823'),
    # --- MCU ---
    'U1':   ('RF_Module', 'ESP32-C6-MINI-1', 'ESP32-C6-MINI-1',
             'RF_Module:ESP32-C6-MINI-1', 'C5736265'),
    'R32':  ('Device', 'R', '10k', R, 'C25804'),
    'C20':  ('Device', 'C', '1uF', C0603, 'C15849'),
    'SW1':  ('Switch', 'SW_Push', 'RESET', BTN, 'C221871'),
    'R33':  ('Device', 'R', '10k', R, 'C25804'),
    'SW2':  ('Switch', 'SW_Push', 'BOOT', BTN, 'C221871'),
    'C21':  ('Device', 'C', '10uF', C0805, 'C15850'),
    'C22':  ('Device', 'C', '100nF', C0603, 'C14663'),
    'LED4': ('Device', 'LED', 'STATUS', LED1206, 'C965807'),
    'R34':  ('Device', 'R', '10k', R, 'C25804'),
    # --- collapse button + new pips (ROUND 8 design of record) ---
    'LED5': ('Device', 'LED', 'PIP_NW', LED1206, 'C2290'),
    'LED6': ('Device', 'LED', 'PIP_SE', LED1206, 'C2290'),
    'R46':  ('Device', 'R', '100k', R, 'C25803'),   # N_CHRG sense pullup
    'R47':  ('Device', 'R', '100k', R, 'C25803'),   # N_STDBY sense pullup
    # Kailh Choc v1 (CPG1350), ~50-60 gf tactile. Footprint vendored from
    # kiswitch under MIT - see schematics/footprints/README.md. Must be the
    # V1 land, NOT V1V2: the dual-compatibility variant adds a second set of
    # pin holes that is not interchangeable with the v1-only land.
    # The three mounting holes are non-plated and go in a SEPARATE drill
    # programme; plating them fouls the switch's plastic bosses.
    'SW3':  ('Switch', 'SW_Push', 'COLLAPSE',
             'kybos:SW_Kailh_Choc_V1_1.00u', ''),
    'R37':  ('Device', 'R', '10k', R, 'C25804'),    # BTN pullup
    'R38':  ('Device', 'R', '1k', R, 'C21190'),     # BTN series (ESD/edge-rate)
    'C26':  ('Device', 'C', '100nF', C0603, 'C14663'),  # BTN debounce/ESD
    'D5':   ('Device', 'D_TVS', 'CDSOD323-T03SC', SOD.replace('123', '323'), ''),
    'R48':  ('Device', 'R', '1M', R, 'C22935'),
    'R49':  ('Device', 'R', '1M', R, 'C22935'),
    'C27':  ('Device', 'C', '100nF', C0603, 'C14663'),
    'R13':  ('Device', 'R', '10k', R, 'C25804'),
    'R23':  ('Device', 'R', '10k', R, 'C25804'),
    # --- analog front-end (bench-validated topology, SMT) ---
    'U2':   ('Comparator', 'LM393', 'LM393', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'C7955'),
    'C8':   ('Device', 'C', '100nF', C0603, 'C14663'),
    # 1.24M, not the bench's 1M. The pump's rail settles at 19.87 V, not
    # 18.0: open-circuit 8 x (3.3 - 0.5) = 22.4 V less 159k of Dickson
    # output impedance. Solving the loop with the zener at 10 V gives
    # 7.96 uA per chain through 1.24M - the bias the bench was validated
    # at. Changing the RAIL and leaving the resistor would have moved the
    # noise source's operating point by 24%.
    'R2':   ('Device', 'R', '1.24M', R, ''),
    'D1':   ('Device', 'D_Zener', 'MMSZ5240B', SOD, 'C19077425'),
    'C3':   ('Device', 'C', '100nF', C0603, 'C14663'),
    'R5':   ('Device', 'R', '100k', R, 'C25803'),
    'R61':  ('Device', 'R', '10k', R, 'C25804'),
    'R62':  ('Device', 'R', '10k', R, 'C25804'),
    'R63':  ('Device', 'R', '5.1k', R, 'C23186'),
    'Q2':   ('Transistor_BJT', 'Q_NPN_BEC', 'MMBT2222A', 'Package_TO_SOT_SMD:SOT-23', 'C82460'),
    'R7':   ('Device', 'R', '5.1k', R, 'C23186'),
    'R8':   ('Device', 'R', '1k', R, 'C21190'),
    'R9':   ('Device', 'R', '100', R, 'C22775'),
    'C4':   ('Device', 'C', '10uF', C0805, 'C15850'),
    'C5':   ('Device', 'C', '22pF', C0603, 'C1653'),
    'C6':   ('Device', 'C', '100nF', C0603, 'C14663'),
    'R10':  ('Device', 'R', '100k', R, 'C25803'),
    'R11':  ('Device', 'R', '100k', R, 'C25803'),
    'R12':  ('Device', 'R', '10k', R, 'C25804'),
    'C7':   ('Device', 'C', '100nF', C0603, 'C14663'),
    'R14':  ('Device', 'R', '1.24M', R, ''),   # see R2
    'D2':   ('Device', 'D_Zener', 'MMSZ5240B', SOD, 'C19077425'),
    'C9':   ('Device', 'C', '100nF', C0603, 'C14663'),
    'R15':  ('Device', 'R', '100k', R, 'C25803'),
    'R161': ('Device', 'R', '10k', R, 'C25804'),
    'R162': ('Device', 'R', '10k', R, 'C25804'),
    'R163': ('Device', 'R', '5.1k', R, 'C23186'),
    'Q3':   ('Transistor_BJT', 'Q_NPN_BEC', 'MMBT2222A', 'Package_TO_SOT_SMD:SOT-23', 'C82460'),
    'R17':  ('Device', 'R', '5.1k', R, 'C23186'),
    'R18':  ('Device', 'R', '1k', R, 'C21190'),
    'R19':  ('Device', 'R', '100', R, 'C22775'),
    'C10':  ('Device', 'C', '10uF', C0805, 'C15850'),
    'C11':  ('Device', 'C', '22pF', C0603, 'C1653'),
    'C12':  ('Device', 'C', '100nF', C0603, 'C14663'),
    'R20':  ('Device', 'R', '100k', R, 'C25803'),
    'R21':  ('Device', 'R', '100k', R, 'C25803'),
    'R22':  ('Device', 'R', '10k', R, 'C25804'),
    'C13':  ('Device', 'C', '100nF', C0603, 'C14663'),

    # --- rev B: cell protection, reverse polarity, master-switch interface ---
    # The reverse-polarity FET sits between J3 pin 1 and EVERYTHING - the bulk
    # cap, the sense divider and the charger's BAT pin. Anything on the
    # connector side of it is still exposed to a reversed cell and the
    # protection is decorative (docs/EU-COMPLIANCE.md 4.3).
    # This is NOT a weaker version of "use a keyed connector": the cells in
    # docs/sourcing.md arrived with MIRRORED PIN ASSIGNMENTS INSIDE
    # CORRECTLY-KEYED PH 2.0 HOUSINGS, four times. No keying defeats a vendor
    # who crimps the housing backwards. The FET is the only measure that
    # addresses the failure actually observed on this bench.
    # Value follows the ordered part (DMP2045U-7, shared line with Q1): the
    # drawn DMP2035U-7 hit an obsolescence trap (restock ~March 2027).
    'Q4':   ('Transistor_FET', 'Q_PMOS_GSD', 'DMP2045U', 'Package_TO_SOT_SMD:SOT-23', 'C459541'),
    'R50':  ('Device', 'R', '100k', R, ''),
    # C28 across gate-source gives the ~1 ms turn-on ramp (tau = R50 x C28 =
    # 1.0 ms). This is NOT arc protection - below ~12 V a silver contact cannot
    # sustain an arc at all. It stops bounce-induced resistive micro-welding as
    # the rocker closes into the bulk capacitance, and the brown-out reset that
    # the inrush would otherwise cause.
    'C28':  ('Device', 'C', '10nF', C0603, ''),
    # S-8240ADQ: OV 4.280/4.080, UV 2.800/3.200, 0 V battery charge INHIBITED
    # (a collapsed cell of unknown provenance must not be charged), discharge
    # overcurrent 0.050 V. SOT-23-6 with VISIBLE SOLDER FILLETS - chosen over
    # the cheaper BQ29700DSER, whose leadless DSE package cannot be optically
    # inspected. On the one part carrying the whole hardware safety argument
    # for a stranger's lithium cell, an uninspectable joint is the wrong trade.
    'U9':   ('Kybos', 'S-8240A', 'S-8240ADQ', 'Package_TO_SOT_SMD:SOT-23-6', ''),
    # Common-drain dual N-ch in the cell NEGATIVE leg. Vgs(th) must be <= the
    # overdischarge detection voltage (2.800 V) or discharge stops before
    # overdischarge is ever detected.
    # Q5 REPLACED 2026-08-28 (owner-approved; production/README.md 5.1). The
    # drawn DMG1024UV was the WRONG PART, not a footprint mismatch: a
    # signal-level dual (450 mOhm @ 4.5 V) whose ~0.9 Ohm round trip put the
    # S-8240A's over-current trip at 56 mA against this board's own 249 mA
    # charge current - it would have false-tripped on every normal charge.
    # DMG9926UDM-7: 32 mOhm max @ V_GS 2.5 V, 20 V, +/-8 V V_GS, 4.2 A,
    # AEC-Q101 (Diodes DS31770 Rev. 4-2, read directly). Trip becomes
    # 0.050 V / 0.064 Ohm = ~0.78 A against 249 mA - 3.1x headroom.
    # The SOT-23-6 LAND IS UNCHANGED; what changes is the symbol pin order
    # (S1 D S2 G2 D G1 - every real SOT-26 common-drain dual puts the drains
    # on pins 2 and 5) and the five local traces. Symbol is generated in
    # kybos.kicad_sym (gen_kybos_syms.py) from the datasheet pin table.
    # WARNING: the MCC SIL2300 alternate has MIRRORED gate assignments
    # (4=G1, 6=G2) and is NOT a drop-in substitute.
    'Q5':   ('Kybos', 'DMG9926UDM', 'DMG9926UDM',
             'Package_TO_SOT_SMD:SOT-23-6', 'C156289'),
    # Protector VDD series resistor. ABLIC's own typical is 330 Ohm and it is
    # WRONG HERE: R52 sits on VBAT, the raw connector node, UPSTREAM of the
    # reverse-polarity FET - the one place Q4 protects nothing. On a reversed
    # user-fitted cell it is the only thing limiting current while U9 sits
    # 3.4-3.9 V beyond absolute maximum. 330 Ohm is correct for the circuit
    # ABLIC designed (a pack-internal IC with a soldered cell); this board
    # added a reversible connector, a fault case their application circuit
    # does not have. 1 k limits the reverse fault to ~3.5 mA (with D14
    # clamping the voltage); delay-time shift from the larger R*C29 is inside
    # the S-8240A's tolerance (docs/EU-COMPLIANCE.md 4.3).
    'R52':  ('Device', 'R', '1k', R, ''),
    'C29':  ('Device', 'C', '100nF', C0603, ''),
    # Reverse-cell clamp across the protector's supply: anode BATT_NEG (U9
    # VSS), cathode N_PROT_VDD. R52 only LIMITS the reverse fault current;
    # without this clamp U9 still sits 3.4-3.9 V past absolute maximum,
    # continuously, on a reversed cell. PMEG2010AEH is already on this BOM as
    # D3, so this adds a designator, not a line. RANGE-LIMITED: V_F rises
    # ~1.5 mV/degC as temperature falls - ~260 mV at 0 degC against U9's
    # -0.3 V limit, marginal below -15 degC. Correct only inside the declared
    # 0..+40 degC ambient range.
    'D14':  ('Device', 'D_Schottky', 'PMEG2010AEH', SOD.replace('123', '123F'), ''),
    'R53':  ('Device', 'R', '470', R, ''),
    # Charger thermistor. Sits on the BOARD UNDERSIDE over the cell pocket with
    # a compliant thermal pad - no wires, no extra connector, and a located
    # enclosure feature rather than a blob of goo at assembly.
    'RT1':  ('Device', 'Thermistor_NTC', '10k_B3380', R, ''),
    # THERM is NOT a ratiometric divider against VDD - that was my error. The
    # MCP73833 drives a 50 uA current source into the pin and compares against
    # FIXED 1.23 V and 0.25 V thresholds, deliberately supply-independent, so
    # the network is designed to present 24 kohm at the cold limit and 5 kohm
    # at the hot limit. [VERIFIED: DS22005B 5.1.4 and 6.1.1.6.]
    #   R58 in SERIES with THERM; R59 in PARALLEL with the NTC to VSS.
    # Solved for a Murata NCP15XH103F03RC (10k, beta 3380): R_cold(0C) =
    # 28.23k, R_hot(45C) = 4.90k gives R58 = 249R, R59 = 150k.
    # Window 0-45 C, not the datasheet example's 0-50: 45 C is the
    # conservative upper limit for a cell whose provenance we do not know,
    # and it is what the GPSR risk assessment wants to be able to state.
    'R58':  ('Device', 'R', '249', R, ''),
    'R59':  ('Device', 'R', '150k', R, ''),

    # --- rev B: pip drive ---------------------------------------------------
    # The per-channel 8-bit current DAC is the whole reason for this part. It
    # lets brightness be set by CURRENT, so the pips run at DC with PWM parked
    # at full scale - which removes the LED PWM carrier entirely. That is the
    # structural fix for KYB-28: rev A's intermodulation got WORSE when the
    # carrier moved 5 kHz -> 25 kHz, the signature of intermodulation rather
    # than a carrier you can relocate. You cannot relocate it; you delete it.
    'U10':  ('Kybos', 'PCA9955B', 'PCA9955B',
             'Package_SO:NXP_HTSSOP-28-1EP_4.4x9.7mm_P0.65mm_EP2.2x3.4mm', ''),
    # REXT 3.0k -> IO_max = 255 x (0.9/4) / 3.0 = 19.1 mA/channel. Deliberately
    # <= 3k: above that the datasheet's open/short LOAD DETECTION stops being
    # trustworthy, and that detection turns the pip driver into something that
    # can self-test the product's primary output in production and in the field.
    'R54':  ('Device', 'R', '3.0k', R, ''),
    'R55':  ('Device', 'R', '2.2k', R, ''),
    'R56':  ('Device', 'R', '2.2k', R, ''),
    'R57':  ('Device', 'R', '10k', R, ''),
    'C30':  ('Device', 'C', '100nF', C0603, ''),
    'C31':  ('Device', 'C', '10uF', C0805, ''),
    # 5 V UI rail. Inductorless, so no magnetic near-field, and PFM is tied LOW
    # (forced PWM) so the frequency is a fixed 2 MHz rather than load-dependent.
    # 2 MHz is exactly 20x the 100 kHz sample rate and aliases to DC, which is
    # the least bad place for it. Idle current is handled by switching the rail
    # OFF via EN, not by letting it hunt in PFM.
    'U11':  ('Regulator_SwitchedCapacitor', 'LM2775DSG', 'LM2775',
             'Package_SON:Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm', ''),
    'C32':  ('Device', 'C', '10uF', C0805, ''),
    # COUT must be >=10 V rated per the datasheet; specified 16 V because a
    # 10 uF 10 V part delivers only ~2 uF at 5 V bias and the part needs >=2 uF
    # of EFFECTIVE output capacitance to stop PFM/PWM transition toggling.
    'C33':  ('Device', 'C', '10uF/16V', C0805, ''),
    'C34':  ('Device', 'C', '1uF', C0603, ''),
    # Piezo, not a magnetic buzzer: ~1-3 mA against 30-90 mA, and a capacitive
    # load does not slam the rail. Driven DIFFERENTIALLY from two GPIOs in
    # antiphase for +6 dB at 3.3 V with zero extra parts. HARD-SILENT during
    # acquisition - a firmware invariant with a health-test assertion, not a
    # convention.
    'BZ1':  ('Device', 'Buzzer', 'PIEZO', 'Buzzer_Beeper:Buzzer_CUI_CPT-9019S-SMT', ''),
}

# ---------------------------------------------------------------------------
# SOURCING (rev B): Eurocircuits first article, Digi-Key/Mouser/Farnell/RS/TME.
# NOT LCSC. Two kinds of line:
#
#   * Passives carry a GENERIC characteristic string (package, value,
#     tolerance, voltage, dielectric). Eurocircuits' GPR/GPC generics are free,
#     so naming an MPN for a 100nF 0603 costs money and buys nothing.
#   * Circuit-critical parts carry a real MPN + Manufacturer + Distributor +
#     DistributorPN, because the design depends on THAT part's behaviour and
#     because REACH Art. 33 evidence is collected per component article
#     (docs/EU-COMPLIANCE.md 3.4) - a named part with a declaration on file is
#     the only thing that bounds that obligation.
#
# The LCSC property is retained alongside: it is no longer the primary source
# but the JLCPCB path still works for a cheap second batch, and deleting a
# verified part number to prove a point is not an improvement.
# ---------------------------------------------------------------------------

# ref -> (MPN, Manufacturer, Distributor, DistributorPN)
# '' for DistributorPN means "stocked, order code not yet captured".
SOURCING = {
    # PORTED BACK from qreg_components.json on 2026-08-28. The 2026-08-27
    # sourcing pass (production/README.md 5.2) was made by editing the JSON
    # hand-off directly, so ONE regeneration of the schematic would have
    # silently reverted 55 sourced lines to the stale table that used to
    # live here - the exact both-halves-drift failure this repo documents.
    # This dict is now the single source again; edit it HERE, never the JSON.
    # The ladder's diode (D6-D13): Vf sets the rail - a Schottky would
    # overshoot and a 1N4148 at ~0.5 V at these microamp currents lands it
    # where the arithmetic says.
    'BZ1': ('CPT-9019S-SMT-TR', 'Same Sky (CUI Devices)', 'Digi-Key', '102-3761-2-ND'),
    'C1':  ('CL31B475KBHNFNE', 'Samsung Electro-Mechanics', 'Digi-Key', '1276-3179-1-ND'),
    'C5':  ('C0603C220J5GACTU', 'Kemet', 'Digi-Key', '399-C0603C220J5GACTUCT-ND'),
    'C11': ('C0603C220J5GACTU', 'Kemet', 'Digi-Key', '399-C0603C220J5GACTUCT-ND'),
    'C19': ('CL31B475KBHNFNE', 'Samsung Electro-Mechanics', 'Digi-Key', '1276-3179-1-ND'),
    'C23': ('GRM188R72A104KA35D', 'Murata', 'Digi-Key', '490-3285-1-ND'),
    'C28': ('GRM188R72A103KA01D', 'Murata', 'Digi-Key', '490-GRM188R72A103KA01DCT-ND'),
    'C33': ('KGM21AR71C106KU', 'Kyocera AVX', 'Digi-Key', '478-KGM21AR71C106KUCT-ND'),
    'C40': ('C0603C680J5GACTU', 'Kemet', 'Digi-Key', '399-C0603C680J5GACTUCT-ND'),
    'C41': ('C0603C680J5GACTU', 'Kemet', 'Digi-Key', '399-C0603C680J5GACTUCT-ND'),
    'C42': ('C0603C680J5GACTU', 'Kemet', 'Digi-Key', '399-C0603C680J5GACTUCT-ND'),
    'C43': ('C0603C680J5GACTU', 'Kemet', 'Digi-Key', '399-C0603C680J5GACTUCT-ND'),
    'C44': ('C0603C680J5GACTU', 'Kemet', 'Digi-Key', '399-C0603C680J5GACTUCT-ND'),
    'C45': ('C0603C680J5GACTU', 'Kemet', 'Digi-Key', '399-C0603C680J5GACTUCT-ND'),
    'C46': ('C0603C680J5GACTU', 'Kemet', 'Digi-Key', '399-C0603C680J5GACTUCT-ND'),
    'D1':  ('MMSZ5240BT1G', 'onsemi', 'Digi-Key', 'MMSZ5240BT1GOSCT-ND'),
    'D2':  ('MMSZ5240BT1G', 'onsemi', 'Digi-Key', 'MMSZ5240BT1GOSCT-ND'),
    # 1727-PMEG2010AEH,115CT-ND, NOT '1157670'. Until 2026-08-29 both these
    # rows carried the bare 7-digit code 1157670, which is Digi-Key's internal
    # PRODUCT-DETAIL ID (the trailing number in the /products/detail/ URL) and
    # is NOT orderable - you cannot put it in a cart or on a purchase order.
    # It was the only row in the file whose distributor part number did not
    # match its named distributor's format; every other Digi-Key line ends
    # -ND. This file is the RoHS/REACH technical-file BOM, whose whole purpose
    # is that every line has a declaration behind it, so an unorderable code
    # is a hole in the declaration rather than a typo. Verified against
    # digikey.com's own part page 2026-08-29; CT is cut tape, matching the
    # other CT-ND rows here. assert_distributor_pn_format() below now refuses
    # the bare-ID shape outright.
    'D3':  ('PMEG2010AEH,115', 'Nexperia', 'Digi-Key',
            '1727-PMEG2010AEH,115CT-ND'),
    'D5':  ('CDSOD323-T03SC', 'Bourns', 'Digi-Key', 'CDSOD323-T03SCCT-ND'),
    'D6':  ('1N4148W-7-F', 'Diodes Incorporated', 'Digi-Key', '1N4148W-FDICT-ND'),
    'D7':  ('1N4148W-7-F', 'Diodes Incorporated', 'Digi-Key', '1N4148W-FDICT-ND'),
    'D8':  ('1N4148W-7-F', 'Diodes Incorporated', 'Digi-Key', '1N4148W-FDICT-ND'),
    'D9':  ('1N4148W-7-F', 'Diodes Incorporated', 'Digi-Key', '1N4148W-FDICT-ND'),
    'D10': ('1N4148W-7-F', 'Diodes Incorporated', 'Digi-Key', '1N4148W-FDICT-ND'),
    'D11': ('1N4148W-7-F', 'Diodes Incorporated', 'Digi-Key', '1N4148W-FDICT-ND'),
    'D12': ('1N4148W-7-F', 'Diodes Incorporated', 'Digi-Key', '1N4148W-FDICT-ND'),
    'D13': ('1N4148W-7-F', 'Diodes Incorporated', 'Digi-Key', '1N4148W-FDICT-ND'),
    'D14': ('PMEG2010AEH,115', 'Nexperia', 'Digi-Key',
            '1727-PMEG2010AEH,115CT-ND'),   # see D3
    'FB1': ('742792040', 'Wurth Elektronik', 'Digi-Key', '732-1620-1-ND'),
    'FB2': ('742792040', 'Wurth Elektronik', 'Digi-Key', '732-1620-1-ND'),
    'J2':  ('USB4105-GF-A', 'GCT', 'Digi-Key', '2073-USB4105-GF-ACT-ND'),
    'J3':  ('S2B-PH-SM4-TB(LF)(SN)', 'JST', 'Digi-Key', '455-S2B-PH-SM4-TBCT-ND'),
    'J4':  ('S2B-PH-SM4-TB(LF)(SN)', 'JST', 'Digi-Key', '455-S2B-PH-SM4-TBCT-ND'),
    'LED2':('150120RS75000', 'Wurth Elektronik', 'Digi-Key', '732-4991-1-ND'),
    'LED3':('150120GS75000', 'Wurth Elektronik', 'Digi-Key', '732-4990-1-ND'),
    'LED4':('150120BS75000', 'Wurth Elektronik', 'Digi-Key', '732-4989-1-ND'),
    'LED5':('QBLP650-IW', 'QT Brightek', 'Digi-Key', '1516-1164-1-ND'),
    'LED6':('QBLP650-IW', 'QT Brightek', 'Digi-Key', '1516-1164-1-ND'),
    'Q1':  ('DMP2045U-7', 'Diodes Incorporated', 'Digi-Key', 'DMP2045U-7DICT-ND'),
    'Q2':  ('MMBT2222ALT1G', 'onsemi', 'Digi-Key', 'MMBT2222ALT1GOSCT-ND'),
    'Q3':  ('MMBT2222ALT1G', 'onsemi', 'Digi-Key', 'MMBT2222ALT1GOSCT-ND'),
    'Q4':  ('DMP2045U-7', 'Diodes Incorporated', 'Digi-Key', 'DMP2045U-7DICT-ND'),
    'Q5':  ('DMG9926UDM-7', 'Diodes Incorporated', 'Digi-Key', 'DMG9926UDMDICT-ND'),
    'R2':  ('RC0603FR-071M24L', 'Yageo', 'Digi-Key', '13-RC0603FR-071M24LCT-ND'),
    'R14': ('RC0603FR-071M24L', 'Yageo', 'Digi-Key', '13-RC0603FR-071M24LCT-ND'),
    'RT1': ('NCU18XH103F60RB', 'Murata', 'Digi-Key', '7363023-ND'),
    'SW1': ('430182050816', 'Wurth Elektronik', 'Digi-Key', '732-7005-1-ND'),
    'SW2': ('430182050816', 'Wurth Elektronik', 'Digi-Key', '732-7005-1-ND'),
    'U1':  ('ESP32-C6-MINI-1-N4', 'Espressif Systems', 'Digi-Key', '1965-ESP32-C6-MINI-1-N4CT-ND'),
    'U2':  ('LM393DR', 'Texas Instruments', 'Digi-Key', '296-1015-1-ND'),
    'U3':  ('MCP73833-FCI/UN', 'Microchip', 'Digi-Key', 'MCP73833-FCI/UN-ND'),
    'U4':  ('TLV75533PDBVR', 'Texas Instruments', 'Digi-Key', '296-50411-1-ND'),
    'U7':  ('USBLC6-2SC6', 'STMicroelectronics', 'Digi-Key', '497-5235-1-ND'),
    'U8':  ('USBLC6-2SC6', 'STMicroelectronics', 'Digi-Key', '497-5235-1-ND'),
    'U9':  ('S-8240ADQ-M6T1U', 'ABLIC', 'Digi-Key', '1662-S-8240ADQ-M6T1UCT-ND'),
    'U10': ('PCA9955BTW/Q900J', 'NXP', 'Digi-Key', '568-12501-1-ND'),
    'U11': ('LM2775DSGT', 'Texas Instruments', 'Digi-Key', '296-42149-1-ND'),
    # U12's Digi-Key catalogue number was READ OFF THE PRODUCT PAGE BY THE
    # OWNER on 2026-08-29 and supplied directly, which is why this line is no
    # longer the LCSC exception it was when it landed. Digi-Key returns a bot
    # page to curl, so no agent in this project could verify it - and this
    # project has already had one tool invent a complete part report from
    # exactly that failure, so an unverified order code was refused rather
    # than guessed. A human with a browser closed it.
    #   296-51894-1-ND  cut tape (CT)      <- USED, matches U4 and U11
    #   296-51894-2-ND  tape and reel (TR)
    #   296-51894-6-ND  Digi-Reel
    # Cut tape is the house style for every other TI part on this BOM.
    # LCSC C2155674 is retained in the comment as the VERIFIED cross-check:
    # the jlcsearch record returns MPN TPS259531DSGR in WSON-8-EP(2x2) with
    # "2.7V~18V" and "34mOhm", matching TI SLVSE57C exactly.
    'U12': ('TPS259531DSGR', 'Texas Instruments', 'Digi-Key', '296-51894-1-ND'),
    # R64/R65/R67 are in gen_production.CRITICAL - not because a generic is
    # electrically wrong (a 1% thick-film 0603 is exactly right for all three)
    # but because their VALUES are the current limit and the enable threshold,
    # and a value substitution is the one thing no check on this board can
    # see. CRITICAL demands a real order code, so they get the Eurocircuits
    # generic they would have got anyway - the same number gen_production
    # derives from the value - and keep the reason attached to the line.
    'R64': ('GPR06031K78', 'Eurocircuits', 'Eurocircuits', 'GPR06031K78'),
    'R65': ('GPR0603100K', 'Eurocircuits', 'Eurocircuits', 'GPR0603100K'),
    'R67': ('GPR060343K2', 'Eurocircuits', 'Eurocircuits', 'GPR060343K2'),
}


# Designators with NO orderable distributor path, with the reason recorded.
# Dumped as _BLOCKED into qreg_components.json; gen_production marks them
# BLOCKED - DO NOT POPULATE and verify_fab_package requires the BOM's BLOCKED
# lines to match this table exactly, in both directions.
# Q5 LEFT THIS TABLE 2026-08-28: DMG9926UDM-7 is real, sourced and drawn.
# Designators the assembler must LEAVE EMPTY, each with the real reason.
# `just fab` exits 2 while this table is non-empty: "built and self-consistent,
# but not orderable as a complete turnkey assembly". The bare-board half of the
# order is unaffected by it.
#
# SW3's entry was rewritten on 2026-08-29. The old one said "NO DISTRIBUTOR
# PATH ... returns nothing on LCSC", which docs/SW3-SOURCING.md had already
# shown to be wrong on two counts (LCSC lists it as C400229/30/31 at zero
# stock, and splitkb has EU stock at EUR 0.82). Leaving a stale reason in
# place is worse than having none: the moment somebody reads commit 77185ad
# ("SW3 is not blocked: it is stocked in the EU and machine-solderable") and
# unblocks the position on the strength of the title, the switch goes through
# the aqueous wash - and THAT is the reason that actually matters.
BLOCKED = {
    'SW3': ('DO NOT POPULATE ON THE LINE - PROCESS SEQUENCE, NOT SOURCING. '
            'Kailh CPG135001 (Choc v1) IS available: LCSC C400229/30/31 '
            '(0 stock at time of writing) and splitkb.com EU stock at EUR '
            '0.82, and Kailh publish a wave-solder profile for it. It is '
            'excluded because its datasheet section 4 precaution 1 says '
            '"After switches were soldered, please be careful not to clean '
            # item 6, not 5 - see the note in gen_production.py's BLOCKED
            # note. This string ships in qreg_bom_distributor.csv.
            'switches with solvent", and ORDER-REMARKS item 6 requires an '
            'aqueous post-assembly wash for the 1 MOhm-class analogue bias '
            'nodes. The two cannot both happen to one board in the usual '
            'order. SW3 IS THEREFORE FITTED AND SOLDERED AFTER THE WASH, '
            'by us or by the assembler as a final operation - see '
            'ORDER-REMARKS item 11. Its three NON-PLATED mounting holes must '
            'still be drilled unplated (ORDER-REMARKS item 2). It is '
            'consigned: it needs its own purchase record in the technical '
            'file.'),
}

# Capacitor dielectric + voltage by (footprint, value). Rev A recorded neither,
# which is exactly the gap that makes a BOM un-orderable from a Western
# distributor. HV-rail parts are 50V 1206: a 25V X5R at 19.87V bias loses about
# half its capacitance, so the voltage rating here is a circuit parameter and
# not paperwork. (19.87, not the 17.7 this said until 2026-08-29 - 17.7 was
# rev A's deleted TPS61040 boost rail; rev B's Dickson pump settles at 19.87.)
CAP_SPEC = {
    (C0603, '100nF'): ('X7R', '50V'),
    (C0603, '1uF'):   ('X7R', '25V'),
    (C0603, '22pF'):  ('C0G', '50V'),
    (C0805, '10uF'):  ('X5R', '25V'),
    ('Capacitor_SMD:C_1206_3216Metric', '4.7uF/50V'): ('X7R', '50V'),
}


def generic_for(lib, sym, value, fp):
    """Eurocircuits-style generic characteristic string, or '' if the part
    needs a real MPN. Package is taken from the footprint so the two can never
    disagree."""
    m = re.search(r'_(\d{4})_\d+Metric', fp)
    pkg = m.group(1) if m else ''
    if (lib, sym) == ('Device', 'R'):
        return f'RES {pkg} {value} 1% 100mW thick-film' if pkg else ''
    if (lib, sym) == ('Device', 'C'):
        spec = CAP_SPEC.get((fp, value))
        if not spec:
            return ''
        val = value.split('/')[0]
        return f'CAP {pkg} {val} {spec[0]} {spec[1]} 10% MLCC'
    if (lib, sym) == ('Device', 'FerriteBead'):
        return f'FERRITE-BEAD {pkg} 600R@100MHz 1.5A'
    return ''


NETS = {
    # USB-C
    ('J2', 'A4'): 'VBUS', ('J2', 'B4'): 'VBUS', ('J2', 'A9'): 'VBUS', ('J2', 'B9'): 'VBUS',
    ('J2', 'A1'): 'GND', ('J2', 'B1'): 'GND', ('J2', 'A12'): 'GND', ('J2', 'B12'): 'GND',
    ('J2', 'A5'): 'CC1', ('J2', 'B5'): 'CC2', ('J2', 'SH'): 'GND',
    ('J2', 'A6'): 'USB_DP_C', ('J2', 'B6'): 'USB_DP_C',
    ('J2', 'A7'): 'USB_DM_C', ('J2', 'B7'): 'USB_DM_C',
    ('R41', '1'): 'CC1', ('R41', '2'): 'GND',
    ('R42', '1'): 'CC2', ('R42', '2'): 'GND',
    ('U7', '1'): 'USB_DM_C', ('U7', '6'): 'USB_DM',
    ('U7', '3'): 'USB_DP_C', ('U7', '4'): 'USB_DP',
    ('U7', '5'): 'VBUS', ('U7', '2'): 'GND',
    ('C15', '1'): 'VBUS', ('C15', '2'): 'GND',
    # VBUS eFuse. The net SPLITS here: everything above stays on the raw
    # connector node (J2, C15's 10 uF bulk, and the two USBLC6 clamps, which
    # MUST stay on the connector side - an ESD clamp behind a series switch
    # protects nothing). Everything the eFuse feeds is VBUS_SW.
    #
    # Pin 6 (FLT, open drain) is deliberately left off this map and comes out
    # as unconnected-(U12-FLT-Pad6), the same treatment as U3's /PG. It is a
    # free fault-report signal if anyone ever wants it on a GPIO.
    ('U12', '3'): 'VBUS', ('U12', '4'): 'VBUS',
    ('U12', '5'): 'VBUS_SW',
    ('U12', '2'): 'N_EFUSE_EN', ('U12', '7'): 'N_EFUSE_ILM',
    ('U12', '8'): 'GND', ('U12', '9'): 'GND',
    # dVdt left floating: SR_ON is then 21.9 V/ms at VIN 5 V (TI SLVSE57C
    # Switching Characteristics), and the only capacitance the eFuse has to
    # charge is C49's 1 uF, so turn-on inrush is 1 uF x 21.9 V/ms = 22 mA. A
    # dVdt capacitor would be solving a problem this rail does not have.
    # NOTE this does NOT soft-start C15: its 10 uF sits UPSTREAM, on the
    # connector node, which is where a USB sink's bulk belongs.
    ('C48', '1'): 'VBUS', ('C48', '2'): 'GND',
    ('C49', '1'): 'VBUS_SW', ('C49', '2'): 'GND',
    ('R64', '1'): 'N_EFUSE_ILM', ('R64', '2'): 'GND',
    ('R65', '1'): 'VBUS', ('R65', '2'): 'N_EFUSE_EN',
    ('R67', '1'): 'N_EFUSE_EN', ('R67', '2'): 'GND',
    # charger + status LEDs
    # MCP73833, MSOP-10. I_REG = 1000 / R_PROG -> 4.02k = 249 mA. Keep the
    # charge current at ~250 mA rather than dropping it: the mechanical rocker
    # carries it, and 250 mA is comfortably above the ~100 mA wetting current
    # a silver contact wants, so every charge cycle wets the contacts.
    # All values below verified against Microchip DS22005B, 2026-08-26.
    # Pin 7 is /PG on the MCP73833 (it is TE on the '834). It is a PSEUDO
    # open-drain that must only ever be pulled up to VIN - there is a diode
    # path back to the input - so it is left unconnected here rather than
    # given a pull-up to +3V3, which would be a fault.
    ('U3', '1'): 'VBUS_SW', ('U3', '2'): 'VBUS_SW', ('U3', '3'): 'N_CHRG',
    ('U3', '4'): 'N_STDBY', ('U3', '5'): 'GND', ('U3', '6'): 'PROG',
    ('U3', '8'): 'N_THERM', ('U3', '9'): 'VBAT_PROT', ('U3', '10'): 'VBAT_PROT',
    ('R43', '1'): 'PROG', ('R43', '2'): 'GND',
    # Cell-temperature sense. RT1 is a 10k beta-3380 NTC on the BOARD
    # UNDERSIDE, pressed to the cell face through a compliant pad.
    ('R58', '1'): 'N_THERM', ('R58', '2'): 'N_THERM_T',
    ('R59', '1'): 'N_THERM_T', ('R59', '2'): 'GND',
    ('RT1', '1'): 'N_THERM_T', ('RT1', '2'): 'GND',
    # pips SW/NE: +3V3 -> LED -> R -> GPIO (active-low sink, same as LED4);
    # TP4056 open-drain CHRG/STDBY freed for MCU sense (pullups R46/R47)
    # Pip anodes on the 5 V UI rail, cathodes straight into the PCA9955B's
    # constant-current sinks. No series resistors: the sink sets the current,
    # so brightness is flat across Vf bins, flat across units, and flat as the
    # cell falls 4.2 -> 3.0 V. Rev A had 2.6-3.0% of the drive voltage across
    # the series resistor, which is why brightness was set by the diode curve
    # and swung ~57% per Vf bin step.
    ('LED2', '2'): '+5V0_UI', ('LED2', '1'): 'LED_SW',
    ('LED3', '2'): '+5V0_UI', ('LED3', '1'): 'LED_NE',
    ('R46', '1'): '+3V3', ('R46', '2'): 'N_CHRG',
    ('R47', '1'): '+3V3', ('R47', '2'): 'N_STDBY',
    # J3 pin 2 is the CELL's negative terminal, and it is NOT board ground:
    # the protector's FET pair sits between them, in the negative leg. That is
    # how every single-cell protector works and it must be drawn that way, not
    # tidied into GND.
    ('J3', '1'): 'VBAT', ('J3', '2'): 'BATT_NEG',
    ('C25', '1'): 'VBAT_PROT', ('C25', '2'): 'GND',
    ('U8', '1'): 'CC1', ('U8', '3'): 'CC2', ('U8', '5'): 'VBUS', ('U8', '2'): 'GND',
    ('TP1', '1'): 'N_AV', ('TP2', '1'): 'N_CMP', ('TP3', '1'): 'N_REF',
    ('TP4', '1'): 'BIT_A', ('TP5', '1'): 'BIT_B', ('TP6', '1'): '+18V',
    ('TP7', '1'): '+5VA', ('TP8', '1'): 'GND', ('TP9', '1'): 'GND',
    ('TP10', '1'): 'N_AV2', ('TP11', '1'): 'N_CMP2', ('TP12', '1'): 'N_REF2',
    ('TP14', '1'): 'UART0_RX', ('TP15', '1'): 'UART0_TX',
    # Power path: battery->drain, load->source, gate high = FET off.
    #
    # THE GATE IS ON VBUS_SW, NOT VBUS, AND THAT IS LOAD-BEARING. On the raw
    # connector node an eFuse trip would collapse VSYS while VBUS was still
    # present and still holding this p-FET OFF, so the cell could not take
    # over and the product would die on exactly the protection event it is
    # fitted to survive. On the switched node the gate falls with the rail and
    # the power path hands over to the cell, which is what it exists for.
    ('Q1', '1'): 'VBUS_SW', ('Q1', '2'): 'VSYS', ('Q1', '3'): 'VBAT_PROT',
    # J4 -> twisted pair -> panel rocker -> back. The rocker breaks the
    # POSITIVE line only, never ground, which is shared with the USB return.
    # Both conductors carry the same current in opposite directions, so a
    # twisted pair encloses essentially no loop area.
    ('J4', '1'): 'VBAT', ('J4', '2'): 'VBAT_SW',
    # Reverse-polarity FET, downstream of the rocker. VBAT_SW -> VBAT_PROT.
    ('Q4', '1'): 'VBAT_GATE', ('Q4', '2'): 'VBAT_SW', ('Q4', '3'): 'VBAT_PROT',
    ('R50', '1'): 'VBAT_GATE', ('R50', '2'): 'GND',
    ('C28', '1'): 'VBAT_GATE', ('C28', '2'): 'VBAT_SW',
    # Cell protector. Senses the CELL, upstream of the rocker, so it protects
    # in every switch position.
    ('U9', '5'): 'N_PROT_VDD', ('U9', '6'): 'BATT_NEG',
    ('U9', '3'): 'N_PROT_CO', ('U9', '1'): 'N_PROT_DO', ('U9', '2'): 'N_PROT_VM',
    ('R52', '1'): 'VBAT', ('R52', '2'): 'N_PROT_VDD',
    ('C29', '1'): 'N_PROT_VDD', ('C29', '2'): 'BATT_NEG',
    ('R53', '1'): 'N_PROT_VM', ('R53', '2'): 'GND',
    # Common-drain dual N-ch. FET1 (discharge) source at the cell negative,
    # gate on DO; FET2 (charge) source at pack negative, gate on CO. DO is
    # referenced to VSS and CO to VM, which is what puts the two sources at
    # the two ends and the drains in the middle.
    # DMG9926UDM pin order: 1=S1 2=D 3=S2 4=G2 5=D 6=G1 (DS31770 Rev. 4-2).
    # Pairing kept from the S-8240A application: DO gates the cell-side FET
    # (S1 = BATT_NEG), CO gates the pack-side FET (S2 = GND); the common
    # drain node is N_PROT_D on pins 2 and 5.
    ('Q5', '1'): 'BATT_NEG', ('Q5', '2'): 'N_PROT_D', ('Q5', '3'): 'GND',
    ('Q5', '4'): 'N_PROT_CO', ('Q5', '5'): 'N_PROT_D', ('Q5', '6'): 'N_PROT_DO',
    # Reverse-cell clamp: D_Schottky pin 1 = K, pin 2 = A (as D3 above).
    ('D14', '1'): 'N_PROT_VDD', ('D14', '2'): 'BATT_NEG',
    # R27 FOLLOWS Q1'S GATE to VBUS_SW - it is that gate's pull-down, and on
    # the raw node it would no longer be one: nothing else discharges VBUS_SW
    # when the eFuse opens or when USB is unplugged, so the gate would float
    # and the power path would not turn on. Its own comment above already
    # says what it is for; the net had to move with it.
    ('R27', '1'): 'VBUS_SW', ('R27', '2'): 'GND',
    ('D3', '2'): 'VBUS_SW', ('D3', '1'): 'VSYS',
    # 3V3 LDO
    ('U4', '1'): 'VSYS', ('U4', '2'): 'GND', ('U4', '3'): 'VSYS', ('U4', '5'): '+3V3',
    ('C16', '1'): 'VSYS', ('C16', '2'): 'GND',
    ('C17', '1'): '+3V3', ('C17', '2'): 'GND',
    # HV boost (FB target 1.233V * (1 + 1M/75k) = 17.67V)
    # --- 7-stage Dickson, ladder order ------------------------------------
    # +3V3 -FB2-> +3V3P, then D6..D13 in series with the flying caps hung on
    # the intermediate nodes, odd nodes on phase A and even on phase B.
    ('FB2', '1'): '+3V3', ('FB2', '2'): '+3V3P',
    ('C47', '1'): '+3V3P', ('C47', '2'): 'GND',
    ('D6', '1'): '+3V3P', ('D6', '2'): 'N_P1',
    ('D7', '1'): 'N_P1', ('D7', '2'): 'N_P2',
    ('D8', '1'): 'N_P2', ('D8', '2'): 'N_P3',
    ('D9', '1'): 'N_P3', ('D9', '2'): 'N_P4',
    ('D10', '1'): 'N_P4', ('D10', '2'): 'N_P5',
    ('D11', '1'): 'N_P5', ('D11', '2'): 'N_P6',
    ('D12', '1'): 'N_P6', ('D12', '2'): 'N_P7',
    ('D13', '1'): 'N_P7', ('D13', '2'): '+HV_RAW',
    ('C40', '1'): 'PUMP_A', ('C40', '2'): 'N_P1',
    ('C41', '1'): 'PUMP_B', ('C41', '2'): 'N_P2',
    ('C42', '1'): 'PUMP_A', ('C42', '2'): 'N_P3',
    ('C43', '1'): 'PUMP_B', ('C43', '2'): 'N_P4',
    ('C44', '1'): 'PUMP_A', ('C44', '2'): 'N_P5',
    ('C45', '1'): 'PUMP_B', ('C45', '2'): 'N_P6',
    ('C46', '1'): 'PUMP_A', ('C46', '2'): 'N_P7',
    ('C19', '1'): '+HV_RAW', ('C19', '2'): 'GND',
    ('C23', '1'): '+HV_RAW', ('C23', '2'): 'GND',
    # --- +5VA, from the UI rail through the 2 MHz filter ------------------
    # +5V0_UI -R66-> +5VA_REG -FB1-> +5VA. R66 (47R) into C2 (10uF) is
    # 75.8 dB at 2 MHz. The front end then adds -32.7 dB of its own by
    # construction - see the note on R5/R61/R62/R63.
    ('R66', '1'): '+5V0_UI', ('R66', '2'): '+5VA_REG',
    ('C24', '1'): '+5VA_REG', ('C24', '2'): 'GND',
    ('FB1', '1'): '+5VA_REG', ('FB1', '2'): '+5VA',
    ('C2', '1'): '+5VA', ('C2', '2'): 'GND',
    ('C14', '1'): '+5VA', ('C14', '2'): 'GND',
    # zener bias filter
    ('R1', '1'): '+HV_RAW', ('R1', '2'): '+18V',
    ('C1', '1'): '+18V', ('C1', '2'): 'GND',
    # MCU
    ('U1', '3'): '+3V3', ('U1', '8'): 'MCU_EN',
    ('U1', '12'): 'BIT_A', ('U1', '13'): 'BIT_B',      # IO0 / IO1
    # MCPWM complementary pair -> the Dickson ladder, on the module's
    # SOUTH-WEST facet. Chosen by geometry, like the pip channels: IO4/IO5
    # (pads 9/10) are on the NORTH-WEST facet, pointing at the USB and
    # charger cluster and away from the pump, and PUMP_A could not be routed
    # from there at all once AnalogCore was fenced - not by the autorouter at
    # any effort, and not by hand: In2 is clear in bands but has no
    # continuous column between y 12 and y 65.
    # Pads 16/19 face the board's interior, which is the direction the
    # corridor to the compartment actually runs. Neither is a strap
    # (the C6's straps are MTMS=IO4, MTDI=IO5, IO8, IO9 and IO15 - Espressif
    # ESP32-C6-MINI-1 v1.5 Table 4-1; an earlier version of this comment
    # listed only IO8/IO9/IO15 and that omission is what made IO4/IO5 look
    # free) and the MCPWM signals reach any
    # GPIO through the matrix, so the choice costs nothing.
    ('U1', '16'): 'PUMP_A', ('U1', '19'): 'PUMP_B',     # IO7 / IO14
    ('U1', '20'): 'PIEZO_A',                            # IO15
    ('U1', '23'): 'BOOT',                               # IO9 strap
    ('U1', '22'): 'IO8',                                # IO8 strap (BOOT-mode requires 1)
    ('U1', '17'): 'USB_DM', ('U1', '18'): 'USB_DP',     # IO12 / IO13
    # collapse-button feature (ROUND 8): pips on IO18-21, sense IO22/23, BTN IO2
    # Rev A drove five pips from five GPIOs. The PCA9955B frees all of them:
    # IO18 becomes the piezo's second phase, IO19/IO20 the I2C bus, IO21 the
    # UI rail enable.
    ('U1', '24'): 'PIEZO_B', ('U1', '25'): 'I2C_SDA',   # IO18 / IO19
    ('U1', '26'): 'I2C_SCL', ('U1', '27'): 'UI_PUMP_EN',  # IO20 / IO21
    ('U1', '28'): 'N_CHRG', ('U1', '29'): 'N_STDBY',    # IO22 / IO23 sense inputs
    ('U1', '5'): 'BTN_MCU',                             # IO2 (LP wake-capable)
    ('U1', '15'): 'VBAT_SENSE',                         # IO6 = ADC1_CH6 (no strap)
    ('U1', '30'): 'UART0_RX',                           # RXD0 = U0RXD / GPIO17
    ('U1', '31'): 'UART0_TX',                           # TXD0 = U0TXD / GPIO16
    ('R32', '1'): '+3V3', ('R32', '2'): 'MCU_EN',
    ('C20', '1'): 'MCU_EN', ('C20', '2'): 'GND',
    ('SW1', '1'): 'MCU_EN', ('SW1', '2'): 'GND',
    ('R33', '1'): '+3V3', ('R33', '2'): 'BOOT',
    ('SW2', '1'): 'BOOT', ('SW2', '2'): 'GND',
    ('C21', '1'): '+3V3', ('C21', '2'): 'GND',
    ('C22', '1'): '+3V3', ('C22', '2'): 'GND',
    ('LED4', '2'): '+5V0_UI', ('LED4', '1'): 'LED_C',
    ('R34', '1'): '+3V3', ('R34', '2'): 'IO8',
    # new pips NW/SE (white) + collapse button chain:
    # +3V3 -10k(R37)- BTN -1k(R38)- BTN_MCU(IO2); C26+D5 at the switch node;
    # J5 = JST-SH parallel header for the B3F-4055 wall-carrier fallback kit
    ('LED5', '2'): '+5V0_UI', ('LED5', '1'): 'LED_NW',
    ('LED6', '2'): '+5V0_UI', ('LED6', '1'): 'LED_SE',
    ('R48', '1'): 'VBAT_PROT', ('R48', '2'): 'VBAT_SENSE',
    ('R49', '1'): 'VBAT_SENSE', ('R49', '2'): 'GND',
    ('C27', '1'): 'VBAT_SENSE', ('C27', '2'): 'GND',
    ('SW3', '1'): 'BTN', ('SW3', '2'): 'GND',
    ('R37', '1'): '+3V3', ('R37', '2'): 'BTN',
    ('R38', '1'): 'BTN', ('R38', '2'): 'BTN_MCU',
    ('C26', '1'): 'BTN', ('C26', '2'): 'GND',
    ('D5', '1'): 'BTN', ('D5', '2'): 'GND',
    ('R13', '1'): '+3V3', ('R13', '2'): 'BIT_A',
    ('R23', '1'): '+3V3', ('R23', '2'): 'BIT_B',
    # --- pip driver -------------------------------------------------------
    # AD0/AD1/AD2 all tied to ground = one fixed I2C address. ~OE tied low:
    # the channel registers reset to zero, so the pips are dark at power-up
    # before firmware touches the bus, and a hardware blanking line would buy
    # nothing on a DC-driven indicator.
    ('U10', '1'): 'N_REXT', ('U10', '2'): 'GND', ('U10', '3'): 'GND',
    ('U10', '4'): 'GND', ('U10', '5'): 'GND',
    ('U10', '25'): 'N_RST9955', ('U10', '26'): 'I2C_SCL', ('U10', '27'): 'I2C_SDA',
    ('U10', '28'): '+3V3',
    ('U10', '10'): 'GND', ('U10', '19'): 'GND', ('U10', '24'): 'GND',
    ('U10', '29'): 'GND',
    # Pip channels are assigned BY GEOMETRY, not by pin order. The PCA9955B's
    # 16 sinks are interchangeable, so which pin drives which pip is free -
    # this has now paid twice: first when all five came off the south face at
    # rot 90 and LED_NE could not be routed at all, and again in the 2026-08-28
    # re-floorplan, where U10 stands at rot 0 beside the sanctuary's east wall
    # (42.7, 37.8) and pins 1-14 face WEST into the AnalogGuardF band - so
    # every connected channel must live on the EAST column (pins 15-28),
    # ordered south-to-north to meet its pip (pitch-17 quincunx centred
    # (50.5, 37.8)). The west column carries only GND, N_REXT and spares.
    # When a net will not route, check which PIN it is on before drawing
    # copper. One line of firmware to match.
    ('U10', '15'): 'LED_SW',    # east column, south end -> LED2 at (42, 46.3)
    ('U10', '16'): 'LED_SE',    #                        -> LED6 at (59, 46.3)
    ('U10', '21'): 'LED_C',     # mid-column, straight east -> LED4 (50.5, 37.8)
    ('U10', '22'): 'LED_NE',    #                        -> LED3 at (59, 29.3)
    ('U10', '23'): 'LED_NW',    # north end              -> LED5 at (42, 29.3)
    ('R54', '1'): 'N_REXT', ('R54', '2'): 'GND',
    ('R55', '1'): '+3V3', ('R55', '2'): 'I2C_SDA',
    ('R56', '1'): '+3V3', ('R56', '2'): 'I2C_SCL',
    ('R57', '1'): '+3V3', ('R57', '2'): 'N_RST9955',
    ('C30', '1'): '+3V3', ('C30', '2'): 'GND',
    ('C31', '1'): '+5V0_UI', ('C31', '2'): 'GND',
    # --- 5 V UI rail (inductorless) ---------------------------------------
    # PFM tied LOW = forced PWM at a fixed 2 MHz. OUTDIS tied HIGH so the rail
    # is actively discharged in shutdown - otherwise a floating rail leaves
    # the pips faintly glowing, which on a die face reads as a fault.
    ('U11', '1'): 'GND', ('U11', '2'): 'N_CFLY_N', ('U11', '3'): 'N_CFLY_P',
    ('U11', '4'): 'VSYS', ('U11', '5'): 'UI_PUMP_EN', ('U11', '6'): '+5V0_UI',
    ('U11', '7'): 'VSYS', ('U11', '8'): 'GND', ('U11', '9'): 'GND',
    ('C32', '1'): 'VSYS', ('C32', '2'): 'GND',
    ('C33', '1'): '+5V0_UI', ('C33', '2'): 'GND',
    ('C34', '1'): 'N_CFLY_P', ('C34', '2'): 'N_CFLY_N',
    # --- piezo ------------------------------------------------------------
    ('BZ1', '1'): 'PIEZO_A', ('BZ1', '2'): 'PIEZO_B',

    # analog channel A  (MMBT2222A SOT-23: 1=B 2=E 3=C)
    ('R2', '1'): '+18V', ('R2', '2'): 'N_AV',
    ('D1', '1'): 'N_AV', ('D1', '2'): 'GND',
    ('C3', '1'): 'N_AV', ('C3', '2'): 'N_BASE',
    ('R5', '1'): '+5VA', ('R5', '2'): 'N_BASE',
    ('R61', '1'): 'N_BASE', ('R61', '2'): 'N_B6A',
    ('R62', '1'): 'N_B6A', ('R62', '2'): 'N_B6B',
    ('R63', '1'): 'N_B6B', ('R63', '2'): 'GND',
    ('Q2', '1'): 'N_BASE', ('Q2', '2'): 'N_EMIT', ('Q2', '3'): 'N_COLL',
    ('R7', '1'): '+5VA', ('R7', '2'): 'N_COLL',
    ('R8', '1'): 'N_EMIT', ('R8', '2'): 'GND',
    ('R9', '1'): 'N_EMIT', ('R9', '2'): 'N_BYPASS',
    ('C4', '1'): 'N_BYPASS', ('C4', '2'): 'GND',
    ('C5', '1'): 'N_COLL', ('C5', '2'): 'GND',
    ('C6', '1'): 'N_COLL', ('C6', '2'): 'N_CMP',
    ('R10', '1'): '+5VA', ('R10', '2'): 'N_CMP',
    ('R11', '1'): 'N_CMP', ('R11', '2'): 'GND',
    ('R12', '1'): 'N_CMP', ('R12', '2'): 'N_REF',
    ('C7', '1'): 'N_REF', ('C7', '2'): 'GND',
    ('U2', '2'): 'N_CMP', ('U2', '3'): 'N_REF', ('U2', '1'): 'BIT_A',
    # analog channel B
    ('R14', '1'): '+18V', ('R14', '2'): 'N_AV2',
    ('D2', '1'): 'N_AV2', ('D2', '2'): 'GND',
    ('C9', '1'): 'N_AV2', ('C9', '2'): 'N_BASE2',
    ('R15', '1'): '+5VA', ('R15', '2'): 'N_BASE2',
    ('R161', '1'): 'N_BASE2', ('R161', '2'): 'N_B16A',
    ('R162', '1'): 'N_B16A', ('R162', '2'): 'N_B16B',
    ('R163', '1'): 'N_B16B', ('R163', '2'): 'GND',
    ('Q3', '1'): 'N_BASE2', ('Q3', '2'): 'N_EMIT2', ('Q3', '3'): 'N_COLL2',
    ('R17', '1'): '+5VA', ('R17', '2'): 'N_COLL2',
    ('R18', '1'): 'N_EMIT2', ('R18', '2'): 'GND',
    ('R19', '1'): 'N_EMIT2', ('R19', '2'): 'N_BYPASS2',
    ('C10', '1'): 'N_BYPASS2', ('C10', '2'): 'GND',
    ('C11', '1'): 'N_COLL2', ('C11', '2'): 'GND',
    ('C12', '1'): 'N_COLL2', ('C12', '2'): 'N_CMP2',
    ('R20', '1'): '+5VA', ('R20', '2'): 'N_CMP2',
    ('R21', '1'): 'N_CMP2', ('R21', '2'): 'GND',
    ('R22', '1'): 'N_CMP2', ('R22', '2'): 'N_REF2',
    ('C13', '1'): 'N_REF2', ('C13', '2'): 'GND',
    ('U2', '6'): 'N_CMP2', ('U2', '5'): 'N_REF2', ('U2', '7'): 'BIT_B',
    ('U2', '8'): '+5VA', ('U2', '4'): 'GND',
    ('C8', '1'): '+5VA', ('C8', '2'): 'GND',
}
# module GND pins
for _p in ['1', '2', '11', '14'] + [str(i) for i in range(36, 54)]:
    NETS[('U1', _p)] = 'GND'

NO_CONNECTS = ([('J2', 'A8'), ('J2', 'B8'), ('U4', '4'), ('U8', '4'), ('U8', '6'),
                ('U3', '7'),    # MCP73833 /PG - power-good, unused
                ('U12', '1'),   # TPS259531 dVdt - left floating on purpose,
                                # see the NETS comment: 21.9 V/ms into 1 uF is
                                # 22 mA of inrush and needs no help
                # TPS259531 /FLT. Open drain, no consumer.
                #
                # ROUTING IT TO A SPARE GPIO WAS ATTEMPTED AND REJECTED,
                # 2026-08-29, on geometry - not on preference. GPIO3 (pad 6)
                # is the correct destination: Espressif's ESP32-C6-MINI-1 v1.5
                # Table 4-1 lists the straps as MTMS, MTDI, GPIO8, GPIO9,
                # GPIO15, and pads 9/10 are IO4=MTMS and IO5=MTDI, so an
                # open-drain line held LOW at reset on either of those would
                # change the SDIO/JTAG boot configuration. GPIO3 has no strap
                # function.
                # What stopped it is the corridor, measured with
                # schematics/audit_route_corridor.py rather than judged by
                # eye. Sweeping every 0.1 mm lane across the U12 -> U1 span:
                #   B.Cu  horizontal, x 49-70, y 10-40 : 14 of 301 clear, and
                #         all 14 are one lane at y 37.4-38.7 - 21 mm SOUTH of
                #         U12 and 26 mm south of U1's free GPIO row.
                #   In2.Cu horizontal, same span       : 0 of 301 clear.
                #   F.Cu  vertical, x 43-50, y 17-27.4 : 0 of 71 clear.
                #   B.Cu  vertical, x 44-52, y 18-38   : 0 of 81 clear.
                #   B.Cu and F.Cu vertical, x 66-74, y 12-38 : 0 of 81 each.
                # So the one usable horizontal lane cannot be REACHED from
                # either end. What is left is a weaving multi-via path
                # through the densest region of the board, hand-placed, on a
                # board whose router must not be re-run. That is how a good
                # board becomes a bad one.
                # The diagnostic case is covered WITHOUT A PAD: ILM is a
                # current monitor and pins to its clamp in current limit, so
                # the eFuse's state IS readable with a multimeter -- measured
                # ACROSS R64, the ILM resistor (docs/BRING-UP.md 6.3).
                # THIS COMMENT SAID "TP13 on N_EFUSE_ILM" UNTIL 2026-08-29.
                # There is no TP13: the board carries TP1-TP12, TP14, TP15,
                # and the only TP13 in the repo is add_prefab_pads.py's
                # --inject-2 fault row, a pad on a net that does not exist.
                ('U12', '6'),
                ('U9', '4')]    # S-8240A NC (datasheet: may be left open)
               # PCA9955B LED5..LED15: eleven spare constant-current channels.
               # Not waste - no 4-channel part exists with the per-channel
               # current DAC that is the whole reason for this choice.
               # NOTE: this list and the LED_* assignments above are two
               # halves of one decision. Reassigning a pip channel WITHOUT
               # editing here aborts the generator with 'no net for U10.N',
               # and if that abort is piped through `tail` it is invisible -
               # the script exits, writes nothing, and every later step
               # silently rebuilds from a stale qreg.net. That happened here.
               # Used after the rot-0 geometry remap: 15 SW, 16 SE, 21 C,
               # 22 NE, 23 NW - all on the east column, facing the pips.
               # Everything else is spare.
               + [('U10', n) for n in ('6', '7', '8', '9', '11', '12', '13',
                                       '14', '17', '18', '20')])
AUTO_NC = {'U1'}          # unassigned module pins (unused GPIOs, NC) -> no-connect
# No flag on nets already driven by a power_out pin (+3V3 from U4, +5V0_UI
# from U11, VBAT_PROT from U3) - that is an ERC error, not a belt-and-braces.
# BATT_NEG and N_PROT_VDD need one: the protector's VSS and VDD are power_in
# pins and the cell that drives them is off-board.
PWR_FLAG_NETS = ['GND', 'VBUS', 'VSYS', '+HV_RAW', '+5VA',
                 'BATT_NEG', 'N_PROT_VDD']

SP = 22.86
ROWS = {
    38.1:  ['J2', 'R41', 'R42', 'U7', 'C15', 'U12', 'C48', 'C49', 'R64', 'R65',
            'R67', 'U3', 'R43', 'R58', 'R59', 'RT1', 'U8',
             'J3', 'C25'],
    83.82: ['Q1', 'R27', 'D3', 'U4', 'C16', 'C17', 'FB2', 'C47'],
    # the Dickson ladder, in ladder order so the sheet reads as the circuit
    105.0: ['D6', 'C40', 'D7', 'C41', 'D8', 'C42', 'D9', 'C43', 'D10', 'C44',
            'D11', 'C45', 'D12', 'C46', 'D13'],
    127.0: ['C19', 'C23', 'R66', 'C24', 'FB1', 'C2', 'C14', 'R1', 'C1', ('U2', 3), 'C8'],
    170.18: ['R32', 'C20', 'SW1', 'R33', 'SW2', 'C21', 'C22', 'R13', 'R23', 'R34', 'R46', 'R47'],
    218.44: ['R2', 'D1', 'C3', 'R5', 'R61', 'R62', 'R63', 'Q2', 'R7', 'R8', 'R9', 'C4'],
    256.54: ['C5', 'C6', 'R10', 'R11', 'R12', 'C7', ('U2', 1)],
    304.8:  ['R14', 'D2', 'C9', 'R15', 'R161', 'R162', 'R163', 'Q3', 'R17', 'R18', 'R19', 'C10'],
    342.9:  ['C11', 'C12', 'R20', 'R21', 'R22', 'C13', ('U2', 2)],
    378.46: ['TP1', 'TP2', 'TP3', 'TP4', 'TP5', 'TP6', 'TP7', 'TP8', 'TP9',
             'TP10', 'TP11', 'TP12', 'TP14', 'TP15'],
    # rev B: battery protection + master-switch interface
    416.56: ['J4', 'Q4', 'R50', 'C28', 'U9', 'Q5', 'R52', 'C29', 'D14',
             'R53', 'R48', 'R49', 'C27'],
    # rev B: pip drive + 5 V UI rail + piezo
    454.66: ['U10', 'R54', 'R55', 'R56', 'R57', 'C30', 'C31', 'U11', 'C32', 'C33', 'C34', 'BZ1'],
    492.76: ['LED2', 'LED3', 'LED4', 'LED5', 'LED6', 'SW3', 'R37', 'R38', 'C26', 'D5'],
}
EXTRAS = [('U1', 1, 480.06, 259.08)]
# Component-level annotations that must be VISIBLE AT THE PART, not only in
# a document nobody opens while substituting: all three items below are only
# correct while the declared 0..+40 degC ambient range holds
# (docs/REVB-INTERFACE.md 3b, production/README.md 5.1a item 1a).
NOTES = [
    # beside U9 / R52 / C29 / D14 in the battery-protection row
    (116.84, 424.5, 'U9 + D14: RANGE-LIMITED to the declared 0..+40 degC. D14 V_F ~260 mV at 0 degC vs U9 -0.3 V abs max (marginal below -15 degC). R52 = 1k, NOT ABLIC 330R typ: it alone limits reverse-cell current, upstream of Q4.'),
    # beside U2 channel A unit
    (162.56, 264.2, 'U2 LM393DR: rated 0..+70 degC - the declared 0 degC minimum IS the part minimum, zero headroom. RANGE-LIMITED. LM2903/LM393B substitutes need re-characterisation of the entropy source, not a paperwork swap.'),
]

HEADERS = [
    (25.4, 27.94, 'USB-C + CHARGER: VBUS -> MCP73833 -> cell. NTC RT1 is on the BOARD UNDERSIDE, pressed to the cell.'),
    (25.4, 73.66, 'POWER PATH + RAILS: VSYS = USB (via D3) or cell (via Q1); TLV75533P 3V3. HV comes from the Dickson pump below.'),
    (25.4, 116.84, 'ANALOG SUPPLY: 7-stage Dickson (MCPWM pair, no inductor) -> +HV_RAW; R1/C1 -> +18V zener bias; +5V0_UI -> R66 -> FB1 -> +5VA'),
    (25.4, 160.02, 'MCU SUPPORT: EN/BOOT, decoupling, BIT pullups, charger STAT sense'),
    (25.4, 208.28, 'CHANNEL A: zener avalanche -> band-pass amp -> comparator (validated topology, UNCHANGED in rev B)'),
    (25.4, 294.64, 'CHANNEL B: identical, XORed with A in firmware'),
    (416.56, 208.28, 'ESP32-C6-MINI-1: IO0/1=BIT_A/B, IO3=HV_EN, IO12/13=USB, IO15/18=piezo, IO19/20=I2C, IO21=UI rail EN'),
    (25.4, 406.4, 'BATTERY: J3 pin2 is the CELL NEGATIVE, not GND - the protector FETs sit between them.'),
    (25.4, 411.0, 'Rocker (off-board, J4) breaks the POSITIVE line only, upstream of Q4. Switch off = cell isolated from every'),
    (25.4, 415.6, 'active circuit, charger included. Charging therefore requires the switch ON - intended, and surfaced on the pips.'),
    (25.4, 444.5, 'PIP DRIVE: PCA9955B constant-current sinks on a 5 V inductorless rail. DC drive, PWM parked at full scale -'),
    (25.4, 449.1, 'no LED PWM carrier at all, which is the structural fix for KYB-28. REXT 3.0k keeps open/short load detection valid.'),
    (25.4, 482.6, 'PIPS + COLLAPSE BUTTON: 1206 LEDs under the pips (light guides deleted). D5 = CDSOD323-T03SC button ESD.'),
]


def u() -> str:
    return str(uuid.uuid4())


LOCAL_LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kybos.kicad_sym')


def local_symbol(name: str) -> str:
    """Pull a symbol out of schematics/kybos.kicad_sym (generated by
    gen_kybos_syms.py). Two parts in this design - the PCA9955B LED driver and
    the S-8240A cell protector - have no symbol in the KiCad 10 libraries."""
    text = open(LOCAL_LIB).read()
    i = text.index(f'(symbol "{name}"')
    depth, j, in_str = 0, i, False
    while True:
        ch = text[j]
        if ch == '"' and text[j - 1] != '\\':
            in_str = not in_str
        elif not in_str:
            if ch == '(':
                depth += 1
            elif ch == ')':
                depth -= 1
                if depth == 0:
                    return text[i:j + 1]
        j += 1


def auto_embed(lib: str, sym: str) -> str:
    if lib == 'Kybos':
        return local_symbol(sym).replace(f'(symbol "{sym}"',
                                         f'(symbol "Kybos:{sym}"', 1)
    raw = extract_symbol(lib, sym)
    m = re.search(r'\(extends "([^"]+)"\)', raw)
    if m:
        return flatten(lib, sym, m.group(1))
    return raw.replace(f'(symbol "{sym}"', f'(symbol "{lib}:{sym}"', 1)


def main() -> None:
    libsyms, pins = {}, {}
    needed = sorted({(lib, sym) for lib, sym, *_ in COMPONENTS.values()})
    for lib, sym in needed:
        raw = auto_embed(lib, sym)
        libsyms[f'{lib}:{sym}'] = raw
        pins[f'{lib}:{sym}'] = pin_map(raw)
    libsyms['power:PWR_FLAG'] = auto_embed('power', 'PWR_FLAG')
    pins['power:PWR_FLAG'] = pin_map(libsyms['power:PWR_FLAG'])

    root = u()
    body = []

    def place(ref, lib_id, value, fp, lcsc, x, y, unit, hide_val=False):
        sym_pins = pins[lib_id].get(unit, []) + pins[lib_id].get(0, [])
        pin_lines = '\n'.join(f'    (pin "{n}" (uuid "{u()}"))' for n, *_ in sym_pins)
        hv = ' (hide yes)' if hide_val else ''
        props = []
        if lcsc:
            props.append(('LCSC', lcsc))
        mpn, mfr, dist, dpn = SOURCING.get(ref, ('', '', '', ''))
        lib_s, sym_s = (COMPONENTS[ref][0], COMPONENTS[ref][1]) if ref in COMPONENTS else ('', '')
        gen = generic_for(lib_s, sym_s, value, fp)
        for key, val in (('MPN', mpn), ('Manufacturer', mfr),
                         ('Distributor', dist), ('DistributorPN', dpn),
                         ('Generic', gen)):
            if val:
                props.append((key, val))
        lcsc_prop = ''.join(f'''
    (property "{k}" "{v}" (at {x} {y} 0)
      (effects (font (size 1.27 1.27)) (hide yes)))''' for k, v in props)
        body.append(f'''  (symbol (lib_id "{lib_id}") (at {x} {y} 0) (unit {unit})
    (in_bom yes) (on_board yes) (dnp no)
    (uuid "{u()}")
    (property "Reference" "{ref}" (at {x} {y - 7.62} 0)
      (effects (font (size 1.27 1.27))))
    (property "Value" "{value}" (at {x} {y + 7.62} 0)
      (effects (font (size 1.27 1.27)){hv}))
    (property "Footprint" "{fp}" (at {x} {y} 0)
      (effects (font (size 1.27 1.27)) (hide yes)))
    (property "Datasheet" "" (at {x} {y} 0)
      (effects (font (size 1.27 1.27)) (hide yes))){lcsc_prop}
{pin_lines}
    (instances (project "qreg"
      (path "/{root}" (reference "{ref}") (unit {unit})))))''')
        for num, px, py, pang in sym_pins:
            ax, ay = round(x + px, 4), round(y - py, 4)
            net = NETS.get((ref, num))
            if net is None:
                if (ref, num) in NO_CONNECTS or ref in AUTO_NC or ref.startswith('#'):
                    if not ref.startswith('#'):
                        body.append(f'  (no_connect (at {ax} {ay}) (uuid "{u()}"))')
                    continue
                raise SystemExit(f'no net for {ref}.{num}')
            out = (pang + 180) % 360
            justify = 'left' if out in (0, 90) else 'right'
            body.append(f'''  (global_label "{net}" (shape passive) (at {ax} {ay} {out})
    (effects (font (size 1.27 1.27)) (justify {justify}))
    (uuid "{u()}"))''')

    for y, row in ROWS.items():
        for i, item in enumerate(row):
            ref, unit = item if isinstance(item, tuple) else (item, 1)
            lib, sym, value, fp, lcsc = COMPONENTS[ref]
            place(ref, f'{lib}:{sym}', value, fp, lcsc, 25.4 + i * SP, y, unit)
    for ref, unit, x, y in EXTRAS:
        lib, sym, value, fp, lcsc = COMPONENTS[ref]
        place(ref, f'{lib}:{sym}', value, fp, lcsc, x, y, unit)

    for i, net in enumerate(PWR_FLAG_NETS):
        x, y = 302.26 + i * 17.78, 170.18
        place(f'#FLG0{i + 1}', 'power:PWR_FLAG', 'PWR_FLAG', '', '', x, y, 1, hide_val=True)
        body.append(f'''  (global_label "{net}" (shape passive) (at {x} {y} 270)
    (effects (font (size 1.27 1.27)) (justify right))
    (uuid "{u()}"))''')

    for x, y, txt in HEADERS:
        body.append(f'''  (text "{txt}" (at {x} {y} 0)
    (effects (font (size 2 2) (bold yes)) (justify left))
    (uuid "{u()}"))''')
    for x, y, txt in NOTES:
        body.append(f'''  (text "{txt}" (at {x} {y} 0)
    (effects (font (size 1.27 1.27) (italic yes)) (justify left))
    (uuid "{u()}"))''')

    libsym_block = '\n'.join(libsyms.values())
    out = f'''(kicad_sch (version 20231120) (generator "gen_qreg_sch.py")
  (uuid "{root}")
  (paper "A2")
  (title_block
    (title "Kybos QREG — dual-channel quantum avalanche REG, product board rev G")
    (date "2026-08-08")
    (comment 1 "USB-C data+charge | MCP73833 charger + S-8240A cell protection | 7-stage Dickson HV pump | R66/FB1 analog rail")
    (comment 2 "front-end topology validated on bench 2026-08-07 (self-run NIST SP 800-22-style battery); ESP32-C6-MINI-1 runs bench firmware unmodified")
    (comment 3 "LCSC properties = JLCPCB assembly part numbers (verified in stock 2026-08-08)"))
  (lib_symbols
{libsym_block}
  )
{chr(10).join(body)}
  (sheet_instances (path "/" (page "1")))
)
'''
    with open(OUT, 'w') as f:
        f.write(out)
    n_pins = len(NETS)
    print(f'wrote {OUT}: {len(COMPONENTS)} components, {n_pins} pin-net entries')

    # JSON hand-off for gen_qreg_pcb.py (KiCad's bundled Python can't import
    # this module). Extra underscore keys are documentation; the PCB generator
    # only looks up refs it places.
    import json
    dump = {ref: list(v) for ref, v in COMPONENTS.items()}
    # Extra keys are documentation for humans and for the fab-package
    # generator; gen_qreg_pcb.py only looks up the refs it places, so the
    # first five positional fields must stay exactly as they are.
    dump['_SOURCING'] = {r: list(v) for r, v in SOURCING.items()}
    dump['_BLOCKED'] = dict(BLOCKED)
    dump['_GENERIC'] = {r: generic_for(v[0], v[1], v[2], v[3])
                        for r, v in COMPONENTS.items()
                        if generic_for(v[0], v[1], v[2], v[3])}
    dump['_FALLBACK_KIT_OFFBOARD'] = [
        'BOM doc only - not placed', 'Omron B3F-4055 (LCSC C84931, ~EUR 0.12)',
        '14x16x1.0 carrier PCB (2-net; copper keep-back >=4mm on antenna-side edge)',
        'JST-SH 2-pin pigtail to J5', 'bring-up fallback for SW3 (CONCEPTS.md ROUND 8)']
    json_path = os.path.join(os.path.dirname(OUT), 'qreg_components.json')
    with open(json_path, 'w') as f:
        json.dump(dump, f)
    print(f'wrote {json_path}')


if __name__ == '__main__':
    main()
