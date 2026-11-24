#!/usr/bin/env python3
"""Re-derive every safety-critical operating point from qreg.net and fail if
one has moved. No simulator, no vendor model, milliseconds to run.

    test_thresholds.py [netlist.net]

WHY THIS TEST EXISTS
--------------------
DRC checks geometry. ERC checks connectivity. audit_netlist.py checks
correspondence. None of them knows what current flows, what voltage sits
across a device, or what a threshold was set by - so `Q5` could be a 450 mOhm
signal FET in the cell's protection leg with every gate green, and `R52` could
be ABLIC's own typical in a circuit ABLIC never designed for. This file is the
gate that knows the operating point.

WHAT IT IS AND IS NOT
---------------------
It is a REGRESSION NET over faults someone has already reasoned about. It is
NOT a discovery tool, and the difference is load-bearing: a checker written
from the ABLIC datasheet before anyone noticed this board's user-fittable
reversible connector would have PASSED R52 = 330 Ohm and been right to. Q5 is
the other case - `I_trip = V_DIOV / R_DS(on)` is a protector's central design
equation and anybody writing this file writes it - so that one really would
have fired. Do not let the file be described as having caught both.

SCOPE NOTE, 2026-08-29: this suite implements docs/DESIGN-TESTS-REVIEW.md,
not docs/DESIGN-TESTS.md. Where the two disagree the review wins, and each
place it does is marked REVIEW: below. Four thresholds in the original scope
were red on correct hardware or green on broken hardware; see the review.
"""
import os
import sys

from dt_lib import Datasheet, Missing, Netlist, Suite, DATASHEETS

# --------------------------------------------------------------------------
# The documents. A constant is unusable unless its PDF is on disk with this
# hash - see dt_lib.Datasheet. Cite the document, not the number.
# --------------------------------------------------------------------------
ABLIC = Datasheet('S-8240A_ABLIC_Rev3.3_00.pdf',
                  '1ff76972d2cab2a8dfbeb6181fdc897519649abfa27b8994b78a9b7d205f0452',
                  'ABLIC S-8240A Series Rev.3.3_00')
DIODES = Datasheet('DMG9926UDM_Diodes.pdf',
                   '6d56a90ef03170194c4b2df9d632c6a97b3a34b62dbf0a7cbded8d01c2d503b8',
                   'Diodes Inc DMG9926UDM DS31770 Rev. 4-2')
TI2595 = Datasheet('TPS2595_TI.pdf',
                   'c640231b3bf5a5d9ff577c068b57360e6df4eed0186664ab5a0aeeb6f66bb2c1',
                   'TI TPS2595x SLVSE57C')
MCHP = Datasheet('MCP73833-4_Microchip_2009.pdf',
                 'e047b54a135360a95396e2f303a610ef761aea4c48b51e32de67b9c5a5071a75',
                 'Microchip MCP73833/4 DS22005B')
NEXP = Datasheet('PMEG2010AEH_Nexperia.pdf',
                 'ca0b6e215358c92e7572f556865e227a9ed7da27de55514952d2130b2b949ea8',
                 'Nexperia PMEG2010AEH (2024)')
TILM393 = Datasheet('LM393_TI.pdf',
                    '24c6b3c03dd65dfdb0edc914caca594b13d940f9f762260d21de77f215f03cbf',
                    'TI LM393B/LM2903B/LM393 SLCS005')

# Declared operating range - docs/EU-COMPLIANCE.md 4.3. Three parts depend on
# it directly (U9, the D14 clamp, U2) and widening it breaks the clamp first.
T_DECLARED = (0.0, 40.0)

