"""Generate the Eurocircuits rev B fabrication + assembly package into production/.

Run as `python3 schematics/gen_production.py [--allow-tbd]`.

Inputs (all committed):
  schematics/qreg_components.json   ref -> [lib, symbol, value, footprint, LCSC]
                                    + _SOURCING (MPN/Mfr/Distributor/DistPN)
                                    + _GENERIC  (characteristic descriptors)
  schematics/qreg.kicad_pcb         placements

Outputs (production/):
  qreg_bom_assembly.csv     designator, value, package, part
  qreg_bom_distributor.csv  MPN / Manufacturer / Distributor / DistributorPN,
                            for the RoHS + REACH technical file
                            (docs/EU-COMPLIANCE.md 3.3-3.4)
  qreg_cpl.csv              Designator, Mid X, Mid Y, Rotation, Layer
  placement_check.csv       the polarity/orientation first-article checklist

Both BOMs come from one walk of the component table, so a part cannot appear in
one and not the other. Rotations carry no delta: Eurocircuits follows
IEC 61188-7, the same convention KiCad writes.

Exit codes: 0 complete; 1 unresolved distributor part numbers (0 under
--allow-tbd); 2 declared _BLOCKED designators.
"""
import argparse
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'production')

# Refs that exist on the board but are not populated: test points, mounting
# holes, fiducials, the copper logo. Anything else missing from the component
# table is an error, not an omission.
NOT_POPULATED = re.compile(r'^(TP\d+|H\d+|FID\d+|G\d+)$')

# ---------------------------------------------------------------------------
# Parts that must carry a real MPN even though a Eurocircuits generic exists in
# the same package and value. Each value is the electrical reason, and is
# emitted as the CriticalityReason column of the distributor BOM.
CRITICAL = {
    'C1':  'HV rail decoupling at ~19.87 V bias. A 25 V X5R loses roughly half '
           'its capacitance at this bias; the dielectric and voltage rating are '
           'the part, not a preference.',
    'C19': 'HV rail decoupling at ~19.87 V bias. Same reason as C1.',
    'C23': 'HV rail 100nF at ~19.87 V bias. 100 V X7R, as the MPN is: a lower '
           'voltage rating loses capacitance at this bias.',
    'R2':  'Avalanche bias resistor, ~1.8 uA. Sets the noise source operating '
           'point; tolerance and long-term stability are error terms in the '
           'entropy, not in a datasheet margin.',
    'R14': 'Avalanche bias resistor, channel B. Same reason as R2.',
    'FB1': 'Supply-decoupling ferrite. Impedance-vs-frequency curve is the '
           'component; "600R 0805" does not specify it.',
    'FB2': 'Supply-decoupling ferrite. Same reason as FB1.',
    'C40': 'Charge-pump flying capacitor. C0G/NP0 required.',
    'C41': 'Charge-pump flying capacitor. C0G/NP0 required.',
    'C42': 'Charge-pump flying capacitor. C0G/NP0 required.',
    'C43': 'Charge-pump flying capacitor. C0G/NP0 required.',
    'C44': 'Charge-pump flying capacitor. C0G/NP0 required.',
    'C45': 'Charge-pump flying capacitor. C0G/NP0 required.',
    'C46': 'Charge-pump flying capacitor. C0G/NP0 required.',
    'C5':  'Crystal/comparator C0G. Same dielectric argument as the pump caps.',
    'C11': 'Crystal/comparator C0G. Same dielectric argument as the pump caps.',
    'R64': 'VBUS eFuse current-limit set resistor. Its VALUE IS THE CURRENT '
           'LIMIT: 1.78k gives I_LIMIT 1.09/1.17/1.24 A (TI SLVSE57C), and '
           'that upper figure times the 5.7 V output clamp is the 7.1 W that '
           'keeps the USB input inside PS1. Rounding it to 1.8k moves the '
           'limit; lowering it moves the limit the wrong way. A 1% 0603 is '
           'electrically fine - what is not fine is the value being treated '
           'as a preference, which is why it is here rather than left '
           'generic. docs/EU-COMPLIANCE.md 4.7.9.',
    'R65': 'VBUS eFuse EN/UVLO divider, high leg. With R67 it sets both the '
           'turn-on threshold AND the clamp that keeps VEN inside its 7 V '
           'absolute maximum while the part itself survives 20 V on IN. '
           'Substituting the ratio re-opens both.',
    'R67': 'VBUS eFuse EN/UVLO divider, low leg. Same reason as R65.',
}

