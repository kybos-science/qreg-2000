#!/usr/bin/env python3
"""Generate the breadboard figures for docs/bench-guide.html.

NAMING CONVENTION (applies to the guide and to every label in these figures):
    never a bare part number or reference designator.  Always pair it with what
    the thing DOES, at least on first mention in a section and wherever a label
    has room:
        "the 78L05, the 5 V regulator"      not "the 78L05"
        "FB1, the ferrite bead"             not "FB1"
        "Q1, the PMOS load switch"          not "Q1"
        "the LM393 dual comparator"         not "the LM393"
        "the MMSZ5240B zeners - the noise source itself"
    This is a beginner-facing document; a bare code forces a lookup mid-task,
    often with a soldering iron in the other hand.  In figures, where space is
    tight, put the function in the caption or a nearby annotation instead.


Reproduces the drawing conventions of figs. 2-7 exactly: same palette, same
geometry (columns 9.5 px apart from x=92, row blocks a-e / f-j), same glyphs,
same footer legend, same caption format.  Emits inline SVG (no external refs).
"""
MONO = 'ui-monospace,Menlo,monospace'

# ---- palette lifted from the existing figures -------------------------------
BOARD, BOARD_E, GAP, HOLE = '#F4F1EA', '#C9C4B6', '#E7E2D6', '#CDC7B8'
RED, BLUE, WIRE_G, LEG, LEGDOT = '#C33', '#337', '#333', '#9AA0A6', '#6A7076'
HV = '#E8956B'                      # the 18 V wire colour used in fig. 4
CELLW = '#B5651D'                   # cell//battery-side wire
DARK, DARK_E = '#2F3B4B', '#1E2833'  # XIAO body
MOD, MOD_E = '#243B52', '#16273A'    # module body (same as the 9 V pack block)
PIN = '#D8DEE9'
RES_B, RES_E = '#E8DCC8', '#B9A882'
CAP_C, CAP_CE = '#D9A44A', '#A87A2E'      # ceramic
CAP_E, CAP_EE, CAP_HL = '#3B4C7A', '#26355A', '#C8CFDF'  # electrolytic
LED_F, LED_E = '#D0342C', '#8E1F14'
BEAD, BEAD_E = '#7A7F85', '#5A5F65'
TO92, TO92_F = '#2E2E2E', '#555'
DIM = '0.28'

def colx(c):  return round(92 + 9.5 * (c - 1), 1)
ROW = {'a':46,'b':56,'c':66,'d':76,'e':86,'f':110,'g':120,'h':130,'i':140,'j':150}
RAIL_TP, RAIL_TN, RAIL_BP, RAIL_BN = 16, 26, 172, 182

def t(x, y, s, size=7, fill='#333', anchor='middle', bold=True, halo=True):
    a = ('<text x="%s" y="%s" font-size="%s" fill="%s" text-anchor="%s" '
         'font-family="%s"' % (x, y, size, fill, anchor, MONO))
    if bold: a += ' font-weight="700"'
    if halo: a += (' paint-order="stroke" stroke="#FFFFFF" stroke-width="2.4" '
                   'stroke-linejoin="round"')
    return a + '>%s</text>' % s

def wire(x1, y1, x2, y2, col, dash=False, bow=0.0):
    cx, cy = (x1 + x2) / 2 + bow, (y1 + y2) / 2 - abs(x2 - x1) * 0.12
    d = ' stroke-dasharray="4 3"' if dash else ''
    return ('<path d="M %s %s Q %s %s %s %s" fill="none" stroke="%s" '
            'stroke-width="2.2" stroke-linecap="round" opacity="0.9"%s/>'
            '<circle cx="%s" cy="%s" r="2" fill="%s"/>'
            '<circle cx="%s" cy="%s" r="2" fill="%s"/>'
            % (x1, y1, round(cx,1), round(cy,1), x2, y2, col, d,
               x1, y1, col, x2, y2, col))

def leg(x1, y1, x2, y2):
    return ('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="1.5"/>'
            '<circle cx="%s" cy="%s" r="1.9" fill="%s"/>'
            '<circle cx="%s" cy="%s" r="1.9" fill="%s"/>'
            % (x1, y1, x2, y2, LEG, x1, y1, LEGDOT, x2, y2, LEGDOT))

def resistor(x, y, rot, bands):
    b = ''.join('<rect x="%s" y="-4" width="2.4" height="8" fill="%s"/>'
                % (v, c) for v, c in zip((-7, -3, 1, 5.5), bands))
    return ('<g transform="translate(%s,%s) rotate(%s)">'
            '<rect x="-11" y="-4" width="22" height="8" rx="3" fill="%s" '
            'stroke="%s" stroke-width="0.8"/>%s</g>' % (x, y, rot, RES_B, RES_E, b))

def ceramic(x, y):
    return ('<circle cx="%s" cy="%s" r="4.6" fill="%s" stroke="%s" '
            'stroke-width="0.8"/>' % (x, y, CAP_C, CAP_CE))

def electro(x, y):
    return ('<circle cx="%s" cy="%s" r="6.5" fill="%s" stroke="%s" stroke-width="0.8"/>'
            '<rect x="%s" y="%s" width="3" height="13" fill="%s" opacity="0.85"/>'
            % (x, y, CAP_E, CAP_EE, round(x+3.6,1), round(y-6.5,1), CAP_HL))