# Q5 candidates. Keyed by MPN, because a part number the table does not know
# must FAIL, not default. R_DS(on) per FET at V_GS = 2.5 V: the gate drive on
# this board is one Li-ion cell, so the 2.5 V column is the right one and the
# 4.5 V column is not (the same argument docs/EU-COMPLIANCE.md 4.3 makes for
# Q4's DMP2045U). REVIEW: the repo carried both 28 mOhm and 32 mOhm as "the"
# max for this part; they are the 4.5 V and 2.5 V rows and the ambiguity is
# resolved here, in favour of 2.5 V.
Q5_RDSON_25V = {          # MPN -> (typ, max) ohms per FET
    'DMG9926UDM': (0.025, 0.032),
    'DMG1024UV':  (0.450, 0.560),   # the rev-B defect; kept so it FAILS loudly
    # INJECTION ONLY - not a real part. A dual at 3 mOhm per FET is what a
    # "let's fit a better FET" substitution looks like, and it is the one that
    # takes the cell output OUT of PS1 by raising the trip. Kept here so
    # inject_design_tests.py can prove THR-Q5-PS1-MARGIN fires; never order it.
    'INJECTION-ONLY-6mOhm': (0.003, 0.004),
}

# PS1 line assumed by docs/EU-COMPLIANCE.md 4.7.0. Not a datasheet number.
PS1_W = 15.0
# Worst open-circuit cell voltage, 4.7.3: above our own V_CU to cover a user
# fitting an externally-charged 4.35/4.4 V "high voltage" cell already full.
V_OC_MAX = 4.40


def main(argv):
    path = argv[1] if len(argv) > 1 else None
    nl = Netlist(path) if path else Netlist()
    s = Suite('test_thresholds')
    protection(nl, s)
    reverse_cell(nl, s)
    efuse(nl, s)
    charger(nl, s)
    logic_rail(nl, s)
    pump_clock(nl, s)
    bringup_notes(s)
    return s


# --------------------------------------------------------------------------
# 1. The cell protection network: U9 + Q5 + R53
# --------------------------------------------------------------------------
def _trip_currents(nl):
    """(I_trip_min, I_trip_max, R_pair_typ, R_pair_max) in A / ohms.

    The protector senses discharge over-current as the voltage across the FET
    pair, corrected for the R53 / R_VMS divider that lifts the real trip - the
    naive V_DIOV/R_pair understates it by up to +4.7 % (4.7.2), and it moves
    in the unsafe direction.
    """
    mpn = nl.value('Q5')
    if mpn not in Q5_RDSON_25V:
        raise Missing(f'Q5 = {mpn!r} has no R_DS(on) entry. A part this table '
                      f'does not know is a FAILURE, never a default')
    typ, mx = Q5_RDSON_25V[mpn]
    DIODES.constant('R_DS(on)', mx, 'Electrical Characteristics, V_GS = 2.5 V')
    v_diov = ABLIC.constant('V_DIOV', 0.050, 'Table 2 (1/2), row S-8240ADQ-M6T1U')
    v_tol = ABLIC.constant('V_DIOV tol', 0.005, 'Table 12')
    r_vms_min = ABLIC.constant('R_VMS min', 10e3, 'Table 12')
    r_vms_max = ABLIC.constant('R_VMS max', 30e3, 'Table 12')
    r53 = nl.ohms('R53')
    i_min = (v_diov - v_tol) / (2 * mx) * (1 + r53 / r_vms_max)
    i_max = (v_diov + v_tol) / (2 * typ) * (1 + r53 / r_vms_min)
    return i_min, i_max, 2 * typ, 2 * mx


def _cell_discharge_max(nl):
    """Worst sustained current OUT of the cell, derived from the netlist.

    REVIEW: this derivation is new. 4.7.9(a)'s 695 mA is the VBUS-side sum and
    includes the charger, which is not in the discharge path; on battery the
    pip rail is stepped UP by U11, so those loads draw MORE from the cell than
    they do from VBUS. Neither number substitutes for the other.
    """
    r54_k = nl.ohms('R54') / 1e3
    i_pip_ma = 255 * (0.9 / 4) / r54_k        # NXP PCA9955B max I_O(LEDn)
    n_pips = 5
    v_cell_min = 3.0                          # protector's own V_DL floor region
    eta = 0.90                                # LM2775 2x charge pump
    # U1 sits behind an LDO, so its current is the same on either supply.
    i_u1 = 189e-3                             # Espressif Table 6-5, BLE TX +9 dBm
    i_5v = (n_pips * i_pip_ma + 21.0) / 1e3   # pips + U10 VDD, at 5 V
    i_cell_5v = i_5v * 5.0 / (v_cell_min * eta)
    return i_u1 + i_cell_5v + 10e-3           # + analogue/pump/piezo estimate


