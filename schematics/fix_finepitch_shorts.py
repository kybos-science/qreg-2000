"""The connections the autorouter cannot make, added by hand.

NOT IDEMPOTENT - run exactly once per route, as a finish step of
route_pipeline.sh. It adds the four tracks unconditionally at hard-coded
coordinates and calls SaveBoard, so a second run stacks duplicate overlapping
copper. The links are already present in the board on disk.

All four are intra-package ties on 0.5 mm-pitch parts, which the router leaves
because it plans escapes:

  U3.1  - U3.2    VBUS       adjacent pads on the MSOP-10 charger
  U3.9  - U3.10   VBAT_PROT  ditto
  U11.1 - EP      GND        WSON-8 corner pad to its own thermal pad
  U11.8 - EP      GND        ditto

Width is 0.30 rather than the Power class's 0.35 so a run clears the next pin's
land by 0.175 mm instead of exactly 0.15.

SaveBoard clobbers qreg.kicad_pro's netclasses; run restore_qreg_pro.py after.

  fix_finepitch_shorts.py [board.kicad_pcb]
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
W = 0.30

# (net, x1, y1, x2, y2) in board mm
LINKS = [
    ('VBUS',      49.90, 17.00, 49.90, 17.50),
    ('VBAT_PROT', 54.10, 17.00, 54.10, 17.50),
    # These two are 0.20 wide, the board minimum: U11's WSON-8 pads sit on
    # 0.50 mm pitch with VSYS wrapping the north face at y 40.78, which leaves
    # w/2 <= 0.17 against the 0.15 clearance rule. The first also runs 0.05 off
    # the pad centreline, where pad 1 (41.125-41.375) and the thermal pad
    # (from 41.20) both still have room. Narrowing costs nothing on a GND stub.
    ('GND',       53.05, 41.30, 53.75, 41.30, 0.20),
    ('GND',       54.95, 41.25, 54.25, 41.25, 0.20),
]

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'qreg.kicad_pcb')
    bd = pcbnew.LoadBoard(path)
    mm = pcbnew.FromMM
    for link in LINKS:
        net, x1, y1, x2, y2 = link[:5]
        w = link[5] if len(link) > 5 else W
        ni = bd.FindNet(net)
        if ni is None:
            raise SystemExit('no such net: %s' % net)
        t = pcbnew.PCB_TRACK(bd)
        t.SetStart(pcbnew.VECTOR2I(mm(40 + x1), mm(40 + y1)))
        t.SetEnd(pcbnew.VECTOR2I(mm(40 + x2), mm(40 + y2)))
        t.SetWidth(mm(w))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(ni)
        bd.Add(t)
        print('  linked %-10s (%.2f,%.2f)-(%.2f,%.2f) w=%.2f'
              % (net, x1, y1, x2, y2, w))
    pcbnew.ZONE_FILLER(bd).Fill(bd.Zones())
    pcbnew.SaveBoard(path, bd)
    print('saved %s' % path)
    print('NOW RUN restore_qreg_pro.py - SaveBoard clobbered the netclasses.')

if __name__ == '__main__':
    main()
