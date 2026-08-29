"""Insert the VBUS eFuse (U12 + C48/C49/R64/R65/R67) into the routed board.

ALREADY APPLIED - 2026-08-29, commit 66d3f4d. This is a HISTORICAL one-off
record, not a step to run. It is safe to invoke only because step 1 matches
track segments by exact endpoint and raises SystemExit if any of them is
missing; since those cuts were made, a re-run aborts before writing. Kept so
the surgery is auditable, not so it can be repeated.

Owner-approved 2026-08-29. The derivation is docs/EU-COMPLIANCE.md 4.7.9; this
file is the surgery.

WHY A SCRIPT AND NOT THE GENERATOR. gen_qreg_pcb.py rebuilds the board from
scratch and destroys the routing, so a six-part insertion into a routed board
is an EDIT, the same way stitch_qreg.py and lift_plane_tracks.py are. LAW 1
applies throughout: list(board.Tracks()) and list(board.GetFootprints()) are
snapshotted BEFORE any Remove().

WHY IT CONTAINS A ROUTER. The pocket east of U8 looked empty on a
courtyard-based free-space scan and is not: the F.Cu VSYS diagonal crosses its
south-east corner, a +3V3 via sits 1.9 mm from U12's chosen centre, and In2.Cu
carries four USB/3V3 diagonals through the same 8 mm square, so a via placed by
eye lands on one of them about half the time. Rather than hand-check thirty
clearances and get one wrong silently, every new track and via here is placed
by a breadth-first search over a 0.05 mm grid whose free-space test is exact
geometry - rotated-rectangle pads, capsule segments, circular vias - and which
is LAYER-AWARE: a track is tested against its own layer, a via against all
four. Nothing is placed that the search could not prove.

That is one statement of the intent. `kicad-cli pcb drc` is the second and
independent one, and `just pcb-verify` asserts the SHAPE of every exception it
is allowed to report, so a clearance this file got wrong cannot pass quietly.

  add_vbus_efuse.py [--dry-run] [board.kicad_pcb]
"""
import math
import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
FP_LIB = ('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints')

TRACK_W = 0.25          # mm, new signal/power tracks in this block
VIA_D, VIA_DRILL = 0.6, 0.3
CLEAR = 0.15            # board Default netclass copper clearance
GRID = 0.05             # mm, router grid

# ref -> (x, y, rot, footprint)   BOARD coordinates (file = board + 40)
PLACE = {
    # WHERE THIS BLOCK IS NOT, AND WHY. The first site was the pocket east of
    # U8 at board x 65.4, 3 mm from J2's VBUS pads and the obvious answer. The
    # router refused it in all four rotations, and it was right: that pocket is
    # a 2-3 mm band pinched between the +3V3 F.Cu diagonal and its via stub on
    # the north-west (x 63.4-63.8, y 13.1-14.2) and the VSYS F.Cu diagonal on
    # the south-east, and U12's WEST pad column has no escape through either -
    # a 0.6 mm via needs 0.9 mm of gap and the widest available is 0.4 mm. Two
    # of the four rotations also put a pad on the VSYS diagonal outright. That
    # is invisible on a courtyard-based free-space scan, which is what made the
    # pocket look like the answer, and it is the reason this file has a router
    # rather than a coordinate table.
    #
    # THE COST OF MOVING, STATED RATHER THAN BURIED: the unprotected VBUS
    # copper between J2 and the eFuse is now about 16 mm instead of about 3.
    # It is all inside the enclosure and none of it is accessible, but it is
    # real and docs/EU-COMPLIANCE.md 4.7.9 says so in those words.
    'U12': (45.2, 17.0, 0,
            'Package_SON:Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm'),
    # 0603s ROTATED 90, which is what makes two flanking columns fit: the
    # courtyard is 3.05 x 1.55, so upright they are 1.55 wide and 1.55+3.09+
    # 1.55 = 6.19 mm fits the 6.5 mm the pocket has, where three 3.05 mm-wide
    # parts would need 9.19. TI SLVSE57C section 11.1 asks for R_ILM and the
    # EN/UVLO divider to sit at their pins - "the trace routing for the RILM
    # ... must be as short as possible to reduce parasitic effects on the
    # CURRENT LIMIT" - so this is the datasheet's requirement, not tidiness.
    # West column faces U12's EN and IN pads; east column faces ILM and OUT.
    'R65': (42.7, 12.2,  90, 'Resistor_SMD:R_0603_1608Metric'),   # VBUS -> EN
    'R67': (42.7, 15.6,  90, 'Resistor_SMD:R_0603_1608Metric'),   # EN -> GND
    'C48': (42.7, 19.0,  90, 'Capacitor_SMD:C_0603_1608Metric'),  # IN bypass
    'R64': (47.6, 15.6,  90, 'Resistor_SMD:R_0603_1608Metric'),   # ILM
    'C49': (47.6, 19.0,  90, 'Capacitor_SMD:C_0603_1608Metric'),  # OUT
}

