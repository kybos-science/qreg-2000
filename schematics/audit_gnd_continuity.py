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

THE CLASS THIS FILE USED TO GET WRONG, and it got it wrong for the whole of
the A1'/A4 cycle. A region with no through-hole feature but with a GND PAD in
it was printed as

    pad-only N mm2 - on a GND pad, no direct via to In1
                     (weaker return, NOT FLOATING)

and counted as a pass, on the reasoning that "the pad carries its own route
out". NOTHING CHECKED THAT. On 2026-08-29 all three such regions on this board
turned out to hold a pad with no track, no via and no other pad on it -
U7.2 (the ONLY ground pin of the USB ESD array, so the ESD protection was
functionally absent), U10.24 and U1.51 - and KiCad was reporting all three as
unconnected zone-to-zone items at the same time. The audit said PROVEN.

A check that assumes the thing it is checking is worse than no check, because
it is also a claim. The pad's route out is now VERIFIED through the board's
own connectivity engine, and a region whose pad has no route out is an ORPHAN
like any other.

DECLARED_ORPHANS below is the two that survive, by SHAPE and in BOTH
directions: an orphan that is not in the table fails, and a declared entry
that stops being an orphan fails too, because an exception that no longer
describes the board is a stale claim.

  audit_gnd_continuity.py [board.kicad_pcb]      exit 1 on any undeclared
                                                 orphan, or a stale declaration
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
LAYERS = [('F.Cu', pcbnew.F_Cu), ('In1.Cu', pcbnew.In1_Cu), ('B.Cu', pcbnew.B_Cu)]

# (layer, ref.pad) -> why this floating region is accepted.
#
# Both are a REDUNDANT ground pad on a part that is grounded several other
# ways, sitting in a pour fragment with no legal seat for a 0.6/0.3 via. The
# "no legal seat" half is not an opinion: the whole island was scanned on a
# 25 um grid against every foreign copper feature on all four layers, with
# pads as ROTATED RECTANGLES, and the best clearance found is quoted below
# against the 0.45 mm a 0.6 mm via needs at the board's 0.15 mm rule.
DECLARED_ORPHANS = {
    ('F.Cu', 'U10.24'):
        'PCA9955B VSS_24, one of four grounds (VSS 10, 19, 24 and the '
        'exposed pad 29, which carries a 12-subpad / 6-via field into In1). '
        'Best clearance anywhere in the 2.7 mm2 island is 0.412 mm against '
        'the 0.450 mm a 0.6 mm via needs, limited by the LED_NW track, and '
        'there is no F.Cu corridor to the exposed pad either: LED_NW enters '
        'pad 23 from the west and must cross the 1.275 mm channel between '
        'the exposed pad and the east pad column somewhere between y 35.7 '
        'and 36.8, which is exactly where pad 24 sits. '
        'PERMANENT ON THIS BOARD, 2026-08-29 - THERE IS NO REV C. The '
        'remedy that used to be recorded here ("REMEDY AT THE NEXT REVISION: '
        'move the LED_NW channel off U10 pin 23 to a west-row output") is a '
        'PIN question, not a copper one, and it is still the right answer '
        'for any future spin - but it costs a schematic change and a reroute '
        'of a pip channel on a board that is otherwise verified and going to '
        'fab. ACCEPTED AS PERMANENT, on the merits: pad 24 is one of FOUR '
        'grounds on this part, and the one that matters - the exposed pad 29 '
        '- carries a 12-subpad, 6-via field straight into the In1 plane. The '
        'part is not weakly grounded; one redundant pad is.',
    ('F.Cu', 'U1.51'):
        'ESP32-C6-MINI-1 GND_51, one of 20 module ground pads (1, 2, 11, 14, '
        '36-53); the other 19 are connected. Best clearance anywhere in the '
        '1.8 mm2 island is 0.493 mm against 0.450 mm needed - LEGAL BY 43 um, '
        'which is inside drill-to-copper registration tolerance, so it is '
        'refused deliberately rather than accepted marginally. No 0.15 mm '
        'track escapes the island either (breadth-first search on a 50 um '
        'grid, 4 mm radius). '
        'PERMANENT ON THIS BOARD, 2026-08-29 - THERE IS NO REV C. The '
        'remedy that used to be recorded here ("shift the I2C_SDA run at '
        'y 25.223 south by 0.15 mm") remains correct and remains cheap, and '
        'it was NOT taken: moving a routed signal 0.15 mm to recover the '
        '20th of 20 module ground pads is copper surgery bought with real '
        'risk for no measurable return. ACCEPTED AS PERMANENT, on the '
        'merits: 19 of the 20 pads are connected, including the whole '
        '36-53 row that forms the module ground ring.',
}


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
    # It is ALSO connected if it lands on a GND pad THAT ITSELF HAS A ROUTE
    # OUT. The route out is the part that used to be assumed; it is now asked
    # of the board's own connectivity engine, which is the same engine that
    # produces the DRC unconnected-items list, so the two cannot disagree.
    bd.BuildConnectivity()
    cn = bd.GetConnectivity()
    gnd_pads = []
    for f in bd.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() != 'GND':
                continue
            routed = bool(cn.GetConnectedTracks(p)) or bool(cn.GetConnectedPads(p))
            gnd_pads.append((p.GetPosition().x, p.GetPosition().y,
                             '%s.%s' % (f.GetReference(), p.GetPadName()),
                             routed))

    bad = 0
    seen_declared = set()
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
                held = [g for g in gnd_pads if _inside((g[0], g[1]), pts)]
                if any(g[3] for g in held):
                    vialess.append((_area_mm2(pts),
                                    ','.join(g[2] for g in held if g[3])))
                    continue
                orphans.append((_area_mm2(pts),
                                ','.join(g[2] for g in held) or '(no pad)'))
            note = ''
            if name == 'In1.Cu' and n != 1:
                note = '  <-- REFERENCE PLANE IS IN %d PIECES' % n
                bad += 1
            print('  %-7s %2d fill region(s), %d orphaned, %d pad-only%s'
                  % (name, n, len(orphans), len(vialess), note))
            for a, who in sorted(vialess, reverse=True):
                print('      pad-only %.2f mm2 - reaches In1 only through %s, '
                      'which IS routed (weaker return, not floating)'
                      % (a, who))
            for a, who in sorted(orphans, reverse=True):
                key = (name, who)
                if key in DECLARED_ORPHANS:
                    seen_declared.add(key)
                    print('      DECLARED ORPHAN %.2f mm2 on %s - accepted, '
                          'see DECLARED_ORPHANS' % (a, who))
                    continue
                print('      ORPHAN %.2f mm2 - copper called ground, holding '
                      '%s, connected to none' % (a, who))
                bad += 1

    # A declaration that no longer describes the board is a stale claim, and a
    # stale claim reads as a pass. Fail on it, in the other direction.
    for key in sorted(set(DECLARED_ORPHANS) - seen_declared):
        print('      STALE DECLARATION %s/%s is no longer an orphan - remove '
              'it from DECLARED_ORPHANS' % key)
        bad += 1

    print('GND continuity %s (%d findings, %d declared orphans)'
          % ('PROVEN' if not bad else 'BROKEN', bad, len(seen_declared)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
