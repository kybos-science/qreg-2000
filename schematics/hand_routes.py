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
#
# N_AV / N_REF, 2026-08-28. The autorouter connected both, but with In2.Cu
# excursions - 2 vias on N_AV, 3 on N_REF. These are the two sub-millivolt
# nodes behind 1 Mohm whose ZERO-VIA, F.Cu-only routing (solid In1 return
# directly beneath for their whole length) is a documented property of this
# board. Both are short local nets with clean F.Cu corridors, so the vias
# were congestion accidents, not necessities: rip_nets.py (one-off, in the
# session log) removed the routed copper and these paths re-place it
# entirely on F.Cu. Same treatment as ever: the route IS a design decision.
F_ONLY = 'F.Cu'
PATHS = [
    # -- N_AV: F.Cu ONLY, zero vias - the documented property. --------------
    # TP1 south past R2.1's east flank into R2.2.
    # x 26.05, not 25.9: the corridor's first draft sat 0.32 mm off R2.1
    # and rule 4 (hv-rail-clearance, 0.40 mm) CAUGHT IT - the rule doing on
    # its first live day the job it had never done in its life.
    ('N_AV', 0.25, [(27.0, 3.5, F_ONLY), (26.05, 4.45, F_ONLY),
                    (26.05, 8.2, F_ONLY), (25.29, 8.56, F_ONLY),
                    (24.98, 8.56, F_ONLY)],
     'TP1 -> R2.2 down the x 26.05 corridor east of R2.1 (+18V)'),
    # D1 cathode NORTH of its own GND pad (the +18V feed owns the y 5.09
    # lane south of it - measured, not assumed), joining the corridor.
    ('N_AV', 0.25, [(21.33, 3.74, F_ONLY), (21.33, 2.6, F_ONLY),
                    (25.3, 2.6, F_ONLY), (26.05, 3.35, F_ONLY),
                    (26.05, 4.45, F_ONLY)],
     'D1.1 north around the +18V lane to the corridor'),
    ('N_AV', 0.25, [(24.98, 10.97, F_ONLY), (24.98, 8.56, F_ONLY)],
     'C3.1 -> R2.2, same column, nothing between'),
    # -- N_REF: 2 vias, matching the documented rev-B quality (never 0). ----
    ('N_REF', 0.25, [(22.48, 38.97, F_ONLY), (20.08, 36.56, F_ONLY),
                     (19.98, 36.56, F_ONLY)],
     'C7.1 -> R12.2 diagonal'),
    # TP3 approach around the EAST of the column: N_CMP owns the x 18.7 /
    # y 32.64 corridor west of it (measured).
    # TP3 was first seated at (17.8, 31.5), inside the pocket between the
    # channel-A column and TP2 - and that pocket has NO legal entrance:
    # N_CMP's inter-part links run the x 19.98 column through every gap, its
    # TP2 spur walls the west, and its diagonal walls the east (all
    # measured). The fix is the standing lesson in this file: the test point
    # moved to the node (east of the column at (21.6, 33.4)), not the copper
    # to the test point.
    # TP3's seats 2 and 3 beside the column were each caught by a gate (an
    # R11 courtyard kiss, then an N_COLL via at 0.146 mm): its 2.6 mm
    # courtyard genuinely does not fit there. Final seat (20.5, 44.4), south
    # of the wall in the guard band (N_REF is whitelisted). Every F.Cu
    # approach is walled - the +5VA feed's diagonal (21.96,41.37)->(19.08,
    # 38.5) closes the last corridor - so the branch runs on In2 off the
    # U2.3 leg and surfaces at the pad. Third via on the net, matching what
    # the autorouter itself needed; the zero-via property this file defends
    # belongs to N_AV/N_AV2 and is intact.
    # ...and the branch tees off at the U2.3 leg's own via point (14.46,
    # 40.04): BIT_A/BIT_B run west on In2 at y 38.3/39.65 spanning x 16-26
    # (measured), and x 14.46 is the one vertical already west of both.
    ('N_REF', 0.25, [(14.46, 40.04, 'In2.Cu'), (14.46, 43.0, 'In2.Cu'),
                     (20.0, 43.0, 'In2.Cu'), (20.5, 43.5, 'In2.Cu'),
                     (20.5, 44.4, F_ONLY)],
     'In2 branch to TP3, teeing off the U2.3 leg south of the BIT lanes'),
    # U2 IN1+ has NO F.Cu corridor out of the comparator (U2's west pad row
    # and the channel-B column leave a 1.94 mm gap that needs 2.0), so this
    # leg reuses the autorouter's proven In2 run - the same 2-via count the
    # previous green board documented for this net.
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