# Tracks to DELETE, by (layer, start, end) in board mm. These are the three
# branches that carried VBUS to the loads that are now behind the eFuse.
DELETE = [
    ('F.Cu', (51.050, 14.975), (51.050, 15.850)),   # -> U3.1/U3.2
    ('F.Cu', (57.623, 14.824), (57.623, 16.111)),   # -> Q1 gate
    ('B.Cu', (61.158, 14.358), (64.816, 18.016)),   # -> D3.2 and R27.1
]

# Track/via ENDPOINTS whose copper survives the cut and now belongs to the
# switched node. Everything reachable from these points on the VBUS net is
# re-netted to VBUS_SW; the flood is done on connectivity, not on a list, so a
# segment nobody remembered cannot be left on the wrong net.
RENET_SEEDS = [(51.050, 15.850), (57.623, 16.111), (64.816, 18.016)]

# Connections the router must make: (net, [terminals]). A terminal is
# ('pad', ref, padname) or ('pt', x, y, layer) for a point on existing copper.
# Order matters only for the search; every terminal ends on one net.
LINKS = [
    # VBUS in, from the nearest surviving connector-side copper: the F.Cu
    # vertical that runs C15 down to the old star at (51.050, 14.975).
    # ORDER IS LOAD-BEARING. The router places links in this order and adds
    # each finished path to its own blocking set, so the pins with the least
    # room to escape go FIRST. U12's EN pad sits between the dVdt pad and an IN
    # pad on a 0.5 mm pitch and has one way out; routed after VBUS it has none,
    # and the first run of this list failed on exactly that.
    ('N_EFUSE_EN',  [('pad', 'U12', '2'), ('pad', 'R67', '1')]),
    ('N_EFUSE_EN',  [('pad', 'R65', '2'), ('pad', 'R67', '1')]),
    ('N_EFUSE_ILM', [('pad', 'U12', '7'), ('pad', 'R64', '1')]),
    ('VBUS',        [('pad', 'U12', '3'), ('pt', 51.050, 13.500, 'F.Cu')]),
    ('VBUS',        [('pad', 'U12', '4'), ('pad', 'U12', '3')]),
    ('VBUS',        [('pad', 'C48', '1'), ('pad', 'U12', '4')]),
    ('VBUS',        [('pad', 'R65', '1'), ('pad', 'C48', '1')]),
    # VBUS_SW out, CHAINED west to east so the router walks the loads in the
    # order they sit on the board instead of dragging every one of them back
    # to the capacitor. The old B.Cu run to D3 survives the cut and is
    # re-netted, so the last link only has to reach its via.
    ('VBUS_SW',     [('pad', 'U12', '5'), ('pad', 'C49', '1')]),
    ('VBUS_SW',     [('pt', 51.050, 15.850, 'F.Cu'), ('pad', 'C49', '1')]),
    ('VBUS_SW',     [('pt', 59.062, 17.550, 'F.Cu'), ('pt', 51.050, 15.850, 'F.Cu')]),
    ('VBUS_SW',     [('pt', 64.816, 18.016, 'F.Cu'), ('pt', 59.062, 17.550, 'F.Cu')]),
]

