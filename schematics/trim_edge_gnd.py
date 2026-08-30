"""Delete redundant GND stubs that sit inside the board-edge keepout.

Freerouting connects U1's GND castellations with short tracks along the
chamfer. Those pads deliberately overhang the outline (qreg.kicad_dru 2b), so
any track reaching them is inside the 0.50 mm copper-to-edge keepout and DRC
reports it - 15 more copper_edge_clearance errors that look exactly like the
15 documented ones and bury them.

The stubs are redundant: the F.Cu pour is on GND with ZONE_CONNECTION_FULL and
overlaps the inner part of every one of those pads, so deleting the track
changes no connectivity. Connectivity is re-checked by DRC afterwards, which
is the point - if a deletion did matter, it comes back as an unconnected item.

SaveBoard clobbers qreg.kicad_pro's netclasses; run restore_qreg_pro.py after.

  trim_edge_gnd.py [--dry-run] [board.kicad_pcb]
"""
import math
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
LIMIT_MM = 0.50


def main():
    args = list(sys.argv[1:])
    dry = '--dry-run' in args
    args = [a for a in args if a != '--dry-run']
    path = args[0] if args else os.path.join(HERE, 'qreg.kicad_pcb')

    bd = pcbnew.LoadBoard(path)
    edges = [(d.GetStart(), d.GetEnd()) for d in bd.GetDrawings()
             if d.GetLayer() == pcbnew.Edge_Cuts]

    def d_edge(p):
        best = None
        for a, b in edges:
            dx, dy = b.x - a.x, b.y - a.y
            L = float(dx * dx + dy * dy)
            t = 0.0 if L == 0 else max(0.0, min(1.0,
                ((p.x - a.x) * dx + (p.y - a.y) * dy) / L))
            d = math.hypot(p.x - (a.x + t * dx), p.y - (a.y + t * dy))
            best = d if best is None else min(best, d)
        return pcbnew.ToMM(best)

    tracks = list(bd.Tracks())                       # snapshot before Remove()
    doomed = []
    for t in tracks:
        if t.Type() == pcbnew.PCB_VIA_T or t.GetNetname() != 'GND':
            continue
        half = pcbnew.ToMM(t.GetWidth()) / 2.0
        if min(d_edge(t.GetStart()), d_edge(t.GetEnd())) - half < LIMIT_MM:
            doomed.append(t)

    print('GND stubs inside the %.2f mm edge keepout: %d' % (LIMIT_MM, len(doomed)))
    if not dry:
        for t in doomed:
            bd.Remove(t)
        pcbnew.ZONE_FILLER(bd).Fill(bd.Zones())
        pcbnew.SaveBoard(path, bd)
        print('saved %s' % path)
        print('NOW RUN restore_qreg_pro.py, then DRC to confirm nothing came '
              'loose.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
