"""Generate a FRESH, UNROUTED QREG rev G board (placement + zones only).

================================================================================
!!  DANGER — THE LIVE BOARD IS THE SINGLE SOURCE OF TRUTH, NOT THIS SCRIPT  !!
================================================================================
schematics/qreg.kicad_pcb is the routed, DRC-clean, as-manufactured layout.
Running this script against that path DESTROYS:
  - ALL routing (~500 track segments, 99 vias),
  - the dual-layer GND stitching vias and island fixes,
  - via tenting (8 vias tented front+back),
  - R30's post-generation +3V3 rework routing,
  - zone fills,
and SaveBoard additionally clobbers qreg.kicad_pro (netclasses live in the
PROJECT file: Default clearance 0.15 / track 0.3 / via 0.6/0.3 — restore and
verify after ANY pcbnew save).

This script exists ONLY for a from-scratch re-spin. It refuses to overwrite an
existing output file unless run with --force; use --out to generate elsewhere.

Run with KiCad's bundled Python (has pcbnew):
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
      schematics/gen_qreg_pcb.py --out /tmp/qreg_respin.kicad_pcb

Full re-spin pipeline (each step manual; the generator only does step 1):
  1. THIS SCRIPT  → placement, pad nets (from schematics/qreg.net), GND pours
     (solid-connect), AnalogCore rule area, silk, logo. Components come from
     schematics/qreg_components.json (dumped by gen_qreg_sch.py — regenerate it
     there first; this old bundled Python can't import that module directly,
     hence the JSON hand-off).
  2. pcbnew.ExportSpecctraDSN(board, dsn_path) — export for autorouting.
  3. freerouting-2.1.0.jar headless: /opt/homebrew/opt/openjdk/bin/java -jar
     freerouting-2.1.0.jar -de board.dsn -do board.ses  (jar lives in the
     session scratchpad or re-download from freerouting GitHub releases).
  4. pcbnew.ImportSpecctraSES(board, ses_path) — pull routes back in.
  5. GND pours: keep ZONE_CONNECTION_FULL (solid connect; emitted here) and
     refill with pcbnew.ZONE_FILLER after EVERY copper change — fill-adjacent
     DRC artifacts appear otherwise.
  6. Island stitch: add stitching vias on BOTH layers for isolated GND islands;
     via-in-pad on a GND pad is the legal fallback for slivers.
  7. Tenting pass: via.SetFrontTentingMode/SetBackTentingMode(
     pcbnew.TENTING_MODE_TENTED) — live board tents U5.2/U8.2/C25.2 GND
     via-in-pads, both C5.2-adjacent vias, and the 3 R34/IO8 signal vias.
  8. Restore schematics/qreg.kicad_pro netclasses (see clobber warning above)
     BEFORE running DRC.
  9. Verification bar (all four, explicitly): 0 ERC; 0 non-silk DRC;
     netlist export matches design intent; AnalogCore hostile-net audit clean
     (whitelist N_.*|GND|\\+5VA|\\+18V — enforced by schematics/qreg.kicad_dru,
     which must ship alongside the board file).

Floorplan (70 x 50 mm, 2 layers):
  - top-left     analog front-end (both channels + LM393), far from radio & boost
  - top-center   MCU support (EN/BOOT buttons, decoupling, BIT pullups, status LED)
  - left edge    USB-C (opening off-board) + ESD + charger + battery connector
  - bottom       power path, 3V3 LDO, HV boost, then 78L05 analog chain
  - right edge   ESP32-C6-MINI-1, antenna overhanging the edge + copper keep-out
"""

import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
# ref -> (lib, sym, value, footprint, lcsc); dumped by gen_qreg_sch's COMPONENTS
# (KiCad's bundled Python predates the syntax used by that module's imports)
import json
COMPONENTS = json.load(open(os.path.join(HERE, 'qreg_components.json')))

FP_DIR = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'
LOGO_DIR = os.path.normpath(os.path.join(HERE, '..', 'brand', 'silkscreen'))
NET_FILE = os.path.join(HERE, 'qreg.net')
DEFAULT_OUT = os.path.join(HERE, 'qreg.kicad_pcb')

W, H = 70.0, 50.0          # board size, mm
OX, OY = 50.0, 50.0        # page offset of board top-left corner