WIN = (40.0, 4.0, 70.0, 28.0)     # router window, board mm


def mm(v):
    return pcbnew.FromMM(v)


def bmm(v):                        # board mm -> internal units (file frame)
    return pcbnew.FromMM(v + 40.0)


def to_board(iu):
    return pcbnew.ToMM(iu) - 40.0


LAYER = {'F.Cu': pcbnew.F_Cu, 'In1.Cu': pcbnew.In1_Cu,
         'In2.Cu': pcbnew.In2_Cu, 'B.Cu': pcbnew.B_Cu}
ROUTE_LAYERS = ['F.Cu', 'B.Cu']
ALL_CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]


# --------------------------------------------------------------- geometry --
def d_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def d_rect(px, py, cx, cy, hx, hy, ang):
    dx, dy = px - cx, py - cy
    ca, sa = math.cos(ang), math.sin(ang)
    lx = dx * ca + dy * sa
    ly = -dx * sa + dy * ca
    return math.hypot(max(abs(lx) - hx, 0.0), max(abs(ly) - hy, 0.0))


def collect_obstacles(bd):
    """Every piece of copper, as exact geometry, with its net and layers."""
    obs = []
    for t in bd.Tracks():
        net = t.GetNetname()
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            obs.append((net, set(ALL_CU), 'c',
                        (to_board(p.x), to_board(p.y)),
                        pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2.0))
        else:
            a, e = t.GetStart(), t.GetEnd()
            obs.append((net, {t.GetLayer()}, 's',
                        ((to_board(a.x), to_board(a.y)),
                         (to_board(e.x), to_board(e.y))),
                        pcbnew.ToMM(t.GetWidth()) / 2.0))
    for f in bd.GetFootprints():
        for pad in f.Pads():
            p = pad.GetPosition()
            sz = pad.GetSize()
            obs.append((pad.GetNetname(),
                        set(l for l in ALL_CU if pad.IsOnLayer(l)), 'r',
                        ((to_board(p.x), to_board(p.y)),
                         (pcbnew.ToMM(sz.x) / 2.0, pcbnew.ToMM(sz.y) / 2.0),
                         math.radians(-pad.GetOrientationDegrees())), 0.0))
    return obs


def obs_dist(o, x, y):
    _net, _ls, kind, d, h = o
    if kind == 'c':
        return math.hypot(x - d[0], y - d[1]) - h
    if kind == 's':
        return d_seg(x, y, d[0][0], d[0][1], d[1][0], d[1][1]) - h
    return d_rect(x, y, d[0][0], d[0][1], d[1][0], d[1][1], d[2])


