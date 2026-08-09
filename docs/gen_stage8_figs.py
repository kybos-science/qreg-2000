#!/usr/bin/env python3
"""Generate the stage-8 (battery power) breadboard figures for docs/bench-guide.html.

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
