"""Lift any signal track off In1.Cu, the solid ground reference.

UNREFERENCED - not called by route_pipeline.sh and not in the Justfile. It
rewrites the live board (and clobbers qreg.kicad_pro on save), though it has
--dry-run and reports collisions rather than forcing a move. `just pcb-verify`
runs audit_plane.py, which is the read-only check for the same condition.

WHY: qreg.kicad_dru rule 5 forbids non-GND copper on In1 because a track
there cuts a slot in the return path under the analogue front end. The
Specctra export can only discourage the router (export_qreg_dsn.py retypes
the layer to "power"); it cannot forbid it, and a wire_keepout that does
forbid it also stops GND pads connecting to the plane. So the last few
tracks are moved here instead.

Every via on this board is a THROUGH via, so a segment running between two
vias on In1 can simply be re-laid on B.Cu without touching either end.
Segments that would collide with existing B.Cu copper are reported, not
moved, so they can be dealt with deliberately.

  lift_plane_tracks.py [--dry-run] [board.kicad_pcb]

LAW 1: snapshot list(board.Tracks()) BEFORE mutating.
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PLANE = pcbnew.In1_Cu
TARGETS = [pcbnew.B_Cu, pcbnew.In2_Cu]


def _seg_dist(p1, p2, p3, p4):
    """Minimum distance between segments p1p2 and p3p4."""
    def d_pt_seg(px, py, ax, ay, bx, by):
        dx, dy = bx - ax, by - ay
        L = float(dx * dx + dy * dy)
        t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
        return ((px - (ax + t * dx)) ** 2 + (py - (ay + t * dy)) ** 2) ** 0.5

    (ax, ay), (bx, by) = p1, p2
    (cx, cy), (dx_, dy_) = p3, p4
    d1, d2 = bx - ax, by - ay
    d3, d4 = dx_ - cx, dy_ - cy
    den = d1 * d4 - d2 * d3
    if den != 0:                       # do they cross?
        t = ((cx - ax) * d4 - (cy - ay) * d3) / float(den)
        u = ((cx - ax) * d2 - (cy - ay) * d1) / float(den)
        if 0 <= t <= 1 and 0 <= u <= 1:
            return 0.0
    return min(d_pt_seg(ax, ay, cx, cy, dx_, dy_),
               d_pt_seg(bx, by, cx, cy, dx_, dy_),
               d_pt_seg(cx, cy, ax, ay, bx, by),
               d_pt_seg(dx_, dy_, ax, ay, bx, by))


def obstacles_on(bd, tracks, layer, victim_ids):
    """Real geometry on `layer`: segments, via barrels, pads - not boxes.
    The first version of this compared BOUNDING BOXES, which for a 35 mm
    diagonal track covers most of the board and declared 21 of 54 segments
    unmovable. Segment-to-segment distance moves nearly all of them."""
    segs, points = [], []
    for t in tracks:
        if id(t) in victim_ids:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            points.append(((p.x, p.y), t.GetNetname(),
                           pcbnew.FromMM(0.6) / 2))
            continue
        if t.GetLayer() != layer:
            continue
        a, b = t.GetStart(), t.GetEnd()
        segs.append((((a.x, a.y), (b.x, b.y)), t.GetNetname(),
                     t.GetWidth() / 2))
    for f in bd.GetFootprints():
        for pad in f.Pads():
            if not pad.IsOnLayer(layer):
                continue
            p = pad.GetPosition()
            sz = pad.GetSize()
            points.append(((p.x, p.y), pad.GetNetname(),
                           max(sz.x, sz.y) / 2))
    return segs, points


def main():
    args = list(sys.argv[1:])
    dry = '--dry-run' in args
    args = [a for a in args if a != '--dry-run']
    path = args[0] if args else os.path.join(HERE, 'qreg.kicad_pcb')

    bd = pcbnew.LoadBoard(path)
    tracks = list(bd.Tracks())                       # law 1

    victims = [t for t in tracks
               if t.Type() != pcbnew.PCB_VIA_T
               and t.GetLayer() == PLANE
               and t.GetNetname() != 'GND']
    if not victims:
        print('In1.Cu is already clean: no non-GND tracks.')
        return 0

    victim_ids = {id(v) for v in victims}
    clearance = pcbnew.FromMM(0.25)
    moved, stuck = 0, []
    cache = {}
    for t in victims:
        a, b = t.GetStart(), t.GetEnd()
        seg = ((a.x, a.y), (b.x, b.y))
        half = t.GetWidth() / 2.0
        placed = False
        for layer in TARGETS:
            if layer not in cache:
                cache[layer] = obstacles_on(bd, tracks, layer, victim_ids)
            segs, points = cache[layer]
            ok = True
            for (oseg, netname, ohalf) in segs:
                if netname == t.GetNetname():
                    continue
                if _seg_dist(seg[0], seg[1], oseg[0], oseg[1]) < clearance + half + ohalf:
                    ok = False
                    break
            if ok:
                for (pt, netname, r) in points:
                    if netname == t.GetNetname():
                        continue
                    if _seg_dist(seg[0], seg[1], pt, pt) < clearance + half + r:
                        ok = False
                        break
            if not ok:
                continue
            if not dry:
                t.SetLayer(layer)
            cache.pop(layer, None)         # geometry changed
            moved += 1
            placed = True
            break
        if not placed:
            stuck.append((t.GetNetname(),
                          pcbnew.ToMM(a.x) - 40, pcbnew.ToMM(a.y) - 40,
                          pcbnew.ToMM(b.x) - 40, pcbnew.ToMM(b.y) - 40))

    for n, ax, ay, bx, by in stuck:
        print('  STUCK  %-12s (%.2f,%.2f)-(%.2f,%.2f) - no clear target layer'
              % (n, ax, ay, bx, by))
    print('lifted %d of %d non-GND segments off In1.Cu; %d stuck'
          % (moved, len(victims), len(stuck)))

    if not dry:
        pcbnew.ZONE_FILLER(bd).Fill(bd.Zones())
        pcbnew.SaveBoard(path, bd)
        print('saved %s' % path)
        print('NOW RUN restore_qreg_pro.py - SaveBoard clobbered the netclasses.')
    return 1 if stuck else 0


if __name__ == '__main__':
    sys.exit(main())
