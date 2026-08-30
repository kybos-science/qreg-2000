"""Generate the JLCPCB assembly package (BOM + CPL) from the ROUTED BOARD.

    python3 schematics/gen_jlcpcb_package.py

Why the board and not schematics/qreg_components.json: the two disagreed, and
the disagreement shipped. The board carried LCSC codes for five 0603 LEDs in
1206 lands, a 27 ohm part in R66's 47 ohm position, and a delisted code on all
thirteen 10k positions, while the component table said something else again.
The board is the thing that gets built, so the board is the source, and this
script then ASSERTS agreement with the component table rather than trusting
either (see check_against_component_table).

Outputs, into production/jlcpcb/:
    qreg_bom_jlcpcb.csv   Comment, Designator, Footprint, LCSC Part #
    qreg_cpl_jlcpcb.csv   Designator, Mid X, Mid Y, Layer, Rotation

Coordinates are board-relative: origin at the south-west corner of Edge.Cuts,
Y increasing north, which is what JLCPCB's placement importer expects. KiCad's
own Y increases south, so it is negated here rather than in a spreadsheet.

Exit codes: 0 complete; 2 one or more designators are CONSIGNED and carry no
LCSC code (the package is orderable, but those positions will not be placed);
1 something is genuinely undeclared.
"""
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PCB = os.path.join(HERE, 'qreg.kicad_pcb')
OUT = os.path.join(ROOT, 'production', 'jlcpcb')

# Board features that are not parts: test points, mounting holes, fiducials,
# the copper logo. Anything else without a part is an error, not an omission.
NOT_POPULATED = re.compile(r'^(TP\d+|H\d+|FID\d+|G\d+)$')

# Positions deliberately not placed by the assembler, with the reason. These
# are NOT failures: each is a decision recorded where it can be read.
CONSIGNED = {
    'SW3': ('Kailh Choc v1, CPG135001. Through-hole. LCSC lists it '
            '(C400229/30/31) at ZERO stock. splitkb.com (Netherlands) stocks '
            'it, EUR 0.82/1. Kailh publish a wave/dip profile (260 +/-5 C, '
            '<=5 s), so machine soldering is manufacturer-sanctioned - but '
            'their datasheet forbids solvent cleaning, so it goes on AFTER '
            'the wash whoever fits it. Three non-plated mounting holes.',
            'splitkb.com / Digi-Key: not carried'),
    'U9':  ('ABLIC S-8240ADQ-M6T1U cell protector, SOT-23-6. ABSENT from the '
            'JLCPCB assembly library - not out of stock, not carried. '
            'DO NOT SUBSTITUTE. The -DQ suffix is a FACTORY-PROGRAMMED '
            'threshold set (ABLIC Rev 3.3 Table 2): overcharge 4.280 V, '
            'overdischarge 2.800 V, discharge overcurrent 0.050 V, charge '
            'overcurrent -0.050 V, 0 V-battery-charge INHIBITED. R52 and Q5 '
            'are derived against those numbers. The library alternatives (DW01A and '
            'friends) have fixed thresholds, no charge-overcurrent detection '
            'at all, and typically ENABLE 0 V charging.',
            'Digi-Key 1662-S-8240ADQ-M6T1UCT-ND'),
    'BZ1': ('Same Sky (CUI) CPT-9019S-SMT-TR piezo, 9x9 mm SMD. Present at '
            'LCSC as C95163 but stock was 6. Land pattern is two 2.0 x 4.2 mm '
            'pads on an 8.0 mm centre pitch. Murata PKMCS0909E4000-R1 '
            '(C910763) matches on body size, 4 kHz and 65 dB and is a '
            'plausible drop-in - but its land pattern could NOT be verified '
            '(Murata, Mouser and Farnell all refused the datasheet to this '
            'environment). An unverified footprint is how you get boards back '
            'that do not work, so it is not adopted here.',
            'Digi-Key 102-3761-2-ND'),
}


def footprint_blocks(text):
    """Yield each top-level (footprint ...) block, brace-matched.

    Not a regex split: footprint bodies contain the same token sequences as
    their delimiters, and a split on '\\n\\t(footprint ' silently truncates a
    block whose body happens to contain one.
    """
    i = 0
    while True:
        i = text.find('\n\t(footprint ', i)
        if i < 0:
            return
        j, depth = i + 2, 0
        while True:
            c = text[j]
            if c == '"':
                j += 1
                while text[j] != '"' or text[j - 1] == '\\':
                    j += 1
            elif c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0:
                    break
            j += 1
        yield text[i:j + 1]
        i = j


def prop(block, name):
    m = re.search(r'\(property "%s" "([^"]*)"' % name, block)
    return m.group(1) if m else ''


def board_extent(text):
    """South-west corner and north edge of Edge.Cuts, for the CPL datum."""
    xs, ys = [], []
    for m in re.finditer(
            r'\(gr_(?:line|arc|rect)\b(.*?)\n\t\)', text, re.S):
        body = m.group(1)
        if '(layer "Edge.Cuts")' not in body:
            continue
        for p in re.finditer(r'\((?:start|end|mid) ([-\d.]+) ([-\d.]+)\)', body):
            xs.append(float(p.group(1)))
            ys.append(float(p.group(2)))
    if not xs:
        sys.exit('no Edge.Cuts geometry found - cannot establish a CPL datum')
    return min(xs), min(ys), max(xs), max(ys)


