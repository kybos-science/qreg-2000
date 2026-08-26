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

Floorplan (rev B: 92 x 68 mm, 4 layers) - full zone map and the distances the
design turns on are in the PLACE table's header comment below.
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
  In1.Cu SOLID UNBROKEN GND. No splits, no moats, no routing.
  In2.Cu power pours only - no fast digital, no USB, no switching nodes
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

W, H = 92.0, 68.0          # board size, mm  (rev B; rev A was 70 x 50)
OX, OY = 40.0, 40.0        # page offset of board top-left corner
LAYERS = 4                 # F.Cu / In1.Cu (solid GND) / In2.Cu (power) / B.Cu

# ---------------------------------------------------------------------------
# REV B FLOORPLAN.  Board frame: origin at the NW corner, +x east, +y south.
#
# Why 92 x 68 and not 88 x 60 (which would have landed the case on A7):
# three constraints collide on the smaller board and each one alone is fatal.
# (1) A 15 mm metal keyswitch in the SE corner cannot clear the antenna -
#     it lands 5-10 mm from the radiator. Here it makes 15.2 mm.
# (2) The HV generator cannot reach the >=25 mm separation the rev B brief
#     asks for without taking the space the keyswitch needs. Here the pump is
#     49 mm from the zeners.
# (3) The analog sanctuary would end up back at rev A's 7.4 cm2. Here it is
#     43 x 40 = 17.2 cm2, a 2.3x increase, which is the single most valuable
#     thing the extra area buys.
# 60.7 cm2 sits inside the 50.5-80 cm2 window that is simultaneously optimal
# at Eurocircuits, Beta LAYOUT and AISLER.
#
# The last 2 mm of depth (66 -> 68) was spent moving the collapse key south:
# it buys 2 mm toward the face's SE corner AND lifts the antenna clearance
# from 14.2 to 15.2 mm, over Espressif's recommendation for the first time.
#
# ZONE MAP
#   A  ANALOG SANCTUARY   (2,2)-(45,42)    zeners at the far NW, both chains,
#                                          LM393, the +5VA regulator chain
#   B  POWER ENTRY        (52,0)-(90,14)   USB-C on the NORTH edge, ESD,
#                                          MCP73833 charger, power path, LDO
#   C  MCU SUPPORT        (62,16)-(80,27)  EN/BOOT, decoupling, BIT pullups
#   D  RADIO              (81.25,17.25)-(97.85,30.75)  module, 5.85 overhang
#   E  UI / DIE PIPS      quincunx centre (59,37), pitch +-10 mm
#   F  COLLAPSE KEY       (73.5,45.5)-(88.5,60.5)   Kailh Choc v1
#   G  HV GENERATOR       (2,48)-(26,66)   ground-fenced, output RC inside
#   H  BATTERY / SWITCH   (28,52)-(74,66)  cell, protector, RP FET, J4
#   J  POWER SPINE        x 46-50          VBUS/VSYS/VBAT/+3V3 north<->south
#
# DISTANCES THE DESIGN TURNS ON (all derived from the table below)
#   zeners -> HV pump centre        49 mm   (brief asks >=25)
#   zeners -> antenna radiator      89 mm
#   LM393  -> HV pump centre        30 mm
#   shield foil east limit -> radiator  43.5 mm   (rev A: 22.5)
#   Choc nearest metal -> radiator  15.2 mm  - record and re-measure after
#       final placement; an input to the post-integration range test, not a
#       pass/fail line (REV-B-BRIEF.md 4.3)
#   cell east edge (x 72) -> radiator   20 mm   (requirement >=17.6)
# ---------------------------------------------------------------------------

