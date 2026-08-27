"""Rewrite qreg.kicad_pro's netclasses after any pcbnew SaveBoard.

WHY THIS EXISTS: netclasses live in the PROJECT file, not the board file, and
pcbnew.SaveBoard() clobbers qreg.kicad_pro every single time. Rev A rediscovered
this repeatedly and restored the values by hand. This script is that step made
reproducible, and it must run AFTER all pcbnew operations and BEFORE DRC -
otherwise DRC measures against KiCad's defaults, not against this board.

Run:  python3 schematics/restore_qreg_pro.py [--check]
      --check verifies without writing, and exits non-zero if wrong.
"""

import json
import os
import sys

PRO = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'qreg.kicad_pro')

# Rev B is a four-layer board and the single Default class rev A used cannot
# express what it needs. Each class below exists for a stated reason; none is
# decoration.
CLASSES = [
    # Everything not matched below: signal routing on a 1.55 mm 4-layer stack.
    dict(name='Default', clearance=0.15, track_width=0.3,
         via_diameter=0.6, via_drill=0.3),
    # Power spine: VBUS/VSYS/VBAT carry up to 250 mA of charge current plus a
    # ~120 mA BLE TX burst, over runs of 40-60 mm.
    #
    # WIDTH 0.6 -> 0.4, 2026-08-27, and the reason is the one already written
    # below for CLEARANCE. That paragraph established the rule - no netclass
    # value may exceed what the finest-pitch part carrying the net can take -
    # then applied it to clearance only. Width has exactly the same failure,
    # and it is worse, because it does not merely produce violations inside a
    # footprint: it makes the net UNROUTABLE and the autorouter simply hands
    # back an unfinished board.
    # Escape width is set by the FINEST-PITCH PAD the net lands on, measured
    # from the library footprints rather than assumed:
    #   U3  MSOP-10   pad 0.350 wide, 0.50 pitch -> w <= 0.35  (VBUS,
    #                 VBAT_PROT, GND)                            <- binding
    #   U11 WSON-8    pad 0.250 wide, 0.50 pitch -> w <= 0.45  (VSYS, +5V0_UI)
    #   U10 HTSSOP-28 pad 0.600 wide, 0.65 pitch -> w <= 0.40  (+3V3)
    # (w/2 + clearance <= distance from our pad centre to the neighbouring
    # pad's near edge.)
    #
    # So the honest figure is 0.35, and the width premium this class was
    # created for is simply not deliverable against these packages. That is a
    # PARTS consequence, not a layout one, and pretending otherwise cost a
    # full routing cycle: at 0.6 mm the autorouter left roughly the whole
    # power class unrouted - about 45 connections, which is what +3V3 (19
    # nodes), VSYS, VBUS, VBAT, VBAT_SW, VBAT_PROT, BATT_NEG and +5V0_UI add
    # up to - and reported it only as a number in a log nobody was reading.
    #
    # 0.35 mm still meets this class's OWN target: 60 mm of 0.35 mm 1 oz
    # copper is ~84 mohm, i.e. 21 mV at 250 mA and 31 mV at a 370 mA combined
    # peak, against the 50 mV the 0.6 mm was chosen for. The current-carrying
    # that matters is done by the In1.Cu plane and by short spine segments,
    # not by these escapes.
    # The via follows the track: 0.6/0.3 carries >1 A and places where an
    # 0.8/0.4 will not, between 0.5 mm-pitch pads.
    dict(name='Power', clearance=0.15, track_width=0.35,
         via_diameter=0.6, via_drill=0.3),
    # HV rail. IPC-2221 asks for far less at 18 V, but the front end has 1 Mohm
    # bias nodes where SURFACE LEAKAGE is a real error term, so this clearance
    # is set by leakage, not by breakdown. Mirrors qreg.kicad_dru rule 4.
    # CLEARANCE 0.15 -> 0.4, 2026-08-28. The old comment kept it at 0.15
    # because a netclass clearance also governs pad-to-pad within a footprint
    # and 0.4 was wider than the 78L05's SOT-89 pad gap - but the 78L05 left
    # with the boost. Every part now touching +18V / +HV_RAW / N_SW / N_FB is
    # an 0603/1206 passive, a SOD-123 diode or a test point, minimum
    # foreign-net pad gap ~0.9 mm. And 0.15 was exactly how the corrected
    # rule 4 found 21 live violations on a routed board: the router routes to
    # the netclass, then DRC condemns what it drew. The netclass now demands
    # what the rule enforces, so the router converges to a passing board.
    dict(name='HV', clearance=0.4, track_width=0.4,
         via_diameter=0.6, via_drill=0.3),
    # Avalanche front end. Narrow tracks keep stray capacitance off the
    # high-impedance nodes; the wide clearance is the same leakage argument.
    dict(name='Analog', clearance=0.25, track_width=0.25,
         via_diameter=0.6, via_drill=0.3),
    # USB 2.0 full speed. At 12 Mbit/s over ~25 mm, controlled impedance is not
    # worth paying a fab class for - this declares the intent (90 ohm
    # differential, matched) without ordering impedance control.
    dict(name='USB', clearance=0.15, track_width=0.3,
         via_diameter=0.6, via_drill=0.3,
         diff_pair_width=0.3, diff_pair_gap=0.2, diff_pair_via_gap=0.25),
]

