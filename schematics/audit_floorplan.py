"""Geometric audit of the rev B floorplan. Run with KiCad's bundled Python.

Reports the numbers the design turns on and flags placement faults that DRC
either cannot see (a part sitting outside the chamfered outline is 'copper to
edge', not 'off board') or reports too late to be useful.

  audit_floorplan.py [board.kicad_pcb]
"""
import math
import sys

import pcbnew

BOARD = sys.argv[1] if len(sys.argv) > 1 else \
    'schematics/qreg.kicad_pcb'
OX, OY = 40.0, 40.0
W, H, C = 96.0, 68.0, 26.0
OUTLINE = [(0, 0), (W - C, 0), (W, C), (W, H), (0, H)]


def b(pt):                       # page mm -> board mm
    return (pt[0] - OX, pt[1] - OY)


def poly_dist(pt, poly):
    """Distance from pt to polygon boundary (0 if inside)."""
    x, y = pt
    inside = False
    n = len(poly)
    best = 1e9
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            inside = not inside
        dx, dy = bx - ax, by - ay
        t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(x - (ax + t * dx), y - (ay + t * dy)))
    return 0.0 if inside else best


def poly_poly_dist(p, q):
    return min(min(poly_dist(v, q) for v in p), min(poly_dist(v, p) for v in q))