# Orientation-critical parts, emitted as placement_check.csv. Each value is the
# instruction the first-article operator acts on.
ORIENT = {
    'U1':  '315 deg rotation, the only non-cardinal placement on the board. '
           'Radiator must point NORTH-EAST over the chamfer, off the board. '
           'FIRST-ARTICLE OPTICAL CHECK, before the run is released.',
    'D1':  'MMSZ5240B zener, SOD-123: cathode band to the +18V/R2 side, NOT to '
           'ground. Reversed, the board still runs and only the entropy is wrong.',
    'D2':  'MMSZ5240B zener, SOD-123: cathode band to the +18V/R14 side.',
    'D3':  'PMEG2010AEH schottky, SOD-123F: cathode toward the boosted rail.',
    'D14': 'PMEG2010AEH schottky, SOD-123F: cathode toward N_PROT_VDD '
           '(U9 pin 5 side), anode on BATT_NEG.',
    'D5':  'CDSOD323-T03SC TVS, SOD-323.',
    'D6': '1N4148W multiplier diode: cathode band toward the next stage '
           '(N_P1), anode on +3V3P.',
    'D7': '1N4148W multiplier diode: cathode band toward the next stage '
           '(N_P2), anode on N_P1.',
    'D8': '1N4148W multiplier diode: cathode band toward the next stage '
           '(N_P3), anode on N_P2.',
    'D9': '1N4148W multiplier diode: cathode band toward the next stage '
           '(N_P4), anode on N_P3.',
    'D10': '1N4148W multiplier diode: cathode band toward the next stage '
           '(N_P5), anode on N_P4.',
    'D11': '1N4148W multiplier diode: cathode band toward the next stage '
           '(N_P6), anode on N_P5.',
    'D12': '1N4148W multiplier diode: cathode band toward the next stage '
           '(N_P7), anode on N_P6.',
    'D13': '1N4148W multiplier diode: cathode band toward the next stage '
           '(+HV_RAW), anode on N_P7.',
    'LED2': 'Red pip LED 1206: anode/cathode per the chosen MPN.',
    'LED3': 'Emerald pip LED 1206.', 'LED4': 'Blue STATUS LED 1206.',
    'LED5': 'White pip LED 1206.',   'LED6': 'White pip LED 1206.',
    'Q1':  'DMP2045U SOT-23 P-channel, G-S-D.',
    'Q2':  'MMBT2222A in SOT-23 is B-E-C, NOT the TO-92 part E-B-C.',
    'Q3':  'MMBT2222A in SOT-23 is B-E-C.',
    'Q4':  'DMP2045U SOT-23 P-channel, G-S-D.',
    'Q5':  'DMG9926UDM SOT-26 dual N-channel, drains on pins 2/5. NOT '
           'interchangeable with SIL2300 (mirrored gates).',
    'U2':  'LM393 SOIC-8: pin 1 marker.',
    'U3':  'MCP73833 MSOP-10: pin 1 marker.',
    'U7':  'USBLC6-2SC6 SOT-23-6.', 'U8': 'USBLC6-2SC6 SOT-23-6.',
    'U9':  'S-8240ADQ SOT-23-6 cell protection.',
    'U10': 'PCA9955B HTSSOP-28 with exposed pad: pin 1 and pad wetting.',
    'U11': 'LM2775 WSON-8 2x2: pin 1 and exposed pad.',
    'U12': 'TPS259531 WSON-8 2x2 (DSG), same package as U11: pin 1 and '
           'exposed-pad wetting. The x1 SUFFIX IS NOT OPTIONAL - x0 latches '
           'instead of auto-retrying, x3 inverts the enable and turns pin 2 '
           'into an OVLO input, and x5 turns pin 6 into a discharge pin. '
           'Two of the three change what a pin does.',
    'U4':  'TLV75533P SOT-23-5 LDO: pin 1 marker. A 5-pin regulator fitted '
           'reversed puts VIN on the GND pin.',
    'J2':  'USB-C receptacle: mouth to the north board edge.',
    'J3':  'JST-PH cell connector: keying wall outward.',
    'J4':  'JST-PH rocker pigtail: keying wall outward.',
    'RT1': 'Charger thermistor, BACK side, must press the cell face.',
    'BZ1': 'Piezo, BACK side, vents south.',
}