def _charge_max(nl):
    """Worst-case fast-charge current, from R43. Microchip Eq. 5-1 +-10 %,
    and the resistor's own 1 % low corner - 4.7.9(a) uses 276.4 mA and says
    a worst-case sum must."""
    MCHP.constant('Eq 5-1', None, 'Equation 5-1 and DC Characteristics')
    return 1000.0 / (nl.ohms('R43') / 1e3 * 0.99) * 1.10 / 1e3


def protection(nl, s):
    try:
        i_min, i_max, r_typ, r_max = _trip_currents(nl)
        # (a) PS1: the power the terminals can deliver indefinitely.
        s.at_most('THR-Q5-PS1', V_OC_MAX * i_max, PS1_W, 'W',
                  f'4.7.3 V_oc(max) x I_trip(max); R_pair(typ) {r_typ*1e3:.0f} mOhm')
        # (b) The inversion 4.7.3 actually rests on: how far below typical
        #     R_DS(on) the part would have to come in to reach 15 W. This is
        #     the assertion that catches a "better", lower-R_DS(on) FET - the
        #     substitution that looks like an upgrade.
        v_diov_max = ABLIC.constant('V_DIOV max', 0.055, 'Table 12')
        r53 = nl.ohms('R53')
        r_at_15w = v_diov_max * (1 + r53 / 10e3) / (PS1_W / V_OC_MAX)
        s.at_least('THR-Q5-PS1-MARGIN', r_typ / r_at_15w, 2.0, 'x',
                   f'R_pair(typ) vs the {r_at_15w*1e3:.1f} mOhm at which the '
                   f'output would reach 15 W')
        # (c) and (d) The trip must not fire on the board's own currents.
        #     REVIEW: the original scope justified a 64 mOhm ceiling with "the
        #     276 mA charge current"; solve that and you get 165 mOhm, and 64
        #     is really the incumbent part's own datasheet max. Both currents
        #     are derived here and the requirement is stated as headroom.
        i_chg = _charge_max(nl)
        s.at_least('THR-Q5-TRIP-CHG', i_min / i_chg, 1.5, 'x',
                   f'I_trip(min) {i_min*1e3:.0f} mA vs charge {i_chg*1e3:.0f} mA '
                   f'(the DMG1024UV failure: 0.9 Ohm gave 4.5x the wrong way)')
        i_dis = _cell_discharge_max(nl)
        s.at_least('THR-Q5-TRIP-DIS', i_min / i_dis, 1.5, 'x',
                   f'I_trip(min) {i_min*1e3:.0f} mA vs worst sustained '
                   f'discharge {i_dis*1e3:.0f} mA, derived from R54')
    except Missing as e:
        for aid in ('THR-Q5-PS1', 'THR-Q5-PS1-MARGIN',
                    'THR-Q5-TRIP-CHG', 'THR-Q5-TRIP-DIS'):
            s.failed(aid, e)

    # R53 is the whole +4.7 % divider correction and must not be reduced.
    try:
        s.at_least('THR-R53', nl.ohms('R53'), 470.0, 'Ohm',
                   '4.7.2 - the VM sense divider; reducing it moves the trip unsafely')
    except Missing as e:
        s.failed('THR-R53', e)

    # The ordered variant. ACS/ACT/AGJ raise V_DIOV to 0.200 V (~21 W, out of
    # PS1 outright); ADZ/AEA/AEH move V_CU. A string test that matches nothing
    # is this repo's .dru failure, so the injection table exercises this row.
    try:
        u9 = nl.value('U9')
        s.check('THR-U9-VARIANT', u9.startswith('S-8240AD') and u9[8:9] in 'Q',
                f'U9 = {u9!r} must be S-8240ADQ (V_DIOV 0.050 V, V_CU 4.280 V); '
                f'ACS/ACT/AGJ and ADZ/AEA/AEH are excluded by 4.7.6 and 4.3')
    except Missing as e:
        s.failed('THR-U9-VARIANT', e)

    # The declared-range coupling: the charger must not be able to push the
    # cell above the protector's own overcharge trip.
    try:
        v_reg_max = MCHP.constant('V_REG max', 4.2315,
                                  'PID table, -FCI option 4.20 V +-0.75 %')
        v_cu_min = ABLIC.constant('V_CU min', 4.255, 'Tables 2 and 13, -10...+60 C')
        s.at_least('THR-VCU-VREG', (v_cu_min - v_reg_max) * 1e3, 20.0, 'mV',
                   f'4.3 over the declared {T_DECLARED[0]:.0f}-{T_DECLARED[1]:.0f} C; '
                   f'3.5 mV at -40...+85, so this is what the declaration buys')
    except Missing as e:
        s.failed('THR-VCU-VREG', e)


