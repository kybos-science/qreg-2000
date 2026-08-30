"""Rewrite qreg.kicad_pro's netclasses after any pcbnew SaveBoard.

Netclasses live in the project file, not the board file, and pcbnew.SaveBoard()
clobbers qreg.kicad_pro every time. Run this AFTER all pcbnew operations and
BEFORE DRC, or DRC measures against KiCad's defaults instead of this board.

Run:  python3 schematics/restore_qreg_pro.py [--check]
      --check verifies without writing, and exits non-zero if wrong.
"""

import json
import os
import sys

PRO = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'qreg.kicad_pro')

# Netclasses for the 1.55 mm four-layer stack. Widths and clearances in mm.
CLASSES = [
    # Everything not matched below: signal routing on a 1.55 mm 4-layer stack.
    dict(name='Default', clearance=0.15, track_width=0.3,
         via_diameter=0.6, via_drill=0.3),
    # Power spine: VBUS/VSYS/VBAT, up to 250 mA of charge current plus a
    # ~120 mA BLE TX burst over runs of 40-60 mm. Track width is capped by the
    # finest-pitch pad the class lands on (U3 MSOP-10, 0.350 mm pad on 0.50 mm
    # pitch), since w/2 + clearance must fit from pad centre to the neighbouring
    # pad's near edge; a wider value leaves the class unroutable. Bulk current
    # is carried by the In1.Cu plane, not by these escapes. The 0.6/0.3 via
    # carries >1 A and still places between 0.5 mm-pitch pads.
    dict(name='Power', clearance=0.15, track_width=0.35,
         via_diameter=0.6, via_drill=0.3),
    # HV rail. Clearance is set by surface leakage into the 1 Mohm bias nodes,
    # not by breakdown, and mirrors qreg.kicad_dru rule 4 so the router draws
    # what DRC then enforces. Every part on +18V / +HV_RAW / N_SW / N_FB is an
    # 0603/1206 passive, a SOD-123 diode or a test point, so 0.4 stays inside
    # the ~0.9 mm minimum foreign-net pad gap.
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

# First matching pattern wins, so N_SW is claimed by HV before any analog
# pattern can take it.
PATTERNS = [
    ('HV', '+18V'), ('HV', '+HV_RAW'), ('HV', 'N_SW'), ('HV', 'N_FB'),
    ('USB', 'USB_D?'), ('USB', 'USB_D?_C'),
    ('Power', 'GND'), ('Power', 'VBUS'), ('Power', 'VSYS'),
    ('Power', 'VBAT'), ('Power', 'VBAT_SW'), ('Power', 'VBAT_PROT'),
    ('Power', 'BATT_NEG'),
    # N_PROT_* are the S-8240's sense nodes: microamps, on a SOT-23-6.
    ('Default', 'N_PROT_*'),
    ('Power', '+3V3'), ('Power', '+5V0_UI'),
    # The analog class is enumerated, never matched with 'N_*': the N_ prefix
    # names any local node in this design, and the class's 0.25 mm clearance is
    # wider than the pad gap of every 0.5 mm-pitch package on the board.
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
