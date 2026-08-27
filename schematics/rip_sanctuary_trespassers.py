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
    """The AnalogCore whitelist, read out of the .dru so it cannot drift.

    Since 2026-08-28 the rule enumerates the sanctuary nets with `==` terms
    (there is no .matches() in the DRC expression language - it silently
    matched nothing AND killed every rule after it), so this parses the
    enumeration back out of rule 1."""
    text = open(DRU).read()
    m = re.search(r'\(rule "analog-core-no-hostile-copper".*?'
                  r'\(condition "([^"]+)"\)', text, re.S)
    names = re.findall(r"A\.NetName == '([^']+)'", m.group(1)) if m else []
    if not names:
        raise SystemExit('could not read the AnalogCore whitelist from qreg.kicad_dru')
    return re.compile('^(%s)$' % '|'.join(re.escape(n) for n in names))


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

    # Per-layer standoffs, mirroring the guard rule areas the .dru enforces
    # (AnalogGuardF = +1.0 mm on F.Cu, AnalogGuardIn2 = +2.0 mm on In2.Cu).
    # Ripping only to the bare rect would leave guard-margin trespassers in
    # place, pass 2 would not re-route them, and DRC would stay red after the
    # pipeline claimed success. A via spans every layer, so it takes the
    # largest standoff.
    def envelope(standoff_mm):
        box = area.BBox()
        b2 = pcbnew.BOX2I(box.GetOrigin(), box.GetSize())
        b2.Inflate(pcbnew.FromMM(standoff_mm))
        return b2
    env = {pcbnew.F_Cu: envelope(1.0), pcbnew.In1_Cu: envelope(0.0),
           pcbnew.In2_Cu: envelope(2.0), pcbnew.B_Cu: envelope(0.0)}
    via_env = envelope(2.0)

    tracks = list(bd.Tracks())                        # law 1
    guilty = set()
    for t in tracks:
        net = t.GetNetname()
        if allow.match(net):
            continue
        box = via_env if t.Type() == pcbnew.PCB_VIA_T else \
            env.get(t.GetLayer())
        if box is None:
            continue
        for p in (t.GetPosition(), t.GetEnd()):
            if box.Contains(p):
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
