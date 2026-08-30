"""Tracks placed by hand, in code, one entry per path.

Paths are polylines with an explicit layer per segment. Where the layer changes
the module drops a THROUGH via (this board has no blind or buried vias) and
checks the via's clearance against foreign copper on every layer before
placing anything.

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
#
# Six live paths: N_AV x3, N_REF x3. They are part of the rebuild path, not a
# record -- a re-route does not reproduce them. N_AV is F.Cu only with zero
# vias: solid In1 return directly beneath for its whole length.
F_ONLY = 'F.Cu'
PATHS = [
    # -- N_AV: F.Cu only, zero vias ----------------------------------------
    # x 26.05 clears R2.1 (+18V) by rule 4, hv-rail-clearance, 0.40 mm.
    ('N_AV', 0.25, [(27.0, 3.5, F_ONLY), (26.05, 4.45, F_ONLY),
                    (26.05, 8.2, F_ONLY), (25.29, 8.56, F_ONLY),
                    (24.98, 8.56, F_ONLY)],
     'TP1 -> R2.2 down the x 26.05 corridor east of R2.1 (+18V)'),
    # North of D1's own GND pad: the +18V feed owns the y 5.09 lane south.
    ('N_AV', 0.25, [(21.33, 3.74, F_ONLY), (21.33, 2.6, F_ONLY),
                    (25.3, 2.6, F_ONLY), (26.05, 3.35, F_ONLY),
                    (26.05, 4.45, F_ONLY)],
     'D1.1 north around the +18V lane to the corridor'),
    ('N_AV', 0.25, [(24.98, 10.97, F_ONLY), (24.98, 8.56, F_ONLY)],
     'C3.1 -> R2.2, same column, nothing between'),
    # -- N_REF: 3 vias ------------------------------------------------------
    ('N_REF', 0.25, [(22.48, 38.97, F_ONLY), (20.08, 36.56, F_ONLY),
                     (19.98, 36.56, F_ONLY)],
     'C7.1 -> R12.2 diagonal'),
    # TP3 at (20.5, 44.4) has no unwalled F.Cu approach, so the branch runs
    # on In2 and surfaces at the pad. It tees off the U2.3 leg's own via at
    # x 14.46, the one vertical west of the BIT_A/BIT_B In2 lanes (y 38.3 and
    # 39.65, spanning x 16-26).
    ('N_REF', 0.25, [(14.46, 40.04, 'In2.Cu'), (14.46, 43.0, 'In2.Cu'),
                     (20.0, 43.0, 'In2.Cu'), (20.5, 43.5, 'In2.Cu'),
                     (20.5, 44.4, F_ONLY)],
     'In2 branch to TP3, teeing off the U2.3 leg south of the BIT lanes'),
    # U2 IN1+ has no F.Cu corridor out of the comparator: U2's west pad row
    # and the channel-B column leave 1.94 mm where 2.0 is needed. Runs on In2.
    ('N_REF', 0.25, [(12.92, 41.03, F_ONLY), (13.47, 41.03, F_ONLY),
                     (14.46, 40.04, F_ONLY), (14.46, 36.03, 'In2.Cu'),
                     (15.36, 35.14, 'In2.Cu'), (17.45, 35.14, 'In2.Cu'),
                     (18.87, 36.56, F_ONLY), (19.98, 36.56, F_ONLY)],
     'U2.3 -> R12.2 via the In2 corridor the router proved'),
]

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
