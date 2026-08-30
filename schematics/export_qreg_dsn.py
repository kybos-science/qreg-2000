"""Export a Specctra DSN for autorouting, minus the SOFT rule areas.

KiCad's DSN exporter writes every rule area as an unconditional Specctra
`(keepout ...)` on every layer it occupies, ignoring the area's disallow flags.
The net-blind areas in SOFT_AREAS are therefore dropped from the routing copy
and left to the net-aware rules in qreg.kicad_dru; AntennaKeepout is absolute
and stays.

The board on disk is not modified: zones are removed from an in-memory copy and
this script never calls SaveBoard.

Run with KiCad's bundled Python:
  export_qreg_dsn.py [out.dsn] [--fence-analog]
"""
import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, 'qreg.kicad_pcb')
# Net-blind areas policed by qreg.kicad_dru. They must not reach the DSN, where
# KiCad writes every rule area as an unconditional keepout.
SOFT_AREAS = {'AnalogCore', 'HVPump', 'AnalogGuardF', 'AnalogGuardIn2'}
PLANE_LAYER = 'GND'                     # In1.Cu's name on this board
EDGE_INSET_UM = 350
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
    """Export the DSN. Routing is a two-pass process.

    Pass 1 (no fence) routes the whole board. Pass 2 (--fence-analog) is run
    after deleting the nets that crossed the sanctuary; the rest of the board
    is already wiring in the DSN, so the router only redoes those, and the
    fence forces them around. Fencing on pass 1 starves the front end of layers
    and it comes back unfinished.
    """
    args = [a for a in sys.argv[1:] if a != '--fence-analog']
    fence = '--fence-analog' in sys.argv[1:]
    out = args[0] if args else '/tmp/qreg.dsn'
    b = pcbnew.LoadBoard(BOARD)

    # Snapshot before mutation: zone proxies break after Remove(), including
    # proxies fetched fresh afterwards.
    zones = list(b.Zones())
    dropped = []
    for z in zones:
        if z.GetIsRuleArea() and z.GetZoneName() in SOFT_AREAS:
            dropped.append(z.GetZoneName())
            b.Remove(z)

    if not pcbnew.ExportSpecctraDSN(b, out):
        raise SystemExit(f'DSN export failed: {out}')

    # KiCad writes every copper layer as "(type signal)", including In1.Cu,
    # which is a solid unbroken GND reference here and must carry no tracks.
    # Withholding the layer is the only way to enforce that: retyping it to
    # "(type power)" or covering it with a (wire_keepout) both fail. The router
    # sees a three-layer board (F.Cu / PWR / B.Cu); KiCad still fills In1 as
    # solid GND, and every via passes it as a through via with an anti-pad.
    text = open(out).read()
    text = _drop_layer(text, PLANE_LAYER)

    # SOFT_AREAS leaves the sanctuary invisible to the router, so a long haul
    # can take the short diagonal across the front end. The fence stops that.
    # It is deliberately asymmetric: the analogue section's own nets are short,
    # local and on F.Cu, while a net crossing the sanctuary must dive to In2 or
    # B.Cu to clear the component field, so growing the inner layers makes
    # going around the cheapest path without denying the front end its copper.
    if fence:
        # Per-layer growth mirrors the guard rule areas the .dru enforces:
        # AnalogGuardF +1.0 mm on F.Cu, AnalogGuardIn2 +2.0 mm on In2/PWR,
        # B.Cu relaxed to the bare rect.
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

    # KiCad writes the boundary as the true board outline, and freerouting
    # keeps only the netclass clearance (0.15 mm) from it, not this board's
    # 0.50 mm copper-to-edge rule. Insetting the boundary is what enforces it.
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
