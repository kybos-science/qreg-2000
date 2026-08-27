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
# Net-blind areas policed by qreg.kicad_dru - they must NOT reach the DSN,
# where KiCad writes every rule area as an unconditional keepout. The two
# guards were added 2026-08-28 and immediately reproduced the docstring's
# trap: exported as hard F.Cu/In2 keepouts over the sanctuary, they made
# the router leave the ENTIRE front end unrouted (60 connections) while
# the trespasser check read the resulting emptiness as 'clean'.
SOFT_AREAS = {'AnalogCore', 'HVPump', 'AnalogGuardF', 'AnalogGuardIn2'}
PLANE_LAYER = 'GND'                     # In1.Cu's name on this board
EDGE_INSET_UM = 350
# Must match ANALOG_CORE['rect'] in gen_qreg_pcb.py.
ANALOG_CORE_MM = (2.0, 2.0, 38.0, 42.0)   # must match gen_qreg_pcb.ANALOG_CORE


def _balanced(text, start):
    """End index of the s-expression whose '(' is at `start`."""
    depth = 0
    for k in range(start, len(text)):
        if text[k] == '(':
            depth += 1
        elif text[k] == ')':
            depth -= 1
            if depth == 0:
                return k + 1
    raise ValueError('unbalanced')


def _drop_all(text, opener):
    """Remove every balanced s-expression beginning with `opener`."""
    while True:
        i = text.find(opener)
        if i < 0:
            return text
        j = _balanced(text, i)
        # swallow the whitespace/newline the block sat on
        k = i
        while k > 0 and text[k - 1] in ' \t':
            k -= 1
        if k > 0 and text[k - 1] == '\n':
            k -= 1
        text = text[:k] + text[j:]


def _drop_layer(text, name):
    """Remove a copper layer from the DSN completely: its declaration, its
    plane, its keepouts, and its shape in every padstack. Then renumber the
    surviving layers so their (index N) is still 0..n-1, which freerouting
    uses to order the stack."""
    text = _drop_all(text, '(layer %s\n' % name)
    text = _drop_all(text, '(plane GND (polygon %s ' % name)
    text = _drop_all(text, '(keepout "" (polygon %s ' % name)
    for shape in ('circle', 'path', 'polygon', 'rect'):
        text = _drop_all(text, '(shape (%s %s ' % (shape, name))
    if '(layer %s' % name in text:
        raise SystemExit('layer %s survived the drop' % name)
    # renumber
    n = [0]

    def _renum(m):
        out = '(index %d)' % n[0]
        n[0] += 1
        return out
    text = re.sub(r'\(index \d+\)', _renum, text)
    return text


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
    """Two passes, and the fence is what separates them.

    PASS 1 (no fence): the router gets the whole board and finishes it. The
    sanctuary is not fenced, so the analogue section's own local nets route
    normally - but nothing stops a long haul taking the short diagonal
    across it, and the pump clock did exactly that.

    PASS 2 (--fence-analog): the offending nets are deleted from the routed
    board, and the sanctuary is fenced on ALL THREE routable layers. The rest
    of the board is already wiring in the DSN, so the router only has the
    deleted nets to do - and now it must go around. Fencing on pass 1 instead
    just starves the front end of layers and it comes back unfinished.
    """
    args = [a for a in sys.argv[1:] if a != '--fence-analog']
    fence = '--fence-analog' in sys.argv[1:]
    out = args[0] if args else '/tmp/qreg.dsn'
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

    # SECOND DSN DEFECT, and the one that matters most.
    # KiCad writes EVERY copper layer as "(type signal)", including In1.Cu,
    # which this design defines as a SOLID UNBROKEN GND REFERENCE. Freerouting
    # believes the file, not the docstring, and the first routed rev B came
    # back with 128 segments across 36 nets on the reference plane - USB_DP
    # and the post-x50 analogue node N_CMP among them. That plane is what the
    # whole EMC argument rests on: a track there cuts a slot in the return
    # path, and rev B's RED Art. 3(1)(b) assessment runs the radio and the
    # converter together, so the re-test would be ours to pay for.
    #
    # Two weaker fixes were tried and are recorded so nobody repeats them:
    #   retyping the layer to "(type power)"  -> 128 segments down to 76, not 0
    #   adding a (wire_keepout) over the plane -> router stops connecting GND
    #                                             pads to it, 90 unrouted
    # The fix that works is to NOT GIVE THE ROUTER THE LAYER AT ALL. It routes
    # a three-layer board (F.Cu / PWR / B.Cu); KiCad still fills In1 as solid
    # GND, and every via is a through via that passes it with an anti-pad.
    text = open(out).read()
    text = _drop_layer(text, PLANE_LAYER)

    # FOURTH: the sanctuary is invisible to the router, by our own doing.
    # SOFT_AREAS drops AnalogCore from the DSN so the router is not forbidden
    # to place the analogue section's OWN copper - but nothing then stops a
    # hostile net taking the short diagonal across it. The pump clock did
    # exactly that: PUMP_A and PUMP_B ran north-east to south-west straight
    # through the front end, vias and all, and only the .dru audit caught it.
    #
    # The fix is asymmetric on purpose. A keep-out on the INNER and BOTTOM
    # layers only:
    #   * the analogue section's own nets are all short, local and on F.Cu
    #     (its parts are on F.Cu), so they lose nothing;
    #   * a long haul crossing the sanctuary needs to dive to In2 or B.Cu to
    #     get past the component field, and now it cannot, so the cheapest
    #     path becomes going around.
    # A keep-out on all four layers would have forbidden the front end its own
    # copper, which is the mistake SOFT_AREAS exists to avoid.
    if fence:
        # Per-layer growth mirrors the guard rule areas the .dru enforces
        # (AnalogGuardF +1.0 mm on F.Cu, AnalogGuardIn2 +2.0 mm on In2/PWR;
        # B.Cu deliberately relaxed to the bare rect). Fencing only the bare
        # rect makes the router place copper the guards then condemn.
        anchor = '    (keepout "" (polygon F.Cu 0'
        i = text.index(anchor)
        fences = ''
        for lay, grow in (('F.Cu', 1.0), ('PWR', 2.0), ('B.Cu', 0.0)):
            ax1, ay1, ax2, ay2 = ANALOG_CORE_MM
            ax1, ay1, ax2, ay2 = ax1 - grow, ay1 - grow, ax2 + grow, ay2 + grow
            poly = '  '.join('%g %g' % (1000 * (x + 40), -1000 * (y + 40))
                             for x, y in ((ax1, ay1), (ax2, ay1), (ax2, ay2),
                                          (ax1, ay2), (ax1, ay1)))
            fences += '    (keepout "" (polygon %s 0  %s))\n' % (lay, poly)
        text = text[:i] + fences + text[i:]

    # THIRD DSN DEFECT. KiCad writes the boundary as the true board outline,
    # and freerouting keeps only the NETCLASS clearance (0.15 mm) from it -
    # not this board's 0.50 mm copper-to-edge rule. Without this, 17 GND
    # tracks land inside the edge keepout and are reported as
    # copper_edge_clearance, indistinguishable from U1's 15 documented ones.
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
          f'dropped layer {PLANE_LAYER} from the router stack; boundary inset '
          f'{EDGE_INSET_UM} um; analog fence {"ON" if fence else "off"}')
    print('board on disk unchanged (no SaveBoard) - the .dru rules still apply '
          'to whatever the router hands back.')


if __name__ == '__main__':
    main()