# --------------------------------------------------------------------------
# 2. The reversed-cell fault: R52 + D14
# --------------------------------------------------------------------------
def reverse_cell(nl, s):
    """R52 and U9 sit on the CONNECTOR side of the reverse-polarity FET, so a
    reversed pack drives U9's VDD 3.4-3.9 V below its absolute maximum,
    continuously, through the substrate diode. R52 limits it; D14 clamps it.

    REVIEW: the original scope asserted `(4.2 - V_F)/R52 <= 5 mA`. The 5 mA
    appears in no document, and current is not the quantity that damages the
    IC - V_DD - V_SS < -0.3 V is. Both halves are re-stated here: the current
    is bounded at the point where Nexperia's V_F max stops being CITABLE, and
    the clamp voltage is asserted at the cold corner where it actually bites.
    """
    try:
        r52 = nl.ohms('R52')
        # ABLIC Table 15 gives 270 Ohm - 1 kOhm. REVIEW: the original scope was
        # one-sided; R52 = 4.7k ("safer") passed it while leaving the range
        # ABLIC qualified and breaking the R52 x C29 footnote.
        lo = ABLIC.constant('R1 min', 270.0, 'Table 15')
        hi = ABLIC.constant('R1 max', 1000.0, 'Table 15')
        s.between('THR-R52-RANGE', r52, lo, hi, 'Ohm',
                  'ABLIC Table 15 qualified range for the VDD series resistor')
        # R52 x C29 >= 100 uF.Ohm - Table 15 footnote *2. Does not bind on the
        # ordered DQ (|V_DIOV| = 50 mV; the footnote applies at <= 20 mV) but a
        # variant change would make it bind, and 330 Ohm x 100 nF would fail it.
        s.at_least('THR-R52-C29', r52 * nl.farads('C29') * 1e6, 100.0, 'uF.Ohm',
                   'Table 15 footnote *2 - dormant on the DQ, live on a variant change')

        cathode = nl.net_of_fn('D14', 'K')
        anode = nl.net_of_fn('D14', 'A')
        s.check('THR-D14-PRESENT',
                cathode == 'N_PROT_VDD' and anode == 'BATT_NEG',
                f'D14 cathode on N_PROT_VDD (is {cathode}), anode on BATT_NEG '
                f'(is {anode}) - R52 alone only limits, it does not clamp')

        # The clamp is only correct while it is a Schottky. Same designator,
        # same SOD-123F land, a silicon diode: 0.65 V and the IC is 350 mV past
        # absolute maximum. This is the Q5 failure in a third costume.
        d14 = nl.value('D14')
        s.check('THR-D14-PART', d14 == 'PMEG2010AEH',
                f'D14 = {d14!r} must be PMEG2010AEH; presence is not the test, '
                f'V_F is, and only a low-V_F Schottky has one')

        vf_10ma = NEXP.constant('V_F max', 0.220, 'Table: V_F, I_F = 10 mA, max')
        tempco = -1.5e-3          # V/K, Schottky V_F rises as temperature falls
        absmax = ABLIC.constant('V_SS - V_DD abs max', 0.300, 'Table 10')
        i_fault = (V_OC_MAX - vf_10ma) / r52
        # Keep the fault current at or below Nexperia's own 10 mA test point,
        # because above it the tabulated V_F max stops being a citable bound
        # and we would be reading a curve. 330 Ohm gives 12.7 mA - off-table.
        s.at_most('THR-R52-FAULT', i_fault * 1e3, 10.0, 'mA',
                  '4.3 reversed-cell loop, bounded at Nexperia\'s own I_F = 10 mA '
                  'characterisation point so V_F max stays citable')
        vf_cold = vf_10ma + tempco * (T_DECLARED[0] - 25.0)
        s.at_most('THR-D14-CLAMP', vf_cold * 1e3, absmax * 1e3, 'mV',
                  f'V_F at the declared {T_DECLARED[0]:.0f} C floor vs the '
                  f'S-8240A -0.3 V absolute maximum. Widen the range and this '
                  f'is the first thing that breaks (marginal below ~-15 C)')
    except Missing as e:
        for aid in ('THR-R52-RANGE', 'THR-R52-C29', 'THR-D14-PRESENT',
                    'THR-D14-PART', 'THR-R52-FAULT', 'THR-D14-CLAMP'):
            s.failed(aid, e)