# ref -> (x, y, rot_deg) relative to board top-left. J2/U1 x are advisory:
# they get re-anchored to the board edge from their computed bounding box.
# Positions synced to the as-routed board: TP4/TP5 moved next to the
# MCU BIT nets, C19 shifted +0.5mm for the 1206 swap, R34 added post-review.
PLACE = {
    # analog front-end, top-left (3.5mm pitch; zener diodes vertical, col 0)
    'D1': (5, 8, 90), 'D2': (5, 18.5, 90),
    'R2': (8, 5, 0), 'C3': (11.5, 5, 0), 'R5': (15, 5, 0), 'R61': (18.5, 5, 0),
    'R62': (22, 5, 0), 'R63': (25.5, 5, 0), 'Q2': (29, 5, 0), 'R7': (32.5, 5, 0),
    'R8': (8, 9.5, 0), 'R9': (11.5, 9.5, 0), 'C4': (15, 9.5, 0), 'C5': (18.5, 9.5, 0),
    'C6': (22, 9.5, 0), 'R10': (25.5, 9.5, 0), 'R11': (29, 9.5, 0), 'R12': (32.5, 9.5, 0), 'C7': (36, 6, 0),
    'R14': (8, 15.5, 0), 'C9': (11.5, 15.5, 0), 'R15': (15, 15.5, 0), 'R161': (18.5, 15.5, 0),
    'R162': (22, 15.5, 0), 'R163': (25.5, 15.5, 0), 'Q3': (29, 15.5, 0), 'R17': (32.5, 15.5, 0),
    'R18': (8, 20, 0), 'R19': (11.5, 20, 0), 'C10': (15, 20, 0), 'C11': (18.5, 20, 0),
    'C12': (22, 20, 0), 'R20': (25.5, 20, 0), 'R21': (29, 20, 0), 'R22': (32.5, 20, 0), 'C13': (36, 17, 0),
    'U2': (38.5, 21.5, 0), 'C8': (44, 21.5, 0),
    'R1': (36.5, 31, 0), 'C1': (41, 31, 0),
    # USB-C + ESD + charger + battery, left/bottom-left
    'J2': (4, 27, 0),
    'R41': (13, 23.5, 0), 'R42': (16, 23.5, 0), 'U7': (14.5, 27.5, 0), 'C15': (14, 31.5, 0),
    'U3': (17.5, 37, 0), 'R43': (12, 34, 0),
    'R44': (9, 41, 0), 'LED2': (9, 44.5, 0), 'R45': (13, 41, 0), 'LED3': (13, 44.5, 0),
    'J3': (22, 46, 0), 'C25': (20.5, 41, 0),
    'Q1': (24, 32, 0), 'D3': (29, 32, 0), 'R27': (33.5, 32, 0),
    'U4': (31, 37, 0), 'C16': (28, 41, 0), 'C17': (31, 41, 0),
    # HV boost, bottom-center (C19 is the 1206 50V part; center as-routed)
    'R30': (36.5, 41.5, 0), 'U5': (40, 37, 180), 'D4': (50, 37, 90), 'L1': (46, 37, 0),
    'C18': (36, 37, 0), 'C19': (48.5, 41.5, 0), 'R28': (41, 41.5, 0), 'R29': (44, 41.5, 0),
    # analog LDO chain, bottom-right (below module)
    'C23': (53, 41.5, 0), 'U6': (56.5, 37, 0), 'C24': (61.5, 37, 0),
    'FB1': (56.5, 41.5, 0), 'C2': (60, 41.5, 0), 'C14': (63.5, 41.5, 0),
    # MCU support, top-center
    'SW1': (44, 7, 0), 'SW2': (44, 14.2, 0),
    'R32': (51, 4.5, 0), 'C20': (54, 4.5, 0), 'R33': (51, 7.5, 0), 'LED4': (54, 7.5, 0),
    'C21': (64.5, 16, 0), 'C22': (51, 19.5, 0), 'R13': (51, 13.5, 0), 'R23': (54, 13.5, 0),
    'R31': (51.5, 22.5, 0),
    # R34: GPIO8 BOOT-fallback pullup (+3V3 -> IO8 -> U1.22), added in the
    # design-review pass. Part data comes from qreg_components.json (already
    # present there); position is as-routed, SW of the +5VA/BOOT F.Cu
    # diagonals — do NOT move it NE across them without rechecking clearance.
    'R34': (53.8, 31.4, 0),
    # CC-line ESD, below USB connector
    'U8': (7, 34.8, 0),
    # power rocker connector, bottom edge (wires to panel-mount KCD11 in the case)
    'J4': (35.5, 46, 0),
    # test points: TP1-TP3/TP6-TP8 probe row on the top edge; TP4/TP5 (BIT_A/B)
    # sit next to the MCU as-routed; TP9 is the second GND (shield foil contact)
    'TP1': (8, 2, 0), 'TP2': (11, 2, 0), 'TP3': (14, 2, 0),
    'TP4': (48.0939, 18.9198, 0), 'TP5': (54.0, 18.5, 0),
    'TP6': (23, 2, 0), 'TP7': (26, 2, 0), 'TP8': (29, 2, 0), 'TP9': (2, 16, 0),
    # module, right edge, antenna off-board
    'U1': (62.5, 25, 0),
}
MOUNTING_HOLES = [(3, 3), (3, 47), (58, 2.5), (45, 47)]
FIDUCIALS = [(2.5, 13), (66, 8), (4.5, 43.5)]   # FID3 as-routed (moved off C-block)