# ------------------------------------------------------------------ router --
class Router(object):
    """BFS on a 0.05 mm grid, F.Cu + B.Cu, through vias, exact clearances.

    The blocking sets are rasterised ONCE from the exact geometry: for every
    obstacle, every grid cell inside its inflated bounding box gets the true
    distance computed and, if it is under the threshold, that obstacle's NET
    recorded. A cell is then usable by net N if the set of nets blocking it is
    empty or {N}. Two thresholds, because a track and a via are different
    objects: the track threshold is per layer, the via threshold spans all
    four.
    """

    def __init__(self, obs, win, grid=GRID):
        self.g = grid
        self.x0, self.y0, self.x1, self.y1 = win
        self.nx = int((self.x1 - self.x0) / grid) + 1
        self.ny = int((self.y1 - self.y0) / grid) + 1
        self.trk = {l: {} for l in ROUTE_LAYERS}    # (i,j) -> set(nets)
        self.via = {}                               # (i,j) -> set(nets)
        t_thr = CLEAR + TRACK_W / 2.0
        v_thr = CLEAR + VIA_D / 2.0
        for o in obs:
            net, ls, kind, d, h = o
            if kind == 'c':
                bx0, by0, bx1, by1 = d[0] - h, d[1] - h, d[0] + h, d[1] + h
            elif kind == 's':
                bx0 = min(d[0][0], d[1][0]) - h
                bx1 = max(d[0][0], d[1][0]) + h
                by0 = min(d[0][1], d[1][1]) - h
                by1 = max(d[0][1], d[1][1]) + h
            else:
                r = math.hypot(d[1][0], d[1][1])
                bx0, by0, bx1, by1 = d[0][0] - r, d[0][1] - r, d[0][0] + r, d[0][1] + r
            pad = v_thr + grid
            i0 = max(0, int((bx0 - pad - self.x0) / grid))
            i1 = min(self.nx - 1, int((bx1 + pad - self.x0) / grid) + 1)
            j0 = max(0, int((by0 - pad - self.y0) / grid))
            j1 = min(self.ny - 1, int((by1 + pad - self.y0) / grid) + 1)
            if i1 < i0 or j1 < j0:
                continue
            layers_here = [l for l in ROUTE_LAYERS if LAYER[l] in ls]
            for i in range(i0, i1 + 1):
                x = self.x0 + i * grid
                for j in range(j0, j1 + 1):
                    y = self.y0 + j * grid
                    dd = obs_dist(o, x, y)
                    if dd < v_thr:
                        self.via.setdefault((i, j), set()).add(net)
                    if dd < t_thr:
                        for l in layers_here:
                            self.trk[l].setdefault((i, j), set()).add(net)

    def cell(self, x, y):
        return (int(round((x - self.x0) / self.g)),
                int(round((y - self.y0) / self.g)))

    def pos(self, i, j):
        return (self.x0 + i * self.g, self.y0 + j * self.g)

    def free_trk(self, l, ij, net):
        s = self.trk[l].get(ij)
        return s is None or s <= {net}

    def free_via(self, ij, net):
        s = self.via.get(ij)
        return (s is None or s <= {net}) and all(
            self.free_trk(l, ij, net) for l in ROUTE_LAYERS)

    def route(self, net, start, goal):
        """start/goal: (x, y, layer). Returns [(x, y, layer), ...] or None."""
        si, sj = self.cell(start[0], start[1])
        gi, gj = self.cell(goal[0], goal[1])
        S = (si, sj, start[2])
        G = (gi, gj, goal[2])
        seen = {S: None}
        from collections import deque
        q = deque([S])
        moves = [(1, 0), (-1, 0), (0, 1), (0, -1),
                 (1, 1), (1, -1), (-1, 1), (-1, -1)]
        while q:
            cur = q.popleft()
            if cur[0] == G[0] and cur[1] == G[1]:
                # arriving on the goal cell on either layer is enough if a via
                # is legal there; prefer the goal layer.
                if cur[2] == G[2] or self.free_via((cur[0], cur[1]), net):
                    goalstate = cur
                    break
            i, j, l = cur
            for di, dj in moves:
                ni, nj = i + di, j + dj
                if not (0 <= ni < self.nx and 0 <= nj < self.ny):
                    continue
                nxt = (ni, nj, l)
                if nxt in seen:
                    continue
                if not self.free_trk(l, (ni, nj), net):
                    continue
                seen[nxt] = cur
                q.append(nxt)
            other = 'B.Cu' if l == 'F.Cu' else 'F.Cu'
            nxt = (i, j, other)
            if nxt not in seen and self.free_via((i, j), net) \
                    and self.free_trk(other, (i, j), net):
                seen[nxt] = cur
                q.append(nxt)
        else:
            return None
        path = []
        cur = goalstate
        while cur is not None:
            path.append(cur)
            cur = seen[cur]
        path.reverse()
        if path[-1][2] != G[2]:
            path.append((G[0], G[1], G[2]))
        return [(self.pos(i, j)[0], self.pos(i, j)[1], l) for i, j, l in path]

    def occupy(self, path, net):
        """Add a just-placed path to the blocking sets so later nets avoid it."""
        t_thr = CLEAR + TRACK_W / 2.0
        v_thr = CLEAR + VIA_D / 2.0
        pts = path
        for k in range(len(pts)):
            x, y, l = pts[k]
            segs = []
            if k + 1 < len(pts) and pts[k + 1][2] == l:
                segs.append(((x, y), (pts[k + 1][0], pts[k + 1][1])))
            isvia = k + 1 < len(pts) and pts[k + 1][2] != l
            for (a, b) in segs or [((x, y), (x, y))]:
                bx0 = min(a[0], b[0]) - v_thr - self.g
                bx1 = max(a[0], b[0]) + v_thr + self.g
                by0 = min(a[1], b[1]) - v_thr - self.g
                by1 = max(a[1], b[1]) + v_thr + self.g
                i0 = max(0, int((bx0 - self.x0) / self.g))
                i1 = min(self.nx - 1, int((bx1 - self.x0) / self.g) + 1)
                j0 = max(0, int((by0 - self.y0) / self.g))
                j1 = min(self.ny - 1, int((by1 - self.y0) / self.g) + 1)
                for i in range(i0, i1 + 1):
                    px = self.x0 + i * self.g
                    for j in range(j0, j1 + 1):
                        py = self.y0 + j * self.g
                        dd = d_seg(px, py, a[0], a[1], b[0], b[1]) - TRACK_W / 2.0
                        if dd < t_thr:
                            self.trk[l].setdefault((i, j), set()).add(net)
                        if isvia:
                            dv = math.hypot(px - x, py - y) - VIA_D / 2.0
                            if dv < v_thr:
                                self.via.setdefault((i, j), set()).add(net)
                                for ll in ROUTE_LAYERS:
                                    self.trk[ll].setdefault((i, j), set()).add(net)