# Requires an ORIENT entry for every populated U designator. placement_check.csv
# otherwise auto-adds a part only when its rotation is non-cardinal, so an IC at
# 0/90/180/270 deg reaches the checklist only by way of ORIENT.
def assert_every_ic_is_orientation_checked(populated_refs):
    missing = sorted((r for r in populated_refs
                      if re.match(r'^U\d+$', r) and r not in ORIENT),
                     key=refkey)
    if missing:
        raise SystemExit(
            'gen_production.py: %d populated IC(s) have no ORIENT entry and '
            'would be silently absent from the first-article optical '
            'checklist: %s.\nplacement_check.csv only auto-adds a part when '
            'its rotation is non-cardinal, so a 0/90/180/270 deg IC that is '
            'not named in ORIENT is never checked by anyone. Add it, with '
            'the pin-1 instruction an operator can act on.'
            % (len(missing), ', '.join(missing)))

# ---------------------------------------------------------------------------
# Eurocircuits generic part numbers.
#   GPR<package><value>[-<voltage>]              tolerance is fixed at 1%,
#                                                power implied by package
#   GPC<package><3-digit pF code>[-<V>][-<dielectric>]
# Value encoding puts the multiplier letter where the decimal point goes:
# 2K2 = 2.2k, 4K02 = 4.02k, 1M24 = 1.24M, 100R = 100 ohm.
MULT = (('M', 1e6), ('K', 1e3), ('R', 1.0))
SI = {'p': 1e-12, 'n': 1e-9, 'u': 1e-6, '': 1.0, 'k': 1e3, 'K': 1e3,
      'M': 1e6, 'm': 1e-3}


def _num(tok):
    """'4.02k' -> 4020.0 ; '100nF' -> 1e-7 ; '1.24M' -> 1.24e6."""
    m = re.fullmatch(r'([\d.]+)\s*([pnumkKMR]?)[FRr]?', tok)
    if not m:
        raise ValueError('cannot read value %r' % tok)
    return float(m.group(1)) * SI.get(m.group(2), 1.0)


def gpr(package, value_tok):
    """Eurocircuits generic resistor number, or raise."""
    ohms = _num(value_tok)
    for letter, scale in MULT:
        if ohms >= scale or letter == 'R':
            mant = ohms / scale
            break
    # 3 significant figures, multiplier letter in place of the decimal point
    s = ('%.10f' % mant).rstrip('0').rstrip('.')
    whole, _, frac = s.partition('.')
    code = whole + letter + frac if frac else whole + letter
    if letter == 'R' and not frac:
        code = whole + 'R'
    return 'GPR%s%s' % (package, code)


def gpc(package, value_tok, voltage, dielectric):
    """Eurocircuits generic capacitor number, or raise."""
    # Integer picofarads: 100nF/1e-12 is 99999.99999999999 in binary floating
    # point, so this rounds once and then stays in integers.
    pf = int(round(_num(value_tok) / 1e-12))
    exp = 0
    while pf >= 100 and pf % 10 == 0:
        pf //= 10
        exp += 1
    if not 10 <= pf <= 99:
        raise ValueError('%s: %s does not encode to two significant digits'
                         % (package, value_tok))
    return 'GPC%s%02d%d-%s-%s' % (package, pf, exp, voltage, dielectric)


DESCR_R = re.compile(
    r'^RES (?P<pkg>\d{4}) (?P<val>[\d.]+[kKMR]?) (?P<tol>[\d.]+%) '
    r'(?P<pwr>\S+) (?P<tech>.+)$')
DESCR_C = re.compile(
    r'^CAP (?P<pkg>\d{4}) (?P<val>[\d.]+[pnum]?F?) (?P<diel>[A-Z0-9]+) '
    r'(?P<v>\d+)V (?P<tol>[\d.]+%) MLCC$')