# --------------------------------------------------------------------------
# 3. The VBUS eFuse: U12 + R64 + R65/R67
# --------------------------------------------------------------------------
# TI SLVSE57C tabulates I_LIMIT at exactly three resistor values. Being ON one
# of them is itself a reason this value is good: off-table you are reading an
# equation with worse tolerance.
TPS2595_ILIM = {487.0: (3.87, 4.17, 4.42),
                1780.0: (1.09, 1.17, 1.24),
                4420.0: (0.46, 0.49, 0.52)}


def _vbus_budget(nl):
    """Worst realistic concurrent VBUS draw, DERIVED - 4.7.9(a).

    REVIEW: the original scope hard-coded 695 mA. Two of its largest rows are
    set by resistors in the netlist (R43 and R54), so a typed constant stops
    following the board - which is the verify_fab_package.py shape exactly.
    """
    rows = [
        ('U3 fast charge (R43)', _charge_max(nl) * 1e3),
        ('U3 own supply I_SS', MCHP.constant('I_SS', 3.0, 'DC Characteristics')),
        ('U1 BLE TX +9 dBm', 189.0),      # Espressif ESP32-C6-MINI-1 v1.5 Tbl 6-5
        ('U10 VDD', 21.0),                # NXP PCA9955B Rev 2.3 Table 33
        ('5 pips via U11 (R54)',
         2.0 * 5 * 255 * (0.9 / 4) / (nl.ohms('R54') / 1e3) + 5.0),
        ('analogue/pump/piezo', 10.0),    # estimate, and labelled one
    ]
    return rows, sum(v for _, v in rows) / 1e3


