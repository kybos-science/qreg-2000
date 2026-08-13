"""Generate the JLCPCB fabrication + assembly package into production/.

Inputs (all committed):
  schematics/qreg_components.json   ref -> [lib, symbol, value, footprint, LCSC]
  schematics/qreg.kicad_pcb         placements (the routed board is TRUTH)

Outputs (production/):
  qreg_bom.csv          JLCPCB BOM      (Comment, Designator, Footprint, LCSC Part #, ...)
  qreg_cpl.csv          JLCPCB CPL      (Designator, Mid X, Mid Y, Layer, Rotation)
  gerbers/              plotted separately by kicad-cli (see README)

NOT PLACED (excluded from both BOM and CPL): 9 test points, 4 mounting holes,
3 fiducials, 1 copper logo = 17 of the 120 footprints. 103 parts are placed.

ROTATION
--------
JLCPCB's zero-degree datum is the part's orientation *on its tape/reel*, which
JLC defines per LCSC part number - not per footprint. There is therefore no
authoritative footprint->rotation table, and the widely-copied community CSVs
disagree with each other (notably matthewlai/JLCKicadTools carries
"^SOT-23 -> -90", a 2024 single-part edit that its own maintainer disowned;
that regex also wrongly swallows SOT-23-5/-6).

DELTA below is added to the KiCad footprint rotation. Values are taken from the
maintained tables that agree with each other - bennymeg/Fabrication-Toolkit
(which JLCPCB's own KiCad 10 guide tells you to use) and KiBot - and are marked
with a confidence level. Anything not listed stays at 0 and MUST be eyeballed in
JLCPCB's parts-placement preview before paying. See production/ROTATION_CHECKLIST.md.
"""
import csv
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'production')

# exact footprint name -> (delta_degrees, confidence, why)
ROTATION = {
    'Package_TO_SOT_SMD:SOT-23':
        (180, 'reliable', 'bare 3-pin SOT-23; FabToolkit+KiBot agree, order-verified'),
    'Package_TO_SOT_SMD:SOT-23-5':
        (270, 'reliable', '5-pin SOT-23 differs from the 3-pin part'),
    'Package_TO_SOT_SMD:SOT-23-6':
        (270, 'reliable', '6-pin SOT-23 differs from the 3-pin part'),
    'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm':
        (270, 'reliable', 'SOIC- family, unanimous across maintained tables'),
    'Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.81mm':
        (270, 'good', 'inferred from SOIC- family; no EP-specific report'),
    'Package_TO_SOT_SMD:SOT-89-3':
        (180, 'good', 'SOT-89; three tables agree on 180'),
    'Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12':
        (180, 'good', 'explicit entry in both tables; placement-sensitive, VERIFY'),
}

# Parts whose orientation is not decidable from a table and must be checked in
# JLCPCB's preview. ref -> what to look for.
VERIFY = {
    'D1': 'MMSZ5240B zener, SOD-123: cathode band must face the silk band',
    'D2': 'MMSZ5240B zener, SOD-123: cathode band must face the silk band',
    'D3': 'B5819W schottky, SOD-123: cathode band toward +18V/VSYS side',
    'D4': 'B5819W schottky, SOD-123: cathode band toward the boost output',
    'D5': 'PESD3V3L1BA TVS, SOD-323: no table entry at all',
    'LED2': 'red pip LED 0603: anode/cathode per LCSC part, not per footprint',
    'LED3': 'emerald pip LED 0603: anode/cathode per LCSC part',
    'LED4': 'blue STATUS LED 0603: anode/cathode per LCSC part',
    'LED5': 'white pip LED 0603: anode/cathode per LCSC part',
    'LED6': 'white pip LED 0603: anode/cathode per LCSC part',
    'U1': 'ESP32-C6-MINI-1: antenna must point EAST, off the board edge',
    'U3': 'TP4056 SOIC-8-1EP: pin 1 dot vs silk pin-1 marker',
    'J2': 'USB-C: connector mouth must face the board edge cutout',
    'J3': 'JST-PH (through-hole, hand-placed): keying tab outward',
    'J4': 'JST-PH (through-hole, hand-placed): keying tab outward',
    'J5': 'JST-SH SM02B: no table entry; check latch direction',
    'SW1': 'PTS645 tact switch: no table entry',
    'SW2': 'PTS645 tact switch: no table entry',
    'SW3': 'PTS645 tact switch: no table entry',
    'Q1': 'SI2301 SOT-23 is G-S-D; confirm body orientation',
    'Q2': 'MMBT2222A SOT-23 is B-E-C (not the TO-92 E-B-C)',
    'Q3': 'MMBT2222A SOT-23 is B-E-C (not the TO-92 E-B-C)',
}