def led(x, y):
    return ('<circle cx="%s" cy="%s" r="4" fill="%s" stroke="%s" stroke-width="0.8"/>'
            % (x, y, LED_F, LED_E))

def bead(x, y, rot):
    return ('<g transform="translate(%s,%s) rotate(%s)"><rect x="-9" y="-4.5" '
            'width="18" height="9" rx="4" fill="%s" stroke="%s"/></g>'
            % (x, y, rot, BEAD, BEAD_E))

def to92(cx, flat_y, up=True):
    """TO-92 body, same glyph as Q2 in fig. 4. cx = centre column x."""
    x0 = round(cx - 10, 1)
    sweep = 0 if up else 1
    dome_y = flat_y
    return ('<path d="M %s %s a 10 10 0 0 %d 20 0 z" fill="%s"/>'
            '<rect x="%s" y="%s" width="20" height="2.5" fill="%s"/>'
            % (x0, dome_y, sweep, TO92, x0, round(flat_y - (2.5 if up else 0), 1), TO92_F))

def module(x, y, w, h, name, sub):
    return ('<rect x="%s" y="%s" width="%s" height="%s" rx="4" fill="%s" stroke="%s"/>'
            % (x, y, w, h, MOD, MOD_E)
            + t(x + w/2, y + 16, name, 8, '#FFF', halo=False)
            + t(x + w/2, y + 26, sub, 6, '#AAB', bold=False, halo=False))

def pad(x, y, label, side='right'):
    dx = {'right': 7, 'left': -7, 'top': 0, 'bottom': 0}[side]
    dy = {'right': 2.5, 'left': 2.5, 'top': -4, 'bottom': 8}[side]
    an = {'right': 'start', 'left': 'end', 'top': 'middle', 'bottom': 'middle'}[side]
    return ('<circle cx="%s" cy="%s" r="2.5" fill="%s"/>' % (x, y, PIN)
            + t(x + dx, y + dy, label, 6.5, '#5A6478', an))

def board(x, y, cols=30, title=None):
    o = ['<rect x="%s" y="%s" width="304" height="192" rx="6" fill="%s" stroke="%s"/>'
         % (x, y, BOARD, BOARD_E)]
    o.append('<rect x="%s" y="%s" width="304" height="8" fill="%s"/>' % (x, y + 88, GAP))
    for ry, col, lab in ((y+10, RED, '+'), (y+20, BLUE, '−'),
                         (y+166, RED, '+'), (y+176, BLUE, '−')):
        o.append('<line x1="92.0" y1="%s" x2="367.5" y2="%s" stroke="%s" '
                 'stroke-width="1.4" opacity="0.75"/>' % (ry, ry, col))
        o.append(t(84.0, ry + 2.5, lab, 8, col))
        o.append(t(375.5, ry + 2.5, lab, 8, col))
    for c in range(1, cols + 1):
        for r in ROW.values():
            o.append('<circle cx="%s" cy="%s" r="1.6" fill="%s"/>' % (colx(c), r, HOLE))
        if c in (1, 5, 10, 15, 20, 25, 30):
            o.append(t(colx(c), 40.0, str(c), 6, '#999', bold=False, halo=False))
    if title:
        o.append(t(84.0, y - 4.0, title, 7.5, '#444', 'start'))
    return ''.join(o)

def g(op, *parts):
    return '<g opacity="%s">%s</g>' % (op, ''.join(parts))