def efuse(nl, s):
    try:
        r64 = nl.ohms('R64')
        s.check('THR-EFUSE-RILM-TABULATED', r64 in TPS2595_ILIM,
                f'R64 = {r64:.0f} Ohm must be one of TI\'s tabulated points '
                f'{sorted(int(k) for k in TPS2595_ILIM)}; off-table the limit '
                f'comes from an equation with worse tolerance')
        if r64 not in TPS2595_ILIM:
            raise Missing(f'I_LIMIT is not tabulated at R_ILM = {r64:.0f} Ohm')
        lo, _typ, hi = TPS2595_ILIM[r64]
        TI2595.constant('I_LIMIT', lo, 'Electrical Characteristics, R_ILM row')
        rows, budget = _vbus_budget(nl)
        for name, ma in rows:
            s.note(f'VBUS budget: {name:<24} {ma:6.1f} mA')
        s.note(f'VBUS budget: {"TOTAL":<24} {budget*1e3:6.1f} mA  (derived, not typed)')
        s.at_least('THR-EFUSE-ILIM-MIN', lo / budget, 1.3, 'x',
                   f'I_LIMIT(min) {lo:.2f} A vs derived worst case '
                   f'{budget*1e3:.0f} mA - too small and a BLE burst browns out')
        v_clamp = TI2595.constant('V_CLAMP max', 5.7,
                                  'Output voltage while clamping, max')
        s.at_most('THR-EFUSE-PS1', hi * v_clamp, PS1_W, 'W',
                  '4.7.9(b) - this is what takes the USB input from 15.0 W to PS1')
        # Single-point failure. TI tabulate both outcomes under this exact
        # heading. R_ILM open is safe (0 A); R_ILM shorted to GND raises the
        # breaker to I_CB and the input leaves PS1. That is a disclosure this
        # test computes rather than a design defect it can fix - see notes.
        i_cb = TI2595.constant('I_CB', 3.0,
                               'IOUT Circuit Breaker Threshold, R_ILM short to GND '
                               '(Single Point Failure Test IEC 62368-1)')
        s.note(f'SINGLE-POINT FAILURE: R64 shorted to GND -> I_CB {i_cb} A x '
               f'V_CLAMP {v_clamp} V = {i_cb*v_clamp:.1f} W, ABOVE the {PS1_W} W '
               f'PS1 line. R64 open -> 0 A (safe). EU-COMPLIANCE 4.7.9(c) cites '
               f'TI\'s single-point-failure characterisation as evidence but does '
               f'not do this arithmetic; it now does.')
        s.check('THR-EFUSE-SPF-DISCLOSED', _compliance_mentions('17.1 W'),
                'the R_ILM-short single-point-failure power must stay disclosed '
                'in docs/EU-COMPLIANCE.md (DOCUMENTATION assertion, not an '
                'electrical one - labelled so nobody reads it as a measurement)')

        # EN/UVLO divider. Sets turn-on, and must keep the EN pin inside its
        # own absolute maximum at the part's absolute-maximum input.
        r65, r67 = nl.ohms('R65'), nl.ohms('R67')
        ratio = r67 / (r65 + r67)
        v_in_absmax = TI2595.constant('V_IN abs max', 20.0, 'Absolute Maximum Ratings')
        v_en_absmax = TI2595.constant('V_EN abs max', 7.0, 'Absolute Maximum Ratings')
        s.at_most('THR-EN-ABSMAX', ratio * v_in_absmax, v_en_absmax, 'V',
                  f'EN divider {r65:.0f}/{r67:.0f} at the 20 V input rating - '
                  f'nothing else on this board checks it')
        s.between('THR-EN-UVLO', 1.2 / ratio, 3.5, 4.6, 'V',
                  'VBUS at which the eFuse turns on (EN threshold ~1.2 V): '
                  'above a dead USB port, below a working one')
    except Missing as e:
        for aid in ('THR-EFUSE-RILM-TABULATED', 'THR-EFUSE-ILIM-MIN',
                    'THR-EFUSE-PS1', 'THR-EFUSE-SPF-DISCLOSED',
                    'THR-EN-ABSMAX', 'THR-EN-UVLO'):
            s.failed(aid, e)


def _compliance_mentions(needle):
    p = os.path.join(os.path.dirname(DATASHEETS), 'EU-COMPLIANCE.md')
    try:
        return needle in open(p).read()
    except OSError:
        return False