# ------------------------------------------------------------------- board --
def netlist_map():
    """(ref, pad) -> net, straight out of qreg.net.

    The node form inside `(nets ...)` is `(ref "R43") (pin "1")`. It is NOT the
    `(pin (num "1"))` form, which is what the `(components ...)` section uses
    for a symbol's own pin list. The first version of this matched the second
    form, found nothing anywhere, and every pad came back with no net - which
    surfaced as the router refusing to connect two pads 0.5 mm apart. Asserted
    below rather than trusted, because "parsed nothing" is the shape of failure
    that reads as success.
    """
    txt = open(os.path.join(HERE, 'qreg.net')).read()
    txt = txt[txt.index('(nets'):]
    out = {}
    for m in re.finditer(r'\(name "([^"]+)"\)((?:(?!\(name ")[\s\S])*)', txt):
        net = m.group(1)
        for n in re.finditer(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', m.group(2)):
            out[(n.group(1), n.group(2))] = net
    if len(out) < 300 or out.get(('U12', '5')) != 'VBUS_SW':
        raise SystemExit('netlist_map parsed %d nodes and U12.5=%r; qreg.net is '
                         'not the file this expects - regenerate it with '
                         'gen_qreg_sch.py and kicad-cli sch export netlist'
                         % (len(out), out.get(('U12', '5'))))
    return out


def same(p, q, tol=0.002):
    return abs(p[0] - q[0]) < tol and abs(p[1] - q[1]) < tol


def main():
    args = [a for a in sys.argv[1:]]
    dry = '--dry-run' in args
    args = [a for a in args if a != '--dry-run']
    path = args[0] if args else os.path.join(HERE, 'qreg.kicad_pcb')

    bd = pcbnew.LoadBoard(path)
    tracks = list(bd.Tracks())            # LAW 1
    fps = list(bd.GetFootprints())
    nets = netlist_map()
    fail = []

    def netcode(name):
        n = bd.FindNet(name)
        if n is None:
            n = pcbnew.NETINFO_ITEM(bd, name)
            bd.Add(n)
        return n

    # 1 ---------------------------------------------------------- the cuts --
    doomed = []
    for lay, a, b in DELETE:
        hit = [t for t in tracks
               if t.Type() == pcbnew.PCB_TRACE_T
               and bd.GetLayerName(t.GetLayer()) == lay
               and ((same((to_board(t.GetStart().x), to_board(t.GetStart().y)), a)
                     and same((to_board(t.GetEnd().x), to_board(t.GetEnd().y)), b))
                    or (same((to_board(t.GetStart().x), to_board(t.GetStart().y)), b)
                        and same((to_board(t.GetEnd().x), to_board(t.GetEnd().y)), a)))]
        if len(hit) != 1:
            fail.append('DELETE %s %s->%s matched %d segments, expected 1'
                        % (lay, a, b, len(hit)))
        doomed += hit
    if fail:
        for f in fail:
            print('  ' + f)
        raise SystemExit('refusing to edit: the board is not what this script '
                         'was written against')
    for t in doomed:
        print('  cut  %-5s (%.3f,%.3f)->(%.3f,%.3f)'
              % (bd.GetLayerName(t.GetLayer()),
                 to_board(t.GetStart().x), to_board(t.GetStart().y),
                 to_board(t.GetEnd().x), to_board(t.GetEnd().y)))
        bd.Remove(t)
    tracks = [t for t in tracks if t not in doomed]

    # 2 ------------------------------------------- flood the switched node --
    # Reachability on the surviving VBUS copper from the three seeds. Done as a
    # flood and not as a list, so a segment nobody remembered cannot be left on
    # the wrong net - which on a power rail is a short, not an omission.
    vbus = [t for t in tracks if t.GetNetname() == 'VBUS']
    ends = {}
    for t in vbus:
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            ends[id(t)] = [(to_board(p.x), to_board(p.y))]
        else:
            ends[id(t)] = [(to_board(t.GetStart().x), to_board(t.GetStart().y)),
                           (to_board(t.GetEnd().x), to_board(t.GetEnd().y))]
    live = set(RENET_SEEDS)
    moved = set()
    changed = True
    while changed:
        changed = False
        for t in vbus:
            if id(t) in moved:
                continue
            if any(any(same(e, s) for s in live) for e in ends[id(t)]):
                moved.add(id(t))
                live.update(ends[id(t)])
                changed = True
    sw = netcode('VBUS_SW')
    for t in vbus:
        if id(t) in moved:
            t.SetNet(sw)
    print('  re-netted %d VBUS segments/vias to VBUS_SW' % len(moved))
    # And the pads that moved with them.
    for f in fps:
        for pad in f.Pads():
            want = nets.get((f.GetReference(), pad.GetPadName()))
            if want and pad.GetNetname() != want:
                pad.SetNet(netcode(want))
                print('  pad  %s.%s  %s' % (f.GetReference(), pad.GetPadName(), want))

    # 3 ------------------------------------------------------ new footprints --
    placed = {}
    for ref, (x, y, rot, fpid) in PLACE.items():
        lib, name = fpid.split(':', 1)
        fp = pcbnew.FootprintLoad(os.path.join(FP_LIB, lib + '.pretty'), name)
        if fp is None:
            raise SystemExit('cannot load footprint %s' % fpid)
        fp.SetPosition(pcbnew.VECTOR2I(bmm(x), bmm(y)))
        fp.SetOrientationDegrees(rot)
        fp.SetReference(ref)
        fp.SetValue(dict(U12='TPS259531', R64='1.78k', R65='100k',
                         R67='43.2k', C48='100nF', C49='1uF')[ref])
        bd.Add(fp)
        for pad in fp.Pads():
            want = nets.get((ref, pad.GetPadName()))
            if want is None:
                if pad.GetPadName() in ('', '9') and ref == 'U12':
                    want = 'GND'
                else:
                    continue
            pad.SetNet(netcode(want))
        placed[ref] = fp
        print('  place %-4s at board (%.3f, %.3f) rot %d' % (ref, x, y, rot))

    # 4 ---------------------------------------------------------- the router --
    # LAW 1, THE OTHER HALF. Snapshotting before Remove() protects the objects
    # you already hold; it does NOT make a proxy fetched AFTER an Add() sound.
    # The first version of this read the obstacle model straight off the
    # mutated board and every pad came back with an empty net name, so every
    # cell in the window looked blocked by a net called "" and the router found
    # no route anywhere - including between two pads 0.5 mm apart on the same
    # net, which is what gave it away. Write the mutated board out and read it
    # back, and the model is of a real file rather than of a bag of proxies.
    stage = path + '.efuse-stage.kicad_pcb'
    pcbnew.SaveBoard(stage, bd)
    bd = pcbnew.LoadBoard(stage)
    os.remove(stage)
    # SaveBoard writes a companion .kicad_pro beside the board, so the staging
    # file leaves one behind too. Remove it: an untracked qreg.kicad_pcb.*.pro
    # sitting next to the real project is exactly the kind of near-identical
    # file somebody restores from by mistake.
    if os.path.exists(stage[:-len('.kicad_pcb')] + '.kicad_pro'):
        os.remove(stage[:-len('.kicad_pcb')] + '.kicad_pro')
    placed = {r: bd.FindFootprintByReference(r) for r in PLACE}

    def netcode(name):                      # rebind: the board object changed
        n = bd.FindNet(name)
        if n is None:
            n = pcbnew.NETINFO_ITEM(bd, name)
            bd.Add(n)
        return n

    obs = collect_obstacles(bd)
    R = Router(obs, WIN)
    added = []

    # 4b ------------------------------------------------ U12 exposed-pad vias --
    # Same treatment U11 gets: GND vias in the thermal pad, so the eFuse's
    # 34 mOhm FET has a path to the In1 plane and not only to the F.Cu pour.
    #
    # THESE ARE CHOSEN BEFORE THE LINKS AND NOT AFTER. Routed last, they had
    # nowhere to go: the router had already run VBUS on B.Cu under the exposed
    # pad, which is a perfectly good route and blocks every via seat in it.
    # The pad with the least freedom goes first, the same reason the link order
    # below is what it is.
    #
    # THESE GO THROUGH THE SAME CHECKER AS EVERYTHING ELSE. The first version
    # placed them blind at the pad centre +/-0.4 mm, because "it is inside the
    # part's own pad, what could it hit" - and DRC came back with two
    # shorting_items: one via landed on BIT_A on In2.Cu and the other on a
    # VBUS track on B.Cu. A via is a THROUGH feature and the pad it sits in is
    # on ONE layer. Exactly the assumption stitch_qreg.py already records
    # having made once.
    gnd = netcode('GND')
    ux, uy = PLACE['U12'][0], PLACE['U12'][1]
    seats = []
    step = 0.05
    n = int(0.7 / step)
    for a in range(-n, n + 1):
        for b in range(-n, n + 1):
            x, y = ux + a * step, uy + b * step
            ij = R.cell(x, y)
            if not R.free_via(ij, 'GND'):
                continue
            if any(math.hypot(x - sx, y - sy) < 0.75 for sx, sy in seats):
                continue
            seats.append((x, y))
            if len(seats) == 2:
                break
        if len(seats) == 2:
            break
    if not seats:
        fail.append('no legal GND via seat inside U12 exposed pad - the eFuse '
                    'would have only the F.Cu pour for a thermal and return '
                    'path. Move U12 or widen the search.')
    for x, y in seats:
        v = pcbnew.PCB_VIA(bd)
        v.SetPosition(pcbnew.VECTOR2I(bmm(x), bmm(y)))
        v.SetDrill(mm(VIA_DRILL))
        v.SetWidth(mm(VIA_D))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetNet(gnd)
        bd.Add(v)
        print('  GND via in U12 exposed pad at board (%.3f, %.3f)' % (x, y))
    for x, y in seats:
        R.occupy([(x, y, 'F.Cu'), (x, y, 'B.Cu')], 'GND')



    def pad_pt(ref, name):
        fp = placed.get(ref) or bd.FindFootprintByReference(ref)
        for p in fp.Pads():
            if p.GetPadName() == name:
                q = p.GetPosition()
                return (to_board(q.x), to_board(q.y), 'F.Cu')
        raise SystemExit('no pad %s.%s' % (ref, name))

    def term(t):
        if t[0] == 'pad':
            return pad_pt(t[1], t[2])
        return (t[1], t[2], t[3])

    for net, terms in LINKS:
        a, b = term(terms[0]), term(terms[1])
        p = R.route(net, a, b)
        if p is None:
            fail.append('NO ROUTE for %s  %s -> %s' % (net, a[:2], b[:2]))
            continue
        R.occupy(p, net)
        added.append((net, p))
        vias = sum(1 for k in range(len(p) - 1) if p[k][2] != p[k + 1][2])
        L = sum(math.hypot(p[k + 1][0] - p[k][0], p[k + 1][1] - p[k][1])
                for k in range(len(p) - 1) if p[k][2] == p[k + 1][2])
        print('  route %-12s (%.2f,%.2f)->(%.2f,%.2f)  %.2f mm, %d via'
              % (net, a[0], a[1], b[0], b[1], L, vias))
    if fail:
        for f in fail:
            print('  ' + f)
        raise SystemExit('refusing to save: %d link(s) unrouted' % len(fail))

    # 5 --------------------------------------------------------- emit copper --
    def emit(net, p):
        n = netcode(net)
        k = 0
        while k < len(p) - 1:
            if p[k][2] != p[k + 1][2]:
                v = pcbnew.PCB_VIA(bd)
                v.SetPosition(pcbnew.VECTOR2I(bmm(p[k][0]), bmm(p[k][1])))
                v.SetDrill(mm(VIA_DRILL))
                v.SetWidth(mm(VIA_D))
                v.SetViaType(pcbnew.VIATYPE_THROUGH)
                v.SetNet(n)
                bd.Add(v)
                k += 1
                continue
            # merge collinear runs so the board does not fill with 0.05 stubs
            j = k + 1
            dx = p[j][0] - p[k][0]
            dy = p[j][1] - p[k][1]
            while j + 1 < len(p) and p[j + 1][2] == p[k][2]:
                ex, ey = p[j + 1][0] - p[j][0], p[j + 1][1] - p[j][1]
                if abs(ex - dx) > 1e-9 or abs(ey - dy) > 1e-9:
                    break
                j += 1
            t = pcbnew.PCB_TRACK(bd)
            t.SetStart(pcbnew.VECTOR2I(bmm(p[k][0]), bmm(p[k][1])))
            t.SetEnd(pcbnew.VECTOR2I(bmm(p[j][0]), bmm(p[j][1])))
            t.SetWidth(mm(TRACK_W))
            t.SetLayer(LAYER[p[k][2]])
            t.SetNet(n)
            bd.Add(t)
            k = j
    for net, p in added:
        emit(net, p)

    if dry:
        print('DRY RUN - nothing written')
        return 0
    pcbnew.ZONE_FILLER(bd).Fill(bd.Zones())
    pcbnew.SaveBoard(path, bd)
    print('saved %s' % path)
    print('NOW RUN restore_qreg_pro.py - SaveBoard just clobbered the netclasses.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