# ============================ FIGURE 8 =======================================
def fig8():
    W, H, Y0 = 470, 506, -14
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 %s %s %s" role="img" '
         'aria-label="Stage 8 — battery power: cell, charger and boost replace the 9 V '
         'pack; S1 moves inline" >' % (Y0, W, H),
         '<rect y="%s" width="%s" height="%s" fill="#FFFFFF"/>' % (Y0, W, H)]

    o.append(board(78, 6, title='BOARD 1 — power + channel A + LM393'))

    # ---- XIAO ---------------------------------------------------------------
    o.append('<rect x="6" y="52" width="72" height="112" rx="4" fill="%s" stroke="%s"/>'
             % (DARK, DARK_E))
    o.append('<rect x="0" y="60" width="10" height="16" rx="2" fill="#8A93A6"/>')
    o.append(t(42.0, 68.0, 'XIAO', 9, '#FFF', halo=False))
    o.append(t(42.0, 78.0, 'ESP32-C6', 7, '#AAB', bold=False, halo=False))
    o.append(t(10.0, 88.0, 'USB-C', 5.5, '#AAB', 'start', bold=False, halo=False))
    o.append(t(42.0, 158.0, 'data only', 6, '#AAB', bold=False, halo=False))
    for cy, lab in ((92, '5V'), (106, 'GND'), (120, '3V3'), (134, 'D0'), (148, 'D1')):
        o.append('<circle cx="74" cy="%s" r="2.5" fill="%s"/>' % (cy, PIN))
        o.append(t(60.0, cy + 2.5, lab, 6.5, PIN, halo=False))

    # ---- off-board modules --------------------------------------------------
    o.append(module(6, 192, 72, 50, 'TP4056', 'charger'))
    o.append(pad(6, 206, 'USB', 'left'))
    o.append(pad(14, 242, 'B+', 'bottom'))
    o.append(pad(26, 242, 'B−', 'bottom'))
    o.append(pad(52, 242, 'OUT+', 'bottom'))
    o.append(pad(70, 242, 'OUT−', 'bottom'))

    o.append(module(36, 288, 42, 50, 'MT3608', '18.0 V'))
    o.append(pad(48, 288, 'VIN+', 'top'))
    o.append(pad(68, 288, 'VIN−', 'top'))
    o.append(pad(78, 312, 'VOUT+', 'right'))
    o.append(pad(78, 328, 'VOUT−', 'right'))

    o.append('<rect x="0" y="360" width="56" height="52" rx="7" fill="none" '
             'stroke="%s" stroke-dasharray="5 4"/>' % BOARD_E)
    o.append('<rect x="6" y="368" width="44" height="36" rx="5" fill="#8E9AA8" '
             'stroke="#5E6874"/>')
    o.append(t(28.0, 384.0, 'LiPo', 7.5, '#FFF', halo=False))
    o.append(t(28.0, 394.0, 'cell', 6, '#26303A', bold=False, halo=False))
    o.append('<circle cx="14" cy="368" r="2.5" fill="%s"/>' % PIN)
    o.append(t(8.0, 364.0, '+', 7, RED))
    o.append('<circle cx="26" cy="368" r="2.5" fill="%s"/>' % PIN)
    o.append(t(32.0, 364.0, '−', 7, BLUE))
    o.append(t(2.0, 420.0, 'flat on the desk — never in', 6, '#666', 'start',
               bold=False, halo=False))
    o.append(t(2.0, 428.0, 'breadboard holes', 6, '#666', 'start', bold=False, halo=False))

    # ---- already built, dimmed ---------------------------------------------
    old = [wire(74.0, 106.0, 92.0, RAIL_TN, WIRE_G),
           leg(colx(1), ROW['b'], 101.5, RAIL_TP), bead(96.8, 36.0, -77),
           leg(colx(3), RAIL_TP, colx(4), RAIL_TN), electro(115.8, 37),
           leg(colx(6), RAIL_TP, colx(7), RAIL_TN), ceramic(144.2, 37),
           leg(colx(4), RAIL_BP, colx(5), RAIL_BN), electro(125.2, 191),
           wire(358.0, RAIL_TN, 358.0, RAIL_BN, WIRE_G)]
    o.append(g(DIM, *old))
    o.append(g(DIM, t(74.8, 74.0, 'FB1', 7, anchor='start'),
               t(140.0, 196.0, 'C1', 7, anchor='start'),
               t(381.5, 104.0, 'join GNDs', 6.5)))

    # ---- removed in this stage ---------------------------------------------
    o.append(wire(74.0, 92.0, colx(1), ROW['a'], '#B04A3A', dash=True))
    o.append(t(88.0, 62.0, 'remove this jumper', 6.5, '#B04A3A', 'start'))

    # ---- the working area, boxed and cross-referenced -----------------------
    o.append('<rect x="86" y="104" width="52" height="52" rx="4" fill="none" '
             'stroke="#A85A38" stroke-width="1.2" stroke-dasharray="3 2"/>')
    o.append(t(146.0, 118.0, 'cols 1–5, rows f–j:', 6.5, '#A85A38', 'start'))
    o.append(t(146.0, 127.0, 'R1 · LED1 · 78L05 · the two 104s', 6.5, '#A85A38', 'start'))
    o.append(t(146.0, 136.0, 'see fig. 9 for every hole', 6.5, '#A85A38', 'start'))

    # ---- new wiring ---------------------------------------------------------
    new = [wire(14, 368, 14, 242, CELLW),
           wire(26, 368, 26, 242, WIRE_G),
           wire(52, 242, 48, 288, CELLW),
           wire(70, 242, 68, 288, WIRE_G),
           wire(78, 312, colx(1), ROW['f'], HV),
           wire(78, 328, 92.0, RAIL_BN, WIRE_G),
           wire(colx(3), ROW['g'], colx(1), ROW['a'], RED, bow=-16)]
    o.append(g('1', *new))

    lab = [t(42.0, 268.0, 'S1', 7, '#333'),
           '<rect x="48" y="262" width="14" height="9" rx="2" fill="#5A6470" stroke="#3E464F"/>',
           '<rect x="49.5" y="263.5" width="5" height="6" rx="1" fill="#D8DEE9"/>',
           t(150.0, 52.0, '5 V out → FB1 row', 6.5, '#A02C2C', 'start'),
           t(234.5, 11.0, '+5VA rail — now from the 78L05', 6.5, RED),
           t(300.0, 167.0, '+18V rail — now from the boost', 6.5, RED),
           t(296.0, 192.0, 'GND — one node with OUT−, VIN−, VOUT−', 6.5, BLUE, 'end')]
    o.append(g('1', *lab))

    o.append(t(8.0, 444.0, 'Stage 8 — the cell, charger and boost replace the 9 V pack',
               8.5, '#222', 'start'))
    for i, s in enumerate((
        '● dimmed = built earlier   ● full colour = this stage   ● dashed red = remove',
        'S1 leaves rows f3–f5 and goes inline between OUT+ and VIN+',
        'board 2 (channel B) is untouched in this stage and is not drawn')):
        o.append(t(8.0, 460.0 + i * 10, s, 7, '#666', 'start', bold=False, halo=False))
    o.append('</svg>')
    return ''.join(o)