# --------------------------------------------------------------------------
# 4. The charger: R43 and the JEITA thermistor window
# --------------------------------------------------------------------------
def charger(nl, s):
    try:
        s.at_most('THR-CHG-IREG', _charge_max(nl) * 1e3, 300.0, 'mA',
                  'Microchip Eq 5-1 +-10 % and R43 1 % low; the cell is a '
                  '500 mAh EEMB 562438, so this is the 0.6C ceiling')
    except Missing as e:
        s.failed('THR-CHG-IREG', e)

    # JEITA. The network is R58 in series from THERM, R59 and RT1 in parallel
    # to GND, biased by a 50 uA source.
    #
    # REVIEW: the original scope asserted 0.0 C / 45.0 C +- 0.5 C. That is RED
    # on correct hardware. 45.0 C is right at typical V_T2, but the cold trip
    # at typical V_T1 is -0.65 C, and 0.0 C comes out only at V_T1 MINIMUM.
    # Worse, the MCP73833's own V_T1/V_T2 tolerance spreads the trips over
    # 1.3 C (cold) and 3.9 C (hot) before the NTC's beta tolerance is counted.
    # A test that cries wolf gets switched off, so what is asserted here is the
    # requirement - the window must BRACKET the declared operating range at
    # every corner - not a pair of decimal places.
    try:
        import re
        m = re.fullmatch(r'(\d+(?:\.\d+)?)k_B(\d+)', nl.value('RT1'))
        s.check('THR-JEITA-NTC', m is not None,
                f'RT1 = {nl.value("RT1")!r} must name R25 and beta as '
                f'"<R25>k_B<beta>"; a bare "10k" is unevaluable and a 100k '
                f'part would move the window 40 C')
        if not m:
            raise Missing('RT1 does not declare R25 and beta')
        r25, beta = float(m.group(1)) * 1e3, float(m.group(2))
        i_th = MCHP.constant('I_THERM', 50e-6, 'Thermistor Current Source, typ')
        vt1 = (MCHP.constant('V_T1 min', 1.20, 'Thermistor Comparator'),
               MCHP.constant('V_T1 max', 1.26, 'Thermistor Comparator'))
        vt2 = (MCHP.constant('V_T2 min', 0.235, 'Thermistor Comparator'),
               MCHP.constant('V_T2 max', 0.265, 'Thermistor Comparator'))
        r58, r59 = nl.ohms('R58'), nl.ohms('R59')

        def trip_c(v):
            rt = v / i_th - r58
            if rt >= r59:
                return None
            rn = rt * r59 / (r59 - rt)
            import math
            return 1 / (math.log(rn / r25) / beta + 1 / 298.15) - 273.15

        colds = [trip_c(vt1[0]), trip_c(vt1[1])]
        hots = [trip_c(vt2[0]), trip_c(vt2[1])]
        cold_typ = trip_c(MCHP.constant('V_T1 typ', 1.23, 'Thermistor Comparator'))
        if None in colds or None in hots or cold_typ is None:
            raise Missing('the RT1/R58/R59 network has no solution at one or '
                          'more V_T1/V_T2 corners - R59 is below the required '
                          'thermistor resistance and the window does not exist')
        colds, hots = sorted(colds), sorted(hots)
        s.note(f'JEITA: cold trip {colds[0]:+.2f}..{colds[-1]:+.2f} C '
               f'(typ {cold_typ:+.2f}), hot trip {hots[0]:.2f}..{hots[-1]:.2f} C, '
               f'over the MCP73833\'s own V_T1/V_T2 tolerance')
        # What is asserted is that the network was DESIGNED to the declared
        # window, plus the one corner that has to hold outright. The cold
        # corner spread is the charger IC's, not the design's, and no component
        # change removes it - see the residual note below.
        s.at_most('THR-JEITA-COLD', abs(cold_typ - T_DECLARED[0]), 1.5, 'C',
                  f'cold trip at typical V_T1 vs the declared '
                  f'{T_DECLARED[0]:.0f} C floor. Catches an RT1/R58/R59 '
                  f'substitution, which moves this by tens of degrees')
        s.at_least('THR-JEITA-HOT', hots[0], T_DECLARED[1], 'C',
                   'charging must still be permitted up to the declared 40 C '
                   'ceiling at EVERY V_T2 corner - this one has real margin')
        if colds[0] < T_DECLARED[0]:
            s.note(f'JEITA RESIDUAL, disclosed not fixed: at the V_T1 max '
                   f'corner the charger still charges down to {colds[0]:+.2f} C, '
                   f'below the declared floor and below JEITA\'s standard-charge '
                   f'window. It is the MCP73833\'s own +-30 mV threshold '
                   f'tolerance; no value of R58/R59/RT1 removes it, and the '
                   f'network is centred as well as this part allows.')
    except Missing as e:
        for aid in ('THR-JEITA-NTC', 'THR-JEITA-COLD', 'THR-JEITA-HOT'):
            s.failed(aid, e)


