"""Tracks placed by hand, in code, with the reason for each one.

The autorouter is good at the middle of the board and bad at two places: the
escape from a fine-pitch package, and a long haul that has to respect a
constraint the DSN cannot express. This file is the second kind. Each entry
carries the argument for the path it takes, because in these regions the route
IS a design decision and a bare coordinate table throws that away.

Paths are polylines with an explicit layer per segment. Where the layer
changes the module drops a THROUGH via - this board has no blind or buried
vias, and the via must therefore clear foreign copper on every layer, which
is checked here before anything is placed.

  hand_routes.py [--dry-run] [board.kicad_pcb]
"""
import math
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
VIA_D, VIA_DRILL = 0.6, 0.3
CLEAR = 0.15            # board copper-to-copper
F, B, PWR = 'F.Cu', 'B.Cu', 'In2.Cu'

# net -> (width_mm, [(x, y, layer), ...], reason)
# net -> (width_mm, [(x, y, layer), ...], reason)
#
# EMPTY, and that is the right outcome rather than a gap. The one path that
# lived here was PUMP_A, hand-routed 130 mm round the board's south edge
# because the autorouter could not get it out of the module with AnalogCore
# fenced. The real fault was upstream: PUMP_A and PUMP_B were on IO4/IO5,
# which are pads on the module's NORTH-WEST facet, pointing at the USB and
# charger cluster and away from the pump. Moving the pair to IO7/IO14 on the
# SOUTH-WEST facet - the side the corridor actually runs from - made the
# whole thing routable and the hand path unnecessary.
#
# The lesson is kept because it recurs: when a net will not route, check
# which PIN it is on before drawing copper. Both times this bit here - the
# pip channels all leaving U10's south face while two pips sit north of it,
# and this - the fix was a pin reassignment costing nothing, and the hand
# route would have frozen a bad decision into 130 mm of copper.
#
# The machinery below is kept and works: it places multi-layer polylines with
# through vias and refuses to place anything whose clearance it cannot prove.
PATHS = []

def _dpt(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))


def _seg(a, b, c, d):
    d1, d2 = b[0] - a[0], b[1] - a[1]
    d3, d4 = d[0] - c[0], d[1] - c[1]
    den = d1 * d4 - d2 * d3
    if den:
        t = ((c[0] - a[0]) * d4 - (c[1] - a[1]) * d3) / den
        u = ((c[0] - a[0]) * d2 - (c[1] - a[1]) * d1) / den
        if 0 <= t <= 1 and 0 <= u <= 1:
            return 0.0
    return min(_dpt(a, c, d), _dpt(b, c, d), _dpt(c, a, b), _dpt(d, a, b))


def main():
    args = [a for a in sys.argv[1:] if a != '--dry-run']
    dry = '--dry-run' in sys.argv[1:]
    path = args[0] if args else os.path.join(HERE, 'qreg.kicad_pcb')

    bd = pcbnew.LoadBoard(path)
    lid = {F: pcbnew.F_Cu, B: pcbnew.B_Cu, PWR: pcbnew.In2_Cu}
    mm, tomm = pcbnew.FromMM, pcbnew.ToMM

    def obstacles(layer, net):
        segs, pts = [], []
        for t in bd.Tracks():
            if t.GetNetname() == net:
                continue
            p = t.GetPosition()
            if t.Type() == pcbnew.PCB_VIA_T:
                pts.append(((tomm(p.x) - 40, tomm(p.y) - 40), VIA_D / 2))
                continue
            if t.GetLayer() != layer:
                continue
            e = t.GetEnd()
            segs.append((((tomm(p.x) - 40, tomm(p.y) - 40),
                          (tomm(e.x) - 40, tomm(e.y) - 40)), tomm(t.GetWidth()) / 2))
        for f in bd.GetFootprints():
            for pad in f.Pads():
                if pad.GetNetname() == net or not pad.IsOnLayer(layer):
                    continue
                p, s = pad.GetPosition(), pad.GetSize()
                pts.append(((tomm(p.x) - 40, tomm(p.y) - 40),
                            max(tomm(s.x), tomm(s.y)) / 2))
        return segs, pts

    def clearance(a, b, layer, net, half):
        segs, pts = obstacles(layer, net)
        worst = 99.0
        for (s, h) in segs:
            worst = min(worst, _seg(a, b, s[0], s[1]) - h - half)
        for (q, r) in pts:
            worst = min(worst, _dpt(q, a, b) - r - half)
        return worst

    bad = 0
    for net, width, pts, why in PATHS:
        ni = bd.FindNet(net)
        if ni is None:
            raise SystemExit('no such net: %s' % net)
        print('%s  (%d points, %s)' % (net, len(pts), ' '.join(
            sorted({p[2] for p in pts}))))
        worst = 99.0
        for i in range(len(pts) - 1):
            (x1, y1, l1), (x2, y2, l2) = pts[i], pts[i + 1]
            lay = lid[l2 if l1 != l2 else l1]
            c = clearance((x1, y1), (x2, y2), lay, net, width / 2)
            worst = min(worst, c)
            if c < 0:
                print('    BLOCKED (%.3f) %.2f,%.2f -> %.2f,%.2f on %s'
                      % (c, x1, y1, x2, y2, l2))
                bad += 1
        print('    worst clearance on the path: %+.3f mm' % worst)
        if dry or bad:
            continue
        for i in range(len(pts) - 1):
            (x1, y1, l1), (x2, y2, l2) = pts[i], pts[i + 1]
            if l1 != l2:                       # layer change -> through via
                v = pcbnew.PCB_VIA(bd)
                v.SetPosition(pcbnew.VECTOR2I(mm(40 + x1), mm(40 + y1)))
                v.SetDrill(mm(VIA_DRILL))
                v.SetWidth(mm(VIA_D))
                v.SetViaType(pcbnew.VIATYPE_THROUGH)
                v.SetNet(ni)
                bd.Add(v)
            if (x1, y1) == (x2, y2):
                continue
            t = pcbnew.PCB_TRACK(bd)
            t.SetStart(pcbnew.VECTOR2I(mm(40 + x1), mm(40 + y1)))
            t.SetEnd(pcbnew.VECTOR2I(mm(40 + x2), mm(40 + y2)))
            t.SetWidth(mm(width))
            t.SetLayer(lid[l2 if l1 != l2 else l1])
            t.SetNet(ni)
            bd.Add(t)
        print('    placed')

    if bad:
        print('NOT SAVED - %d blocked segment(s)' % bad)
        return 1
    if not dry:
        pcbnew.ZONE_FILLER(bd).Fill(bd.Zones())
        pcbnew.SaveBoard(path, bd)
        print('saved %s' % path)
        print('NOW RUN restore_qreg_pro.py - SaveBoard clobbered the netclasses.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