def ec_generic(ref, descr):
    """Descriptor string -> (EC part number, human characteristic).

    Raises on any descriptor it does not understand.
    """
    m = DESCR_R.match(descr)
    if m:
        return (gpr(m.group('pkg'), m.group('val')),
                '%s %s %s %s %s' % (m.group('pkg'), m.group('val'),
                                    m.group('tol'), m.group('pwr'),
                                    m.group('tech')))
    m = DESCR_C.match(descr)
    if m:
        return (gpc(m.group('pkg'), m.group('val'), m.group('v'),
                    m.group('diel')),
                '%s %s %s %sV %s MLCC' % (m.group('pkg'), m.group('val'),
                                          m.group('diel'), m.group('v'),
                                          m.group('tol')))
    raise ValueError('%s: no generic encoding for %r' % (ref, descr))


# ---------------------------------------------------------------------------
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
                           float(at.group(3) or 0) % 360,
                           lay.group(1) if lay else 'F.Cu')
    return out


def refkey(r):
    m = re.match(r'([A-Za-z]+)(\d+)', r)
    return (m.group(1), int(m.group(2))) if m else (r, 0)



# Required shape of a distributor part number, per distributor. A format check,
# not a lookup: it says the code is the right KIND of number, not that it names
# the right part.
DPN_SHAPE = {
    'Digi-Key':     (re.compile(r'-ND$'),
                     "Digi-Key order codes end in '-ND'. A bare numeric code "
                     "is the product-detail ID from the URL, not an orderable "
                     "part number."),
    'Eurocircuits': (re.compile(r'^GP[RC]'),
                     "Eurocircuits house codes start GPR (resistor) or GPC "
                     "(capacitor)."),
}


