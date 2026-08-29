"""The connections the autorouter cannot make, added by hand.

!! WARNING - NOT IDEMPOTENT. DO NOT RE-RUN ON THE CURRENT BOARD. !!

This is a finish step of route_pipeline.sh and it assumes it is running on a
freshly-routed board that does not have these four links yet. It has NO
guard: it adds the four tracks unconditionally at hard-coded coordinates and
calls SaveBoard. Running it a second time stacks duplicate overlapping copper
on the live board and clobbers qreg.kicad_pro's netclasses (run
restore_qreg_pro.py afterwards if you ever do save the board).

These four links are already present in the board on disk. There is no reason
to run this file by hand.

All four are on 0.5 mm-pitch packages, where the escape corridor is narrower
than anything freerouting will attempt:

  U3.1  - U3.2    VBUS       adjacent pads on the MSOP-10 charger
  U3.9  - U3.10   VBAT_PROT  ditto
  U11.1 - EP      GND        WSON-8 corner pad to its own thermal pad
  U11.8 - EP      GND        ditto

Each is a straight hop between pads that are already touching distance apart;
the router left them because it plans escapes, not intra-package ties. Width
is 0.30 rather than the Power class's 0.35 so the run clears the NEXT pin's
land by 0.175 mm instead of exactly 0.15 - see the arithmetic in the code.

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
    # These two are 0.20 wide, the board minimum, not the usual 0.30. U11 is
    # a WSON-8 on 0.50 mm pitch: pad 8 spans y 41.125-41.375 and its
    # neighbour pad 7 starts at 41.625, while VSYS wraps the north face at
    # y 40.78 on its way round to pad 7. On the pad centreline that leaves
    # w/2 <= 0.17 against VSYS - a 0.30 track misses by 0.02 mm, which is
    # what DRC caught. Moving the link off-centre does not help: it runs into
    # pad 7 and N_CFLY_N instead. Narrowing does, with 0.22 mm to spare, and
    # costs nothing on a GND stub that carries no current.
    # y 41.30 on this one, 0.05 off centre: VSYS is a Power-class 0.35 track
    # here and the centreline left 0.1409 against the 0.15 rule. Pad 1 spans
    # 41.125-41.375 and the thermal pad starts at 41.20, so 41.30 sits on
    # both with room to spare at either end.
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