# ============================ FIGURE 9 =======================================
def fig9():
    """Detail: board 1, bottom block, columns 1-7 - one hole at a time."""
    W, H, Y0 = 470, 330, -10
    X0, S = 74.0, 30.0
    def cx(c): return round(X0 + S * (c - 1), 1)
    RY = {'f': 96, 'g': 128, 'h': 160, 'i': 192, 'j': 224}
    GAPY, RP, RN = 52, 256, 276

    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 %s %s %s" role="img" '
         'aria-label="Stage 8 detail — board 1 bottom block, columns 1 to 7: every leg '
         'in its own hole">' % (Y0, W, H),
         '<rect y="%s" width="%s" height="%s" fill="#FFFFFF"/>' % (Y0, W, H),
         '<rect x="40" y="40" width="250" height="250" rx="6" fill="%s" stroke="%s"/>'
         % (BOARD, BOARD_E),
         '<rect x="40" y="40" width="250" height="24" fill="%s"/>' % GAP,
         t(292.0, GAPY + 3, 'centre gap', 7, '#8A8578', 'start', bold=False)]
    for ry, col, lab in ((RP, RED, '+18V rail'), (RN, BLUE, 'GND rail')):
        o.append('<line x1="52" y1="%s" x2="278" y2="%s" stroke="%s" stroke-width="2" '
                 'opacity="0.75"/>' % (ry, ry, col))
        o.append(t(292.0, ry + 3, lab, 7.5, col, 'start'))
    for c in range(1, 8):
        for ry in RY.values():
            o.append('<circle cx="%s" cy="%s" r="4.4" fill="%s"/>' % (cx(c), ry, HOLE))
        o.append(t(cx(c), 80.0, str(c), 8, '#999', bold=False, halo=False))
    for r, ry in RY.items():
        o.append(t(56.0, ry + 3, r, 8, '#999', bold=False, halo=False))

    new = []
    new.append(wire(4, 96, cx(1), RY['f'], HV))
    new.append(leg(cx(1), RY['g'], cx(1), RP))
    new.append(resistor(cx(1), 208.0, 90, ('#7B3F00', '#111111', '#D0342C', '#C9A227')))
    new.append(leg(cx(1), RY['h'], cx(2), RY['h']))
    new.append(led(round((cx(1) + cx(2)) / 2, 1), RY['h']))
    new.append(leg(cx(2), RY['i'], cx(2), RN))
    new.append(resistor(cx(2), 238.0, 90, ('#7B3F00', '#111111', '#E8956B', '#C9A227')))
    for c in (3, 4, 5):
        new.append(leg(cx(c), RY['f'], cx(c), 66.0))
    new.append('<path d="M %s 66 a 30 30 0 0 1 60 0 z" fill="%s"/>'
               '<rect x="%s" y="66" width="60" height="3" fill="%s"/>'
               % (cx(4) - 30, TO92, cx(4) - 30, TO92_F))
    new.append(leg(cx(3), RY['j'], cx(3), RN)); new.append(ceramic(cx(3), 250))
    new.append(leg(cx(5), RY['j'], cx(5), RN)); new.append(ceramic(cx(5), 250))
    new.append(wire(cx(1), RY['i'], cx(5), RY['g'], HV))
    new.append(leg(cx(4), RY['h'], cx(4), RN))
    new.append(wire(cx(3), RY['g'], 286, 100, RED))
    o.append(g('1', *new))

    lab = [t(cx(4), 22.0, '78L05 — flat face toward you', 8, '#333'),
           t(cx(3), 84.0, 'OUT', 7, '#333'), t(cx(4), 84.0, 'GND', 7, '#333'),
           t(cx(5), 84.0, 'IN', 7, '#333'),
           t(4.0, 86.0, 'VOUT+', 7.5, '#A85A38', 'start'),
           t(cx(1) + 9, 212.0, 'R1 1k', 7, anchor='start'),
           t(cx(2) + 13, RY['h'] + 14, 'LED1', 7, '#8E1F14', 'start'),
           t(cx(2) + 9, 246.0, 'R24 10k', 7, anchor='start'),
           t(cx(3), 268.0, '104', 7), t(cx(5), 268.0, '104', 7),
           t(cx(2) + 4, 152.0, '18 V jumper: col 1 row i → col 5 row g', 6.5, '#A85A38', 'start'),
           t(cx(4) + 7, 182.0, 'GND jumper', 6.5, anchor='start'),
           t(292.0, 96.0, '→ up to top block,', 7, '#A02C2C', 'start'),
           t(292.0, 106.0, 'col 1 (FB1 row) = +5VA', 7, '#A02C2C', 'start')]
    o.append(g('1', *lab))

    o.append(t(8.0, 306.0, 'Stage 8 detail — board 1, bottom block, columns 1–7',
               8.5, '#222', 'start'))
    o.append(t(8.0, 320.0, 'holes drawn oversize; every leg sits in the hole its dot '
               'marks. Rows f–j = the lower block.', 7, '#666', 'start',
               bold=False, halo=False))
    o.append('</svg>')
    return ''.join(o)


if __name__ == '__main__':
    import io, os
    d = os.path.dirname(os.path.abspath(__file__))
    open(os.path.join(d, 'fig8.svg'), 'w').write(fig8())
    open(os.path.join(d, 'fig9.svg'), 'w').write(fig9())
    print('fig8', len(fig8()), 'bytes;  fig9', len(fig9()), 'bytes')


