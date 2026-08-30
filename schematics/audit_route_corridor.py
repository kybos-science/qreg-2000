"""Walks the geometry: is there room for this copper, and is there a lane?

  audit_route_corridor.py plan  <json>          check proposed copper
  audit_route_corridor.py lanes <layer> <net> <a0> <a1> <b0> <b1> [h|v]
  audit_route_corridor.py selftest

`plan` tests proposed pads and segments against every foreign-net feature on
the layer, using polygon-exact COURTYARDS, not pad radii. `lanes` sweeps a
span for clear horizontal or vertical corridors and reports how many of the
candidate lanes survive. Distances are computed in plain python:
SHAPE_POLY_SET.Collide reports 0.000 mm between features 2.4 mm apart.

`selftest` asserts, against the live board, that the checker calls a
deliberately illegal segment (straight across U3's pads on a foreign net) BAD
and a real DRC-clean feature (TP1's own pad on its own net) OK.

Cited by production/README.md and add_prefab_pads.py for the U12 /FLT-to-GPIO
finding. Reproduce it with:
    audit_route_corridor.py lanes B.Cu   N_EFUSE_FLT 49 70 10 40 h
    audit_route_corridor.py lanes In2.Cu N_EFUSE_FLT 49 70 10 40 h
    audit_route_corridor.py lanes B.Cu   N_EFUSE_FLT 18 38 44 52 v
    audit_route_corridor.py lanes B.Cu   N_EFUSE_FLT 12 38 66 74 v

All coordinates are BOARD (document) coordinates: pcbnew minus (40, 40).
"""
import json, sys, math
import pcbnew
MM = 1e6; OFF = 40.0

def load(path):
    bd = pcbnew.LoadBoard(path)
    per = {}
    def add(lay, net, ps):
        per.setdefault(lay, []).append((net, ps, ps.BBox()))
    for t in bd.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            for lay in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
                ps = pcbnew.SHAPE_POLY_SET()
                t.TransformShapeToPolygon(ps, lay, 0, 5000, pcbnew.ERROR_INSIDE)
                add(lay, t.GetNetname(), ps)
            continue
        lay = t.GetLayer()
        ps = pcbnew.SHAPE_POLY_SET()
        t.TransformShapeToPolygon(ps, lay, 0, 5000, pcbnew.ERROR_INSIDE)
        add(lay, t.GetNetname(), ps)
    for f in bd.GetFootprints():
        for p in f.Pads():
            for lay in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
                if not p.IsOnLayer(lay): continue
                ps = pcbnew.SHAPE_POLY_SET()
                p.TransformShapeToPolygon(ps, lay, 0, 5000, pcbnew.ERROR_INSIDE)
                add(lay, '%s.%s|%s' % (f.GetReference(), p.GetNumber(), p.GetNetname()), ps)
    return bd, per

def seg_poly(x1, y1, x2, y2, w):
    sh = pcbnew.SHAPE_SEGMENT(pcbnew.VECTOR2I(int(x1*MM), int(y1*MM)),
                              pcbnew.VECTOR2I(int(x2*MM), int(y2*MM)), int(w*MM))
    ps = pcbnew.SHAPE_POLY_SET()
    sh.TransformToPolygon(ps, 5000, pcbnew.ERROR_INSIDE)
    return ps

def disc_poly(x, y, d):
    ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
    for i in range(32):
        a = 2*math.pi*i/32
        ps.Append(int((x + d/2*math.cos(a))*MM), int((y + d/2*math.sin(a))*MM))
    return ps

def pts(ps):
    """All outline vertex rings of a SHAPE_POLY_SET, in mm."""
    rings = []
    for i in range(ps.OutlineCount()):
        ol = ps.Outline(i)
        rings.append([(ol.CPoint(k).x/MM, ol.CPoint(k).y/MM)
                      for k in range(ol.PointCount())])
    return rings


def _seg_seg(p1, p2, p3, p4):
    def d_pt_seg(px, py, ax, ay, bx, by):
        dx, dy = bx-ax, by-ay
        L = dx*dx + dy*dy
        t = 0.0 if L == 0 else max(0.0, min(1.0, ((px-ax)*dx + (py-ay)*dy)/L))
        return math.hypot(px-(ax+t*dx), py-(ay+t*dy))
    # proper intersection -> 0
    def cross(o, a, b):
        return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    d1, d2 = cross(p3, p4, p1), cross(p3, p4, p2)
    d3, d4 = cross(p1, p2, p3), cross(p1, p2, p4)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return 0.0
    return min(d_pt_seg(p1[0], p1[1], p3[0], p3[1], p4[0], p4[1]),
               d_pt_seg(p2[0], p2[1], p3[0], p3[1], p4[0], p4[1]),
               d_pt_seg(p3[0], p3[1], p1[0], p1[1], p2[0], p2[1]),
               d_pt_seg(p4[0], p4[1], p1[0], p1[1], p2[0], p2[1]))


def poly_dist(a_rings, b_rings):
    best = 1e9
    for A in a_rings:
        for B in b_rings:
            for i in range(len(A)):
                p1, p2 = A[i], A[(i+1) % len(A)]
                for j in range(len(B)):
                    p3, p4 = B[j], B[(j+1) % len(B)]
                    d = _seg_seg(p1, p2, p3, p4)
                    if d < best:
                        best = d
                        if best == 0.0:
                            return 0.0
    return best


