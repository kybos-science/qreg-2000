"""Generate the Eurocircuits rev B fabrication + assembly package into production/.

Supersedes the rev A JLCPCB generator. The two are not variants of each other:
JLCPCB's placement datum is defined per LCSC part number (the part's orientation
on its own tape/reel), so rev A carried a table of per-footprint rotation deltas
and a "check it in the preview" ritual. Eurocircuits states it follows
IEC 61188-7 (zero-point at the component centroid, pin 1 convention fixed,
positive rotation counter-clockwise), which is the same convention KiCad writes.
**Therefore this generator applies NO rotation delta.** Porting rev A's deltas to
a Eurocircuits CPL would rotate 11 parts wrongly. The deltas are deleted, not
disabled, so they cannot be revived by accident.

Inputs (all committed):
  schematics/qreg_components.json   ref -> [lib, symbol, value, footprint, LCSC]
                                    + _SOURCING (MPN/Mfr/Distributor/DistPN)
                                    + _GENERIC  (characteristic descriptors)
  schematics/qreg.kicad_pcb         placements (the routed board is TRUTH)

Outputs (production/):
  qreg_bom_assembly.csv     what to populate: designator, value, package, part
  qreg_bom_distributor.csv  MPN / Manufacturer / Distributor / DistributorPN,
                            for the RoHS + REACH technical file (EU-COMPLIANCE
                            3.3-3.4: LCSC generics do not carry declarations)
  qreg_cpl.csv              Designator, Mid X, Mid Y, Rotation, Layer
  placement_check.csv       the polarity/orientation first-article checklist

TWO BOMs, ONE PART LIST. Both are emitted from the same walk of the same
component table; a part cannot appear in one and not the other. The assembly
BOM names Eurocircuits GPR/GPC generics wherever the circuit does not care
which brand of passive it gets, because those are free. The distributor BOM
resolves every line to something a distributor can quote and issue a REACH/RoHS
declaration against.

CRITICAL PARTS ARE NOT GENERIC. Four classes are pulled back out of the generic
range by CRITICAL below, each with the electrical reason it cannot be a
"0603 100nF, any brand" line. Silently letting one of these become a generic is
the failure this file is written to prevent.

FAILS LOUDLY. Every way this generator can produce a package that looks complete
and is not -- an unplaced part, an unsourced part, a descriptor it cannot parse,
a blank DistributorPN -- exits non-zero with the offending refs named. Pass
--allow-tbd to emit a draft with TBD markers; the exit status still reports it.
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
# the same package and value. Each entry is the electrical reason, and each
# reason is why a substitution would not be caught by any test we run.
CRITICAL = {
    # THE BIAS IS 19.87 V, NOT 17.7. 17.7 was rev A's TPS61040 BOOST rail;
    # that circuit (U5, L1, D4, R28-R30, C18) was deleted on 2026-08-27 and
    # replaced by the 7-stage Dickson charge pump, whose rail settles at
    # 19.87 V - open-circuit 8 x (3.3 - 0.5) = 22.4 V less 159k of Dickson
    # output impedance, solved against the zener at 10 V (gen_qreg_sch.py,
    # the R2 comment). Every rev B document says 19.87: README.md, BRING-UP
    # 5.6 ("Expect 19.87 V, not 18 V"), VALIDATION, EU-COMPLIANCE 1.
    # These three strings said 17.7 until 2026-08-29 and went out in the
    # DISTRIBUTOR BOM - the RoHS/REACH technical-file BOM, whose whole point
    # is that every line has a declaration behind it - so the order package
    # understated the bias of the very argument it was making, by 2.2 V.
    # The part choice does not move: 50 V was right at 17.7 and is righter
    # at 19.87. C1 sits across +18V/GND and C19/C23 across +HV_RAW/GND, with
    # only R1's 1k at ~8 uA between them, so all three see the full rail.
    'C1':  'HV rail decoupling at ~19.87 V bias. A 25 V X5R loses roughly half '
           'its capacitance at this bias; the dielectric and voltage rating are '
           'the part, not a preference.',
    'C19': 'HV rail decoupling at ~19.87 V bias. Same reason as C1.',
    'C23': 'HV rail 100nF at ~19.87 V bias. 50 V X7R required.',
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

# Orientation-critical parts. Eurocircuits runs a DFM check and follows
# IEC 61188-7, but no convention protects against a part whose own datasheet
# pin-1 differs from the footprint, and nothing at all protects U1's 315 deg.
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
    'D6':  '1N4148W multiplier diode: cathode toward the next stage.',
    'D7':  '1N4148W multiplier diode.', 'D8': '1N4148W multiplier diode.',
    'D9':  '1N4148W multiplier diode.', 'D10': '1N4148W multiplier diode.',
    'D11': '1N4148W multiplier diode.', 'D12': '1N4148W multiplier diode.',
    'D13': '1N4148W multiplier diode.',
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
    # U4 was ABSENT from this table until 2026-08-29 - the only populated IC
    # with no entry, and therefore the only one missing from the first-article
    # optical checklist. It sits at 0 deg, so the rotation fallback below never
    # picked it up. assert_every_ic_is_orientation_checked() now makes that
    # class of omission impossible; this note is what the operator reads.
    'U4':  'TLV75533P SOT-23-5 LDO: pin 1 marker. A 5-pin regulator fitted '
           'reversed puts VIN on the GND pin.',
    'J2':  'USB-C receptacle: mouth to the north board edge.',
    'J3':  'JST-PH cell connector: keying wall outward.',
    'J4':  'JST-PH rocker pigtail: keying wall outward.',
    'RT1': 'Charger thermistor, BACK side, must press the cell face.',
    'BZ1': 'Piezo, BACK side, vents south.',
}

# EVERY POPULATED IC MUST BE IN THAT TABLE, and this is what makes it so.
#
# placement_check.csv is described in production/README.md 1 as "the
# first-article optical checklist", and it is written from ORIENT plus one
# fallback: a part is auto-added only when `rotation % 90 != 0`. That fallback
# catches U1's 315 deg and nothing else, so an IC sitting at a cardinal angle
# appears in the checklist ONLY if a human remembered to type it in here.
#
# One did not. U4 - TLV75533PDBVR, the 3.3 V LDO, SOT-23-5, 0 deg - was the
# only populated IC absent from the checklist, for as long as the checklist
# has existed. Every other U had an entry; U4 had none, and nothing noticed,
# because the table is hand-maintained and hand-maintained tables are checked
# by whoever is looking.
#
# So it is not hand-checked any more. An IC has a pin 1 by construction, so
# "every populated U is orientation-critical" is a rule and not a judgement,
# and it can be asserted. This refuses rather than warns: a first-article
# checklist that silently omits a part is worse than no checklist, because the
# operator reads it as complete.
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
    # Integer picofarads: 100nF is 1e-7/1e-12 = 99999.99999999999 in binary
    # floating point, and a `% 10 == 0` test on that silently produces the
    # wrong code. Round once, then stay in integers.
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

    Raises on anything it does not understand. A descriptor that silently
    fell through to 'no generic' would put an unspecified part on the board.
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



# THE DISTRIBUTOR PART NUMBER MUST LOOK LIKE THE DISTRIBUTOR IT NAMES.
#
# qreg_bom_distributor.csv is the RoHS/REACH technical-file BOM: its whole
# purpose is that every line has a declaration behind it, and a declaration
# needs an order code somebody can actually order against.
#
# D3 and D14 carried "1157670" against distributor "Digi-Key" for as long as
# the file has existed. That is not an orderable Digi-Key part number - it is
# Digi-Key's internal PRODUCT-DETAIL ID, the trailing digits of the
# /products/detail/ URL. You cannot put it in a cart or on a purchase order.
# It was the ONLY row of 53 whose code did not match its distributor's format,
# and nothing looked, because nothing had ever been asked to.
#
# So the shape is asserted per distributor. This is deliberately a FORMAT
# check and not a lookup: it cannot tell you the number is for the right part,
# only that it is the right KIND of number - which is exactly the failure that
# happened, and is the part that can be checked offline.
DPN_SHAPE = {
    # Digi-Key order codes end -ND (CT/TR/DKR variants included). A bare run
    # of digits is the product-detail ID and is rejected by name.
    'Digi-Key':     (re.compile(r'-ND$'),
                     "Digi-Key order codes end in '-ND'. A bare numeric code "
                     "is the product-detail ID from the URL, not an orderable "
                     "part number."),
    # Eurocircuits generics are their own house codes, GPR/GPC.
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
            # A declared blocker: a part this package CANNOT source, with the
            # reason written down. It still appears in both BOMs, marked, so
            # nobody discovers it missing at the assembler.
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
            # Critical part with no sourcing entry: this is the failure the
            # CRITICAL table exists to make loud. Do NOT fall back to generic.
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
            # The assembly BOM is the file an operator reads at the line, so
            # the note has to carry the ACTION and the WHY, not a pointer to a
            # document they do not have open. SW3's whole hazard is that the
            # reason is a process-order one: fit it before the wash and the
            # switch is ruined in a way no electrical test detects.
            note = ('DO NOT POPULATE ON THE LINE - FIT AFTER THE WASH. '
                    # ITEM 6, NOT ITEM 5. The wash was item 5 until fa32638
                    # inserted "THE CHAMFERED OUTLINE IS INTENTIONAL" ahead of
                    # it and pushed it to 6; production/README.md was updated
                    # and this generator was not, so the two files that are
                    # actually UPLOADED pointed the assembler at the wrong
                    # remark while the prose beside them was right. Item 5 is
                    # the outline; item 6 is POST-ASSEMBLY CLEAN; item 11 is
                    # SW3 DO NOT POPULATE. Corrected 2026-08-29.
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
    # Rotation is the raw KiCad value: CCW-positive, IEC 61188-7, NO delta.
    #
    # BLOCKED designators are NOT in the CPL. Until 2026-08-29 they were, and
    # the package contradicted itself: qreg_cpl.csv carried a normal placement
    # row for SW3 while qreg_bom_assembly.csv carried "BLOCKED - DO NOT
    # POPULATE" for the same part. Both files are uploaded, so the operator
    # got one instruction from each and had to guess.
    # The CPL is an instruction to a machine: "place this part, here". A part
    # the BOM forbids has no business in it. The BOM still carries the row,
    # marked, so nobody discovers the position empty at the assembler - that
    # is what the BOM row is FOR, and it is why the two files differ here on
    # purpose rather than by accident.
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

    # Exit 2, distinct from the exit 1 above: the package is complete for
    # everything that CAN be sourced, and the gaps are named with reasons.
    # An undeclared gap must never be able to reach this exit code.
    if blocked:
        sys.exit(2)


if __name__ == '__main__':
    main()
