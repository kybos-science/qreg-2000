"""Rip up every net that trespasses in AnalogCore, ready for a fenced re-route.

PASS 2 of the routing pipeline. Pass 1 gives the router the whole board with
the sanctuary UNFENCED, because fencing it on the first pass starves the
analogue front end of the layers its own local nets need and it comes back
unfinished. The cost is that nothing stops a long haul taking the short
diagonal across the front end, and something always does - PUMP_A and +3V3 on
the current route, PUMP_A/PUMP_B/PIEZO_B on the one before.

So: find them, rip out those nets ENTIRELY, and hand the board back to the
router with the sanctuary fenced on all three routable layers
(export_qreg_dsn.py --fence-analog). Everything else is already wiring in the
DSN, so the router has only the ripped nets to redo and must now go around.

This does NOT touch qreg.kicad_dru or the AnalogCore rule area. The whitelist
is the definition of trespass, not a knob - it is read here so the two can
never drift.

  rip_sanctuary_trespassers.py [--dry-run] [board.kicad_pcb]

LAW 1: snapshot list(board.Tracks()) BEFORE any Remove().
"""
import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
DRU = os.path.join(HERE, 'qreg.kicad_dru')


def whitelist():
    """The AnalogCore whitelist, read out of the .dru so it cannot drift."""
    text = open(DRU).read()
    m = re.search(r"intersectsArea\('AnalogCore'\) && !A\.NetName\.matches\("
                  r"'([^']+)'\)", text)
    if not m:
        raise SystemExit('could not read the AnalogCore whitelist from qreg.kicad_dru')
    return re.compile('^(%s)$' % m.group(1).replace('\\\\', '\\'))


def main():
    args = [a for a in sys.argv[1:] if a != '--dry-run']
    dry = '--dry-run' in sys.argv[1:]
    path = args[0] if args else os.path.join(HERE, 'qreg.kicad_pcb')

    allow = whitelist()
    bd = pcbnew.LoadBoard(path)

    area = None
    for z in bd.Zones():
        if z.GetIsRuleArea() and z.GetZoneName() == 'AnalogCore':
            area = z.Outline()
    if area is None:
        raise SystemExit('AnalogCore rule area is not on the board')

    tracks = list(bd.Tracks())                        # law 1
    guilty = set()
    for t in tracks:
        net = t.GetNetname()
        if allow.match(net):
            continue
        for p in (t.GetPosition(), t.GetEnd()):
            if area.Collide(pcbnew.VECTOR2I(p.x, p.y)):
                guilty.add(net)
                break

    if not guilty:
        print('no trespassers: AnalogCore is clean, pass 2 not needed')
        return 0

    doomed = [t for t in tracks if t.GetNetname() in guilty]
    print('trespassing nets: %s' % ', '.join(sorted(guilty)))
    print('ripping %d segments/vias across %d nets' % (len(doomed), len(guilty)))
    if not dry:
        for t in doomed:
            bd.Remove(t)
        pcbnew.ZONE_FILLER(bd).Fill(bd.Zones())
        pcbnew.SaveBoard(path, bd)
        print('saved %s' % path)
        print('NEXT: restore_qreg_pro.py, then '
              'export_qreg_dsn.py --fence-analog, then route.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
