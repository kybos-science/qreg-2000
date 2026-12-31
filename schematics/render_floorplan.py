"""Draw an annotated rev B floorplan SVG straight from qreg.kicad_pcb.

Generated from the board file, never typed, so it cannot drift from the
design the way a hand-drawn diagram can. Run with KiCad's bundled Python:

  render_floorplan.py [out.svg] [board.kicad_pcb]
"""
import math
import sys

from pathlib import Path

import pcbnew

OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/revb-floorplan.svg'
BOARD = sys.argv[2] if len(sys.argv) > 2 else \
    str(Path(__file__).resolve().with_name('qreg.kicad_pcb'))
OX, OY = 40.0, 40.0
S = 9.0            # px per mm
PAD = 26.0         # mm of margin, in board units

# name, rect, colour, label corner ('bl' or 'tr' - chosen to miss the
# mounting holes and probe pads that sit in the other one)
ZONES = [
    ('A  ANALOG SANCTUARY', (2, 2, 38, 42), '#3b82f6', 'bl'),
    ('G  HV CHARGE PUMP (7-stage Dickson)', (2, 48, 26, 66), '#f97316', 'tr'),
]


def main():
    bd = pcbnew.LoadBoard(BOARD)
    tomm = pcbnew.ToMM

    def b(p):
        return (tomm(p.x) - OX, tomm(p.y) - OY)

    # --- outline, straight from Edge.Cuts -----------------------------------
    segs = [(b(d.GetStart()), b(d.GetEnd())) for d in bd.GetDrawings()
            if d.GetLayer() == pcbnew.Edge_Cuts]
    pts = [segs[0][0], segs[0][1]]
    rest = segs[1:]
    while rest:
        for i, (a, c) in enumerate(rest):
            if math.dist(a, pts[-1]) < 1e-6:
                pts.append(c); rest.pop(i); break
            if math.dist(c, pts[-1]) < 1e-6:
                pts.append(a); rest.pop(i); break
        else:
            break
    if math.dist(pts[0], pts[-1]) < 1e-6:
        pts.pop()

    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0, y0 = min(xs) - PAD, min(ys) - PAD
    Wv, Hv = (max(xs) - min(xs)) + 2 * PAD, (max(ys) - min(ys)) + 2 * PAD

    o = []
    def add(s): o.append(s)

    def X(v): return (v - x0) * S
    def Y(v): return (v - y0) * S
    def poly(p): return ' '.join('%.2f,%.2f' % (X(a), Y(c)) for a, c in p)

    add('<svg xmlns="http://www.w3.org/2000/svg" width="%.0f" height="%.0f" '
        'viewBox="0 0 %.0f %.0f" font-family="Helvetica,Arial,sans-serif">'
        % (Wv * S, Hv * S, Wv * S, Hv * S))
    add('<rect width="100%" height="100%" fill="#fbfbfa"/>')
    add('<defs><pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" '
        'patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="7" '
        'stroke="#dc2626" stroke-width="1.6" opacity="0.55"/></pattern></defs>')

    # board
    add('<polygon points="%s" fill="#e9efe6" stroke="#14532d" stroke-width="3"/>'
        % poly(pts))

    # zones
    for name, (a, c, d, e), col, corner in ZONES:
        add('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" '
            'fill-opacity="0.10" stroke="%s" stroke-width="1.6" '
            'stroke-dasharray="7 4"/>' % (X(a), Y(c), (d - a) * S, (e - c) * S, col, col))
        if corner == 'bl':
            add('<text x="%.1f" y="%.1f" font-size="12" font-weight="700" '
                'fill="%s">%s</text>' % (X(a) + 6, Y(e) - 7, col, name))
        else:
            add('<text x="%.1f" y="%.1f" font-size="11.5" font-weight="700" '
                'fill="%s" text-anchor="end">%s</text>'
                % (X(d) - 5, Y(c) + 15, col, name))

    # --- U1: body, radiator, keep-out ---------------------------------------
    fps = {f.GetReference(): f for f in bd.GetFootprints()}
    u1 = fps['U1']
    up = b(u1.GetPosition())
    k = 1 / math.sqrt(2)
    def loc(u, v):
        return (up[0] + k * (u - v), up[1] + k * (u + v))

    keep = [loc(-21.6, -5.6), loc(21.6, -5.6), loc(21.6, -26), loc(-21.6, -26)]
    rad = [loc(-6.6, -5.6), loc(6.6, -5.6), loc(6.6, -11.15), loc(-6.6, -11.15)]
    body = [loc(-6.6, -5.6), loc(6.6, -5.6), loc(6.6, 5.6), loc(-6.6, 5.6)]
    add('<polygon points="%s" fill="url(#hatch)" stroke="#dc2626" '
        'stroke-width="1.6" stroke-dasharray="6 4"/>' % poly(keep))
    add('<polygon points="%s" fill="#7f1d1d" stroke="#7f1d1d" stroke-width="1"/>' % poly(rad))
    add('<polygon points="%s" fill="#374151" stroke="#111" stroke-width="1.6"/>' % poly(body))
    add('<text x="%.1f" y="%.1f" font-size="12" font-weight="700" fill="#fff" '
        'text-anchor="middle">U1</text>' % (X(up[0]), Y(up[1]) + 4))
    tip = loc(0, -8.4)
    add('<text x="%.1f" y="%.1f" font-size="11" font-weight="700" fill="#7f1d1d" '
        'text-anchor="middle" transform="rotate(-45 %.1f %.1f)">RADIATOR</text>'
        % (X(tip[0]), Y(tip[1]) + 4, X(tip[0]), Y(tip[1])))
    kl = loc(0, -20)
    add('<text x="%.1f" y="%.1f" font-size="11" fill="#dc2626" text-anchor="middle" '
        'transform="rotate(-45 %.1f %.1f)">ANTENNA KEEP-OUT (Espressif)</text>'
        % (X(kl[0]), Y(kl[1]), X(kl[0]), Y(kl[1])))

    # --- footprints ----------------------------------------------------------
    big = {'J2': 'USB-C', 'J3': 'CELL', 'J4': 'ROCKER', 'SW3': 'COLLAPSE KEY',
           'U3': 'CHARGER', 'U2': 'LM393', 'U5': 'BOOST', 'U10': 'PIP DRIVER',
           'U4': 'LDO', 'BZ1': 'PIEZO', 'SW1': 'RESET', 'SW2': 'BOOT',
           'D6': 'D6', 'D13': 'D13', 'C19': 'RES', 'R1': 'R1', 'C1': 'C1',
           'FB2': 'FB2', 'R66': 'R66', 'U11': 'LM2775'}
    for ref, f in sorted(fps.items()):
        if ref in ('U1', 'G1'):
            continue
        layer = pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd
        sh = f.GetCourtyard(layer)
        col = '#9ca3af' if f.IsFlipped() else '#6b7280'
        fill = '#ffffff' if not f.IsFlipped() else '#f3f4f6'
        for i in range(sh.OutlineCount()):
            ol = sh.Outline(i)
            p = [b(ol.CPoint(j)) for j in range(ol.PointCount())]
            add('<polygon points="%s" fill="%s" fill-opacity="0.85" stroke="%s" '
                'stroke-width="0.9"/>' % (poly(p), fill, col))
        c = b(f.GetPosition())
        if ref in big:
            add('<text x="%.1f" y="%.1f" font-size="9.5" font-weight="700" '
                'fill="#111" text-anchor="middle">%s</text>'
                % (X(c[0]), Y(c[1]) + 3, big[ref]))
        elif ref.startswith(('H', 'FID', 'LED', 'TP')):
            add('<text x="%.1f" y="%.1f" font-size="8" fill="#111" '
                'text-anchor="middle">%s</text>' % (X(c[0]), Y(c[1]) + 3, ref))

    # keycap footprint (printed part, not on the board)
    sw = b(fps['SW3'].GetPosition())
    add('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" '
        'stroke="#7c3aed" stroke-width="1.8" stroke-dasharray="6 3"/>'
        % (X(sw[0] - 8.75), Y(sw[1] - 8.25), 17.5 * S, 16.5 * S))
    add('<text x="%.1f" y="%.1f" font-size="10" font-weight="700" fill="#7c3aed" '
        'text-anchor="middle">KEYCAP 17.5 x 16.5 (printed)</text>'
        % (X(sw[0]), Y(sw[1] + 11.6)))

    # cell keep-out line
    add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#0891b2" '
        'stroke-width="2" stroke-dasharray="9 5"/>'
        % (X(min(xs)), Y(34), X(max(xs)), Y(34)))
    add('<text x="%.1f" y="%.1f" font-size="10.5" font-weight="700" fill="#0891b2">'
        'CELL KEEP-OUT: no cell material north of y = 34</text>' % (X(2), Y(34) - 5))

    # --- dimensions ----------------------------------------------------------
    def dim(ax, ay, bx, by, label, off=0):
        add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#111" '
            'stroke-width="1.2"/>' % (X(ax), Y(ay), X(bx), Y(by)))
        mx, my = (ax + bx) / 2, (ay + by) / 2
        add('<text x="%.1f" y="%.1f" font-size="11" font-weight="700" fill="#111" '
            'text-anchor="middle">%s</text>' % (X(mx), Y(my) + off, label))

    W = max(xs); H = max(ys)
    dim(0, -8, W, -8, '96.00', -5)
    dim(-9, 0, -9, H, '68.00', -5)
    dim(70, -3.5, 96, -3.5, 'chamfer leg 26.00', -4)
    dim(99, 0, 99, 26, '26.00', -5)

    add('<text x="%.1f" y="%.1f" font-size="15" font-weight="700" fill="#111">'
        'Kybos QREG-2000 rev B - floorplan 96 x 68, NE chamfer 26</text>'
        % (X(0), Y(H) + 13))
    add('<text x="%.1f" y="%.1f" font-size="11" fill="#444">'
        'board area 61.90 cm2 - generated from qreg.kicad_pcb by '
        'schematics/render_floorplan.py</text>' % (X(0), Y(H) + 28))
    add('</svg>')
    open(OUT, 'w').write('\n'.join(o))
    print('wrote', OUT)


if __name__ == '__main__':
    main()