# ---------------------------------------------------------------------------
# Detail-view helpers (zoomed board, oversized holes) - the fig. 9 idiom.
# ---------------------------------------------------------------------------
def detail(cols, x0=74.0, pitch=30.0, rows=('f','g','h','i','j'),
           top_y=96, row_pitch=32, bx=40, bw=250, by=40, bh=250,
           gap=True, rails=(None, None), lab_y=None, gap_h=24):
    """Frame for a zoomed block view. Returns (svg_parts, cx(), RY, rail_y)."""
    RY = {r: top_y + i * row_pitch for i, r in enumerate(rows)}
    rp, rn = rails
    def cx(c): return round(x0 + pitch * (c - 1 - (cols[0] - 1)), 1)
    o = ['<rect x="%s" y="%s" width="%s" height="%s" rx="6" fill="%s" stroke="%s"/>'
         % (bx, by, bw, bh, BOARD, BOARD_E)]
    if gap:
        o.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>'
                 % (bx, by, bw, gap_h, GAP))
        o.append(t(bx + bw + 4, by + gap_h / 2 + 3, 'centre gap', 7, '#8A8578', 'start', bold=False))
    for ry, col, lab in ((rp, RED, '+18V rail'), (rn, BLUE, 'GND rail')):
        if ry is None: continue
        o.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="2" '
                 'opacity="0.75"/>' % (bx + 12, ry, bx + bw - 12, ry, col))
        o.append(t(bx + bw + 4, ry + 3, lab, 7.5, col, 'start'))
    for c in range(cols[0], cols[1] + 1):
        for ry in RY.values():
            o.append('<circle cx="%s" cy="%s" r="4.4" fill="%s"/>' % (cx(c), ry, HOLE))
        o.append(t(cx(c), lab_y if lab_y else by + 40, str(c), 8, '#999', bold=False, halo=False))
    for r, ry in RY.items():
        o.append(t(bx + 16, ry + 3, r, 8, '#999', bold=False, halo=False))
    return o, cx, RY


def footer(o, title, *lines):
    y = 0
    for i, l in enumerate(lines):
        y = 306 + i * 13
    o.append(t(8.0, 306.0, title, 8.5, '#222', 'start'))
    for i, l in enumerate(lines):
        o.append(t(8.0, 320.0 + i * 10, l, 7, '#666', 'start', bold=False, halo=False))


# ============================ FIGURE 10 ======================================
def fig10():
    """Charger status tap - a module diagram, not a breadboard."""
    W, H, Y0 = 470, 350, -10
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 %s %s %s" role="img" '
         'aria-label="Stage 8 — tapping the TP4056 charger module CHRG and STDBY pins">'
         % (Y0, W, H),
         '<rect y="%s" width="%s" height="%s" fill="#FFFFFF"/>' % (Y0, W, H)]

    # the module
    o.append('<rect x="20" y="30" width="190" height="200" rx="6" fill="%s" stroke="%s"/>'
             % (MOD, MOD_E))
    o.append(t(115.0, 50.0, 'TP4056 charger module', 8.5, '#FFF', halo=False))
    o.append(t(115.0, 62.0, 'the €0.50 USB charging board', 6.5, '#AAB', bold=False, halo=False))
    o.append('<rect x="8" y="76" width="24" height="20" rx="3" fill="#8A93A6"/>')
    o.append(t(44.0, 90.0, 'USB in (power only)', 6.5, '#D8DEE9', 'start', halo=False))

    # the two LED branches drawn schematically inside the module
    for i, (yy, name, colr, pin, gpio, mean) in enumerate((
            (128, 'red LED', '#D0342C', 'CHRG', 'D4 / GPIO22', 'low = charging'),
            (186, 'blue LED', '#3B72C4', 'STDBY', 'D5 / GPIO23', 'low = full'))):
        o.append(t(44.0, yy - 18, '5 V', 7, '#D8DEE9', 'start', halo=False))
        o.append('<line x1="44" y1="%s" x2="66" y2="%s" stroke="#9AA0A6" stroke-width="1.5"/>'
                 % (yy, yy))
        o.append(resistor(78.0, yy, 0, ('#7B3F00', '#111111', '#D0342C', '#C9A227')))
        o.append(t(78.0, yy - 12, '1k', 6.5, '#D8DEE9', halo=False))
        o.append('<line x1="90" y1="%s" x2="112" y2="%s" stroke="#9AA0A6" stroke-width="1.5"/>'
                 % (yy, yy))
        o.append('<polygon points="112,%s 112,%s 128,%s" fill="%s"/>'
                 % (yy - 7, yy + 7, yy, colr))
        o.append('<line x1="128" y1="%s" x2="128" y2="%s" stroke="%s" stroke-width="2"/>'
                 % (yy - 7, yy + 7, colr))
        o.append(t(120.0, yy + 22, name, 6.5, '#AAB', halo=False))
        o.append('<line x1="128" y1="%s" x2="176" y2="%s" stroke="#9AA0A6" stroke-width="1.5"/>'
                 % (yy, yy))
        # the tap point
        o.append('<circle cx="176" cy="%s" r="5" fill="#E8B15C" stroke="#8A6520"/>' % yy)
        o.append(t(176.0, yy - 12, 'tap here', 6.5, '#E8B15C', halo=False))
        o.append(t(196.0, yy + 3, pin, 7, '#FFF', halo=False))
        # out to the MCU
        o.append(wire(176, yy, 300, yy, '#6B7280'))
        o.append(t(238.0, yy - 8, gpio, 7, '#333'))
        o.append(t(238.0, yy + 14, mean, 6.5, '#666', bold=False))

    # the MCU
    o.append('<rect x="300" y="86" width="86" height="150" rx="4" fill="%s" stroke="%s"/>'
             % (DARK, DARK_E))
    o.append(t(343.0, 106.0, 'XIAO', 9, '#FFF', halo=False))
    o.append(t(343.0, 118.0, 'ESP32-C6', 7, '#AAB', bold=False, halo=False))
    for yy, lab in ((128, 'D4'), (186, 'D5'), (214, 'GND')):
        o.append('<circle cx="300" cy="%s" r="2.5" fill="%s"/>' % (yy, PIN))
        o.append(t(314.0, yy + 3, lab, 7, PIN, 'start', halo=False))
    o.append(wire(115, 230, 300, 214, WIRE_G))
    o.append(t(200.0, 250.0, 'module GND → the shared GND rail → XIAO GND', 7, '#333'))

    o.append(t(396.0, 150.0, 'no pull-up', 7, '#2E7D5B', 'start'))
    o.append(t(396.0, 160.0, 'resistors: the', 7, '#2E7D5B', 'start'))
    o.append(t(396.0, 170.0, 'firmware turns', 7, '#2E7D5B', 'start'))
    o.append(t(396.0, 180.0, 'on the chip’s', 7, '#2E7D5B', 'start'))
    o.append(t(396.0, 190.0, 'internal ones', 7, '#2E7D5B', 'start'))

    footer(o, 'Stage 8 — tapping the charger’s two status pins',
           'both pins are open-drain: the chip can only pull them LOW; nothing drives them high',
           'the LED’s far end (away from its 1k resistor) IS the pin — that is the pad you solder to')
    o.append('</svg>')
    return ''.join(o)


