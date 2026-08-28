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


# ---------------------------------------------------------------------------
# NAMED, VALUE-ASSERTED EXCEPTIONS. Not an allowance and not a threshold that
# was quietly lowered: each entry states the exact number it expects, and the
# audit FAILS if the geometry moves off it in EITHER direction. A part that
# drifts to 0.20 fails; a part that improves to 0.35 fails too, because then
# the exception is stale and must be deleted rather than left standing.
#
# EDGE_EXC -- courtyard-to-outline below the 0.30 mm floor.
#   SW3 0.25: board ask A1' (owner-approved 2026-08-28) slides the Kailh Choc
#   4.091 east and 5.000 south to hold the keycap's 0.8182 proportion to the
#   FACE's south-east corner (enclosure/SPEC.md 6.5, 7.6). At board (86.59,
#   60.00) the courtyard's south edge lands at 67.75 against a 68.00 outline.
#   WHAT 0.30 IS AND IS NOT: it is this file's own mechanical floor. It is NOT
#   a fab rule and NOT a KiCad DRC check -- KiCad has no courtyard-to-edge
#   rule at all, which is exactly why this audit exists. What the fab and the
#   assembler actually see at A1' is:
#       copper (nearest SW3 pad/hole) -> outline   6.28 mm
#       F.SilkS box                   -> outline   0.40 mm
#       switch BODY (F.Fab, 15x15)    -> outline   0.50 mm nominal,
#                                                  0.30 mm at the +-0.20
#                                                  outline tolerance
#   so the switch body never overhangs the routed edge, at any tolerance in
#   the stack. The 0.05 mm shortfall is envelope halo, not material.
EDGE_EXC = {'SW3': 0.25}

# OVERLAP_EXC -- courtyard pairs allowed to intersect.
#   {SW3,H4}: the same A1' move puts the Choc's 15.5 mm courtyard over H4's
#   M2 clearance hole (6.41 mm east, 5.00 mm south of the switch centre,
#   inside the 13.7 mm body). LEGAL ONLY BECAUSE NOTHING STANDS AT H4 ABOVE
#   THE BOARD: the south-east closure screw came off the board entirely
#   (enclosure/case.scad "FEASIBILITY FINDING"; holes3 = H1,H2,H3) and H4 is
#   a plain support boss in the BASE, under the board, which the board lands
#   on -- directly under the switch, where finger load wants support anyway.
#   >>> IF A SCREW, PILLAR OR INSERT IS EVER RESTORED AT H4, A1' IS DEAD. <<<
OVERLAP_EXC = {frozenset(('SW3', 'H4'))}
EXC_TOL = 0.005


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
    faults = [0]          # every fault class in this file lands here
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
            if ref in EDGE_EXC:
                want = EDGE_EXC[ref]
                if abs(d - want) <= EXC_TOL:
                    print('  EDGE %.2f mm  %-6s  DECLARED EXCEPTION, holds exactly'
                          % (d, ref))
                else:
                    print('  EDGE %.2f mm  %-6s  DECLARED %.2f AND IT MOVED -- '
                          'the exception is stale, re-derive or delete it'
                          % (d, ref, want))
                    bad += 1
                continue
            if d < 0.30:
                print('  EDGE %.2f mm  %-6s' % (d, ref))
                bad += 1
    for ref in EDGE_EXC:
        if ref not in fps:
            print('  EDGE exception names %s, which is not on the board' % ref)
            bad += 1
    faults[0] += bad
    print('  faults: %d' % bad)

    # --- courtyard overlaps ------------------------------------------------
    print('=' * 72)
    print('COURTYARD OVERLAPS (same side)')
    items = []
    for ref, f in sorted(fps.items()):
        for o in crty(f):
            items.append((ref, f.IsFlipped(), o))
    n = 0
    seen_exc = set()
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            ra, fa, pa = items[i]
            rb_, fb, pb = items[j]
            if ra == rb_ or fa != fb:
                continue
            if _bbox_far(pa, pb):
                continue
            if _overlap(pa, pb):
                if frozenset((ra, rb_)) in OVERLAP_EXC:
                    print('  %-6s <-> %-6s  DECLARED EXCEPTION' % (ra, rb_))
                    seen_exc.add(frozenset((ra, rb_)))
                    continue
                print('  %-6s <-> %-6s' % (ra, rb_))
                n += 1
    for pair in OVERLAP_EXC - seen_exc:
        print('  overlap exception %s does not occur -- it is stale, delete it'
              % sorted(pair))
        n += 1
    faults[0] += n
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
        bad_metal = d_rad((hx, hy)) < 15
        if bad_metal:
            faults[0] += 1
        print('  M2 insert %-3s (%5.1f,%5.1f) -> radiator  %6.2f mm %s'
              % (ref, hx, hy, d_rad((hx, hy)),
                 'VIOLATION <15' if bad_metal else 'ok'))
    for yc in (30, 32, 34, 36):
        print('  cell line y=%d, worst corner (96,%d) -> radiator %5.2f mm %s'
              % (yc, yc, d_rad((96, yc)),
                 'ok' if d_rad((96, yc)) >= 17.6 else 'under 17.6'))
    print('  shield foil east limit x=48.5 -> radiator %.1f mm' % d_rad((48.5, 20)))
    # areas
    print('  AnalogCore area    %.2f cm2' % ((38 - 2) * (42 - 2) / 100.0))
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


    return 1 if faults[0] else 0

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
    # THIS FILE USED TO ALWAYS EXIT 0, AND `just pcb-verify` GATED ON A GREP.
    # Found 2026-08-28 by fault injection while landing board asks A1'/A4: a
    # board with a courtyard overlap, an off-outline part or an M2 insert
    # inside the antenna's 15 mm metal circle printed the fault and STILL
    # left the bar GREEN, because the recipe's `grep -E "faults:|overlaps:"`
    # succeeds on the WORD "faults:" whatever number follows it. A gate that
    # matches the label instead of the value is a report wearing a gate's
    # clothes. It now exits non-zero, and the recipe gates on that.
    sys.exit(main())
