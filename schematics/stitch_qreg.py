"""Stitch isolated GND pour islands to the In1.Cu reference plane.

Routing chops the F.Cu and B.Cu ground pours into islands. An island with no
via or through-hole pad in it is copper that is CALLED ground and is not
connected to any, which is worse than no copper at all: it is a floating
antenna sitting next to the nets it was drawn to shield.

In1.Cu is the solid unbroken reference, so 'connected' here means 'has at
least one through-hole feature reaching In1'. Islands that have none get a
stitching via at their centre of area, nudged if that point is unusable.

  stitch_qreg.py [--dry-run] [board.kicad_pcb]

LAW 1 applies: snapshot list(board.Tracks()) and list(board.GetFootprints())
BEFORE any Remove(); proxies break after mutation.
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
VIA_D, VIA_DRILL = 0.6, 0.3
CLEAR = 0.30          # keep the new via this far from anything foreign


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

    tracks = list(bd.Tracks())                 # law 1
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

    # obstacles the new via must avoid: any pad or track not on GND
    obstacles = []
    for f in fps:
        for pad in f.Pads():
            if pad.GetNetname() != 'GND':
                obstacles.append(pad.GetBoundingBox())
    for t in tracks:
        if t.GetNetname() != 'GND':
            obstacles.append(t.GetBoundingBox())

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
        and from foreign copper. A bounding-box centroid is not good enough -
        on an irregular island it usually lands outside the island entirely,
        which is why the first version of this rejected every one."""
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
                    if d >= need:
                        v = pcbnew.VECTOR2I(int(x), int(y))
                        clr = need * 4
                        for ob in obstacles:
                            o2 = pcbnew.BOX2I(ob.GetOrigin(), ob.GetSize())
                            o2.Inflate(int(need))
                            if o2.Contains(v):
                                clr = 0
                                break
                        score = min(d, clr)
                        if score > best_score:
                            best, best_score = v, score
                x += step
            y += step
        return best

    added, orphaned = 0, []
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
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
                    # Documented fallback: a sliver too narrow for a free via
                    # gets VIA-IN-PAD on a GND pad that lies inside it. The
                    # pad is already GND, so the via adds a path down to In1
                    # without changing any net.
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
                            if min(pcbnew.ToMM(sz.x), pcbnew.ToMM(sz.y)) < 0.7:
                                continue        # pad too small to drill
                            cand2 = pcbnew.VECTOR2I(pp.x, pp.y)
                            # The first version of this fallback skipped the
                            # obstacle check and drilled a via straight through
                            # an HV_EN track on In1, shorting it to GND. A via
                            # is a THROUGH feature: it must clear foreign
                            # copper on EVERY layer, not just this one.
                            clash2 = False
                            for ob in obstacles:
                                o2 = pcbnew.BOX2I(ob.GetOrigin(), ob.GetSize())
                                o2.Inflate(int(need))
                                if o2.Contains(cand2):
                                    clash2 = True
                                    break
                            if clash2:
                                continue
                            seat = cand2
                            break
                        if seat is not None:
                            break
                if seat is None:
                    cx = sum(xs) // len(xs)
                    cy = sum(ys) // len(ys)
                    orphaned.append((lname, pcbnew.ToMM(cx), pcbnew.ToMM(cy), area_mm2))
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

    for lname, x, y, a in orphaned:
        print('  ORPHAN  %-6s island near (%.2f, %.2f), bbox %.1f mm2 - no clear '
              'via seat; needs a hand fix or via-in-pad'
              % (lname, x - 40, y - 40, a))

    print('stitching vias added: %d   unresolved islands: %d' % (added, len(orphaned)))
    if not dry:
        pcbnew.ZONE_FILLER(bd).Fill(bd.Zones())
        pcbnew.SaveBoard(path, bd)
        print('saved %s' % path)
        print('NOW RUN restore_qreg_pro.py - SaveBoard just clobbered the netclasses.')
    return 1 if orphaned else 0


if __name__ == '__main__':
    sys.exit(main())
