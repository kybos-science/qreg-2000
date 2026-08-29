"""Remove the VBUS_SW via that lands 0.018 mm from an existing one.

ALREADY APPLIED - 2026-08-29, commit 7aad8fc. HISTORICAL one-off record, not
a step to run. It requires all four targets to match to 1e-4 mm and exits 2
with "REFUSING:" otherwise; the via it removes is already gone, so a re-run
refuses. Note it hard-codes an absolute path to this checkout.

WHAT IS WRONG. add_vbus_efuse.py routed Q1's gate onto VBUS_SW by dropping a
NEW via at (104.600, 58.250) and hopping to it on F.Cu from the pre-existing
autorouter via at (104.816, 58.0161). The two centres are 0.3184 mm apart and
both drills are 0.30 mm, so there is 0.0184 mm of laminate between the holes -
against this board's own declared min_hole_to_hole of 0.25 mm. The drill breaks
into the neighbouring hole; the barrels cannot be plated as two vias.

WHY NOTHING CAUGHT IT. The two vias are on the SAME NET, so every clearance
test - the router's own exact-geometry free-space test included - is correctly
satisfied at zero separation. hole-to-hole is the one constraint that is not
net-scoped, and KiCad 10 files it as a WARNING, so `just pcb-verify`, which
counts errors, went green with the defect on the board.

THE FIX. Delete the new via and the two F.Cu stubs that reach it (both stubs
lie inside the surviving via's own 0.6 mm land, so they carry nothing), and
walk the B.Cu run to the surviving via instead. The replacement copper is
entirely inside the union of the two vias' existing lands, so no clearance
anywhere on the board can get worse.

Run:  <kicad python> schematics/fix_vbus_sw_hole_pair.py [--inject-<n>]
      then schematics/restore_qreg_pro.py, then DRC.
"""
import sys, math
import pcbnew

MM = 1e6
BOARD = 'schematics/qreg.kicad_pcb'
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