# ============================ FIGURE 11 ======================================
def fig11():
    """The four LED pips, board 2 lower block, columns 19-29."""
    W, H, Y0 = 470, 356, -10
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 %s %s %s" role="img" '
         'aria-label="Stage 9 — the four LED pips on board 2, lower block, columns 19 to 29">'
         % (Y0, W, H),
         '<rect y="%s" width="%s" height="%s" fill="#FFFFFF"/>' % (Y0, W, H)]
    parts, cx, RY = detail((19, 29), x0=52.0, pitch=29.0, bx=26, bw=330, by=40, bh=232,
                           top_y=100, row_pitch=32, rails=(None, 250))
    o += parts

    rows = (('f', 22, '1k', 'red', 'SW · roll 0', 'D10', LED_F, LED_E),
            ('g', 24, '1k', 'green', 'NE · roll 1', 'D8', '#2E9E5B', '#1B6B3C'),
            ('h', 26, '220', 'yellow', 'NW · power', 'D9', '#D9A44A', '#A87A2E'),
            ('i', 28, '220', 'blue', 'SE · link', 'D3', '#3B72C4', '#24508F'))
    new = []
    for r, c, rv, colour, name, padname, lf, le in rows:
        y = RY[r]
        new.append(leg(cx(20), y, cx(c), y))
        new.append(resistor(round((cx(20) + cx(c)) / 2, 1), y, 0,
                            ('#7B3F00', '#111111', '#D0342C', '#C9A227')))
        new.append(leg(cx(c), y, cx(c + 1), y))
        new.append('<circle cx="%s" cy="%s" r="5" fill="%s" stroke="%s" stroke-width="0.8"/>'
                   % (round((cx(c) + cx(c + 1)) / 2, 1), y, lf, le))
        new.append(wire(cx(c + 1), y, 366, y, '#6B7280'))
    # the 3V3 bus
    new.append(leg(cx(19), RY['j'], cx(20), RY['j']))
    new.append(wire(20, RY['j'], cx(19), RY['j'], RED))
    o.append(g('1', *new))

    lab = [t(cx(20) + 26, RY['j'] + 4, '3V3 bus = columns 19 + 20', 7, '#A02C2C', 'start'),
           t(6.0, RY['j'] - 12, '3V3 in', 7, '#A02C2C', 'start')]
    for r, c, rv, colour, name, padname, lf, le in rows:
        y = RY[r]
        lab.append(t(round((cx(20) + cx(c)) / 2, 1), y - 12, rv, 6.5))
        lab.append(t(372.0, y - 5, padname, 7.5, '#333', 'start'))
        lab.append(t(372.0, y + 6, name, 6.5, '#666', 'start', bold=False))
        lab.append(t(round((cx(c) + cx(c + 1)) / 2, 1), y - 13, colour, 6, '#666', bold=False))
    lab.append(t(190.0, 30.0, 'resistor → anode (long leg) → cathode (short leg) → the pin',
                 7, '#8E1F14'))
    o.append(g('1', *lab))

    footer(o, 'Stage 9 — the four LED pips: board 2, lower block, columns 19–29',
           'ACTIVE LOW: the short leg (cathode) goes to the XIAO pin, the long leg (anode) to the '
           'resistor.',
           'Wired the familiar way round — anode to the pin — every pip stays dark all evening.')
    o.append('</svg>')
    return ''.join(o)