def load_components():
    with open(os.path.join(HERE, 'qreg_components.json')) as f:
        d = json.load(f)
    out = {}
    for ref, v in d.items():
        if ref.startswith('_'):
            continue
        lib, sym, value, fp, lcsc = v
        if not lcsc:            # test points carry no LCSC -> not placed
            continue
        out[ref] = {'value': value, 'footprint': fp, 'lcsc': lcsc}
    return out


def load_placements(pcb):
    """ref -> (x, y, rot, layer) straight from the board file."""
    s = open(pcb).read()
    out = {}
    for b in re.split(r'\n\t\(footprint ', s)[1:]:
        m = re.search(r'\(property "Reference" "([^"]+)"', b)
        if not m:
            continue
        at = re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', b)
        lay = re.search(r'\n\t\t\(layer "([^"]+)"\)', b)
        out[m.group(1)] = (float(at.group(1)), float(at.group(2)),
                           float(at.group(3) or 0),
                           lay.group(1) if lay else 'F.Cu')
    return out


def main():
    comps = load_components()
    place = load_placements(os.path.join(HERE, 'qreg.kicad_pcb'))
    if not os.path.isdir(OUT):
        os.makedirs(OUT)

    missing = sorted(set(comps) - set(place))
    if missing:
        sys.exit('components with no placement: %s' % missing)

    # ---- BOM: one line per LCSC part number ----
    # Group by LCSC alone, not by (value, footprint, LCSC): J3/J4, LED5/LED6 and
    # SW1/SW2 are the same ordered part carrying different schematic values, and
    # JLCPCB expects a single line per part number.
    groups = {}
    for ref, c in comps.items():
        groups.setdefault(c['lcsc'], []).append(ref)

    def refkey(r):
        m = re.match(r'([A-Za-z]+)(\d+)', r)
        return (m.group(1), int(m.group(2)))

    bom_path = os.path.join(OUT, 'qreg_bom.csv')
    with open(bom_path, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #', 'Quantity'])
        for lcsc in sorted(groups, key=lambda g: refkey(sorted(groups[g], key=refkey)[0])):
            refs = sorted(groups[lcsc], key=refkey)
            vals = []
            for r in refs:
                if comps[r]['value'] not in vals:
                    vals.append(comps[r]['value'])
            fps = set(comps[r]['footprint'] for r in refs)
            if len(fps) != 1:
                sys.exit('LCSC %s spans multiple footprints: %s' % (lcsc, fps))
            w.writerow(['/'.join(vals), ','.join(refs),
                        fps.pop().split(':')[-1], lcsc, len(refs)])

    # ---- CPL ----
    cpl_path = os.path.join(OUT, 'qreg_cpl.csv')
    rows = []
    for ref in sorted(comps, key=refkey):
        x, y, rot, layer = place[ref]
        fp = comps[ref]['footprint']
        delta = ROTATION.get(fp, (0, '', ''))[0]
        final = (rot + delta) % 360
        rows.append([ref, '%.4f' % x, '%.4f' % -y,
                     'Top' if layer == 'F.Cu' else 'Bottom', '%.4f' % final])
    with open(cpl_path, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        w.writerows(rows)

    # ---- rotation audit table (feeds the checklist) ----
    audit = []
    for ref in sorted(comps, key=refkey):
        fp = comps[ref]['footprint']
        d, conf, why = ROTATION.get(fp, (0, 'none', 'no table entry -> left at 0'))
        x, y, rot, layer = place[ref]
        audit.append((ref, comps[ref]['value'], fp.split(':')[-1], rot, d,
                      (rot + d) % 360, conf, why, VERIFY.get(ref, '')))
    with open(os.path.join(OUT, 'rotation_audit.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Value', 'Footprint', 'KiCad rot', 'JLC delta',
                    'CPL rotation', 'Confidence', 'Basis', 'Preview check'])
        w.writerows(audit)

    print('BOM  %s  (%d lines, %d parts)' % (bom_path, len(groups), len(comps)))
    print('CPL  %s  (%d rows)' % (cpl_path, len(rows)))
    print('placed=%d  excluded=%d' % (len(comps), len(place) - len(comps)))
    print('excluded refs: %s' % sorted(set(place) - set(comps), key=lambda r: r))
    nz = [r for r in audit if r[4]]
    print('rotation corrections applied to %d parts: %s'
          % (len(nz), sorted(set(r[0] for r in nz))))


if __name__ == '__main__':
    main()
