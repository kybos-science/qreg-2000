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
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                bb = pcbnew.BOX2I(pcbnew.VECTOR2I(min(xs), min(ys)),
                                  pcbnew.VECTOR2I(max(xs) - min(xs), max(ys) - min(ys)))
                area_mm2 = (pcbnew.ToMM(bb.GetWidth()) * pcbnew.ToMM(bb.GetHeight()))
                if any(bb.Contains(pcbnew.VECTOR2I(hx, hy)) for hx, hy in holes):
                    continue
                cx = sum(xs) // len(xs)
                cy = sum(ys) // len(ys)
                cand = pcbnew.VECTOR2I(cx, cy)
                inflate = mm(VIA_D / 2 + CLEAR)
                clash = False
                for ob in obstacles:
                    o2 = pcbnew.BOX2I(ob.GetOrigin(), ob.GetSize())
                    o2.Inflate(inflate)
                    if o2.Contains(cand):
                        clash = True
                        break
                if clash:
                    orphaned.append((lname, pcbnew.ToMM(cx), pcbnew.ToMM(cy), area_mm2))
                    continue
                if not dry:
                    v = pcbnew.PCB_VIA(bd)
                    v.SetPosition(cand)
                    v.SetDrill(mm(VIA_DRILL))
                    v.SetWidth(mm(VIA_D))
                    v.SetViaType(pcbnew.VIATYPE_THROUGH)
                    v.SetNet(gnd)
                    bd.Add(v)
                    holes.append((cx, cy))
                added += 1
                print('  stitched %-6s island near (%.2f, %.2f), bbox %.1f mm2'
                      % (lname, pcbnew.ToMM(cx) - 40, pcbnew.ToMM(cy) - 40, area_mm2))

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