# ============================ FIGURE 12 ======================================
def fig12():
    """Button + battery-sense divider, board 2 lower block, columns 1-8."""
    W, H, Y0 = 470, 370, -10
    BX, BW = 54, 300
    RY = {'f': 116, 'g': 148, 'h': 180, 'i': 212, 'j': 244}
    GAPT, GAPB, ROWE, URAIL, LRAIL = 52, 80, 30, 14, 268
    def cx(c): return round(88.0 + 34.0 * (c - 1), 1)
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 %s %s %s" role="img" '
         'aria-label="Stage 9 — the collapse button and the battery-sense divider on board 2, '
         'columns 1 to 8">' % (Y0, W, H),
         '<rect y="%s" width="%s" height="%s" fill="#FFFFFF"/>' % (Y0, W, H),
         '<rect x="%s" y="4" width="%s" height="%s" rx="6" fill="%s" stroke="%s"/>'
         % (BX, BW, 284, BOARD, BOARD_E),
         '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>'
         % (BX, GAPT, BW, GAPB - GAPT, GAP),
         t(BX + BW + 4, GAPT + 18, 'centre gap', 7, '#8A8578', 'start', bold=False),
         '<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="2" opacity="0.75"/>'
         % (BX + 12, URAIL, BX + BW - 12, URAIL, BLUE),
         t(BX + BW + 4, URAIL + 3, 'upper GND rail', 7.5, BLUE, 'start'),
         '<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="2" opacity="0.75"/>'
         % (BX + 12, LRAIL, BX + BW - 12, LRAIL, BLUE),
         t(BX + BW + 4, LRAIL + 3, 'lower GND rail', 7.5, BLUE, 'start')]
    for c in range(1, 9):
        o.append('<circle cx="%s" cy="%s" r="4.4" fill="%s"/>' % (cx(c), ROWE, HOLE))
        for ry in RY.values():
            o.append('<circle cx="%s" cy="%s" r="4.4" fill="%s"/>' % (cx(c), ry, HOLE))
        o.append(t(cx(c), 98.0, str(c), 8, '#999', bold=False, halo=False))
    o.append(t(BX + 16, ROWE + 3, 'e', 8, '#999', bold=False, halo=False))
    for r, ry in RY.items():
        o.append(t(BX + 16, ry + 3, r, 8, '#999', bold=False, halo=False))

    new = []
    # 3V3 in at col 1, pull-up to the button node at col 2
    new.append(wire(16, RY['j'], cx(1), RY['j'], RED))
    new.append(leg(cx(1), RY['f'], cx(2), RY['f']))
    new.append(resistor(round((cx(1) + cx(2)) / 2, 1), RY['f'], 0,
                        ('#7B3F00', '#111111', '#E8956B', '#C9A227')))
    # debounce cap, button node -> lower GND rail
    new.append(leg(cx(2), RY['j'], cx(2), LRAIL))
    new.append(ceramic(cx(2), 256))
    # series resistor into the switch
    new.append(leg(cx(2), RY['g'], cx(4), RY['g']))
    new.append(resistor(round((cx(2) + cx(4)) / 2, 1), RY['g'], 0,
                        ('#7B3F00', '#111111', '#D0342C', '#C9A227')))
    new.append(leg(cx(4), RY['g'], cx(4), RY['f']))
    # the tactile switch, straddling the gap
    new.append('<rect x="%s" y="%s" width="%s" height="%s" rx="3" fill="#5A6470" '
               'stroke="#3E464F"/>' % (cx(4) - 13, 44, (cx(5) - cx(4)) + 26, 44))
    new.append('<circle cx="%s" cy="66" r="8" fill="#D8DEE9" stroke="#9AA0A6"/>'
               % round((cx(4) + cx(5)) / 2, 1))
    for c in (4, 5):
        new.append('<line x1="%s" y1="88" x2="%s" y2="%s" stroke="%s" stroke-width="1.5"/>'
                   % (cx(c), cx(c), RY['f'], LEG))
        new.append('<line x1="%s" y1="44" x2="%s" y2="%s" stroke="%s" stroke-width="1.5"/>'
                   % (cx(c), cx(c), ROWE, LEG))
        new.append('<circle cx="%s" cy="%s" r="1.9" fill="%s"/>' % (cx(c), RY['f'], LEGDOT))
        new.append('<circle cx="%s" cy="%s" r="1.9" fill="%s"/>' % (cx(c), ROWE, LEGDOT))
    new.append(leg(cx(5), ROWE, cx(5), URAIL))
    # out to the MCU
    new.append(wire(cx(2), RY['h'], 24, RY['h'], '#6B7280'))
    # ---- the battery-sense divider, columns 6-8
    new.append(wire(16, RY['i'], cx(6), RY['j'], CELLW, bow=6))
    new.append(leg(cx(6), RY['g'], cx(7), RY['g']))
    new.append(resistor(round((cx(6) + cx(7)) / 2, 1), RY['g'], 0,
                        ('#7B3F00', '#111111', '#2E9E5B', '#C9A227')))
    new.append(leg(cx(7), RY['i'], cx(7), LRAIL))
    new.append(resistor(cx(7), 232.0, 90, ('#7B3F00', '#111111', '#2E9E5B', '#C9A227')))
    new.append(leg(cx(7), RY['j'], cx(8), RY['j']))
    new.append(leg(cx(8), RY['j'], cx(8), LRAIL))
    new.append(ceramic(cx(8), 256))
    new.append(wire(cx(7), RY['h'], 380, RY['h'], '#6B7280'))
    o.append(g('1', *new))

    lab = [t(10.0, RY['j'] + 4, '3V3', 7, '#A02C2C', 'start'),
           t(round((cx(1) + cx(2)) / 2, 1), RY['f'] - 12, '10k pull-up', 6.5),
           t(cx(2) + 14, 260.0, '100nF debounce', 6.5, anchor='start'),
           t(round((cx(2) + cx(4)) / 2, 1), RY['g'] - 12, '1k', 6.5),
           t(cx(5) + 22, 62.0, 'tactile button', 7, anchor='start'),
           t(cx(5) + 22, 72.0, 'straddles the gap', 6.5, '#666', 'start', bold=False),
           t(20.0, RY['h'] - 8, 'D7', 7.5, '#333', 'start'),
           t(20.0, RY['h'] + 4, 'button', 6, '#666', 'start', bold=False),
           t(10.0, RY['i'] - 8, 'OUT+ from', 6.5, '#A8632C', 'start'),
           t(10.0, RY['i'] + 1, 'the charger', 6.5, '#A8632C', 'start'),
           t(round((cx(6) + cx(7)) / 2, 1), RY['g'] - 12, '1M', 6.5),
           t(cx(7) + 13, 232.0, '1M', 6.5, anchor='start'),
           t(cx(8) + 12, 260.0, '100nF', 6.5, anchor='start'),
           t(384.0, RY['h'] - 6, 'D2', 7.5, '#333', 'start'),
           t(384.0, RY['h'] + 5, 'battery sense', 6.5, '#666', 'start', bold=False),
           t(cx(6) + 6, ROWE + 3, 'upper half → GND', 6.5, BLUE, 'start')]
    o.append(g('1', *lab))

    o.append(t(8.0, 322.0, 'Stage 9 — the collapse button and the battery-sense divider '
               '(board 2, columns 1–8)', 8.5, '#222', 'start'))
    o.append(t(8.0, 336.0, 'the switch’s two internal nodes end up in different blocks: '
               'lower half = the 1k, upper half = GND', 7, '#666', 'start',
               bold=False, halo=False))
    o.append(t(8.0, 346.0, 'the divider’s midpoint sits at half the cell voltage; the firmware '
               'reads it and doubles it', 7, '#666', 'start', bold=False, halo=False))
    o.append('</svg>')
    return ''.join(o)


