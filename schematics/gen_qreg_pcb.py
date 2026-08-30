"""Generate a FRESH, UNROUTED QREG rev B board (placement + zones only).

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
  3. freerouting-2.1.0.jar headless. ALL OF THESE FLAGS ARE MANDATORY - a
     bare -de/-do invocation does not terminate:
       java -jar freerouting-2.1.0.jar -de board.dsn -do board.ses \
            -mp 120 -mt 1 -oit 0.01 -dct 1 -da
       * -mt 1  single-threaded. The jar's own warning: "Multi-threaded route
         optimization is broken and it is known to generate clearance
         violations." It is also faster to converge here, being deterministic.
       * -mp    bounds the run. Without it the optimizer runs unbounded and
         the .ses is never written.
       * -dct 1 dialog confirmation timeout. Without it the router finishes,
         logs completion, then blocks forever on a confirmation dialog it
         cannot draw, spinning a core and never writing the .ses.
       * -da    disables the analytics client.
     The option list is undocumented and `--help` hangs the same way. It is in
     app/freerouting/settings/GlobalSettings.class:
       -da -dct -de -di -dl -do -dr -help -host -hr -im -inc -is -l
       -mp -mt -oit -us
     Watch the log: each pass prints "(N unrouted and M violations)". The M
     is freerouting seeing U1's pads cross the outline and is the same 15
     documented in qreg.kicad_dru 2b. N should fall to single digits within
     ~5 passes; if it plateaus high, a NETCLASS WIDTH is too wide to escape
     some pad - see restore_qreg_pro.py's Power class for how that presents.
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
     (whitelist: the ENUMERATED sanctuary nets in schematics/qreg.kicad_dru
     rule 1, which must ship alongside the board file; audit_analog_core.py
     re-states it independently).

Floorplan (rev B: 92 x 68 mm, 4 layers) - full zone map and the distances the
design turns on are in docs/REVB-INTERFACE.md.
  - NW           analog sanctuary: zeners at the extreme NW corner, both
                 channels, LM393, +5VA regulator chain (43 x 40 = 17.2 cm2)
  - north edge   USB-C (opening through the NORTH wall), ESD, MCP73833
                 charger, power path, 3V3 LDO
  - NE           MCU support; ESP32-C6-MINI-1 on the east edge with 5.85 mm
                 of overhang so no board material sits under the radiator
  - centre       the five die pips, now UNDER the pips themselves - this is
                 what deletes the light-guide subsystem
  - SE           collapse key (Kailh Choc v1)
  - SW           HV generator in its own ground-fenced compartment, 49 mm
                 from the zeners
  - south edge   cell connector, protector, reverse-polarity FET, and J4 to
                 the panel rocker

Layer stack:
  F.Cu   components, signal, GND fill stitched to In1 on ~5 mm pitch
  In1.Cu SOLID UNBROKEN GND. No splits, no moats, no routing. This one is
         REAL and enforced twice: export_qreg_dsn.py retypes the layer to
         "power" so the autorouter will not use it, and qreg.kicad_dru rule 5
         fails DRC on any non-GND track or via that lands there anyway.
  In2.Cu power rails AND general routing. It carries no pour, so the router
         uses it as the third signal layer - which is what lets In1 stay
         sacred. Signals here reference In1 directly. Nothing whose return
         path would have to cross a rail edge belongs here, and with no rail
         pours there is no rail edge to cross.
  B.Cu   bottom-side routing, the charger NTC, the piezo, GND fill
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
LOCAL_FP_DIR = os.path.join(HERE, 'footprints', 'kybos.pretty')
LOGO_DIR = os.path.normpath(os.path.join(HERE, '..', 'brand', 'silkscreen'))
NET_FILE = os.path.join(HERE, 'qreg.net')
DEFAULT_OUT = os.path.join(HERE, 'qreg.kicad_pcb')

W, H = 96.0, 68.0          # board bounding box, mm  (rev B; rev A was 70 x 50)
CHAMFER = 26.0             # NE corner chamfer leg; outline is a pentagon
# Outline, clockwise from the NW corner. The NE corner is cut away so the
# module's radiator - rotated 45 deg to point north-east - cantilevers over
# open air while retreating inside the 96 x 68 bounding rectangle. Both
# chamfer vertices are convex (135 deg interior), so no inside-corner router
# radius is required.
OUTLINE = [(0.0, 0.0), (W - CHAMFER, 0.0), (W, CHAMFER), (W, H), (0.0, H)]
# Board-setup copper-to-edge clearance. The GND pours are drawn inset by this
# rather than flush with the outline; see the comment at the pour.
ZONE_EDGE_INSET = 0.5


def _inset(poly, d):
    """Shrink a convex polygon by d mm: offset every edge along its inward
    normal, then intersect consecutive offset lines."""
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    lines = []
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        ex, ey = bx - ax, by - ay
        ln = (ex * ex + ey * ey) ** 0.5
        nx, ny = -ey / ln, ex / ln
        if (cx - ax) * nx + (cy - ay) * ny < 0:      # point it inward
            nx, ny = -nx, -ny
        lines.append((nx, ny, nx * (ax + nx * d) + ny * (ay + ny * d)))
    out = []
    for i in range(n):
        a1, b1, c1 = lines[i - 1]
        a2, b2, c2 = lines[i]
        det = a1 * b2 - a2 * b1
        out.append(((c1 * b2 - c2 * b1) / det, (a1 * c2 - a2 * c1) / det))
    return out

# --- U1 anchor, derived rather than typed ----------------------------------
# At rot 315 the footprint's local -y axis (the antenna) points north-east, so
# a local point's perpendicular distance from the chamfer's outward normal is
# -v. Espressif's keep-out polygon starts at local y = -5.60 (the radiator
# root) and the pad rows stop at -5.30; a 0.30 mm copper-to-edge clearance and
# a 0.20 mm outline tolerance do not both fit in that 0.30 mm gap, so the
# 0.35 mm goes to the keep-out (qreg.kicad_dru rule 2b).
U1_EDGE_MARGIN = 0.35      # board edge sits this far SW of the radiator root
U1_S = 5.60 - U1_EDGE_MARGIN            # 5.25 mm: anchor -> board edge
_R2 = 2.0 ** 0.5
U1_POS = (W - CHAMFER / 2.0 - U1_S / _R2, CHAMFER / 2.0 + U1_S / _R2)


def _u1(u, v):
    """Map a U1-local (u, v) in mm to board coordinates at rot 315."""
    k = 1.0 / _R2
    return (U1_POS[0] + k * (u - v), U1_POS[1] + k * (u + v))
OX, OY = 40.0, 40.0        # page offset of board top-left corner
LAYERS = 4                 # F.Cu / In1.Cu (solid GND) / In2.Cu (power) / B.Cu

# ---------------------------------------------------------------------------
# REV B FLOORPLAN.  Board frame: origin at the NW corner, +x east, +y south.
# Annotated version: docs/img/revb-floorplan.svg (schematics/render_floorplan.py).
#
# ZONE MAP
#   A  ANALOG SANCTUARY   (2,2)-(38,42)    zeners at the north edge, chains
#                                          in four N-S columns, LM393 south
#   B  POWER ENTRY        (52,0)-(90,14)   USB-C on the NORTH edge, ESD,
#                                          MCP73833 charger, power path, LDO
#   C  MCU SUPPORT        (62,16)-(80,27)  EN/BOOT, decoupling, BIT pullups
#   D  RADIO              (81.25,17.25)-(97.85,30.75)  module, 5.85 overhang
#   E  UI / DIE PIPS      quincunx centre (50.5,37.8), pitch 17; U10 in the
#                         vacated strip at (42.7,37.8); LM2775 row at y 42
#   F  COLLAPSE KEY       (73.5,45.5)-(88.5,60.5)   Kailh Choc v1
#   G  HV GENERATOR       (2,48)-(26,66)   ground-fenced, output RC inside
#   H  BATTERY / SWITCH   (28,52)-(74,66)  cell, protector, RP FET, J4
#   J  POWER SPINE        x 46-50          VBUS/VSYS/VBAT/+3V3 north<->south
#
# The separations the design turns on are measured off the board by
# audit_floorplan.py and audit_analog_core.py, which run in `just pcb-verify`.
# ---------------------------------------------------------------------------

# PLACEMENT COMES OUT OF qreg.kicad_pcb, NOT OUT OF THIS FILE.
#
# The board is the source of truth for where every part sits, so this script
# reads it rather than carrying a second copy that can disagree with it.
# load_placement() returns board-frame coordinates: the page offset (OX, OY)
# is removed, +x east, +y south from the NW corner.
BOARD_FILE = os.path.join(HERE, 'qreg.kicad_pcb')


def load_placement():
    """ref -> (x_mm, y_mm, rot_deg, flipped) for every footprint on the board."""
    b = pcbnew.LoadBoard(BOARD_FILE)
    out = {}
    for fp in b.GetFootprints():
        p = fp.GetPosition()
        out[fp.GetReference()] = (pcbnew.ToMM(p.x) - OX, pcbnew.ToMM(p.y) - OY,
                                  fp.GetOrientationDegrees(), fp.IsFlipped())
    return out


# --- Rule areas ------------------------------------------------------------
# AnalogCore: flags deliberately OFF (net-blind flags would ban the analog
# section's own tracks); qreg.kicad_dru does the policing by zone name.
# East wall 45 -> 38 (2026-08-28): the sanctuary gives up the strip the
# centred die needs; the signal chains fill (2,2)-(38,42) with 4 mm of margin
# east of the columns rather than 2.25.
ANALOG_CORE = {'name': 'AnalogCore', 'rect': (2.0, 2.0, 38.0, 42.0)}

# Layer-scoped guard margins around the sanctuary: grown copies of the
# AnalogCore rect, each drawn on ONE copper layer, because rule areas are
# per-layer objects and that is the layer scoping that actually works in the
# DRC expression language (qreg.kicad_dru rules 1b/1c bind to these BY NAME).
# F.Cu gets 1.0 mm of standoff, In2.Cu - the layer a long haul dives to, with
# no pour to stop it - gets 2.0 mm. B.Cu is deliberately relaxed (base rule
# only): it sits under the solid In1 plane and legitimately carries only
# BIT_A/BIT_B beneath the sanctuary. audit_analog_core.py re-states the same
# standoffs independently and self-tests them by injection.
ANALOG_GUARDS = [
    ('AnalogGuardF', 1.0, 'F.Cu'),
    ('AnalogGuardIn2', 2.0, 'In2.Cu'),
]

# GND stitching fence just east of the chain columns: through vias on ~4.5 mm
# pitch tying F.Cu pour, In1 plane, and B.Cu pour into a wall between the
# front end and everything east of it - the gradient the disallow rules
# cannot build in copper. All GND, all inside the sanctuary (whitelisted).
GND_FENCE = [(33.0, y) for y in (3, 7.5, 12, 16.5, 21, 25.5, 30, 34.5, 39)]

# HVPump: same treatment, and it exists for the MIRROR rule - keeping the
# front end's own 1 Mohm nets OUT of the switching compartment is the failure
# nobody looks for.
HV_PUMP = {'name': 'HVPump', 'rect': (2.0, 48.0, 26.0, 66.0)}

# AntennaKeepout: ALL disallow flags ON, every layer. This is the one place
# the flags are wanted, because there is no legitimate copper here at all.
# The module footprint carries its own equivalent zone and KiCad 10.0.5's
# filler SILENTLY IGNORES IT - the defect that put copper under rev A's
# radiator in the fabricated gerbers. Drawn from the module's own polygon
# (local +-21.6 x, -5.6..-26 y) mapped through the 270-degree rotation.
# Espressif's own polygon (local +-21.6 x, -5.6..-26 y) mapped through the
# 315-degree rotation, so it is a DIAMOND, not a rectangle. Drawn by hand at
# board level because KiCad 10.0.5's zone filler silently ignores the copy
# embedded in the footprint - the defect that put copper under rev A's
# radiator in the fabricated gerbers.
ANTENNA_KEEPOUT = {'name': 'AntennaKeepout',
                   'poly': [_u1(-21.6, -5.6), _u1(21.6, -5.6),
                            _u1(21.6, -26.0), _u1(-21.6, -26.0)]}

# EMI shield fence silk: foil lid seating outline + label.
# Foil east limit = sanctuary_east + 1.5 (the foil must cover the sanctuary)
# and it may reach no further: a pip aperture may not open onto the foil, and
# the west pip column now sits at x 42 (42 - 1.7 aperture - 0.8 = 39.5).
SHIELD_SILK_RECT = (1.5, 1.5, 39.5, 41.5)
SHIELD_SILK_WIDTH = 0.15
SHIELD_LABEL = ('SHIELD ZONE - FIT FOIL LID  TP8+TP9 = GND', 4.0, 44.0, 0.9)

# Back-silk brand logo (footprint lives in brand/silkscreen/).
LOGO = {'ref': 'G1', 'name': 'kybos_logo', 'pos': (30.0, 46.0), 'rot': 180}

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
    # 1.55 mm: what Eurocircuits' pooled 4-layer service builds and what
    # docs/REVB-INTERFACE.md 1 froze. NewBoard defaults to 1.6, and a
    # regeneration that silently reverted the declared thickness is exactly
    # the both-halves-drift failure verify_fab_package.py now refuses.
    board.GetDesignSettings().SetBoardThickness(pcbnew.FromMM(1.55))
    # Four layers. L2 is a solid unbroken GND reference and L3 carries the
    # power pours; segregation of the analog section is done by GEOMETRY and
    # by the AnalogCore net rule, never by cutting the plane. A split plane
    # with anything crossing it is the classic radiated-emissions failure, and
    # rev B's EMC assessment is a whole-product RED Art. 3(1)(b) campaign with
    # the radio and the converter running at the same time - we would be
    # paying for that re-test ourselves.
    board.SetCopperLayerCount(LAYERS)
    for lid, nm in ((pcbnew.In1_Cu, 'GND'), (pcbnew.In2_Cu, 'PWR')):
        board.SetLayerName(lid, nm)
    netmap = load_netmap()

    # nets
    nets = {}
    for name in sorted(set(netmap.values())):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni

    place = load_placement()
    # Underscore keys in COMPONENTS are sourcing pseudo-parts, not footprints.
    refs = [r for r in COMPONENTS if not r.startswith('_')]
    missing = sorted(set(refs) - set(place))
    if missing:
        raise SystemExit('not on %s: %s' % (BOARD_FILE, ', '.join(missing)))

    unmatched = []
    for ref in refs:
        x, y, rot, flipped = place[ref]
        lib, symname, value, fpid, lcsc = COMPONENTS[ref]
        fplib, fpname = fpid.split(':')
        # 'kybos' is the project's own vendored library (third-party
        # footprints KiCad does not ship, copied in so a bare clone builds -
        # see schematics/footprints/README.md for source and licence).
        libdir = (LOCAL_FP_DIR if fplib == 'kybos'
                  else f'{FP_DIR}/{fplib}.pretty')
        fp = pcbnew.FootprintLoad(libdir, fpname)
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
        # Flip BEFORE setting the orientation: a flip mirrors the angle, so
        # the board's own value only survives if it is applied afterwards.
        # U1 sits at a NON-CARDINAL 315 deg, which is a CPL rotation-error
        # class a 0/90 board does not have - confirm the fab's CPL convention
        # before release (docs/REVB-INTERFACE.md).
        fp.SetPosition(vec(x, y))
        if flipped:
            try:
                fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            except (AttributeError, TypeError):
                fp.Flip(fp.GetPosition(), True)
        set_rot(fp, rot)
        # pad -> net
        for pad in fp.Pads():
            num = pad.GetNumber()
            net = netmap.get((ref, num))
            if net is None and ref == 'J2' and num.startswith('S'):
                net = netmap.get(('J2', 'SH'))
            if net is None and ref == 'U1' and num == '54':
                net = 'GND'   # module EP
            if net is None and (not num or num == 'MP'):
                # Unnumbered mechanical pads and the SMT JST's mounting posts.
                # GND rather than no-net: the posts are what hold a side-entry
                # connector down when someone tugs the cell lead, and a
                # floating copper pad next to a battery connector is not
                # something to leave to chance.
                net = 'GND'
            if net is None:
                if (ref, num) not in unmatched:
                    unmatched.append((ref, num))
                continue
            pad.SetNet(nets[net])

    holes = [place['H%d' % i][:2] for i in range(1, 1 + sum(
        1 for r in place if re.fullmatch(r'H\d+', r)))]
    fids = [place['FID%d' % i][:2] for i in range(1, 1 + sum(
        1 for r in place if re.fullmatch(r'FID\d+', r)))]
    for i, (x, y) in enumerate(holes, 1):
        fp = pcbnew.FootprintLoad(f'{FP_DIR}/MountingHole.pretty', 'MountingHole_2.2mm_M2')
        fp.SetReference(f'H{i}')
        fp.SetValue('M2')
        board.Add(fp)
        fp.SetPosition(vec(x, y))
        # An NPTH pad carries no copper, so the zone filler has nothing to
        # clear and fills flush to the barrel - 15 hole_clearance violations
        # (5 holes x 3 pour layers, actual 0.0000 mm). A local clearance on
        # the pad is what makes the pours respect the drill.
        for pad in fp.Pads():
            pad.SetLocalClearance(mm(0.3))
    for i, (x, y) in enumerate(fids, 1):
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
    # MSOP-10 has NO exposed pad. Rev A's farm targeted the TP4056's EP on
    # pad 9; on the MCP73833 pad 9 is VBAT, so that farm was drilling vias
    # into a live battery pad. Deleted. The two thermal-pad parts rev B adds
    # get farms instead, at the board's own 0.3 mm drill - the library's
    # _ThermalVias footprint variants carry 0.2 mm drills, below what this
    # board (and Eurocircuits' standard class) works to.
    for fx, fy in GND_FENCE:
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(vec(fx, fy))
        via.SetDrill(mm(0.3))
        via.SetWidth(mm(0.6))
        via.SetViaType(pcbnew.VIATYPE_THROUGH)
        via.SetNet(nets['GND'])
        board.Add(via)
    via_farm('U1', '54', 3, 3, 1.6)
    # Farm extents must fit INSIDE the exposed pad: a 0.6 mm via at 1.0 mm
    # pitch needs pad >= (n-1)*pitch + 0.6 in each axis.
    # U10 EP is 2.2 x 3.4 -> 2x3 at 1.0 gives 1.6 x 2.6.
    # U11 EP is 0.9 x 1.6 -> 1x2 at 0.8 gives 0.6 x 1.4.
    via_farm('U10', '29', 2, 3, 1.0)
    via_farm('U11', '9', 1, 2, 0.8)

    # board outline
    corners = OUTLINE
    for i in range(len(corners)):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(vec(*corners[i]))
        seg.SetEnd(vec(*corners[(i + 1) % len(corners)]))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(mm(0.1))
        board.Add(seg)

    # GND pours, both layers, solid pad connection (pipeline step 5 keeps this)
    # GND pours on F.Cu, In1.Cu (the solid reference plane) and B.Cu.
    # In2.Cu is deliberately left BARE: it is the power layer, and pouring GND
    # over it first would mean carving the rails out of a plane instead of
    # drawing them, which is how you end up with a power layer full of slots
    # that nobody meant to create.
    # The pour outline is the board outline INSET BY THE EDGE CLEARANCE, not
    # the board outline itself. Drawing it flush and trusting the filler to
    # pull back is what left 3 copper_edge_clearance violations (one per pour
    # layer, actual 0.0000 mm) on every rev B board generated so far - they
    # were being read as pre-existing noise rather than as a real fill fault.
    pour = _inset(corners, ZONE_EDGE_INSET)
    for layer in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.B_Cu):
        zone = pcbnew.ZONE(board)
        zone.SetLayer(layer)
        zone.SetNet(nets['GND'])
        chain = pcbnew.SHAPE_LINE_CHAIN()
        for cx, cy in pour:
            chain.Append(vec(cx, cy))
        chain.SetClosed(True)
        zone.Outline().AddOutline(chain)
        zone.SetLocalClearance(mm(0.3))
        zone.SetMinThickness(mm(0.2))
        zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        # Routing chops these pours into islands. An island with no via and no
        # through-hole pad is copper CALLED ground that is connected to none -
        # a floating sliver beside the nets the pour was drawn to shield, and
        # DRC reports it only as an 'unconnected item' among the ratsnest.
        # Islands worth keeping get a stitching via from stitch_qreg.py; the
        # rest must not exist, so the filler is told to drop them.
        zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        board.Add(zone)

    # --- named rule areas ---------------------------------------------------
    def rule_area(spec, disallow_all, layers=None):
        ra = pcbnew.ZONE(board)
        ra.SetIsRuleArea(True)
        ra.SetZoneName(spec['name'])
        lset = pcbnew.LSET()
        for lid in layers or (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu,
                              pcbnew.B_Cu):
            lset.AddLayer(lid)
        ra.SetLayerSet(lset)
        ra.SetDoNotAllowTracks(disallow_all)
        ra.SetDoNotAllowVias(disallow_all)
        ra.SetDoNotAllowPads(disallow_all)
        # NOT footprints: U1's own body legitimately extends into its own
        # keep-out, and flagging the module for occupying the space its
        # antenna needs is noise that trains people to ignore the report.
        ra.SetDoNotAllowFootprints(False)
        try:
            ra.SetDoNotAllowZoneFills(disallow_all)
        except AttributeError:
            ra.SetDoNotAllowCopperPour(disallow_all)
        if 'poly' in spec:
            pts = spec['poly']
        else:
            x1, y1, x2, y2 = spec['rect']
            pts = ((x1, y1), (x2, y1), (x2, y2), (x1, y2))
        chain = pcbnew.SHAPE_LINE_CHAIN()
        for cx, cy in pts:
            chain.Append(vec(cx, cy))
        chain.SetClosed(True)
        ra.Outline().AddOutline(chain)
        board.Add(ra)

    # Flags OFF for these two: net-blind flags would ban the analog section's
    # own tracks, and the pump compartment's own. qreg.kicad_dru polices both
    # by zone name, which is the only thing that can be net-aware.
    rule_area(ANALOG_CORE, False)
    lid_by_name = {'F.Cu': pcbnew.F_Cu, 'In2.Cu': pcbnew.In2_Cu}
    for gname, grow, lname in ANALOG_GUARDS:
        x1, y1, x2, y2 = ANALOG_CORE['rect']
        rule_area({'name': gname,
                   'rect': (x1 - grow, y1 - grow, x2 + grow, y2 + grow)},
                  False, layers=[lid_by_name[lname]])
    rule_area(HV_PUMP, False)
    # Flags ON for this one: there is no legitimate copper under a radiator.
    rule_area(ANTENNA_KEEPOUT, True)

    # silkscreen: board name, shield fence + label
    txt = pcbnew.PCB_TEXT(board)
    txt.SetText('Kybos QREG rev G')
    # Between the pip rows: the SW/SE pips now own y ~45-47.5, so the name
    # sits below them, above the battery row.
    txt.SetPosition(vec(50.5, 49.0))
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

    # Fill the pours BEFORE saving. This is not cosmetic: the Specctra DSN
    # export represents a FILLED zone as a plane, and an unfilled one as
    # nothing at all. Export an unfilled board and the autorouter sees every
    # GND pad as an unconnected node and tries to route the ground net as
    # tracks - which congests the board, wastes the whole routing budget and
    # leaves the signals it should have been routing unrouted.
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())

    pcbnew.SaveBoard(out, board)
    print(f'wrote {out}: {len(refs)} footprints + {len(holes)} holes')
    print('REMINDER: this board is UNROUTED. Pipeline steps 2-9 in the module')
    print('docstring are still ahead of you, and qreg.kicad_pro netclasses must')
    print('be restored after every SaveBoard.')
    if unmatched:
        print('PADS WITHOUT NET (review):', unmatched)


if __name__ == '__main__':
    main()
