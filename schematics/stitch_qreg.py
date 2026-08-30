"""Stitch isolated GND pour islands to the In1.Cu reference plane.

Routing chops the F.Cu and B.Cu ground pours into islands. An island with no
via or through-hole pad in it is copper that is CALLED ground and is not
connected to any, which is worse than no copper at all: it is a floating
antenna sitting next to the nets it was drawn to shield.

In1.Cu is the solid unbroken reference, so 'connected' here means 'has at
least one through-hole feature reaching In1'. Islands that have none get a
stitching via at their centre of area, nudged if that point is unusable.

Writes the board and refills the zones; run restore_qreg_pro.py afterwards.
Exits 1 if any island was left unstitched.

  stitch_qreg.py [--dry-run] [board.kicad_pcb]
"""
import math
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
VIA_D, VIA_DRILL = 0.6, 0.3
ADD_NOPOUR = False    # see the keep-out block
CLEAR = 0.20          # hole-to-foreign-copper margin; board rule is 0.15 copper, 0.25 hole


def mm(v):
    return pcbnew.FromMM(v)


def main():
    args = [a for a in sys.argv[1:]]
    dry = '--dry-run' in args
    args = [a for a in args if a != '--dry-run']
    path = args[0] if args else os.path.join(HERE, 'qreg.kicad_pcb')

    bd = pcbnew.LoadBoard(path)
    gnd = bd.FindNet('GND')
    if gnd is None:
        raise SystemExit('no GND net')

    tracks = list(bd.Tracks())                 # snapshot before mutation
    fps = list(bd.GetFootprints())

    # every existing through-hole feature that reaches In1.Cu
    holes = []
    for t in tracks:
        if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == 'GND':
            p = t.GetPosition()
            holes.append((p.x, p.y))
    for f in fps:
        for pad in f.Pads():
            if pad.GetNetname() != 'GND':
                continue
            if pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH,):
                p = pad.GetPosition()
                holes.append((p.x, p.y))

    # Obstacles the new via must avoid, as exact geometry: tracks as segments,
    # pads as rotated rectangles. Bounding boxes and circumscribed circles both
    # over-report clearance and reject legal seats. A via is a through feature,
    # so this collects foreign copper from every layer, not just the island's.
    obs_segs, obs_pts, obs_rects = [], [], []
    for t in tracks:
        if t.GetNetname() == 'GND':
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            obs_pts.append(((p.x, p.y), pcbnew.FromMM(0.35)))
            continue
        a, e = t.GetStart(), t.GetEnd()
        obs_segs.append((((a.x, a.y), (e.x, e.y)), t.GetWidth() / 2.0))
    for f in fps:
        for pad in f.Pads():
            if pad.GetNetname() == 'GND':
                continue
            p = pad.GetPosition()
            sz = pad.GetSize()
            ang = math.radians(-pad.GetOrientationDegrees())
            obs_rects.append(((p.x, p.y), (sz.x / 2.0, sz.y / 2.0), ang))

    def d_pt_seg(px, py, ax, ay, bx, by):
        dx, dy = bx - ax, by - ay
        L = float(dx * dx + dy * dy)
        t_ = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
        return ((px - (ax + t_ * dx)) ** 2 + (py - (ay + t_ * dy)) ** 2) ** 0.5

    def d_pt_rect(px, py, c, half, ang):
        dx, dy = px - c[0], py - c[1]
        ca, sa = math.cos(ang), math.sin(ang)
        lx = dx * ca + dy * sa
        ly = -dx * sa + dy * ca
        ox = max(abs(lx) - half[0], 0.0)
        oy = max(abs(ly) - half[1], 0.0)
        return (ox * ox + oy * oy) ** 0.5

    def clear_of_obstacles(pt, margin):
        x, y = pt
        for (seg, half) in obs_segs:
            if d_pt_seg(x, y, seg[0][0], seg[0][1], seg[1][0], seg[1][1]) < margin + half:
                return False
        for (p, r) in obs_pts:
            if ((x - p[0]) ** 2 + (y - p[1]) ** 2) ** 0.5 < margin + r:
                return False
        for (c, half, ang) in obs_rects:
            if d_pt_rect(x, y, c, half, ang) < margin:
                return False
        return True

    def inside(pt, poly):
        x, y = pt
        r = False
        n = len(poly)
        for i in range(n):
            ax, ay = poly[i]
            bx, by = poly[(i + 1) % n]
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / float(by - ay) + ax:
                r = not r
        return r

    def edge_dist(pt, poly):
        x, y = pt
        best = None
        n = len(poly)
        for i in range(n):
            ax, ay = poly[i]
            bx, by = poly[(i + 1) % n]
            dx, dy = bx - ax, by - ay
            L = float(dx * dx + dy * dy)
            t = 0.0 if L == 0 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L))
            d = ((x - (ax + t * dx)) ** 2 + (y - (ay + t * dy)) ** 2) ** 0.5
            best = d if best is None else min(best, d)
        return best

    need = mm(VIA_D / 2 + CLEAR)

    def find_seat(poly, holes_in):
        """Best via centre inside this island: furthest from its own boundary
        and from foreign copper. Scans a grid rather than taking a centroid,
        which on an irregular island lands outside the island."""
        xs = [q[0] for q in poly]
        ys = [q[1] for q in poly]
        w, h = max(xs) - min(xs), max(ys) - min(ys)
        step = max(int(max(w, h) / 28), mm(0.15))
        best, best_score = None, 0
        y = min(ys)
        while y <= max(ys):
            x = min(xs)
            while x <= max(xs):
                pt = (x, y)
                if inside(pt, poly) and not any(inside(pt, hp) for hp in holes_in):
                    d = edge_dist(pt, poly)
                    if d >= need and clear_of_obstacles(pt, need):
                        if d > best_score:
                            best, best_score = pcbnew.VECTOR2I(int(x), int(y)), d
                x += step
            y += step
        return best

    lay_id = {bd.GetLayerName(l): l for l in
              (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.B_Cu)}
    added, orphaned = 0, []
    for layer in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.B_Cu):
        lname = bd.GetLayerName(layer)
        for z in bd.Zones():
            if z.GetIsRuleArea() or not z.IsOnLayer(layer):
                continue
            if z.GetNetname() != 'GND':
                continue
            fp = z.GetFilledPolysList(layer)
            for i in range(fp.OutlineCount()):
                o = fp.Outline(i)
                pts = [(o.CPoint(j).x, o.CPoint(j).y) for j in range(o.PointCount())]
                hps = []
                try:
                    for hi in range(fp.HoleCount(i)):
                        ho = fp.Hole(i, hi)
                        hps.append([(ho.CPoint(j).x, ho.CPoint(j).y)
                                    for j in range(ho.PointCount())])
                except Exception:
                    pass
                xs = [q[0] for q in pts]
                ys = [q[1] for q in pts]
                area_mm2 = (pcbnew.ToMM(max(xs) - min(xs))
                            * pcbnew.ToMM(max(ys) - min(ys)))
                if any(inside((hx, hy), pts) for hx, hy in holes):
                    continue
                seat = find_seat(pts, hps)
                if seat is None:
                    # Fallback for a sliver too narrow to seat a free via:
                    # via-in-pad on a GND pad inside it. The pad is already
                    # GND, so this adds a path to In1 without changing a net.
                    for f in bd.GetFootprints():
                        for pad in f.Pads():
                            if pad.GetNetname() != 'GND':
                                continue
                            if not pad.IsOnLayer(layer):
                                continue
                            pp = pad.GetPosition()
                            if not inside((pp.x, pp.y), pts):
                                continue
                            sz = pad.GetSize()
                            # The threshold is the via pad's own diameter:
                            # below it the via copper overhangs the SMD pad,
                            # and clear_of_obstacles decides whether that
                            # overhang reaches a neighbour.
                            if min(pcbnew.ToMM(sz.x), pcbnew.ToMM(sz.y)) < VIA_D:
                                continue        # pad narrower than the via pad
                            cand2 = pcbnew.VECTOR2I(pp.x, pp.y)
                            # A via is a through feature and must clear foreign
                            # copper on every layer, not just this one.
                            if not clear_of_obstacles((pp.x, pp.y), need):
                                continue
                            seat = cand2
                            break
                        if seat is not None:
                            break
                if seat is None:
                    cx = sum(xs) // len(xs)
                    cy = sum(ys) // len(ys)
                    orphaned.append((lname, pcbnew.ToMM(cx), pcbnew.ToMM(cy),
                                     area_mm2,
                                     (min(xs), min(ys), max(xs), max(ys))))
                    continue
                if not dry:
                    v = pcbnew.PCB_VIA(bd)
                    v.SetPosition(seat)
                    v.SetDrill(mm(VIA_DRILL))
                    v.SetWidth(mm(VIA_D))
                    v.SetViaType(pcbnew.VIATYPE_THROUGH)
                    v.SetNet(gnd)
                    bd.Add(v)
                    holes.append((seat.x, seat.y))
                added += 1
                print('  stitched %-6s island at (%.2f, %.2f), bbox %.1f mm2'
                      % (lname, pcbnew.ToMM(seat.x) - 40,
                         pcbnew.ToMM(seat.y) - 40, area_mm2))

    # Disabled: covering an unstitchable island with a zone-fill keep-out
    # re-fragments the remaining pour and isolates GND pads, which is a worse
    # fault than the floating sliver it removes. Stitch or leave alone.
    if not dry and orphaned and ADD_NOPOUR:
        for lay, x, y, _a, box in orphaned:
            ra = pcbnew.ZONE(bd)
            ra.SetIsRuleArea(True)
            ra.SetZoneName('NoPour_%s_%d_%d' % (lay, int(x), int(y)))
            lset = pcbnew.LSET()
            lset.AddLayer(lay_id[lay])
            ra.SetLayerSet(lset)
            ra.SetDoNotAllowTracks(False)
            ra.SetDoNotAllowVias(False)
            ra.SetDoNotAllowPads(False)
            ra.SetDoNotAllowFootprints(False)
            try:
                ra.SetDoNotAllowZoneFills(True)
            except AttributeError:
                ra.SetDoNotAllowCopperPour(True)
            pad_ = pcbnew.FromMM(0.05)
            x1, y1, x2, y2 = box
            chain = pcbnew.SHAPE_LINE_CHAIN()
            for cx, cy in ((x1 - pad_, y1 - pad_), (x2 + pad_, y1 - pad_),
                           (x2 + pad_, y2 + pad_), (x1 - pad_, y2 + pad_)):
                chain.Append(pcbnew.VECTOR2I(int(cx), int(cy)))
            chain.SetClosed(True)
            ra.Outline().AddOutline(chain)
            bd.Add(ra)
        print('  added %d no-pour keep-outs over unstitchable islands' % len(orphaned))

    for lay, x, y, a, _b in orphaned:
        print('  ORPHAN  %-6s island near (%.2f, %.2f), bbox %.1f mm2 -> %s'
              % (bd.GetLayerName(lay_id[lay]), x - 40, y - 40, a,
                 'no-pour keep-out added' if ADD_NOPOUR else
                 'LEFT IN PLACE (no via seat, no pad fallback)'))

    print('stitching vias added: %d   unresolved islands: %d' % (added, len(orphaned)))
    if not dry:
        pcbnew.ZONE_FILLER(bd).Fill(bd.Zones())
        pcbnew.SaveBoard(path, bd)
        print('saved %s' % path)
        print('NOW RUN restore_qreg_pro.py - SaveBoard just clobbered the netclasses.')
    return 1 if orphaned else 0


if __name__ == '__main__':
    sys.exit(main())
