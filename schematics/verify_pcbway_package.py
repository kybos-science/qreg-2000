#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
# SPDX-License-Identifier: Apache-2.0
"""Checks production/pcbway/ against the generated package.

The PCBWay BOM is maintained by hand, so every claim it makes is compared
with production/qreg_bom_distributor.csv and production/qreg_cpl.csv, which
gen_production.py writes from the board. Exits 1 on any disagreement.
"""
import csv
import re
import sys
from pathlib import Path

PROD = Path(__file__).resolve().parent.parent / 'production'
PCBWAY = PROD / 'pcbway'

# Generic MLCCs: (value, package) -> the MPN the PCBWay BOM names for it.
GENERIC_CAPS = {
    ('10uF', 'C_0805_2012Metric'): 'CL21A106KAYNNNE',
    ('100nF', 'C_0603_1608Metric'): 'CC0603KRX7R9BB104',
    ('1uF', 'C_0603_1608Metric'): 'CL10B105KA8NNNC',
}
MULT = {'R': 1.0, 'K': 1e3, 'M': 1e6}


def ohms_from_value(value):
    m = re.fullmatch(r'([\d.]+)([kM]?)', value)
    if not m:
        raise ValueError(f'unreadable resistor value {value!r}')
    return float(m.group(1)) * MULT[m.group(2).upper() or 'R']


def ohms_from_yageo(mpn):
    """RC0603FR-07<value>L, where R/K/M stands in the decimal position."""
    m = re.fullmatch(r'RC0603FR-07(\d+)([RKM])(\d*)L', mpn)
    if not m:
        raise ValueError(f'not a Yageo RC0603FR-07 1% code: {mpn!r}')
    return float(f'{m.group(1)}.{m.group(3) or 0}') * MULT[m.group(2)]


def by_ref(path, qty_col):
    out = {}
    for row in csv.DictReader(open(path, newline='')):
        refs = row['Designator'].split(',')
        if int(row[qty_col]) != len(refs):
            fail(f'{path.name}: {row["Designator"]} lists {len(refs)} '
                 f'designators but quantity {row[qty_col]}')
        for ref in refs:
            if ref in out:
                fail(f'{path.name}: {ref} appears on more than one line')
            out[ref] = row
    return out


faults = []


def fail(msg):
    faults.append(msg)


def main():
    ours = by_ref(PROD / 'qreg_bom_distributor.csv', 'Quantity')
    theirs = by_ref(PCBWAY / 'qreg_bom_pcbway.csv', 'Qty')

    for ref in sorted(set(ours) - set(theirs)):
        fail(f'{ref} is populated on the board and missing from the PCBWay BOM')
    for ref in sorted(set(theirs) - set(ours)):
        fail(f'{ref} is in the PCBWay BOM and not populated on the board')

    for ref in sorted(set(ours) & set(theirs)):
        o, t = ours[ref], theirs[ref]
        for col in ('Value', 'Package'):
            if o[col] != t[col]:
                fail(f'{ref} {col}: board {o[col]!r}, PCBWay BOM {t[col]!r}')
        if o['PartType'] == 'MPN' and o['Manufacturer'] != 'Eurocircuits':
            if o['MPN'] != t['MPN']:
                fail(f'{ref} MPN: generated {o["MPN"]!r}, PCBWay {t["MPN"]!r}')
        elif o['MPN'] == 'BLOCKED':
            if not t['MPN'] or t['MPN'] == 'BLOCKED':
                fail(f'{ref} carries no orderable part number')
        elif ref.startswith('R'):
            try:
                want, got = ohms_from_value(o['Value']), ohms_from_yageo(t['MPN'])
                if abs(want - got) > 1e-6 * want:
                    fail(f'{ref} is {o["Value"]} on the board; {t["MPN"]} '
                         f'decodes to {got:g} ohm')
            except ValueError as e:
                fail(f'{ref}: {e}')
        else:
            want = GENERIC_CAPS.get((o['Value'], o['Package']))
            if want != t['MPN']:
                fail(f'{ref} ({o["Value"]}, {o["Package"]}): expected '
                     f'{want!r}, PCBWay BOM names {t["MPN"]!r}')

    if (PROD / 'qreg_cpl.csv').read_bytes() != \
            (PCBWAY / 'qreg_cpl_pcbway.csv').read_bytes():
        fail('pcbway/qreg_cpl_pcbway.csv differs from qreg_cpl.csv - copy it '
             'again after `just bom`')

    if (PROD / 'qreg_gerbers.zip').read_bytes() != \
            (PCBWAY / 'qreg_gerbers.zip').read_bytes():
        fail('pcbway/qreg_gerbers.zip differs from qreg_gerbers.zip - copy '
             'it again after `just gerbers`')

    with open(PCBWAY / 'qreg_bom_pcbway.csv', newline='') as f:
        lines = sum(1 for _ in csv.reader(f)) - 1
    with open(PROD / 'qreg_cpl.csv', newline='') as f:
        placements = sum(1 for _ in csv.reader(f)) - 1
    notes = (PCBWAY / 'ASSEMBLY-NOTES.txt').read_text()
    for claim in (f'{len(theirs)} parts on {lines} lines',
                  f'{placements} machine placements'):
        if claim not in notes:
            fail(f'ASSEMBLY-NOTES.txt does not say "{claim}"')

    for f in faults:
        print('  FAIL ', f)
    if faults:
        sys.exit(1)
    print(f'  pcbway: {len(theirs)} designators on {lines} lines agree with '
          f'the generated BOM; CPL identical ({placements} placements)')


if __name__ == '__main__':
    main()
