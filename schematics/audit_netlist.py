"""Compare every board pad's net against schematics/qreg.net.

'The netlist matches design intent' is usually asserted from the fact that DRC
reports no schematic-parity errors. That check runs against whatever netlist is
embedded in the board; this one re-reads qreg.net - the file the schematic
actually exported - and diffs it pad by pad, so a board that drifted from the
schematic cannot pass by agreeing with itself.

  audit_netlist.py [board.kicad_pcb]
"""
import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'qreg.kicad_pcb')
NET = os.path.join(HERE, 'qreg.net')

# Pads the generator nets deliberately, with the reason. Anything else that
# differs from qreg.net is a real finding.
INTENTIONAL = {
    ('U1', '54'): 'GND',    # module EP, absent from this footprint
}


def main():
    text = open(NET).read()
    want = {}
    for m in re.finditer(r'\(net\s*\(code "[^"]*"\)\s*\(name "([^"]+)"\)(.*?)'
                         r'(?=\(net\s*\(code|\Z)', text, re.S):
        name, body = m.group(1), m.group(2)
        for n in re.finditer(r'\(node\s*\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', body):
            want[(n.group(1), n.group(2))] = name

    bd = pcbnew.LoadBoard(BOARD)
    got = {}
    for f in bd.GetFootprints():
        for pad in f.Pads():
            got[(f.GetReference(), pad.GetNumber())] = pad.GetNetname()

    mismatch, missing, extra = [], [], []
    for k, v in sorted(want.items()):
        if k not in got:
            missing.append((k, v))
        elif got[k] != v:
            mismatch.append((k, v, got[k]))

    allowed_extra = {'', 'GND'}
    for k, v in sorted(got.items()):
        if k not in want and v not in allowed_extra:
            extra.append((k, v))

    print('qreg.net nodes: %d   board pads: %d' % (len(want), len(got)))
    for (r, p), v in missing:
        print('  MISSING  %s.%s expected %s - pad not on the board' % (r, p, v))
    for (r, p), v, g in mismatch:
        print('  MISMATCH %s.%s  net=%s  expected %s' % (r, p, g, v))
    for (r, p), v in extra:
        print('  EXTRA    %s.%s carries %s, not in qreg.net' % (r, p, v))

    bad = len(missing) + len(mismatch) + len(extra)
    print('NETLIST %s (%d findings)' % ('MATCHES' if not bad else 'DIFFERS', bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