def worst(per, lay, ps, mynet, limit):
    """Smallest clearance to any foreign-net copper on `lay`.

    Pure-python polygon distance. SHAPE_POLY_SET.Collide(poly, clearance) was
    tried first and reported 0.000 mm between features 2.4 mm apart - it was
    validated against TP1's own pad, which the board's clean DRC proves is
    legal, and it failed that. A checker that reports a violation where the
    board is known good is as useless as one that reports none where it is
    bad, so it was replaced rather than trusted.
    """
    bb = ps.BBox(); bb.Inflate(int(limit*MM))
    mine = pts(ps)
    best = (float(limit), None)
    for net, other, obb in per.get(lay, []):
        base = net.split('|')[-1]
        if base == mynet: continue
        if not bb.Intersects(obb): continue
        d = poly_dist(mine, pts(other))
        if d < best[0]: best = (d, net)
    return best


def main():
    bd, per = load(sys.argv[1])
    plan = json.load(open(sys.argv[2]))
    LIM = 0.15   # board Default clearance
    bad = 0
    for s in plan.get('segments', []):
        lay, x1, y1, x2, y2, w, net = s
        lid = bd.GetLayerID(lay)
        ps = seg_poly(x1+OFF, y1+OFF, x2+OFF, y2+OFF, w)
        d, who = worst(per, lid, ps, net, 1.5)
        flag = 'OK ' if d >= LIM else 'BAD'
        if d < LIM: bad += 1
        print('%s %-6s (%7.3f,%7.3f)->(%7.3f,%7.3f) %-12s min %.3f mm to %s'
              % (flag, lay, x1, y1, x2, y2, net, d, who))
    for v in plan.get('vias', []):
        x, y, drill, dia, net = v
        for lay in ('F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu'):
            lid = bd.GetLayerID(lay)
            ps = disc_poly(x+OFF, y+OFF, dia)
            d, who = worst(per, lid, ps, net, 1.5)
            flag = 'OK ' if d >= LIM else 'BAD'
            if d < LIM: bad += 1
            print('%s VIA %-6s (%7.3f,%7.3f) d%.2f %-12s min %.3f mm to %s'
                  % (flag, lay, x, y, dia, net, d, who))
    for p in plan.get('pads', []):
        x, y, dia, net = p
        lid = pcbnew.F_Cu
        ps = disc_poly(x+OFF, y+OFF, dia)
        d, who = worst(per, lid, ps, net, 2.0)
        flag = 'OK ' if d >= LIM else 'BAD'
        if d < LIM: bad += 1
        print('%s PAD F.Cu  (%7.3f,%7.3f) d%.2f %-12s min %.3f mm to %s'
              % (flag, x, y, dia, net, d, who))
    print('%d proposed features violate the %.2f mm Default clearance' % (bad, LIM))
    return 1 if bad else 0




def selftest(board):
    """A checker that cannot be shown to fail is not evidence."""
    bd, per = load(board)
    ok = True
    illegal = seg_poly(48.9 + OFF, 18.0 + OFF, 55.1 + OFF, 18.0 + OFF, 0.25)
    d, who = worst(per, pcbnew.F_Cu, illegal, 'NOSUCHNET', 1.5)
    print('  illegal segment across U3 -> %.3f mm to %s  %s'
          % (d, who, 'ok (reported)' if d < 0.15 else 'BAD (not reported)'))
    ok &= d < 0.15
    legal = disc_poly(27.0 + OFF, 3.5 + OFF, 1.5)
    d, who = worst(per, pcbnew.F_Cu, legal, 'N_AV', 2.0)
    print("  TP1's own pad on its own net -> %.3f mm to %s  %s"
          % (d, who, 'ok (clean)' if d >= 0.15 else 'BAD (false alarm)'))
    ok &= d >= 0.15
    print('  selftest %s' % ('PASSED' if ok else 'FAILED'))
    return 0 if ok else 1


def lanes(board, layer, net, a0, a1, b0, b1, mode):
    bd, per = load(board)
    lid = bd.GetLayerID(layer)
    if lid < 0:
        sys.exit('no such layer: %s' % layer)
    clear = 0
    total = 0
    b = b0
    while b <= b1 + 1e-9:
        if mode == 'h':
            ps = seg_poly(a0 + OFF, b + OFF, a1 + OFF, b + OFF, 0.25)
        else:
            ps = seg_poly(b + OFF, a0 + OFF, b + OFF, a1 + OFF, 0.25)
        d, who = worst(per, lid, ps, net, 1.0)
        total += 1
        if d >= 0.15:
            clear += 1
            print('  %s=%.2f  clear %.3f mm (nearest %s)'
                  % ('y' if mode == 'h' else 'x', b, d, who))
        b += 0.1
    print('%d of %d candidate lanes clear on %s' % (clear, total, layer))
    return 0 if clear else 1


if __name__ == '__main__':
    import os
    BOARD = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         'qreg.kicad_pcb')
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'selftest'
    if cmd == 'selftest':
        sys.exit(selftest(BOARD))
    if cmd == 'lanes':
        layer, net = sys.argv[2], sys.argv[3]
        a0, a1, b0, b1 = [float(v) for v in sys.argv[4:8]]
        mode = sys.argv[8] if len(sys.argv) > 8 else 'h'
        sys.exit(lanes(BOARD, layer, net, a0, a1, b0, b1, mode))
    if cmd == 'plan':
        sys.argv = [sys.argv[0], BOARD, sys.argv[2]]
        sys.exit(main())
    sys.exit('usage: audit_route_corridor.py plan|lanes|selftest ...')