def main():
    bd = pcbnew.LoadBoard(BOARD)
    fps = {f.GetReference(): f for f in bd.GetFootprints()}
    tomm = pcbnew.ToMM

    u1 = fps['U1']
    pos = b((tomm(u1.GetPosition().x), tomm(u1.GetPosition().y)))
    rot = u1.GetOrientationDegrees()
    k = 1 / math.sqrt(2)

    def loc(u, v):
        return (pos[0] + k * (u - v), pos[1] + k * (u + v))

    radiator = [loc(-6.6, -5.6), loc(6.6, -5.6), loc(6.6, -11.15), loc(-6.6, -11.15)]
    print('=' * 72)
    print('U1 anchor  %.3f, %.3f   rot %.1f' % (pos[0], pos[1], rot))
    print('radiator quad: ' + '  '.join('(%.2f,%.2f)' % p for p in radiator))
    rx = [p[0] for p in radiator]
    ry = [p[1] for p in radiator]
    print('radiator bbox  x %.2f..%.2f   y %.2f..%.2f' % (min(rx), max(rx), min(ry), max(ry)))
    print('retreat inside bounding rect:  east %.2f mm   north %.2f mm'
          % (W - max(rx), min(ry)))

    # --- courtyard extraction ---------------------------------------------
    def crty(f):
        layer = pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd
        sh = f.GetCourtyard(layer)
        out = []
        for i in range(sh.OutlineCount()):
            o = sh.Outline(i)
            out.append([b((tomm(o.CPoint(j).x), tomm(o.CPoint(j).y)))
                        for j in range(o.PointCount())])
        return out

    print('=' * 72)
    print('OFF-OUTLINE / EDGE CLEARANCE  (courtyard vs the pentagon, min 0.30)')
    bad = 0
    for ref, f in sorted(fps.items()):
        if ref in ('U1', 'G1', 'J2'):     # both legitimately overhang an edge
            continue
        for o in crty(f):
            outs = [v for v in o if not _inside(v)]
            if outs:
                print('  OFF BOARD  %-6s %s'
                      % (ref, ['(%.2f,%.2f)' % q for q in outs][:3]))
                bad += 1
                continue
            d = min(_edge_gap(v) for v in o)
            if d < 0.30:
                print('  EDGE %.2f mm  %-6s' % (d, ref))
                bad += 1
    print('  faults: %d' % bad)

    # --- courtyard overlaps ------------------------------------------------
    print('=' * 72)
    print('COURTYARD OVERLAPS (same side)')
    items = []
    for ref, f in sorted(fps.items()):
        for o in crty(f):
            items.append((ref, f.IsFlipped(), o))
    n = 0
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            ra, fa, pa = items[i]
            rb_, fb, pb = items[j]
            if ra == rb_ or fa != fb:
                continue
            if _bbox_far(pa, pb):
                continue
            if _overlap(pa, pb):
                print('  %-6s <-> %-6s' % (ra, rb_))
                n += 1
    print('  overlaps: %d' % n)

    # --- decisive distances -------------------------------------------------
    print('=' * 72)
    print('DECISIVE DISTANCES')

    def fpos(ref):
        f = fps[ref]
        return b((tomm(f.GetPosition().x), tomm(f.GetPosition().y)))

    def d_rad(pt):
        return poly_dist(pt, radiator)

    zeners = [fpos('D1'), fpos('D2')]
    pump = [fpos(r) for r in ('D6', 'D9', 'D13', 'C43', 'C19')]   # Dickson ladder
    px = sum(p[0] for p in pump) / len(pump)
    py = sum(p[1] for p in pump) / len(pump)
    print('  zeners -> HV pump centre      %.1f / %.1f mm  (>= 25)'
          % (math.dist(zeners[0], (px, py)), math.dist(zeners[1], (px, py))))
    print('  LM393  -> HV pump centre      %.1f mm' % math.dist(fpos('U2'), (px, py)))
    print('  zeners -> radiator            %.1f / %.1f mm'
          % (d_rad(zeners[0]), d_rad(zeners[1])))
    # keyswitch: nearest metal = switch body 13.8 mm square about SW3
    sw = fpos('SW3')
    body = [(sw[0] + dx, sw[1] + dy) for dx, dy in
            ((-6.9, -6.9), (6.9, -6.9), (6.9, 6.9), (-6.9, 6.9))]
    print('  Choc metal -> radiator        %.1f mm  (rev A: 15.30)'
          % poly_poly_dist(body, radiator))
    holes = sorted((r, fpos(r)) for r in fps if r.startswith('H') and r[1:].isdigit())
    for ref, (hx, hy) in holes:
        print('  M2 insert %-3s (%5.1f,%5.1f) -> radiator  %6.2f mm %s'
              % (ref, hx, hy, d_rad((hx, hy)),
                 'VIOLATION <15' if d_rad((hx, hy)) < 15 else 'ok'))
    for yc in (30, 32, 34, 36):
        print('  cell line y=%d, worst corner (96,%d) -> radiator %5.2f mm %s'
              % (yc, yc, d_rad((96, yc)),
                 'ok' if d_rad((96, yc)) >= 17.6 else 'under 17.6'))
    print('  shield foil east limit x=48.5 -> radiator %.1f mm' % d_rad((48.5, 20)))
    # areas
    print('  AnalogCore area    %.2f cm2' % ((45 - 2) * (42 - 2) / 100.0))
    print('  HVPump area        %.2f cm2' % ((26 - 2) * (66 - 48) / 100.0))
    print('  board area         %.2f cm2 (bbox %.2f)'
          % ((W * H - C * C / 2) / 100.0, W * H / 100.0))
    print('  chamfer edge length %.2f mm' % (C * math.sqrt(2)))

    print('=' * 72)
    print('NEAREST COPPER TO THE RADIATOR (excluding U1 itself)')
    rows = []
    for ref, f in fps.items():
        if ref == 'U1':
            continue
        best = 1e9
        for pad in f.Pads():
            sh = pad.GetEffectivePolygon(pcbnew.F_Cu)
            for i in range(sh.OutlineCount()):
                o = sh.Outline(i)
                for j in range(o.PointCount()):
                    best = min(best, poly_dist(b((tomm(o.CPoint(j).x),
                                                  tomm(o.CPoint(j).y))), radiator))
        if best < 1e8:
            rows.append((best, ref))
    for d, ref in sorted(rows)[:8]:
        print('   %-6s %6.2f mm' % (ref, d))

    print('=' * 72)
    print('GND POUR -> RADIATOR (nearest board copper)')
    pours = [z for z in bd.Zones() if not z.GetIsRuleArea()]
    bestp = 1e9
    for z in pours:
        sh = z.GetFilledPolysList(z.GetLayer())
        for i in range(sh.OutlineCount()):
            o = sh.Outline(i)
            for j in range(o.PointCount()):
                bestp = min(bestp, poly_dist(
                    b((tomm(o.CPoint(j).x), tomm(o.CPoint(j).y))), radiator))
    print('   filled GND pour closest approach: %.2f mm' % bestp)

    print('=' * 72)
    print('COLLAPSE KEY / CASE')
    for gap, wall in ((1.0, 1.2), (1.5, 1.2), (2.0, 1.2)):
        ex = (W + gap) - (sw[0] + 8.75)
        so = (H + gap) - (sw[1] + 8.25)
        print('   board-to-wall gap %.1f: cap edge -> east inner wall %.2f, '
              'south inner wall %.2f' % (gap, ex, so))
    print('   radiator -> north inner wall / east inner wall, gap g: '
          '%.2f + g  /  %.2f + g' % (min(ry), W - max(rx)))


def _inside(v):
    x, y = v
    inside = False
    n = len(OUTLINE)
    for i in range(n):
        ax, ay = OUTLINE[i]
        bx, by = OUTLINE[(i + 1) % n]
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            inside = not inside
    return inside


def _edge_gap(v):
    """Perpendicular distance from an INSIDE point to the outline."""
    x, y = v
    best = 1e9
    n = len(OUTLINE)
    for i in range(n):
        ax, ay = OUTLINE[i]
        bx, by = OUTLINE[(i + 1) % n]
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(x - (ax + t * dx), y - (ay + t * dy)))
    return best


def _bbox_far(a, bq):
    ax = [p[0] for p in a]; ay = [p[1] for p in a]
    bx = [p[0] for p in bq]; by = [p[1] for p in bq]
    return max(ax) < min(bx) or max(bx) < min(ax) or max(ay) < min(by) or max(by) < min(ay)


def _overlap(a, bq):
    for v in a:
        if poly_dist(v, bq) == 0.0:
            return True
    for v in bq:
        if poly_dist(v, a) == 0.0:
            return True
    return False


if __name__ == '__main__':
    main()