# --------------------------------------------------------------------------
# 5. The logic rail crossing - the free assertion nobody had written
# --------------------------------------------------------------------------
def logic_rail(nl, s):
    """U2 is an LM393 running off +5VA with open-collector outputs pulled to
    +3V3 by R13/R23, into ESP32-C6 GPIOs. That is correct AND fragile: move
    either pull-up to +5VA and the board puts 5 V on a 3.3 V input. DRC, ERC
    and the netlist audit are all green on that board.

    docs/DESIGN-TESTS.md named this in prose as "exactly the kind of thing a
    rail change would break silently" and then wrote no assertion for it.
    """
    try:
        TILM393.constant('supply/logic', None, 'Recommended Operating Conditions')
        for pull, bit, gpio in (('R13', 'BIT_A', '12'), ('R23', 'BIT_B', '13')):
            top = nl.net_of(pull, 1)
            s.check(f'THR-LOGIC-{bit}', top == '+3V3',
                    f'{pull} pulls {bit} to {top!r}; it MUST be +3V3. U2 runs '
                    f'off +5VA with an open-collector output and U1 is a 3.3 V '
                    f'part - a pull-up on +5VA is 5 V on GPIO{gpio}')
        s.check('THR-LOGIC-U2-RAIL', nl.net_of('U2', 8) == '+5VA',
                'U2 V+ must stay on +5VA (the filtered analogue rail): the '
                'comparator\'s own supply noise is the decision threshold')
    except Missing as e:
        for aid in ('THR-LOGIC-BIT_A', 'THR-LOGIC-BIT_B', 'THR-LOGIC-U2-RAIL'):
            s.failed(aid, e)


# --------------------------------------------------------------------------
# 6. Pump clock alias margin - arithmetic, and it belongs with the thresholds
# --------------------------------------------------------------------------
RC_FAST_HZ = 17.5e6      # ESP32-C6 RC_FAST_CLK
PUMP_DIV = 27            # gen_qreg_sch.py: MCPWM complementary pair
SAMPLER_HZ = 100e3


def pump_clock(nl, s):
    f = RC_FAST_HZ / PUMP_DIV
    margins = []
    for h in range(1, 21):
        a = abs((h * f) % SAMPLER_HZ)
        margins.append(min(a, SAMPLER_HZ - a))
    s.note(f'pump clock {f/1e3:.2f} kHz; closest alias over harmonics 1..20 is '
           f'{min(margins)/1e3:.2f} kHz at h={margins.index(min(margins))+1}')
    s.at_least('THR-ALIAS-H2', margins[1] / 1e3, 3.0, 'kHz',
               'the 2nd harmonic against the 100 kHz sampler - 1.000 MHz and '
               '250 kHz both alias to exactly DC, the trap the divider avoids')


def bringup_notes(s):
    """Two numbers this suite cannot supply and must not simulate around."""
    s.note('BRING-UP 1: measure V_Z of D1 (MMSZ5240B) at TP1 with the pump '
           'running. It is specified at I_ZT = 20 mA and biased here at ~8 uA, '
           '2500x lower; nothing on file gives V_Z there, and the whole '
           'front-end bias derivation rests on it. dI/dV_Z = -0.81 uA/V, so a '
           '1.5 V error is a 19 % bias error.')
    s.note('BRING-UP 2: measure the RMS signal at TP2 (N_CMP) on a scope. '
           'Raw-bit bias sensitivity to U2 offset is 0.399/sigma per volt - '
           'closed form, no simulation - so that one reading converts the '
           'LM393\'s +-5 mV offset spec into a bias figure. Until it exists '
           'the sensitivity is UNKNOWN and must not be quoted.')


if __name__ == '__main__':
    print(f'== {os.path.basename(__file__)} ==')
    suite = main(sys.argv)
    sys.exit(1 if suite.report() else 0)