# AnalogCore sanctuary (rel coords, both copper layers). The rule area is
# emitted with ALL disallow flags OFF on purpose: net-blind zone flags would
# ban the analog section's own tracks. The actual enforcement — no copper of
# non-whitelisted nets (N_.*|GND|\+5VA|\+18V) inside — is the custom rule in
# schematics/qreg.kicad_dru, which references this area BY NAME. Keep the name
# and the .kicad_dru file in sync, and ship both.
ANALOG_CORE = {'name': 'AnalogCore', 'rect': (2.0, 2.0, 33.0, 22.5)}

# EMI shield fence silk (rel coords): foil lid seating outline + label.
SHIELD_SILK_RECT = (1.5, 1.5, 45.5, 29.5)
SHIELD_SILK_WIDTH = 0.15
SHIELD_LABEL = ('SHIELD ZONE - FIT FOIL LID  TP8+TP9 = GND', 23.5, 31.0, 0.9)

# Back-silk brand logo (footprint lives in brand/silkscreen/, generated by
# gen_kybos_logo_mod.py there).
LOGO = {'ref': 'G1', 'name': 'kybos_logo', 'pos': (35.0, 25.0), 'rot': 180}

# --------------------------------------------------------------------------
# NOT REPRODUCED by this generator — live-board content a re-spin must redo
# manually (enumerated from the design-review drift list; pipeline steps 2-9 above):
#   * ALL routing: ~500 segments + 99 vias, incl. dual-layer GND stitching
#     vias, island fixes, and GND via-in-pads (U5.2, U8.2, C25.2, C5-adjacent)
#   * R34's IO8 route: pad22 -> via (106.25,78.2) -> B.Cu -> via (105.5,81.4)
#     -> R34.2, +3V3 tap via (102.2,81.4) — dives under the +5VA/BOOT diagonals
#   * R30 pad-1 rework ROUTING (2 F.Cu segments to the +3V3 corner at
#     (83.145, 88.267)); the pad NET itself is correct here since qreg.net
#     already carries R30.1 on +3V3
#   * via tenting attributes (8 vias tented front+back)
#   * zone fills (refill post-route)
#   * qreg.kicad_pro netclasses (SaveBoard clobbers the project file)
# --------------------------------------------------------------------------


def mm(v):
    return pcbnew.FromMM(v)


