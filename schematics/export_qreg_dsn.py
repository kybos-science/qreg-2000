"""Export a Specctra DSN for autorouting, minus the SOFT rule areas.

WHY THIS EXISTS - a trap that cost a full routing cycle to find:

KiCad's DSN exporter writes EVERY rule area out as an unconditional Specctra
`(keepout ...)` on every layer it occupies, and it does this REGARDLESS of the
area's disallow flags. AnalogCore and HVPump both carry all their flags OFF on
purpose - they are net-blind, so switching them on would ban each section's own
tracks, and the actual policing is done by net-aware rules in qreg.kicad_dru.
KiCad's own DRC honours that distinction. The DSN export does not.

The result is silent and looks like a router failure: freerouting is forbidden
from placing copper anywhere in the analog sanctuary or the HV compartment, so
+5VA, N_AV, N_CMP, N_BASE, N_COLL, N_EMIT, +18V, +HV_RAW, N_SW and N_FB all
come back unrouted, and nothing in any log says why.

So the routing copy drops the two SOFT areas and keeps AntennaKeepout, which is
genuinely absolute - there is no legitimate copper under a radiator, and the
router must be told so.

The board on disk is NOT modified: the zones are removed from an in-memory copy
only, and this script never calls SaveBoard. The .dru rules still police the
imported result, so a route that wanders into the sanctuary is caught by DRC
rather than permitted.

Run with KiCad's bundled Python:
  export_qreg_dsn.py [out.dsn]
"""
import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, 'qreg.kicad_pcb')
SOFT_AREAS = {'AnalogCore', 'HVPump'}   # net-blind: policed by qreg.kicad_dru
PLANE_LAYER = 'GND'                     # In1.Cu's name on this board
EDGE_INSET_UM = 350                     # 0.50 board rule - 0.15 router clearance


def _inset(poly, d):
    """Shrink a convex polygon by d: offset each edge inward, intersect."""
    cx = sum(q[0] for q in poly) / len(poly)
    cy = sum(q[1] for q in poly) / len(poly)
    lines = []
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        ex, ey = bx - ax, by - ay
        L = (ex * ex + ey * ey) ** 0.5
        nx, ny = -ey / L, ex / L
        if (cx - ax) * nx + (cy - ay) * ny < 0:
            nx, ny = -nx, -ny
        lines.append((nx, ny, nx * (ax + nx * d) + ny * (ay + ny * d)))
    out = []
    for i in range(n):
        a1, b1, c1 = lines[i - 1]
        a2, b2, c2 = lines[i]
        det = a1 * b2 - a2 * b1
        out.append(((c1 * b2 - c2 * b1) / det, (a1 * c2 - a2 * c1) / det))
    return out


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/qreg.dsn'
    b = pcbnew.LoadBoard(BOARD)

    # Law 1: snapshot before mutation. Zone proxies break after Remove(),
    # even for later fresh calls.
    zones = list(b.Zones())
    dropped = []
    for z in zones:
        if z.GetIsRuleArea() and z.GetZoneName() in SOFT_AREAS:
            dropped.append(z.GetZoneName())
            b.Remove(z)

    if not pcbnew.ExportSpecctraDSN(b, out):
        raise SystemExit(f'DSN export failed: {out}')

    # SECOND DSN DEFECT, and this one is worse than the rule areas.
    # KiCad writes EVERY copper layer as "(type signal)", including In1.Cu,
    # which this design defines as a SOLID UNBROKEN GND REFERENCE with no
    # routing on it at all. Freerouting believes the file, not the docstring,
    # and treats the reference plane as a free layer: the first routed rev B
    # came back with 128 segments and 698 mm of track across 36 non-GND nets
    # on In1 - including USB_DM/USB_DP and the front end's own N_AV, N_CMP and
    # N_REF - while B.Cu got 14 segments. That is a carved-up reference plane
    # under the analogue section, i.e. the classic radiated-emissions failure
    # the four-layer stack existed to avoid, and DRC says nothing about it
    # because nothing is technically violated.
    # Retyping the layer to "power" is what actually stops the router.
    text = open(out).read()
    before = text
    text = re.sub(r'(\(layer ' + re.escape(PLANE_LAYER) + r'\s*\n\s*\(type )signal(\))',
                  r'\1power\2', text, count=1)
    if text == before:
        raise SystemExit(f'could not retype layer {PLANE_LAYER!r} to power in {out}')
    # A wire_keepout over the plane was tried here and REVERTED: freerouting
    # stops connecting GND pads to the plane through it, so the board came
    # back with 90 unrouted instead of 39. Retyping is as far as the DSN can
    # take this; the residual tracks are lifted off the plane afterwards by
    # lift_plane_tracks.py, and qreg.kicad_dru rule 5 proves the result.
    # THIRD DSN DEFECT. KiCad writes the boundary as the true board outline,
    # and freerouting keeps only the NETCLASS clearance (0.15 mm) away from
    # it - not this board's 0.50 mm copper-to-edge rule. The first clean route
    # came back with 17 GND tracks inside the edge keepout, reported as
    # copper_edge_clearance and indistinguishable in the report from U1's 15
    # documented pad overhangs.
    # Insetting the boundary by (0.50 - 0.15) makes the router's own clearance
    # land exactly on our rule.
    m = re.search(r'\(path pcb 0([-\d.\s]+)\)', text)
    if not m:
        raise SystemExit(f'could not find the boundary path in {out}')
    nums = [float(v) for v in m.group(1).split()]
    pts = list(zip(nums[0::2], nums[1::2]))
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    inset = _inset(pts, EDGE_INSET_UM)
    body = '  '.join('%g %g' % q for q in inset + [inset[0]])
    text = text.replace(m.group(0), '(path pcb 0  ' + body + ')', 1)

    open(out, 'w').write(text)

    print(f'exported {out}; dropped soft rule areas: {dropped or "none"}; '
          f'retyped {PLANE_LAYER} -> power (router discouraged; lift_plane_tracks.py finishes the job)')
    print('board on disk unchanged (no SaveBoard) - the .dru rules still apply '
          'to whatever the router hands back.')


if __name__ == '__main__':
    main()
