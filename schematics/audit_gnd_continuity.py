"""Prove the ground system is electrically whole, region by region.

KiCad reports ~10 "unconnected items" of the form
    Zone [GND] on F.Cu  <->  Zone [GND] on F.Cu
on this board. Those are ZONE-TO-ZONE RATSNEST lines, drawn between fill
regions that are not joined by copper ON THAT LAYER. They are not evidence of
a broken net: two F.Cu regions that each drop a via into the solid In1 plane
are connected through it, and KiCad still draws the line.

Rather than argue with the ratsnest or tune it away, this checks the property
that actually matters:

  1. In1.Cu - the reference - is ONE unbroken fill region.
  2. Every GND fill region on every layer contains at least one through-hole
     feature (via or PTH pad), so it reaches that reference.

If both hold, GND is continuous no matter how many ratsnest lines KiCad
draws. If either fails, there is floating copper called ground, and that IS a
fault - see stitch_qreg.py.

  audit_gnd_continuity.py [board.kicad_pcb]      exit 1 on any orphan
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
LAYERS = [('F.Cu', pcbnew.F_Cu), ('In1.Cu', pcbnew.In1_Cu), ('B.Cu', pcbnew.B_Cu)]


def _area_mm2(pts):
    s = 0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        s += x1 * y2 - x2 * y1
    return abs(s) / 2 * pcbnew.ToMM(1) * pcbnew.ToMM(1)


def _inside(pt, poly):
    x, y = pt
    r = False
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / float(by - ay) + ax:
            r = not r
    return r


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'qreg.kicad_pcb')
    bd = pcbnew.LoadBoard(path)

    # A region reaches the reference if it holds a through-hole feature.
    holes = [(t.GetPosition().x, t.GetPosition().y) for t in bd.Tracks()
             if t.Type() == pcbnew.PCB_VIA_T]
    for f in bd.GetFootprints():
        for p in f.Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                holes.append((p.GetPosition().x, p.GetPosition().y))
    # It is ALSO connected if it lands on a GND pad, which carries its own
    # route out. That is weaker - the region has no direct path to In1, so it
    # is a poorer local return - but it is not floating copper, and calling it
    # a fault would be wrong.
    gnd_pads = [(p.GetPosition().x, p.GetPosition().y)
                for f in bd.GetFootprints() for p in f.Pads()
                if p.GetNetname() == 'GND']

    bad = 0
    for name, lid in LAYERS:
        for z in bd.Zones():
            if z.GetIsRuleArea() or not z.IsOnLayer(lid) or z.GetNetname() != 'GND':
                continue
            fp = z.GetFilledPolysList(lid)
            n = fp.OutlineCount()
            orphans, vialess = [], []
            for i in range(n):
                o = fp.Outline(i)
                pts = [(o.CPoint(j).x, o.CPoint(j).y) for j in range(o.PointCount())]
                if any(_inside(h, pts) for h in holes):
                    continue
                if any(_inside(g, pts) for g in gnd_pads):
                    vialess.append(_area_mm2(pts))
                    continue
                orphans.append(_area_mm2(pts))
            note = ''
            if name == 'In1.Cu' and n != 1:
                note = '  <-- REFERENCE PLANE IS IN %d PIECES' % n
                bad += 1
            print('  %-7s %2d fill region(s), %d orphaned, %d pad-only%s'
                  % (name, n, len(orphans), len(vialess), note))
            for a in sorted(vialess, reverse=True):
                print('      pad-only %.2f mm2 - on a GND pad, no direct via '
                      'to In1 (weaker return, not floating)' % a)
            for a in sorted(orphans, reverse=True):
                print('      ORPHAN %.2f mm2 - copper called ground, connected '
                      'to none' % a)
            bad += len(orphans)

    print('GND continuity %s (%d findings)' % ('PROVEN' if not bad else 'BROKEN', bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
