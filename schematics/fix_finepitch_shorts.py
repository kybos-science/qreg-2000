"""Four connections the autorouter cannot make, added by hand.

All four are on 0.5 mm-pitch packages, where the escape corridor is narrower
than anything freerouting will attempt:

  U3.1  - U3.2    VBUS       adjacent pads on the MSOP-10 charger
  U3.9  - U3.10   VBAT_PROT  ditto
  U11.1 - EP      GND        WSON-8 corner pad to its own thermal pad
  U11.8 - EP      GND        ditto
  C3.2  - R5.2    N_BASE     adjacent parts on a sanctuary row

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
    ('GND',       53.05, 41.25, 53.75, 41.25),
    ('GND',       54.95, 41.25, 54.25, 41.25),
    # C3 pad 2 to R5 pad 2. The router left the last 4 mm because AnalogCore
    # is barred on In2 and B.Cu, so it had only F.Cu and the component field
    # is dense. It goes NORTH of the row, not along it: R5's own body and its
    # +5VA pad sit directly between the two, and the straight hop shorted
    # N_BASE to +5VA. Detour clears the test-point row (courtyards end y 4.30)
    # by 0.375 mm and the component row (tops y 5.22) by 0.295 mm.
    # It goes SOUTH: the north corridor is 0.51 mm wide between the
    # test-point courtyards (bottom y 4.30) and a +5VA run at y 4.81, and a
    # 0.25 mm track with 0.15 clearance needs 0.55. South of the row there is
    # 0.695 mm to the component bottoms and 0.685 to the +5VA run at y 8.41.
    # Kept on F.Cu deliberately - a via here would hang capacitance on the
    # transistor's base, which is a high-impedance node by design.

]

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'qreg.kicad_pcb')
    bd = pcbnew.LoadBoard(path)
    mm = pcbnew.FromMM
    for net, x1, y1, x2, y2 in LINKS:
        ni = bd.FindNet(net)
        if ni is None:
            raise SystemExit('no such net: %s' % net)
        t = pcbnew.PCB_TRACK(bd)
        t.SetStart(pcbnew.VECTOR2I(mm(40 + x1), mm(40 + y1)))
        t.SetEnd(pcbnew.VECTOR2I(mm(40 + x2), mm(40 + y2)))
        t.SetWidth(mm(W))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(ni)
        bd.Add(t)
        print('  linked %-10s (%.2f,%.2f)-(%.2f,%.2f)' % (net, x1, y1, x2, y2))
    pcbnew.ZONE_FILLER(bd).Fill(bd.Zones())
    pcbnew.SaveBoard(path, bd)
    print('saved %s' % path)
    print('NOW RUN restore_qreg_pro.py - SaveBoard clobbered the netclasses.')

if __name__ == '__main__':
    main()