# Order matters: the FIRST matching pattern wins, so the boost switching node
# N_SW is claimed by HV before the N_.* analog pattern can take it. Getting
# that backwards would put the converter's switching node on the front end's
# netclass, which is precisely the confusion the AnalogCore rule exists to
# prevent.
PATTERNS = [
    ('HV', '+18V'), ('HV', '+HV_RAW'), ('HV', 'N_SW'), ('HV', 'N_FB'),
    ('USB', 'USB_D?'), ('USB', 'USB_D?_C'),
    ('Power', 'GND'), ('Power', 'VBUS'), ('Power', 'VSYS'),
    ('Power', 'VBAT'), ('Power', 'VBAT_SW'), ('Power', 'VBAT_PROT'),
    ('Power', 'BATT_NEG'),
    # N_PROT_* are the S-8240's sense nodes - microamps, on a SOT-23-6. They
    # were on the power class for their name, not for any current they carry.
    ('Default', 'N_PROT_*'),
    ('Power', '+3V3'), ('Power', '+5V0_UI'),
    # The analog class is enumerated, NOT matched with 'N_*'. The N_ prefix is
    # used across this design for any local node - N_CFLY_P is the LM2775's
    # flying cap, N_CHRG is a charger status line, N_REXT sets the LED driver's
    # current - and a greedy 'N_*' put all of them on the front end's 0.25 mm
    # clearance. That clearance is WIDER THAN THE PAD GAP on every 0.5 mm-pitch
    # package on this board, so the pattern did not merely mislabel nets, it
    # generated DRC violations inside MSOP-10, WSON-8 and SOT-23-5 footprints.
    # The front end has no fine-pitch parts, which is why the wide clearance is
    # safe there and only there.
    ('Analog', '+5VA'),
    ('Analog', 'N_AV'), ('Analog', 'N_AV2'),
    ('Analog', 'N_CMP'), ('Analog', 'N_CMP2'),
    ('Analog', 'N_REF'), ('Analog', 'N_REF2'),
    ('Analog', 'N_BASE'), ('Analog', 'N_BASE2'),
    ('Analog', 'N_EMIT'), ('Analog', 'N_EMIT2'),
    ('Analog', 'N_COLL'), ('Analog', 'N_COLL2'),
    ('Analog', 'N_B6A'), ('Analog', 'N_B6B'),
    ('Analog', 'N_B16A'), ('Analog', 'N_B16B'),
    ('Analog', 'N_BYPASS'), ('Analog', 'N_BYPASS2'),
]

DEFAULTS = dict(bus_width=12, line_style=0, microvia_diameter=0.3,
                microvia_drill=0.1, pcb_color='rgba(0, 0, 0, 0.000)',
                schematic_color='rgba(0, 0, 0, 0.000)', tuning_profile='',
                wire_width=6, diff_pair_width=0.3, diff_pair_gap=0.25,
                diff_pair_via_gap=0.25)


def build():
    classes = []
    for i, c in enumerate(CLASSES):
        d = dict(DEFAULTS)
        d.update(c)
        d['priority'] = 2147483647 if c['name'] == 'Default' else i
        classes.append(d)
    return {'classes': classes, 'meta': {'version': 5}, 'net_colors': None,
            'netclass_assignments': None,
            'netclass_patterns': [{'netclass': n, 'pattern': p}
                                  for n, p in PATTERNS]}


def main():
    doc = json.load(open(PRO))
    want = build()
    if '--check' in sys.argv:
        got = doc.get('net_settings', {})
        ok = (len(got.get('classes', [])) == len(want['classes'])
              and got.get('netclass_patterns') == want['netclass_patterns'])
        print('netclasses OK' if ok else 'NETCLASSES CLOBBERED - rerun without --check')
        sys.exit(0 if ok else 1)
    doc['net_settings'] = want
    json.dump(doc, open(PRO, 'w'), indent=2)
    print(f'restored {len(want["classes"])} netclasses and '
          f'{len(want["netclass_patterns"])} patterns in {PRO}')


if __name__ == '__main__':
    main()