def collect():
    text = open(PCB, encoding='utf8').read()
    minx, miny, maxx, maxy = board_extent(text)
    parts, skipped, undeclared = [], [], []
    for blk in footprint_blocks(text):
        ref = prop(blk, 'Reference')
        if not ref:
            continue
        if NOT_POPULATED.match(ref):
            skipped.append(ref)
            continue
        at = re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', blk)
        lay = re.search(r'\n\t\t\(layer "([^"]+)"\)', blk)
        lcsc, mpn = prop(blk, 'LCSC'), prop(blk, 'MPN')
        if not lcsc and ref not in CONSIGNED:
            undeclared.append(ref)
        parts.append(dict(
            ref=ref, value=prop(blk, 'Value'),
            fp=re.search(r'\(footprint "([^"]*)"', blk).group(1),
            lcsc=lcsc, mpn=mpn,
            x=float(at.group(1)) - minx,
            y=maxy - float(at.group(2)),
            rot=float(at.group(3) or 0) % 360,
            layer='bottom' if (lay and lay.group(1) == 'B.Cu') else 'top'))
    return parts, skipped, undeclared, (maxx - minx, maxy - miny)


def check_against_component_table(parts):
    """Second, independent statement of the same intent.

    Compares the board's LCSC codes against schematics/qreg_components.json.
    This is deliberately an ASSERTION about specific values, not a diff that
    goes quiet when both sides drift together: a code missing from BOTH is
    still reported, because the board side is checked for emptiness on its own.
    """
    path = os.path.join(HERE, 'qreg_components.json')
    if not os.path.exists(path):
        return ['qreg_components.json absent - cross-check NOT performed']
    tbl = json.load(open(path))
    bad = []
    for p in parts:
        ent = tbl.get(p['ref'])
        if ent is None:
            continue           # board-only part (the eFuse block); not an error
        want = ent[4] if len(ent) > 4 else ''
        if want and p['lcsc'] and want != p['lcsc']:
            bad.append('%s: board %s != component table %s'
                       % (p['ref'], p['lcsc'], want))
        elif want and not p['lcsc']:
            bad.append('%s: board has no LCSC code but the table says %s'
                       % (p['ref'], want))
    return bad



# ---------------------------------------------------------------------------
# VALUE-AGAINST-PART. The gate that R66 needed and did not have.
#
# `just design-tests` simulates the VALUE read out of the netlist. When the
# value is right and the order code is wrong, every one of those tests is green
# and the board still comes back wrong. That happened here: R66's 47 ohm
# position carried C25190 (0603WAF270JT5E, 27 ohm), and all five 1206 LED lands
# carried 0603 parts. Nothing in the repo could see it.
#
# This walks the two facts that a part number can contradict - the electrical
# value, and the physical size - and asserts them against the catalogue text
# frozen in schematics/lcsc_verified.json.

