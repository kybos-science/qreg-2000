"""Fail if anything but GND has copper on In1.Cu, the solid reference plane.

This exists because the equivalent .dru rule DOES NOT WORK - see
qreg.kicad_dru section 5 for the three forms tried and the evidence that all
three match nothing. A rule that silently matches nothing reads like
enforcement and is worse than no rule, so the enforcement lives here.

  audit_plane.py [board.kicad_pcb]      exit 1 if the plane is not solid
"""
import collections
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PLANE = pcbnew.In1_Cu


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'qreg.kicad_pcb')
    bd = pcbnew.LoadBoard(path)

    bad = collections.defaultdict(float)
    count = collections.Counter()
    for t in bd.Tracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            continue
        if t.GetLayer() != PLANE:
            continue
        n = t.GetNetname()
        if n == 'GND':
            continue
        bad[n] += pcbnew.ToMM(t.GetLength())
        count[n] += 1

    if not bad:
        print('In1.Cu is a SOLID GND reference: no foreign copper. PASS')
        return 0

    total = sum(bad.values())
    print('In1.Cu CARRIES %d SIGNAL SEGMENTS, %.1f mm, across %d nets - the '
          'reference plane is slotted:' % (sum(count.values()), total, len(bad)))
    for n, mm_ in sorted(bad.items(), key=lambda kv: -kv[1]):
        print('   %-12s %2d seg  %6.1f mm' % (n, count[n], mm_))
    print('FAIL')
    return 1


if __name__ == '__main__':
    sys.exit(main())