# ref -> (x, y, rot_deg) relative to board top-left.
# J2 and U1 are re-anchored to the board edge from their bounding boxes.
PLACE = {
    # -- ZONE A: analog sanctuary, NW. Zeners at the extreme NW corner, which
    # is the point furthest from every switching node on the board. The chains
    # run west->east on a 4 mm pitch (rev A used 3.5 and had no room to probe).
    'D1': (6, 8, 90), 'D2': (6, 22, 90),
    'R2': (10, 6, 0), 'C3': (14, 6, 0), 'R5': (18, 6, 0), 'R61': (22, 6, 0),
    'R62': (26, 6, 0), 'R63': (30, 6, 0), 'Q2': (34, 6, 0), 'R7': (38, 6, 0),
    'R8': (10, 11, 0), 'R9': (14, 11, 0), 'C4': (18, 11, 0), 'C5': (22, 11, 0),
    'C6': (26, 11, 0), 'R10': (30, 11, 0), 'R11': (34, 11, 0), 'R12': (38, 11, 0),
    'C7': (42, 8.5, 0),
    'R14': (10, 20, 0), 'C9': (14, 20, 0), 'R15': (18, 20, 0), 'R161': (22, 20, 0),
    'R162': (26, 20, 0), 'R163': (30, 20, 0), 'Q3': (34, 20, 0), 'R17': (38, 20, 0),
    'R18': (10, 25, 0), 'R19': (14, 25, 0), 'C10': (18, 25, 0), 'C11': (22, 25, 0),
    'C12': (26, 25, 0), 'R20': (30, 25, 0), 'R21': (34, 25, 0), 'R22': (38, 25, 0),
    'C13': (42, 22.5, 0),
    'U2': (34, 30, 0), 'C8': (40, 30, 0),
    # +5VA chain at the sanctuary's SE corner: the analog rails enter at ONE
    # point (~x 45, y 36) so the front end's return currents flow east, away
    # from the zeners, instead of across them.
    'C23': (26, 37, 0), 'U6': (31, 37, 0), 'C24': (36, 37, 0),
    'FB1': (26, 41, 0), 'C2': (31, 41, 0), 'C14': (36, 41, 0),
    # probe row on the north edge; TP9 is the second shield-foam GND contact
    'TP1': (10, 3, 0), 'TP2': (14, 3, 0), 'TP3': (18, 3, 0),
    'TP6': (22, 3, 0), 'TP7': (26, 3, 0), 'TP8': (30, 3, 0), 'TP9': (4, 32, 0),

    # -- ZONE B: power entry, north edge. USB-C moves to the NORTH wall, which
    # frees the west wall entirely for board insertion (REV-B-BRIEF.md 4.2)
    # and keeps VBUS and the charge current out of the sanctuary's half of the
    # board.
    'J2': (60, 4, 0),
    'U7': (52, 11, 0), 'U8': (57, 11, 0), 'R41': (61, 10, 0), 'R42': (61, 13, 0),
    'C15': (52, 15, 0),
    # the LDO's caps take a second row: at y 3 the USB-C courtyard reaches
    # x 65.5 and the SE mount hole's keep-out disc starts at 85.7, leaving
    # only 20 mm of edge for five parts
    'U4': (68, 3, 0), 'C16': (68, 7, 0), 'C17': (71, 7, 0),
    'Q1': (77, 3, 0), 'D3': (82.5, 3, 0), 'R27': (77, 7, 0),
    'U3': (68, 10, 0), 'R43': (73, 10, 0), 'R46': (76, 10, 0), 'R47': (79, 10, 0),

    # -- ZONE C: MCU support
    'SW1': (55, 20, 0), 'SW2': (67, 20, 0),
    'R32': (62, 25, 0), 'C20': (65, 25, 0), 'R33': (68, 25, 0), 'R34': (71, 25, 0),
    'R13': (74, 25, 0), 'R23': (77, 25, 0),
    # module decoupling hard against U1's pin 3 on the west edge
    'C21': (78, 17, 0), 'C22': (78, 21, 0),
    'TP4': (74, 29, 0), 'TP5': (77, 29, 0),

    # -- ZONE D: radio. x chosen so the radiator (module local y -5.6..-11.15,
    # i.e. board x cx+5.45..cx+11.0) starts 0.30 mm EAST of the board edge:
    # 86.85 + 5.45 = 92.30 against a 92.00 edge. That 0.30 mm is the routing
    # tolerance, and it is why no board material can sit under the radiator
    # even at the extreme of Eurocircuits' outline tolerance.
    'U1': (86.85, 24, 270),

    # -- ZONE E: die pips. Quincunx centre (59,37), pitch +-10 mm, 1206 parts.
    # The LEDs are now UNDER the pips, which is what deletes the entire light
    # guide subsystem (grooves, drop bores, sleeves, arches, and five hand-cut
    # filament offcuts per unit).
    'LED5': (49, 27, 0), 'LED3': (69, 27, 0), 'LED4': (59, 37, 0),
    'LED2': (49, 47, 0), 'LED6': (69, 47, 0),

    # -- ZONE F: collapse key
    'SW3': (81, 53, 0),

    # -- ZONE G: HV generator, ground-fenced. The output RC (R1/C1) sits INSIDE
    # the fence so what leaves the compartment is already filtered.
    'R1': (8, 52, 0), 'C1': (14, 52, 0),
    'U5': (8, 58, 0), 'L1': (14, 58, 0), 'D4': (20, 58, 90),
    'C18': (8, 63, 0), 'C19': (14, 63, 0), 'R28': (20, 63, 0),
    'R29': (24, 63, 0), 'R30': (24, 58, 0),

    # -- ZONE H: battery, protection, master-switch interface.
    # J3 and J4 are S2B-PH-SM4-TB: ZERO through-hole pads (verified against the
    # footprint), so nothing protrudes below the board. Combined with the
    # rocker aperture sitting below the board underside, rev A's F5 collision
    # becomes geometrically impossible rather than merely cleared.
    'J3': (34, 60.5, 0), 'J4': (68, 60.5, 0),
    # Reverse-polarity FET and the protector sit between J3 and everything
    # else. Physical order west->east follows the electrical order so the
    # cell's current path is a straight line and the loop the rocker's wire
    # pair closes with it stays small.
    'Q4': (30, 51, 0), 'R50': (34, 51, 0), 'C28': (38, 51, 0),
    'U9': (44, 51, 0), 'Q5': (50, 51, 0),
    'R52': (56, 51, 0), 'C29': (60, 51, 0), 'R53': (64, 51, 0), 'C25': (70, 51, 0),
    'R48': (50, 55.5, 0), 'R49': (54, 55.5, 0), 'C27': (58, 55.5, 0),

    # -- ZONE E (cont): pip driver and the 5 V UI rail.
    # U10 lies along x (rot 90) so its 16 outputs face the pips rather than
    # the sanctuary, and so the I2C/control side faces the module.
    'U10': (59, 31.5, 90),
    'R54': (50.5, 31, 0), 'R55': (50.5, 34, 0), 'C31': (50.5, 37, 0),
    'R56': (67.5, 31, 0), 'R57': (67.5, 34, 0), 'C30': (67.5, 37, 0),
    'U11': (54, 42, 0), 'C32': (59, 42, 0), 'C33': (63, 42, 0), 'C34': (67, 42, 0),

    # Charger thermistor: BOTTOM SIDE, over the cell pocket, pressed to the
    # cell face by a compliant pad in the bay ceiling.
    'RT1': (58, 26, 0), 'R58': (82, 7, 0), 'R59': (86, 7, 0),

    # Piezo: BOTTOM SIDE, south-centre, venting through the south wall beside
    # the rocker aperture.
    # It was under the collapse key until DRC found the reason it cannot be:
    # the Kailh Choc's three NPTH mounting holes and two PTH pins go straight
    # THROUGH the board, so a bottom-side part under the key lands on them.
    # A courtyard check comparing same-side footprints cannot see that - and
    # mine did not.
    # Here it is 53 mm from the radiator (a piezo disc contains metal), 3.5 mm
    # clear of the cell bay's south edge, 8.7 mm clear of the rocker's
    # under-board volume, and 12 mm from the south wall for the duct.
    'BZ1': (32, 60, 0),

    # -- ZONE F (cont): collapse button support
    'R37': (74, 44, 0), 'R38': (78, 44, 0), 'C26': (82, 44, 0), 'D5': (86, 44, 0),
}