_R_SUFFIX = {'': 1, 'k': 1e3, 'K': 1e3, 'M': 1e6, 'm': 1e6}
_C_SUFFIX = {'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'U': 1e-6}


def _value_ohms(v):
    m = re.fullmatch(r'([\d.]+)([kKM]?)', v.strip())
    return float(m.group(1)) * _R_SUFFIX[m.group(2)] if m else None


def _value_farads(v):
    m = re.match(r'([\d.]+)\s*([pnuU])F', v.strip())
    return float(m.group(1)) * _C_SUFFIX[m.group(2)] if m else None


def _desc_ohms(d):
    m = re.search(r'(?<![\w.])([\d.]+)\s*([kKMm]?)\u03a9', d)
    return float(m.group(1)) * _R_SUFFIX.get(m.group(2), 1) if m else None


def _desc_farads(d):
    m = re.match(r'\s*([\d.]+)\s*([pnuU\u00b5])F\b', d)
    if not m:
        return None
    s = m.group(2).replace('\u00b5', 'u')
    return float(m.group(1)) * _C_SUFFIX[s]


def _imperial(footprint):
    m = re.search(r'_(\d{4})_\d+Metric', footprint)
    return m.group(1) if m else None


def check_part_facts(parts):
    """Assert each placed part's catalogue entry against its value and land."""
    path = os.path.join(HERE, 'lcsc_verified.json')
    facts = json.load(open(path))
    bad, checked = [], 0
    for p in parts:
        if not p['lcsc']:
            continue
        f = facts.get(p['lcsc'])
        if f is None:
            bad.append('%s: %s is not in lcsc_verified.json - no catalogue '
                       'fact was ever recorded for it' % (p['ref'], p['lcsc']))
            continue
        desc = f['description']

        # size: a 0603 part in a 1206 land cannot bridge the gap
        want = _imperial(p['fp'])
        if want and f['package'] and re.fullmatch(r'\d{4}', f['package']):
            checked += 1
            if want != f['package']:
                bad.append('%s: land is %s but %s (%s) is a %s part'
                           % (p['ref'], want, p['lcsc'], f['mfr'], f['package']))

        # electrical value
        if p['ref'].startswith('R') and not p['ref'].startswith('RT'):
            want_o, got_o = _value_ohms(p['value']), _desc_ohms(desc)
            if want_o is not None and got_o is not None:
                checked += 1
                if abs(got_o - want_o) > 0.01 * want_o:
                    bad.append('%s: value %s but %s (%s) is %g ohm'
                               % (p['ref'], p['value'], p['lcsc'], f['mfr'], got_o))
        elif p['ref'].startswith('C'):
            want_f, got_f = _value_farads(p['value']), _desc_farads(desc)
            if want_f is not None and got_f is not None:
                checked += 1
                if abs(got_f - want_f) > 0.01 * want_f:
                    bad.append('%s: value %s but %s (%s) is %gF'
                               % (p['ref'], p['value'], p['lcsc'], f['mfr'], got_f))
    return bad, checked


def main():
    parts, skipped, undeclared, (bw, bh) = collect()
    os.makedirs(OUT, exist_ok=True)

    if undeclared:
        sys.exit('UNDECLARED: %s carry no LCSC code and are not listed as '
                 'CONSIGNED. Every position must be either sourced or '
                 'deliberately not sourced.' % ', '.join(sorted(undeclared)))

    # Geometry assertion: a placement outside the outline is a datum error, and
    # a datum error looks exactly like a correct file until the boards arrive.
    for p in parts:
        if not (-0.5 <= p['x'] <= bw + 0.5 and -0.5 <= p['y'] <= bh + 0.5):
            sys.exit('%s at (%.3f, %.3f) is outside the %.2f x %.2f board - '
                     'the CPL datum is wrong' % (p['ref'], p['x'], p['y'], bw, bh))

    placed = [p for p in parts if p['lcsc']]
    with open(os.path.join(OUT, 'qreg_bom_jlcpcb.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #', 'MPN'])
        by = {}
        for p in placed:
            by.setdefault((p['value'], p['fp'].split(':')[-1], p['lcsc'],
                           p['mpn']), []).append(p['ref'])
        for (val, fp, lcsc, mpn), refs in sorted(by.items(), key=lambda k: k[0][2]):
            w.writerow([val, ','.join(sorted(refs)), fp, lcsc, mpn])

    with open(os.path.join(OUT, 'qreg_cpl_jlcpcb.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        for p in sorted(placed, key=lambda z: z['ref']):
            w.writerow([p['ref'], '%.4f' % p['x'], '%.4f' % p['y'],
                        p['layer'], '%.4f' % p['rot']])

    with open(os.path.join(OUT, 'CONSIGNED.md'), 'w') as f:
        f.write('# Positions JLCPCB will not place\n\n')
        f.write('Generated by `schematics/gen_jlcpcb_package.py`. These are '
                'decisions, not gaps.\n\n')
        f.write('> **THIS PACKAGE DOES NOT PRODUCE A FINISHED BOARD.**\n'
                '> JLCPCB cannot fit these three from its own library. Unless '
                'they are consigned\n> to JLCPCB, or the job is placed with an '
                'assembler that sources by manufacturer\n> part number, the '
                'boards arrive with three positions empty and someone has to\n'
                '> solder them. See docs/MANUFACTURING-OPTIONS.md section B.\n\n')
        for ref in sorted(CONSIGNED):
            mpn = next((p['mpn'] for p in parts if p['ref'] == ref), '')
            why, where = CONSIGNED[ref]
            f.write('## `%s` - %s\n\n%s\n\n**Where to buy:** %s\n\n'
                    % (ref, mpn or '(no MPN)', why, where))

    facts_bad, facts_n = check_part_facts(parts)
    drift = check_against_component_table(parts)
    print('board            %.2f x %.2f mm' % (bw, bh))
    print('placed positions %d  (BOM lines %d, unique LCSC codes %d)'
          % (len(placed), len(by), len({p['lcsc'] for p in placed})))
    print('consigned        %d  %s' % (len(CONSIGNED), ', '.join(sorted(CONSIGNED))))
    print('not populated    %d  (test points, mounting holes, fiducials, logo)'
          % len(skipped))
    print('total footprints %d' % (len(parts) + len(skipped)))
    if facts_bad:
        print('\nVALUE-AGAINST-PART - %d disagreement(s):' % len(facts_bad))
        for b in facts_bad:
            print('  ' + b)
    else:
        print('value-vs-part    %d assertions, all hold '
              '(size and R/C value against the frozen catalogue text)' % facts_n)
    if drift:
        print('\nCROSS-CHECK AGAINST qreg_components.json - %d disagreement(s):'
              % len(drift))
        for d in drift:
            print('  ' + d)
    else:
        print('cross-check      board and qreg_components.json agree')
    print('\nwritten to production/jlcpcb/')
    if facts_bad or drift:
        return 1
    return 2 if CONSIGNED else 0


if __name__ == '__main__':
    sys.exit(main())
