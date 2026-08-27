"""Tests for the Eurocircuits generic-part-number encoders.

These exist because a wrong GPR/GPC number is the quietest possible fault in
the fab package: it is a syntactically valid part number for a *different*
component, so it passes every downstream check and arrives as the wrong part
on the board. The encoders are therefore tested against hand-worked values
from Eurocircuits' own "Understanding Generic Part Numbers" guideline, and
against inputs they must REFUSE.

    python3 schematics/test_gen_production.py     # exits non-zero on failure
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_production as g

# GPR<package><value>: multiplier letter replaces the decimal point,
# tolerance fixed at 1%, power implied by the package.
RESISTORS = [
    ('0603', '47',     'GPR060347R'),
    ('0603', '100',    'GPR0603100R'),
    ('0603', '249',    'GPR0603249R'),    # E96, confirm it is stocked
    ('0603', '330',    'GPR0603330R'),
    ('0603', '470',    'GPR0603470R'),
    ('0603', '1k',     'GPR06031K'),
    ('0603', '2.2k',   'GPR06032K2'),
    ('0603', '3.0k',   'GPR06033K'),      # trailing zero must not survive
    ('0603', '4.02k',  'GPR06034K02'),    # E96, confirm it is stocked
    ('0603', '5.1k',   'GPR06035K1'),
    ('0603', '10k',    'GPR060310K'),
    ('0603', '100k',   'GPR0603100K'),
    ('0603', '150k',   'GPR0603150K'),
    ('0603', '1M',     'GPR06031M'),
    ('0603', '1.24M',  'GPR06031M24'),    # bias resistor - MPN'd, encoder still checked
]

# GPC<package><3-digit pF code>-<voltage>-<dielectric>
CAPACITORS = [
    ('0603', '22pF',  '50', 'C0G', 'GPC0603220-50-C0G'),
    ('0603', '68pF',  '50', 'C0G', 'GPC0603680-50-C0G'),
    ('0603', '10nF',  '50', 'X7R', 'GPC0603103-50-X7R'),
    # 100nF is the binary-floating-point trap: 1e-7/1e-12 is 99999.99999999999
    ('0603', '100nF', '50', 'X7R', 'GPC0603104-50-X7R'),
    ('0603', '1uF',   '25', 'X7R', 'GPC0603105-25-X7R'),
    ('0805', '10uF',  '25', 'X5R', 'GPC0805106-25-X5R'),
    ('1206', '4.7uF', '50', 'X7R', 'GPC1206475-50-X7R'),
]

# Descriptors the parser MUST refuse. A parser that quietly returns something
# for these is the whole failure mode: an unspecified part with a part number.
MUST_REJECT = [
    'RES 0603 banana 1% 100mW thick-film',   # unreadable value
    'CAP 0603 100nF 50V MLCC',               # no dielectric stated
    'CAP 0603 100nF X7R 10% MLCC',           # no voltage stated
    'FERRITE-BEAD 0805 600R@100MHz 1.5A',    # no generic range for ferrites
    'RES 0603 10k 1%',                       # truncated
    'INDUCTOR 0805 4.7uH 20%',               # not a class we encode
]


def main():
    fails = []
    for pkg, val, want in RESISTORS:
        got = g.gpr(pkg, val)
        if got != want:
            fails.append('gpr(%s, %s) = %s, want %s' % (pkg, val, got, want))
    for pkg, val, v, diel, want in CAPACITORS:
        got = g.gpc(pkg, val, v, diel)
        if got != want:
            fails.append('gpc(%s, %s, %s, %s) = %s, want %s'
                         % (pkg, val, v, diel, got, want))
    for descr in MUST_REJECT:
        try:
            got = g.ec_generic('X1', descr)
        except ValueError:
            continue
        fails.append('ec_generic accepted %r -> %s' % (descr, got[0]))

    n = len(RESISTORS) + len(CAPACITORS) + len(MUST_REJECT)
    for f in fails:
        print('FAIL: %s' % f)
    print('%d/%d checks passed' % (n - len(fails), n))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