# Footprints mounted on the BACK of the board.
BACK_SIDE = {'RT1', 'BZ1'}

# M2 clearance holes. Five, not four: (89,36) sits directly under the module's
# cantilever - the module now overhangs 5.85 mm of unsupported air and nothing
# should be pressing on it - and (89,65) reacts the collapse key.
# None of them is aimed at the cell, and none passes through the rocker's
# under-board volume (board x 45.2-58.8, y 57.1-72.3).
MOUNTING_HOLES = [(3, 3), (3, 65), (89, 3), (89, 36), (89, 65)]
FIDUCIALS = [(84, 14), (44, 65), (78, 65)]

# --- Rule areas, all four copper layers ------------------------------------
# AnalogCore: flags deliberately OFF (net-blind flags would ban the analog
# section's own tracks); qreg.kicad_dru does the policing by zone name.
ANALOG_CORE = {'name': 'AnalogCore', 'rect': (2.0, 2.0, 45.0, 42.0)}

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
ANTENNA_KEEPOUT = {'name': 'AntennaKeepout', 'rect': (92.3, 2.4, 113.0, 45.6)}

# EMI shield fence silk: foil lid seating outline + label. East limit x 48.5
# puts the nearest metal 43.5 mm from the radiator (rev A: 22.5).
SHIELD_SILK_RECT = (1.5, 1.5, 48.5, 41.5)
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


