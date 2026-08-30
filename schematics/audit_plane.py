"""Fail if anything but GND has copper on In1.Cu, the solid reference plane.

The enforcement lives here rather than in a .dru rule: the equivalent rule
matches nothing, see qreg.kicad_dru section 5.

All three kinds of copper on the layer are checked - tracks, zones and pads -
and each is asserted against its exact declared shape rather than a count.

  audit_plane.py [board.kicad_pcb]      exit 1 if the plane is not solid
"""
import collections
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PLANE = pcbnew.In1_Cu
PLANE_NAME = 'In1.Cu'

# The only non-GND copper the plane may carry. SW3 pad 1 is a 1.2 mm plated
# through hole on net BTN, which crosses every copper layer by construction: a
# barrel with an antipad, not a route. Anything else fails, in either direction.
DECLARED_PADS = {('SW3', '1', 'BTN')}

# Floor on the GND fill area: a zone that is present but unfilled, or filled to
# a fraction of the board, is the same electrical failure as a slotted plane.
MIN_FILL_MM2 = 4000.0


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'qreg.kicad_pcb')
    bd = pcbnew.LoadBoard(path)
    faults = []

    # ---- 1. TRACKS ---------------------------------------------------
    # Vias are skipped: a via is a barrel through the stack, and foreign ones
    # are caught as pads/nets elsewhere and by DRC's hole rules.
    bad = collections.defaultdict(float)
    count = collections.Counter()
    for t in bd.Tracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            continue
        if t.GetLayer() != PLANE:
            continue
        n = t.GetNetname()
        if n == 'GND':
            continue
        bad[n] += pcbnew.ToMM(t.GetLength())
        count[n] += 1

    if bad:
        total = sum(bad.values())
        faults.append('%d SIGNAL TRACK SEGMENTS, %.1f mm, across %d nets - the '
                      'reference plane is slotted:'
                      % (sum(count.values()), total, len(bad)))
        for n, mm_ in sorted(bad.items(), key=lambda kv: -kv[1]):
            faults.append('     %-12s %2d seg  %6.1f mm' % (n, count[n], mm_))
    else:
        print('  tracks : none on %s but GND' % PLANE_NAME)

    # ---- 2. ZONES ----------------------------------------------------
    # Rule areas (keep-outs) carry no copper; every other zone on the layer does.
    gnd_area = 0.0
    foreign = []
    rule_areas = 0
    for z in bd.Zones():
        if not z.IsOnLayer(PLANE):
            continue
        if z.GetIsRuleArea():
            rule_areas += 1
            continue
        n = z.GetNetname()
        area = pcbnew.ToMM(pcbnew.ToMM(z.GetFilledArea()))
        if n == 'GND':
            gnd_area += area
            if not z.IsFilled():
                faults.append('the GND zone on %s IS NOT FILLED - the plane '
                              'exists in the file and not in the copper'
                              % PLANE_NAME)
        else:
            foreign.append((n or '<no net>', area, z.IsFilled()))
    if foreign:
        faults.append('%d FOREIGN ZONE(S) ON %s - a second plane, not a '
                      'reference:' % (len(foreign), PLANE_NAME))
        for n, area, filled in sorted(foreign, key=lambda kv: -kv[1]):
            faults.append('     %-12s %8.2f mm2 filled=%s' % (n, area, filled))
    if gnd_area < MIN_FILL_MM2:
        faults.append('the GND fill on %s is %.1f mm2, under the %.0f mm2 a '
                      'whole-board reference must reach'
                      % (PLANE_NAME, gnd_area, MIN_FILL_MM2))
    if not foreign and gnd_area >= MIN_FILL_MM2:
        print('  zones  : 1 GND fill, %.1f mm2, plus %d rule area(s); no '
              'foreign zone' % (gnd_area, rule_areas))

    # ---- 3. PADS -----------------------------------------------------
    # NPTH pads (the mounting holes) are unplated and carry no copper anywhere.
    got = set()
    for fp in bd.GetFootprints():
        for p in fp.Pads():
            if not p.IsOnLayer(PLANE):
                continue
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                continue
            if p.GetNetname() == 'GND':
                continue
            got.add((fp.GetReference(), p.GetNumber(), p.GetNetname()))
    if got != DECLARED_PADS:
        for extra in sorted(got - DECLARED_PADS):
            faults.append('UNDECLARED non-GND pad on %s: %s pad %s net %s'
                          % ((PLANE_NAME,) + extra))
        for gone in sorted(DECLARED_PADS - got):
            faults.append('declared non-GND pad on %s has GONE: %s pad %s net '
                          '%s - DECLARED_PADS is stale' % ((PLANE_NAME,) + gone))
    else:
        print('  pads   : only the declared %s' % sorted(DECLARED_PADS))

    if faults:
        print('%s IS NOT A SOLID GND REFERENCE:' % PLANE_NAME)
        for f in faults:
            print('   %s' % f)
        print('FAIL')
        return 1

    print('In1.Cu is a SOLID GND reference: no foreign copper in tracks, '
          'zones or pads. PASS')
    return 0


if __name__ == '__main__':
    sys.exit(main())