def assert_distributor_pn_format(rows):
    bad = []
    for r in sorted(rows, key=lambda r: refkey(r['ref'])):
        dist, dpn = r.get('dist'), r.get('dpn')
        if not dist or not dpn or dpn == 'TBD':
            continue
        rule = DPN_SHAPE.get(dist)
        if rule and not rule[0].search(dpn):
            bad.append((r['ref'], dist, dpn, rule[1]))
    if bad:
        for ref, dist, dpn, why in bad:
            print('FATAL: %s has distributor %s but part number %r. %s'
                  % (ref, dist, dpn, why), file=sys.stderr)
        sys.exit('refusing to write a technical-file BOM with %d '
                 'unorderable distributor part number(s)' % len(bad))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--allow-tbd', action='store_true',
                    help='emit a draft package with TBD distributor numbers '
                         '(still exits non-zero)')
    args = ap.parse_args()

    with open(os.path.join(HERE, 'qreg_components.json')) as f:
        data = json.load(f)
    sourcing = data.get('_SOURCING', {})
    generic = data.get('_GENERIC', {})
    blocked = data.get('_BLOCKED', {})
    comps = {k: v for k, v in data.items() if not k.startswith('_')}
    place = load_placements(os.path.join(HERE, 'qreg.kicad_pcb'))
    if not os.path.isdir(OUT):
        os.makedirs(OUT)

    fatal = []

    # Every board footprint is either populated (in the component table) or
    # explicitly not populated. Nothing may fall between.
    stray = sorted(r for r in place
                   if r not in comps and not NOT_POPULATED.match(r))
    if stray:
        fatal.append('board footprints with no component-table entry: %s' % stray)
    missing = sorted(set(comps) - set(place))
    if missing:
        fatal.append('components with no placement: %s' % missing)

    populated = {r: c for r, c in comps.items() if not NOT_POPULATED.match(r)}

    rows = []          # one per populated designator
    tbd = []
    for ref in sorted(populated, key=refkey):
        _, _, value, footprint, _lcsc = populated[ref]
        pkg = footprint.split(':')[-1]
        crit = CRITICAL.get(ref)

        if ref in blocked:
            # A declared blocker appears in both BOMs marked BLOCKED, and is
            # left out of the CPL.
            mpn = mfr = dist = dpn = 'BLOCKED'
            kind = 'BLOCKED'
            characteristic = ''
            crit = blocked[ref]
        elif ref in sourcing and (crit or ref not in generic):
            mpn, mfr, dist, dpn = (list(sourcing[ref]) + ['', '', '', ''])[:4]
            kind = 'MPN'
            characteristic = ''
            if not dpn:
                dpn = 'TBD'
                tbd.append(ref)
        elif crit:
            # A critical part never falls back to a generic.
            fatal.append('%s is circuit-critical (%s) but has no _SOURCING '
                         'entry' % (ref, crit.split('.')[0]))
            continue
        elif ref in generic:
            try:
                ecpn, characteristic = ec_generic(ref, generic[ref])
            except ValueError as e:
                fatal.append(str(e))
                continue
            mpn, mfr, dist, dpn, kind = ecpn, 'Eurocircuits', 'Eurocircuits', ecpn, 'GENERIC'
        elif ref in sourcing:
            mpn, mfr, dist, dpn = (list(sourcing[ref]) + ['', '', '', ''])[:4]
            kind = 'MPN'
            characteristic = ''
            if not dpn:
                dpn = 'TBD'
                tbd.append(ref)
        else:
            fatal.append('%s (%s, %s) has neither a _SOURCING entry nor a '
                         '_GENERIC descriptor' % (ref, value, pkg))
            continue

        if kind == 'MPN' and (not mpn or mpn == 'TBD'):
            tbd.append(ref)
            mpn = mpn or 'TBD'

        x, y, rot, layer = place[ref]
        rows.append(dict(ref=ref, value=value, pkg=pkg, kind=kind, mpn=mpn,
                         mfr=mfr, dist=dist, dpn=dpn, char=characteristic,
                         crit=crit or '', x=x, y=y, rot=rot,
                         side='Top' if layer == 'F.Cu' else 'Bottom'))

    if fatal:
        for f in fatal:
            print('FATAL: %s' % f, file=sys.stderr)
        sys.exit('refusing to write a package with %d unresolved item(s)'
                 % len(fatal))

    assert_distributor_pn_format(rows)

    # ---- assembly BOM: grouped by part number ----------------------------
    groups = {}
    for r in rows:
        groups.setdefault((r['kind'], r['mpn'], r['pkg']), []).append(r)

    def gkey(g):
        return refkey(sorted((r['ref'] for r in groups[g]), key=refkey)[0])

    with open(os.path.join(OUT, 'qreg_bom_assembly.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Quantity', 'Value', 'Package', 'Part',
                    'PartType', 'Characteristic', 'Side', 'Note'])
        for g in sorted(groups, key=gkey):
            rs = sorted(groups[g], key=lambda r: refkey(r['ref']))
            vals = []
            for r in rs:
                if r['value'] not in vals:
                    vals.append(r['value'])
            sides = sorted(set(r['side'] for r in rs))
            # The note is read at the line, so it carries the action and the
            # reason rather than a document reference. ORDER-REMARKS item 6 is
            # POST-ASSEMBLY CLEAN, item 11 is SW3 DO NOT POPULATE.
            note = ('DO NOT POPULATE ON THE LINE - FIT AFTER THE WASH. '
                    'Kailh datasheet forbids solvent cleaning; ORDER-REMARKS '
                    'items 6 and 11'
                    if g[0] == 'BLOCKED' else
                    'CIRCUIT-CRITICAL' if rs[0]['crit'] else '')
            w.writerow([','.join(r['ref'] for r in rs), len(rs),
                        '/'.join(vals), g[2], g[1], g[0],
                        rs[0]['char'], '/'.join(sides), note])

    # ---- distributor BOM: for the RoHS/REACH technical file ---------------
    with open(os.path.join(OUT, 'qreg_bom_distributor.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Quantity', 'Value', 'Package', 'MPN',
                    'Manufacturer', 'Distributor', 'DistributorPN', 'PartType',
                    'Characteristic', 'CriticalityReason'])
        for g in sorted(groups, key=gkey):
            rs = sorted(groups[g], key=lambda r: refkey(r['ref']))
            vals = []
            for r in rs:
                if r['value'] not in vals:
                    vals.append(r['value'])
            w.writerow([','.join(r['ref'] for r in rs), len(rs),
                        '/'.join(vals), g[2], rs[0]['mpn'], rs[0]['mfr'],
                        rs[0]['dist'], rs[0]['dpn'], g[0], rs[0]['char'],
                        rs[0]['crit']])

    # ---- CPL --------------------------------------------------------------
    # Gerber space: X as-is, Y negated (KiCad Y grows south, gerber Y grows
    # north). Absolute origin, no auxiliary origin is set on the board, so the
    # CPL and the gerbers share one frame. Board NW corner sits at (40, -40).
    # Rotation is the raw KiCad value: CCW-positive, IEC 61188-7, no delta.
    #
    # BLOCKED designators are omitted: the CPL tells a machine to place a part,
    # and the assembly BOM forbids these. The BOM keeps the row, marked.
    with open(os.path.join(OUT, 'qreg_cpl.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Mid X', 'Mid Y', 'Rotation', 'Layer'])
        for r in sorted(rows, key=lambda r: refkey(r['ref'])):
            if r['kind'] == 'BLOCKED':
                continue
            w.writerow([r['ref'], '%.4f' % r['x'], '%.4f' % -r['y'],
                        '%.4f' % r['rot'], r['side']])

    # ---- first-article placement checklist --------------------------------
    assert_every_ic_is_orientation_checked([r['ref'] for r in rows])
    with open(os.path.join(OUT, 'placement_check.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Value', 'Package', 'Rotation', 'Side',
                    'What to check'])
        for r in sorted(rows, key=lambda r: refkey(r['ref'])):
            note = ORIENT.get(r['ref'], '')
            if not note and r['rot'] % 90:
                note = 'NON-CARDINAL ROTATION - verify optically'
            if note:
                w.writerow([r['ref'], r['value'], r['pkg'],
                            '%g' % r['rot'], r['side'], note])

    noncardinal = [r['ref'] for r in rows if r['rot'] % 90]
    bottom = [r['ref'] for r in rows if r['side'] == 'Bottom']
    print('populated        %d designators, %d distinct part numbers'
          % (len(rows), len(groups)))
    print('  generic (GPR/GPC) %d designators, %d numbers'
          % (sum(1 for r in rows if r['kind'] == 'GENERIC'),
             sum(1 for g in groups if g[0] == 'GENERIC')))
    print('  MPN               %d designators, %d numbers'
          % (sum(1 for r in rows if r['kind'] == 'MPN'),
             sum(1 for g in groups if g[0] == 'MPN')))
    print('circuit-critical %d: %s'
          % (len(CRITICAL), ' '.join(sorted(CRITICAL, key=refkey))))
    print('non-cardinal     %s' % (noncardinal or 'none'))
    print('bottom side      %s' % (bottom or 'none'))
    print('not populated    %s'
          % ' '.join(sorted((r for r in place if NOT_POPULATED.match(r)),
                            key=refkey)))
    print('wrote qreg_bom_assembly.csv qreg_bom_distributor.csv qreg_cpl.csv '
          'placement_check.csv')

    if blocked:
        print('\n' + '=' * 70, file=sys.stderr)
        print('%d DESIGNATOR(S) BLOCKED - THIS PACKAGE IS NOT ORDERABLE FOR '
              'ASSEMBLY' % len(blocked), file=sys.stderr)
        print('=' * 70, file=sys.stderr)
        for ref in sorted(blocked, key=refkey):
            print('\n  %s: %s' % (ref, blocked[ref]), file=sys.stderr)

    if tbd:
        u = sorted(set(tbd), key=refkey)
        print('\nUNRESOLVED distributor part numbers (%d): %s'
              % (len(u), ' '.join(u)), file=sys.stderr)
        print('The distributor BOM is the RoHS/REACH evidence base '
              '(docs/EU-COMPLIANCE.md 3.3-3.4). A TBD line has no declaration '
              'behind it and cannot go in the technical file.', file=sys.stderr)
        sys.exit(0 if args.allow_tbd else 1)

    # Exit 2: complete for everything sourceable, with declared _BLOCKED gaps.
    if blocked:
        sys.exit(2)


if __name__ == '__main__':
    main()
