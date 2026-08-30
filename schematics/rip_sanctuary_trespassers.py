"""Rip up every net that trespasses in AnalogCore, ready for a fenced re-route.

Pass 2 of the routing pipeline. Pass 1 routes the whole board with the
sanctuary unfenced, since fencing it there starves the analogue front end of
the layers its own local nets need; this then rips out every net that crossed
the sanctuary, so pass 2 (export_qreg_dsn.py --fence-analog) has only those
nets left to redo and must route them around.

The whitelist that defines trespass is read out of qreg.kicad_dru rather than
restated, so the two cannot drift. Nothing here modifies the .dru or the
AnalogCore rule area.

SaveBoard clobbers qreg.kicad_pro's netclasses; run restore_qreg_pro.py after.

  rip_sanctuary_trespassers.py [--dry-run] [board.kicad_pcb]
"""
import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
DRU = os.path.join(HERE, 'qreg.kicad_dru')


def whitelist():
    """The AnalogCore whitelist, read out of the .dru so it cannot drift.

    Rule 1 enumerates the sanctuary nets as `A.NetName == '...'` terms; this
    parses that enumeration back out and returns it as one regex.
    """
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
    # (AnalogGuardF = +1.0 mm on F.Cu, AnalogGuardIn2 = +2.0 mm on In2.Cu), so
    # trespassers in the guard margin are ripped too. A via spans every layer
    # and so takes the largest standoff.
    def envelope(standoff_mm):
        box = area.BBox()
        b2 = pcbnew.BOX2I(box.GetOrigin(), box.GetSize())
        b2.Inflate(pcbnew.FromMM(standoff_mm))
        return b2
    env = {pcbnew.F_Cu: envelope(1.0), pcbnew.In1_Cu: envelope(0.0),
           pcbnew.In2_Cu: envelope(2.0), pcbnew.B_Cu: envelope(0.0)}
    via_env = envelope(2.0)

    tracks = list(bd.Tracks())                        # snapshot before Remove()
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