# ============================ FIGURE 13 ======================================
def fig13():
    """Logic-analyzer probe map - a labelled diagram."""
    W, H, Y0 = 470, 330, -10
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 %s %s %s" role="img" '
         'aria-label="Stage 11 — which logic-analyzer probe clips onto which node">'
         % (Y0, W, H),
         '<rect y="%s" width="%s" height="%s" fill="#FFFFFF"/>' % (Y0, W, H)]
    o.append('<rect x="14" y="34" width="104" height="220" rx="5" fill="%s" stroke="%s"/>'
             % (DARK, DARK_E))
    o.append(t(66.0, 54.0, '8-ch analyzer', 8.5, '#FFF', halo=False))
    o.append(t(66.0, 66.0, '24 MHz · fx2lafw', 6.5, '#AAB', bold=False, halo=False))

    chans = (('GND', 'the GND rail  ← FIRST, ALWAYS', '#333', 'all'),
             ('CH0', 'BIT_A — channel A comparator out', '#6B7280', 'A, B'),
             ('CH1', 'BIT_B — channel B comparator out', '#6B7280', 'A, B'),
             ('CH2', 'CHRG tap  (D4)', '#D0342C', 'C'),
             ('CH3', 'STDBY tap  (D5)', '#3B72C4', 'C'),
             ('CH4', 'button node  (D7)', '#8A6520', 'D, F'),
             ('CH5', 'SW pip, red  (D10)', LED_F, 'E, F'),
             ('CH6', 'NE pip, green  (D8)', '#2E9E5B', 'F'),
             ('CH7', 'NW pip, power  (D9)', '#D9A44A', 'E'))
    y = 88
    for name, target, colr, cap in chans:
        o.append('<circle cx="118" cy="%s" r="2.5" fill="%s"/>' % (y, PIN))
        o.append(t(104.0, y + 3, name, 7, PIN, 'end', halo=False))
        o.append(wire(118, y, 236, y, colr))
        o.append(t(244.0, y + 3, target, 7, '#333', 'start'))
        o.append(t(414.0, y + 3, cap, 6.5, '#666', 'start', bold=False))
        y += 20
    o.append(t(414.0, 78.0, 'capture', 6.5, '#999', 'start', bold=False))
    o.append(t(244.0, 78.0, 'clip onto', 6.5, '#999', 'start', bold=False))

    o.append('<rect x="236" y="264" width="228" height="30" rx="4" fill="#F6E7E2" '
             'stroke="#B3402F"/>')
    o.append(t(244.0, 276.0, 'NEVER the 18 V rail, the boost output, or the cell.', 6.5,
               '#B3402F', 'start'))
    o.append(t(244.0, 286.0, 'These are 3.3 V inputs — one wrong clip kills two devices.',
               6.5, '#B3402F', 'start'))
    o.append(t(8.0, 276.0, 'Stage 11 — the probe map', 8.5, '#222', 'start'))
    o.append(t(8.0, 290.0, 'ground first, off last', 7, '#666', 'start', bold=False, halo=False))
    o.append('</svg>')
    return ''.join(o)