def antenna_direction(fp):
    """Unit-ish vector from pad centroid toward bbox center = away from pins
    (for modules: toward the antenna; for connectors: toward the opening)."""
    pads = list(fp.Pads())
    cx = sum(p.GetPosition().x for p in pads) / len(pads)
    cy = sum(p.GetPosition().y for p in pads) / len(pads)
    bb = fp.GetBoundingBox()
    return (bb.GetCenter().x - cx, bb.GetCenter().y - cy)


def orient_toward(fp, target):
    """Rotate fp so its pad-free end points toward target
    ('left'/'right'/'up'/'down'). 'up' is what puts the USB-C opening through
    the north wall in rev B."""
    best, best_score = 0, None
    for deg in (0, 90, 180, 270):
        set_rot(fp, deg)
        dx, dy = antenna_direction(fp)
        score = {'right': dx, 'left': -dx, 'down': dy, 'up': -dy}[target]
        if best_score is None or score > best_score:
            best, best_score = deg, score
    set_rot(fp, best)
    return best


def fab_top(fp):
    """Topmost F.Fab coordinate of a footprint, in internal units, or None.
    F.Fab is the part's real body outline; F.SilkS and the courtyard are not."""
    tops = [g.GetBoundingBox().GetTop() for g in fp.GraphicalItems()
            if g.GetLayer() == pcbnew.F_Fab]
    return min(tops) if tops else None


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

    unmatched = []
    for ref, (x, y, rot) in PLACE.items():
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
        if ref == 'U1':
            set_rot(fp, 270)   # antenna toward +x, off the right board edge
        elif ref == 'J2':
            orient_toward(fp, 'up')
        else:
            set_rot(fp, rot)
        fp.SetPosition(vec(x, y))
        if ref in BACK_SIDE:
            try:
                fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            except (AttributeError, TypeError):
                fp.Flip(fp.GetPosition(), True)
        # edge anchoring
        if ref == 'J2':   # rev B: NORTH edge. Receptacle face 1.0 mm proud of
            # the board edge so it lands within 1.0-1.5 mm of the case's outer
            # skin - a USB-C plug inserts ~6.5 mm and its overmould is wider
            # than the opening, so this edge is PINNED to the north wall.
            # Anchored on F.Fab, NOT GetBoundingBox(): the bounding box is
            # inflated by silkscreen, and anchoring a mechanical interface to
            # a cosmetic layer is how a connector ends up 2.8 mm from where
            # the enclosure expects it.
            top = fab_top(fp)
            if top is None:
                raise SystemExit('J2 has no F.Fab outline to anchor to')
            fp.Move(pcbnew.VECTOR2I(0, mm(OY - 1.0) - top))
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
    # MSOP-10 has NO exposed pad. Rev A's farm targeted the TP4056's EP on
    # pad 9; on the MCP73833 pad 9 is VBAT, so that farm was drilling vias
    # into a live battery pad. Deleted. The two thermal-pad parts rev B adds
    # get farms instead, at the board's own 0.3 mm drill - the library's
    # _ThermalVias footprint variants carry 0.2 mm drills, below what this
    # board (and Eurocircuits' standard class) works to.
    via_farm('U1', '54', 3, 3, 1.6)
    # Farm extents must fit INSIDE the exposed pad: a 0.6 mm via at 1.0 mm
    # pitch needs pad >= (n-1)*pitch + 0.6 in each axis.
    # U10 EP is 2.2 x 3.4 -> 2x3 at 1.0 gives 1.6 x 2.6.
    # U11 EP is 0.9 x 1.6 -> 1x2 at 0.8 gives 0.6 x 1.4.
    via_farm('U10', '29', 2, 3, 1.0)
    via_farm('U11', '9', 1, 2, 0.8)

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
    # GND pours on F.Cu, In1.Cu (the solid reference plane) and B.Cu.
    # In2.Cu is deliberately left BARE: it is the power layer, and pouring GND
    # over it first would mean carving the rails out of a plane instead of
    # drawing them, which is how you end up with a power layer full of slots
    # that nobody meant to create.
    for layer in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.B_Cu):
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

    # --- named rule areas, all four copper layers ---------------------------
    def rule_area(spec, disallow_all):
        ra = pcbnew.ZONE(board)
        ra.SetIsRuleArea(True)
        ra.SetZoneName(spec['name'])
        lset = pcbnew.LSET()
        for lid in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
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
        x1, y1, x2, y2 = spec['rect']
        chain = pcbnew.SHAPE_LINE_CHAIN()
        for cx, cy in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
            chain.Append(vec(cx, cy))
        chain.SetClosed(True)
        ra.Outline().AddOutline(chain)
        board.Add(ra)

    # Flags OFF for these two: net-blind flags would ban the analog section's
    # own tracks, and the pump compartment's own. qreg.kicad_dru polices both
    # by zone name, which is the only thing that can be net-aware.
    rule_area(ANALOG_CORE, False)
    rule_area(HV_PUMP, False)
    # Flags ON for this one: there is no legitimate copper under a radiator.
    rule_area(ANTENNA_KEEPOUT, True)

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

    # Fill the pours BEFORE saving. This is not cosmetic: the Specctra DSN
    # export represents a FILLED zone as a plane, and an unfilled one as
    # nothing at all. Export an unfilled board and the autorouter sees every
    # GND pad as an unconnected node and tries to route the ground net as
    # tracks - which congests the board, wastes the whole routing budget and
    # leaves the signals it should have been routing unrouted.
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())

    pcbnew.SaveBoard(out, board)
    print(f'wrote {out}: {len(PLACE)} footprints + {len(MOUNTING_HOLES)} holes')
    print('REMINDER: this board is UNROUTED. Pipeline steps 2-9 in the module')
    print('docstring are still ahead of you, and qreg.kicad_pro netclasses must')
    print('be restored after every SaveBoard.')
    if unmatched:
        print('PADS WITHOUT NET (review):', unmatched)


if __name__ == '__main__':
    main()
