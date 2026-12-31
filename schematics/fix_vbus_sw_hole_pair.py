"""Removes the VBUS_SW via that lands 0.0184 mm from an existing one.

APPLIED. This is a record, not a step: it is not in route_pipeline.sh and a
re-route discards its copper. It requires all four targets to match to
1e-4 mm and exits 2 with "REFUSING:" otherwise, so a re-run refuses. It
uses the board next to this script.

The pair: a via at (104.600, 58.250) and the autorouter via at
(104.816, 58.0161), centres 0.3184 mm apart with 0.30 mm drills, leaving
0.0184 mm of laminate against a declared min_hole_to_hole of 0.25 mm. Both
vias are on the same net, so every net-scoped clearance test is satisfied;
hole_to_hole is not net-scoped and KiCad files it at warning severity.

The fix deletes the new via and the two F.Cu stubs reaching it (both lie
inside the surviving via's own 0.6 mm land) and walks the B.Cu run to the
surviving via. The replacement copper is entirely inside the union of the two
vias' existing lands.

Run:  <kicad python> schematics/fix_vbus_sw_hole_pair.py [--inject-<n>]
      then schematics/restore_qreg_pro.py, then DRC.
"""
import sys, math
from pathlib import Path

import pcbnew

MM = 1e6
BOARD = str(Path(__file__).resolve().with_name('qreg.kicad_pcb'))
KEEP = (104.816, 58.0161)     # pre-existing via, survives
DROP = (104.600, 58.250)      # via added by add_vbus_efuse.py, removed
NET  = 'VBUS_SW'

# F.Cu stubs that only exist to reach DROP. Both lie inside KEEP's 0.6 land.
STUBS = [((104.800, 58.000), (104.800, 58.050)),
         ((104.800, 58.050), (104.600, 58.250))]
# The B.Cu run that starts at DROP and must start at KEEP's x instead.
RUN   = ((104.600, 58.250), (99.750, 58.250))

inject = next((a for a in sys.argv[1:] if a.startswith('--inject')), None)
if inject == '--inject-1':      # a DROP coordinate that matches nothing
    DROP = (104.600, 58.260)
if inject == '--inject-2':      # a RUN that matches nothing
    RUN = ((104.600, 58.251), (99.750, 58.250))
if inject == '--inject-3':      # a stub that matches nothing
    STUBS[0] = ((104.801, 58.000), (104.800, 58.050))

def close(a, b, tol=1e-4):
    return abs(a[0]-b[0]) < tol and abs(a[1]-b[1]) < tol

bd = pcbnew.LoadBoard(BOARD)

# LAW 1: snapshot before any mutation. Proxies break after Remove().
tracks = list(bd.GetTracks())
fps    = list(bd.GetFootprints())

drop_via = None; keep_via = None; stub_items = []; run_item = None
for t in tracks:
    s = (t.GetStart().x/MM, t.GetStart().y/MM)
    e = (t.GetEnd().x/MM,   t.GetEnd().y/MM)
    if t.GetClass() == 'PCB_VIA':
        if close(s, DROP): drop_via = t
        if close(s, KEEP): keep_via = t
        continue
    lay = bd.GetLayerName(t.GetLayer())
    if t.GetNetname() != NET: continue
    for a, b in STUBS:
        if lay == 'F.Cu' and ((close(s,a) and close(e,b)) or (close(s,b) and close(e,a))):
            stub_items.append(t)
    if lay == 'B.Cu' and ((close(s,RUN[0]) and close(e,RUN[1])) or
                          (close(s,RUN[1]) and close(e,RUN[0]))):
        run_item = t

# REFUSE unless every single target was found. A partial match here would
# leave the net broken, and a script that half-applies is worse than one that
# does not run.
problems = []
if drop_via is None: problems.append(f'via to remove not found at {DROP}')
if keep_via is None: problems.append(f'via to keep not found at {KEEP}')
if len(stub_items) != len(STUBS):
    problems.append(f'expected {len(STUBS)} F.Cu stubs, matched {len(stub_items)}')
if run_item is None: problems.append(f'B.Cu run not found at {RUN}')
if problems:
    for p in problems: print('REFUSING:', p)
    sys.exit(2)

kx, ky = KEEP
w = run_item.GetWidth()

# 1. walk the B.Cu run's DROP-side end across to KEEP's x
if close((run_item.GetStart().x/MM, run_item.GetStart().y/MM), RUN[0]):
    run_item.SetStart(pcbnew.VECTOR2I(int(kx*MM), int(RUN[0][1]*MM)))
else:
    run_item.SetEnd(pcbnew.VECTOR2I(int(kx*MM), int(RUN[0][1]*MM)))

# 2. new B.Cu link from that point down onto KEEP - 0.234 mm, wholly inside
#    KEEP's own 0.6 mm land plus the removed via's land
link = pcbnew.PCB_TRACK(bd)
link.SetStart(pcbnew.VECTOR2I(int(kx*MM), int(RUN[0][1]*MM)))
link.SetEnd(pcbnew.VECTOR2I(int(kx*MM), int(ky*MM)))
link.SetWidth(w)
link.SetLayer(bd.GetLayerID('B.Cu'))
link.SetNetCode(keep_via.GetNetCode())
bd.Add(link)

# 3. remove the offending via and its two dead F.Cu stubs
for t in stub_items + [drop_via]:
    bd.Remove(t)

pcbnew.ZONE_FILLER(bd).Fill(bd.Zones())
pcbnew.SaveBoard(BOARD, bd)
print(f'removed via {DROP}, kept {KEEP}, walked B.Cu run and added a '
      f'{abs(RUN[0][1]-ky):.4f} mm link at x={kx}')
print('NOW RUN restore_qreg_pro.py - SaveBoard just clobbered the netclasses.')