def vec(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def set_rot(fp, deg):
    try:
        fp.SetOrientationDegrees(deg)
    except AttributeError:
        fp.SetOrientation(pcbnew.EDA_ANGLE(deg, pcbnew.DEGREES_T))


def load_netmap():
    text = open(NET_FILE).read()
    netmap = {}
    for m in re.finditer(r'\(net\s*\(code "[^"]*"\)\s*\(name "([^"]+)"\)(.*?)(?=\(net\s*\(code|\Z)',
                         text, re.S):
        name, body = m.group(1), m.group(2)
        for n in re.finditer(r'\(node\s*\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', body, re.S):
            netmap[(n.group(1), n.group(2))] = name
    return netmap


def antenna_direction(fp):
    """Unit-ish vector from pad centroid toward bbox center = away from pins
    (for modules: toward the antenna; for connectors: toward the opening)."""
    pads = list(fp.Pads())
    cx = sum(p.GetPosition().x for p in pads) / len(pads)
    cy = sum(p.GetPosition().y for p in pads) / len(pads)
    bb = fp.GetBoundingBox()
    return (bb.GetCenter().x - cx, bb.GetCenter().y - cy)


def orient_toward(fp, target):
    """Rotate fp so its pad-free end points toward target ('left'/'right')."""
    best, best_score = 0, None
    for deg in (0, 90, 180, 270):
        set_rot(fp, deg)
        dx, _ = antenna_direction(fp)
        score = dx if target == 'right' else -dx
        if best_score is None or score > best_score:
            best, best_score = deg, score
    set_rot(fp, best)
    return best


def parse_args(argv):
    out, force = DEFAULT_OUT, False
    args = list(argv)
    while args:
        a = args.pop(0)
        if a == '--force':
            force = True
        elif a == '--out':
            if not args:
                raise SystemExit('--out needs a path')
            out = args.pop(0)
        else:
            raise SystemExit('usage: gen_qreg_pcb.py [--out PATH] [--force]')
    return out, force


def main():
    out, force = parse_args(sys.argv[1:])
    if os.path.exists(out) and not force:
        raise SystemExit(
            'REFUSING to overwrite existing board file:\n  %s\n'
            'The live qreg.kicad_pcb is the routed source of truth; regenerating\n'
            'destroys routing, stitching, tenting and rework (see module docstring).\n'
            'Use --out for a scratch location, or --force if you REALLY mean it.' % out)

    board = pcbnew.NewBoard(out)
    netmap = load_netmap()

    # nets
    nets = {}
    for name in sorted(set(netmap.values())):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni

    unmatched = []
    for ref, (x, y, rot) in PLACE.items():
        lib, symname, value, fpid, lcsc = COMPONENTS[ref]
        fplib, fpname = fpid.split(':')
        fp = pcbnew.FootprintLoad(f'{FP_DIR}/{fplib}.pretty', fpname)
        if fp is None:
            raise SystemExit(f'footprint not found: {fpid}')
        fp.SetReference(ref)
        fp.SetValue(value)
        # keep the lib nickname + LCSC on the board footprint (schematic-parity
        # cosmetics flagged in design review)
        fp.SetFPID(pcbnew.LIB_ID(fplib, fpname))
        if lcsc:
            fp.SetField('LCSC', lcsc)
        board.Add(fp)
        if ref == 'U1':
            set_rot(fp, 270)   # antenna toward +x, off the right board edge
        elif ref == 'J2':
            orient_toward(fp, 'left')
        else:
            set_rot(fp, rot)
        fp.SetPosition(vec(x, y))
        # edge anchoring
        if ref == 'J2':   # connector lip 1.2mm past left board edge
            bb = fp.GetBoundingBox()
            fp.Move(pcbnew.VECTOR2I(mm(OX - 2.2) - bb.GetLeft(), 0))
        # pad -> net
        for pad in fp.Pads():
            num = pad.GetNumber()
            net = netmap.get((ref, num))
            if net is None and ref == 'J2' and num.startswith('S'):
                net = netmap.get(('J2', 'SH'))
            if net is None and ref == 'U1' and num == '54':
                net = 'GND'   # module EP
            if net is None:
                if (ref, num) not in unmatched:
                    unmatched.append((ref, num))
                continue
            pad.SetNet(nets[net])

    for i, (x, y) in enumerate(MOUNTING_HOLES, 1):
        fp = pcbnew.FootprintLoad(f'{FP_DIR}/MountingHole.pretty', 'MountingHole_2.2mm_M2')
        fp.SetReference(f'H{i}')
        fp.SetValue('M2')
        board.Add(fp)
        fp.SetPosition(vec(x, y))
    for i, (x, y) in enumerate(FIDUCIALS, 1):
        fp = pcbnew.FootprintLoad(f'{FP_DIR}/Fiducial.pretty', 'Fiducial_1mm_Mask2mm')
        fp.SetReference(f'FID{i}')
        fp.SetValue('Fiducial')
        board.Add(fp)
        fp.SetPosition(vec(x, y))

    # back-silk brand logo (flipped to B side, as on the live board)
    logo = pcbnew.FootprintLoad(LOGO_DIR, LOGO['name'])
    if logo is None:
        raise SystemExit(f'logo footprint not found in {LOGO_DIR}')
    logo.SetReference(LOGO['ref'])
    logo.SetValue(LOGO['name'])
    board.Add(logo)
    logo.SetPosition(vec(*LOGO['pos']))
    try:
        logo.Flip(logo.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    except (AttributeError, TypeError):
        logo.Flip(logo.GetPosition(), True)
    set_rot(logo, LOGO['rot'])

    # thermal via farms on GND: TP4056 EP and module EP (JLC min 0.3 drill)
    def via_farm(ref, pad_num, nx, ny, pitch):
        for f in board.GetFootprints():
            if f.GetReference() == ref:
                pad = f.FindPadByNumber(pad_num)
                if pad is None:
                    return
                c = pad.GetPosition()
                for ix in range(nx):
                    for iy in range(ny):
                        via = pcbnew.PCB_VIA(board)
                        via.SetPosition(pcbnew.VECTOR2I(
                            c.x + mm((ix - (nx - 1) / 2) * pitch),
                            c.y + mm((iy - (ny - 1) / 2) * pitch)))
                        via.SetDrill(mm(0.3))
                        via.SetWidth(mm(0.6))
                        via.SetViaType(pcbnew.VIATYPE_THROUGH)
                        via.SetNet(nets['GND'])
                        board.Add(via)
    via_farm('U3', '9', 2, 3, 1.0)
    via_farm('U1', '54', 3, 3, 1.6)

    # board outline
    corners = [(0, 0), (W, 0), (W, H), (0, H)]
    for i in range(4):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(vec(*corners[i]))
        seg.SetEnd(vec(*corners[(i + 1) % 4]))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(mm(0.1))
        board.Add(seg)

    # GND pours, both layers, solid pad connection (pipeline step 5 keeps this)
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        zone = pcbnew.ZONE(board)
        zone.SetLayer(layer)
        zone.SetNet(nets['GND'])
        chain = pcbnew.SHAPE_LINE_CHAIN()
        for cx, cy in corners:
            chain.Append(vec(cx, cy))
        chain.SetClosed(True)
        zone.Outline().AddOutline(chain)
        zone.SetLocalClearance(mm(0.3))
        zone.SetMinThickness(mm(0.2))
        zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        board.Add(zone)

    # AnalogCore named rule area (see ANALOG_CORE comment: flags deliberately
    # OFF; qreg.kicad_dru does the real policing by zone name)
    ra = pcbnew.ZONE(board)
    ra.SetIsRuleArea(True)
    ra.SetZoneName(ANALOG_CORE['name'])
    lset = pcbnew.LSET()
    lset.AddLayer(pcbnew.F_Cu)
    lset.AddLayer(pcbnew.B_Cu)
    ra.SetLayerSet(lset)
    ra.SetDoNotAllowTracks(False)
    ra.SetDoNotAllowVias(False)
    ra.SetDoNotAllowPads(False)
    ra.SetDoNotAllowFootprints(False)
    try:
        ra.SetDoNotAllowZoneFills(False)
    except AttributeError:
        ra.SetDoNotAllowCopperPour(False)
    x1, y1, x2, y2 = ANALOG_CORE['rect']
    chain = pcbnew.SHAPE_LINE_CHAIN()
    for cx, cy in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
        chain.Append(vec(cx, cy))
    chain.SetClosed(True)
    ra.Outline().AddOutline(chain)
    board.Add(ra)

    # silkscreen: board name, shield fence + label
    txt = pcbnew.PCB_TEXT(board)
    txt.SetText('Kybos QREG rev G')
    txt.SetPosition(vec(52, 48.5))
    txt.SetLayer(pcbnew.F_SilkS)
    txt.SetTextSize(pcbnew.VECTOR2I(mm(1.2), mm(1.2)))
    board.Add(txt)

    sx1, sy1, sx2, sy2 = SHIELD_SILK_RECT
    fence = ((sx1, sy1, sx2, sy1), (sx2, sy1, sx2, sy2),
             (sx2, sy2, sx1, sy2), (sx1, sy2, sx1, sy1))
    for ax, ay, bx, by in fence:
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(vec(ax, ay))
        seg.SetEnd(vec(bx, by))
        seg.SetLayer(pcbnew.F_SilkS)
        seg.SetWidth(mm(SHIELD_SILK_WIDTH))
        board.Add(seg)
    label, lx, ly, lsize = SHIELD_LABEL
    txt = pcbnew.PCB_TEXT(board)
    txt.SetText(label)
    txt.SetPosition(vec(lx, ly))
    txt.SetLayer(pcbnew.F_SilkS)
    txt.SetTextSize(pcbnew.VECTOR2I(mm(lsize), mm(lsize)))
    board.Add(txt)

    pcbnew.SaveBoard(out, board)
    print(f'wrote {out}: {len(PLACE)} footprints + {len(MOUNTING_HOLES)} holes')
    print('REMINDER: this board is UNROUTED. Pipeline steps 2-9 in the module')
    print('docstring are still ahead of you, and qreg.kicad_pro netclasses must')
    print('be restored after every SaveBoard.')
    if unmatched:
        print('PADS WITHOUT NET (review):', unmatched)


if __name__ == '__main__':
    main()
