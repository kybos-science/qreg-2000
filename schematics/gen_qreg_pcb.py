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
  3. freerouting-2.1.0.jar headless. USE THESE FLAGS - the bare -de/-do
     invocation that used to be written here does not terminate:
       java -jar freerouting-2.1.0.jar -de board.dsn -do board.ses \
            -mp 120 -mt 1 -oit 0.01 -dct 1 -da
     TWO TRAPS, both learned by burning 41 minutes of wall clock on a run
     that produced nothing:
       * -mt 1 IS MANDATORY. Freerouting prints its own warning and then
         does it anyway: "Multi-threaded route optimization is broken and it
         is known to generate clearance violations." Left to itself it takes
         every core and grinds forever in the broken optimizer. Single
         threaded is also FASTER to converge here (55 unrouted after one
         pass vs 84) because the passes are deterministic.
       * -mp bounds the run. Without it the auto-router finishes and the
         OPTIMIZER runs unbounded, so the .ses is never written and there is
         nothing in stdout to say why - the jar logs nothing at all unless
         you redirect its output to a file and read it.
       * -dct 1 IS ALSO MANDATORY, and it is the one that actually costs you
         the run. -dct is the DIALOG CONFIRMATION TIMEOUT. Without it the
         router finishes, logs "Auto-routing was completed" and
         "Optimization was completed", and then blocks forever on a
         confirmation dialog it cannot draw because there is no display -
         spinning a core at 100% and never writing the .ses. The log looks
         exactly like a completed job. -da disables the analytics client.
         The option list is undocumented and `--help` hangs the same way; it
         was recovered by unpacking the jar and reading the strings out of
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
  In1.Cu SOLID UNBROKEN GND. No splits, no moats, no routing. This one is
         REAL and enforced twice: export_qreg_dsn.py retypes the layer to
         "power" so the autorouter will not use it, and qreg.kicad_dru rule 5
         fails DRC on any non-GND track or via that lands there anyway.
  In2.Cu power rails AND general routing. It carries no pour, so calling it
         "power pours only" was never true of the built board - the router
         uses it as the third signal layer, which is what makes a 3-layer
         routing problem out of a 4-layer stack and is exactly why In1 can be
         held sacred. Signals here reference In1 directly, which is fine.
         The one thing that does NOT belong here is anything whose return
         path would have to cross a rail edge, and there are no rail pours to
         cross.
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
# open air while RETREATING back inside the 96 x 68 bounding rectangle.
# Both chamfer vertices are CONVEX (135 deg interior), so no inside-corner
# router radius is required; R1.00 would only be needed for a notch.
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
# With the footprint rotated 315 deg its local -y axis (the antenna) points
# north-east, so the perpendicular distance of any local point from the
# chamfer's outward normal is simply -v. Espressif's keep-out polygon starts
# at local y = -5.60 (the radiator root); the pad rows stop at -5.30.
# Fitting a 0.30 mm copper-to-edge clearance AND a 0.20 mm outline tolerance
# inside that 0.30 mm gap is impossible - see qreg.kicad_dru rule 2b. We give
# the 0.35 mm to the keep-out, exactly as the orthogonal rev B layout did.
U1_EDGE_MARGIN = 0.35      # board edge sits this far SW of the radiator root
U1_S = 5.60 - U1_EDGE_MARGIN            # 5.25 mm: anchor -> board edge
_R2 = 2.0 ** 0.5
U1_POS = (W - CHAMFER / 2.0 - U1_S / _R2, CHAMFER / 2.0 + U1_S / _R2)
U1_ROT = 315.0


def _u1(u, v):
    """Map a U1-local (u, v) in mm to board coordinates at rot 315."""
    k = 1.0 / _R2
    return (U1_POS[0] + k * (u - v), U1_POS[1] + k * (u + v))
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
# ZONE MAP (re-floorplanned 2026-08-28 for the centred die)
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
# DISTANCES THE DESIGN TURNS ON (all derived from the table below)
#   zeners -> HV pump centre        ~53 mm  (brief asks >=25; D1 (22.98,3.74)
#                                   and D2 (8.98,3.74) to pump centre (14,57))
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
    # -- ZONE A: analog sanctuary, NW - RE-FLOORPLANNED 2026-08-28 for the
    # centred die (owner-ruled: "if the pcb is preventing the pips from being
    # in the center, the pcb needs rearranging"). The sanctuary's east wall
    # moves 45 -> 38, and the 36 signal-chain parts move as ONE RIGID 90-deg
    # CLOCKWISE rotation:  X = 30.98 - y_old,  Y = x_old - 2.26,  rot -= 90.
    # A placement change, not a topology change: spacings, relative
    # orientations and pin geometry all rotate together, the two channels
    # stay exact translations of each other, and no net, value, ground
    # reference or rail-entry structure changes. CW and not CCW: CCW would
    # have put the zeners ~10 mm from the HV pump - a 4x degradation on the
    # one hard aggressor - where CW keeps them ~53 mm away at the north edge.
    # The chains now run NORTH -> SOUTH in four columns (A pair x 24.98 and
    # 19.98, B pair x 10.98 and 5.98), zeners at the top.
    'D1': (22.98, 3.74, 0), 'D2': (8.98, 3.74, 0),
    'R2': (24.98, 7.74, 270), 'C3': (24.98, 11.74, 270), 'R5': (24.98, 15.74, 270),
    'R61': (24.98, 19.74, 270), 'R62': (24.98, 23.74, 270), 'R63': (24.98, 27.74, 270),
    'Q2': (24.98, 31.74, 270), 'R7': (24.98, 35.74, 270),
    'R8': (19.98, 7.74, 270), 'R9': (19.98, 11.74, 270), 'C4': (19.98, 15.74, 270),
    'C5': (19.98, 19.74, 270), 'C6': (19.98, 23.74, 270), 'R10': (19.98, 27.74, 270),
    'R11': (19.98, 31.74, 270), 'R12': (19.98, 35.74, 270),
    'C7': (22.48, 39.74, 270),
    'R14': (10.98, 7.74, 270), 'C9': (10.98, 11.74, 270), 'R15': (10.98, 15.74, 270),
    'R161': (10.98, 19.74, 270), 'R162': (10.98, 23.74, 270), 'R163': (10.98, 27.74, 270),
    'Q3': (10.98, 31.74, 270), 'R17': (10.98, 35.74, 270),
    'R18': (5.98, 7.74, 270), 'R19': (5.98, 11.74, 270), 'C10': (5.98, 15.74, 270),
    'C11': (5.98, 19.74, 270), 'C12': (5.98, 23.74, 270), 'R20': (5.98, 27.74, 270),
    'R21': (5.98, 31.74, 270), 'R22': (5.98, 35.74, 270),
    'C13': (8.48, 39.74, 270),
    # Re-placed (not rotated): the comparator sits in the inter-column gap at
    # the south, inputs beside their own output nodes (C7/C13 columns),
    # BIT_A/BIT_B leaving south-east toward U1. C8 decouples its V+ pin.
    'U2': (15.4, 40.4, 0), 'C8': (15.4, 35.2, 0),
    # Rail entry stays a SINGLE point, now on the SOUTH-EAST wall - the point
    # furthest from the zeners (which are north): R66 sits OUTSIDE the wall
    # (zone E below), +5VA_REG crosses at y ~40, then C24 -> FB1 -> +5VA with
    # C2/C14 on two staggered rows against the south wall.
    'C24': (36.3, 39.9, 0),
    'FB1': (32.4, 41.3, 0), 'C2': (28.4, 39.9, 0), 'C14': (25.0, 41.3, 0),
    # Test points: TP1 (N_AV) and TP6 (+18V) on the north row beside the
    # zeners; TP2 beside the comparator input it probes. TP3 hangs off
    # C7.1 just SOUTH of the wall (N_REF is whitelisted in the guard band):
    # its 2.6 mm courtyard fits nowhere along the column side - the pocket
    # west of the column is walled off by N_CMP's own inter-part links,
    # and every seat between the column and Q2 was caught by the courtyard
    # gate or the N_COLL via clearance. A test point does not get to set
    # the topology of the node it observes (a test point
    # does not get to set the topology of the node it observes); TP7 (+5VA)
    # beside the rail entry; TP8/TP9 are the shield-foam GND contacts and are
    # FROZEN by the enclosure at (30, 3) and (4, 32) - they do not move.
    'TP1': (27.0, 3.5, 0), 'TP6': (17.5, 4.2, 0),
    'TP2': (14.6, 31.5, 0), 'TP3': (20.5, 44.4, 0),
    'TP7': (30.9, 37.4, 0), 'TP8': (30, 3, 0), 'TP9': (4, 32, 0),

    # -- ZONE B: power entry, north edge. USB-C moves to the NORTH wall, which
    # frees the west wall entirely for board insertion (REV-B-BRIEF.md 4.2)
    # and keeps VBUS and the charge current out of the sanctuary's half of the
    # board.
    # J2's x is bounded on BOTH sides now: its pads must stay east of the
    # sanctuary (x 45) or VBUS lands inside AnalogCore, and its courtyard must
    # leave 3 mm around H5's insert boss. x 53 is the only comfortable seat,
    # which puts the port 5 mm east of the board centre - an input to the face
    # composition, not something the face may move.
    'J2': (53, 4, 0),
    'R41': (47.5, 10, 0), 'R42': (47.5, 13, 0),     # CC1/CC2 pulldowns
    'C15': (52, 10.5, 0),                            # VBUS bulk
    'U7': (57.5, 10.5, 0), 'U8': (57.5, 14.5, 0),    # USBLC6 ESD pair
    # VBUS eFuse block, landed 2026-08-29 by add_vbus_efuse.py (owner-approved;
    # derivation docs/EU-COMPLIANCE.md 4.7.9). NOT in the pocket east of U8 at
    # x 65.4, which is where it obviously belongs and where it cannot go: that
    # pocket is pinched between the +3V3 F.Cu diagonal with its via stub and
    # the VSYS F.Cu diagonal, and U12's pad columns have no via escape through
    # either in any of the four rotations. The 0603s are ROTATED 90 so two
    # columns fit either side of U12 in 6.5 mm; TI SLVSE57C section 11.1 wants
    # R_ILM and the EN divider at their pins, so flanking columns are the
    # datasheet's requirement rather than a preference.
    'U12': (45.2, 17.0, 0),
    'R65': (42.7, 12.2, 90), 'R67': (42.7, 15.6, 90),
    'C48': (42.7, 19.0, 90),
    'R64': (47.6, 15.6, 90), 'C49': (47.6, 19.0, 90),
    # Charger + power path, in the corridor between the sanctuary's east wall
    # and the module. Q1/D3/R27 sit here, NOT in the north-east wedge: Q1 is
    # the power-path PMOS and its drain is VBAT, which comes up from the cell
    # in the south. Putting it beside the antenna would drag the battery rail
    # across the whole board.
    'U3': (52, 18, 0), 'Q1': (60, 18.5, 0), 'D3': (65, 18.5, 0),
    'R27': (65, 22, 0),
    'R43': (47.5, 22, 0), 'R46': (51, 22, 0), 'R47': (54.5, 22, 0),
    'R58': (58, 22, 0), 'R59': (61.5, 25, 0),
    # 3V3 LDO in the north-east wedge, between the chamfer and the module's
    # north-west facet: the shortest possible +3V3 run to U1, and the wedge is
    # otherwise dead board. Linear, so nothing switching goes near the radio.
    'U4': (67.5, 6.5, 0), 'C16': (71, 9.5, 0), 'C17': (67, 10.5, 0),

    # -- ZONE C: MCU support
    # Everything here faces U1's SOUTH-WEST facet - the pin row opposite the
    # antenna - so no MCU signal has to travel around the module. The block is
    # x 72-95, y 23-46: the pips own x 46-71 and the collapse key owns y 47+.
    'SW1': (78, 32.5, 0), 'SW2': (78, 40, 0),
    'C21': (73.5, 23.5, 0), 'C22': (83, 27, 0),     # module decoupling
    'R13': (87, 24.5, 0), 'R23': (91, 28, 0),       # tucked under the chamfer
    'C20': (86, 34, 0), 'R32': (86, 41, 0), 'R33': (90, 41, 0),
    'TP4': (93.5, 41, 0), 'TP5': (92, 36, 0),
    # Added 2026-08-29, pre-fab. TP10/11/12 are channel B's copies of channel
    # A's TP1/TP2/TP3 - a symmetry repair, see docs/CHANNEL-SYMMETRY.md.
    # TP10 is the EXACT -14.000 mm mirror of TP1, because the two channels are
    # a pure translation of each other by that vector. TP11 and TP12 are NOT
    # at their mirror points and that is recorded rather than glossed: TP2's
    # mirror is x = 0.600, which is off the west edge, and TP3's mirror sits
    # on the far side of an N_CMP2 diagonal that an F.Cu stub cannot cross.
    'TP10': (13.000, 3.500, 0),
    'TP11': (1.700, 29.500, 0),
    'TP12': (10.344, 41.925, 0),
    # UART0 out of the module. Pads 30/31 (RXD0/TXD0) were unrouted and
    # USB-CDC was the only console on the board.
    'TP14': (86.750, 22.350, 0),
    'TP15': (89.500, 21.950, 0),

    # -- ZONE D: radio, rotated 45 deg into the chamfered NE corner. Position
    # and rotation are DERIVED (U1_POS / U1_ROT above), not typed: the module
    # body sits flush with the chamfer and the radiator cantilevers 5.55 mm
    # over open air, retreating 4.16 mm back inside the bounding rectangle on
    # BOTH the north and east edges. That retreat is what stops the antenna
    # buying case width.
    'U1': (U1_POS[0], U1_POS[1], U1_ROT),

    # -- ZONE E: die pips. Quincunx centre (50.5, 37.8), pitch 17 - the die
    # is CENTRED on the face: 50.5 = sanctuary_east 38 + 1.5 (foil cover)
    # + 0.8 (aperture off the foil) + 1.7 (aperture radius) + 8.5 (pitch/2),
    # and the enclosure shifts the board 2.5 mm west in the cavity (x_off
    # 5.70 -> 3.20, change A8, case.scad) so board 50.5 = model 53.70, the
    # exact face centre. The LEDs stay UNDER the pips (no light guides).
    'LED5': (42, 29.3, 0), 'LED3': (59, 29.3, 0), 'LED4': (50.5, 37.8, 0),
    'LED2': (42, 46.3, 0), 'LED6': (59, 46.3, 0),

    # -- ZONE F: collapse key
    # Cap is 17.5 x 16.5 mm (Choc 1u). Seated so the CAP EDGE - the line the
    # eye actually reads - lands 5.5 mm from the east inner wall and 6.0 mm
    # from the south inner wall, at the ordinary 1.5 mm board-to-wall gaps the
    # antenna no longer forbids.
    # A1', LANDED ON THE BOARD 2026-08-28 AND OWNER-APPROVED. Was
    # (82.5, 55.0). The coordinate is DERIVED and may not be rounded: the
    # keycap's proportion to the face's south-east corner, 8.10 : 9.90 =
    # 0.8182, is held by sliding the key along that corner's diagonal at
    # 50.71 deg - 5.000 south AND 4.091 east. enclosure/SPEC.md 6.5, 7.6.
    'SW3': (86.59, 60.0, 0),

    # -- ZONE G: HV generator, ground-fenced. The output RC (R1/C1) sits INSIDE
    # the fence so what leaves the compartment is already filtered.
    # The 7-stage Dickson, laid out IN LADDER ORDER as a serpentine so the
    # chain is a physical chain: the node between each diode pair is exactly
    # where its flying cap sits, and no intermediate node runs more than one
    # pitch. Stage voltages climb ~2.8 V a row, so the top of the ladder and
    # the bottom never end up adjacent.
    'FB2': (5, 50, 0), 'C47': (9.5, 50, 0),
    'D6': (14, 50, 0), 'C40': (18.5, 50, 0), 'D7': (23, 50, 0),
    'C41': (5, 54, 0), 'D8': (9.5, 54, 0), 'C42': (14, 54, 0),
    'D9': (18.5, 54, 0), 'C43': (23, 54, 0),
    'D10': (5, 58, 0), 'C44': (9.5, 58, 0), 'D11': (14, 58, 0),
    'C45': (18.5, 58, 0), 'D12': (23, 58, 0),
    'C46': (7.5, 62, 0), 'D13': (12.5, 62, 0),
    # pump output: reservoir, HF decoupling, then the RC out to +18V, so what
    # leaves the fence is already filtered.
    'C19': (17.5, 62, 0), 'C23': (22, 62, 0), 'R1': (25.5, 62, 0),
    'C1': (10, 65.5, 0),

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
    # Reverse-cell clamp across U9's supply (anode BATT_NEG, cathode
    # N_PROT_VDD), beside the protector it protects.
    'D14': (46, 55.5, 0),

    # -- ZONE E (cont): pip driver and the 5 V UI rail.
    # U10 stands VERTICAL (rot 0) in the strip the sanctuary vacated, its
    # EAST column (pins 15-28) carrying every connected channel toward the
    # pips (the schematic's channel remap - see gen_qreg_sch.py). It cannot
    # sit at the wall itself: at rot 0 the west pads land 3.05 mm west of the
    # origin, and AnalogGuardF bans non-sanctuary copper west of x 39, so
    # x = 42.7 puts the west pads at 39.65 with 0.65 mm to spare - and the
    # west column carries only GND, N_REXT and unconnected spares anyway.
    'U10': (42.7, 37.8, 0),
    # N_REXT's resistor right at pin 1 (west column, north end), clear of the
    # guard; the +3V3-side support (VDD decouple, I2C pullups, RESET pullup)
    # in one row along U10's north-east shoulder, between the NW/NE pips.
    'R54': (40.2, 31.5, 0),
    'C30': (45.6, 31.9, 0), 'R57': (48.6, 31.9, 0), 'R55': (51.6, 31.9, 0),
    'R56': (54.6, 31.9, 0),
    # C34 is the LM2775's FLYING CAP - against pins 2/3 on the west face; the
    # input and output caps follow their own pins east, and C31 (the +5V0_UI
    # bulk that used to sit alone in the pip field) joins the cluster.
    'U11': (54, 42, 0), 'C34': (50, 42, 0), 'C33': (58, 42, 0),
    'C32': (62, 42, 0), 'C31': (66, 42, 0),
    # The 2 MHz filter into the analogue rail sits JUST OUTSIDE the east wall
    # at the +5VA_REG crossing (y ~44), so unfiltered +5V0_UI never enters
    # the sanctuary: its east pad (+5V0_UI) stays east of the F.Cu guard at
    # x 39; only the filtered +5VA_REG crosses the wall to C24.
    'R66': (40.6, 43.8, 0),

    # Charger thermistor: BOTTOM SIDE, over the cell pocket, pressed to the
    # cell face by a compliant pad in the bay ceiling.
    # RT1 must be pressed to the CELL, and the cell may not come north of
    # y = 30 (radiator clearance, see the interface table), so the thermistor
    # goes south with it rather than staying beside the charger.
    # A4, LANDED ON THE BOARD 2026-08-28 AND OWNER-GRANTED. Was (50, 45).
    # The 2026-08-28 bay re-layout moved the cell pocket 8 mm west and 3
    # north, which left the gap pad's south margin inside the pocket at
    # 1.00 mm; at (45, 37) it is 9.00 mm and the pad presses well inside the
    # cell face. REVB-INTERFACE.md 3.
    'RT1': (45.0, 37.0, 0),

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
    'R37': (73, 45, 0), 'R38': (77, 45, 0), 'C26': (81, 45, 0), 'D5': (85, 45, 0),
    'R34': (89, 45, 0),
}

# Footprints mounted on the BACK of the board.
BACK_SIDE = {'RT1', 'BZ1'}

# M2 clearance holes. The old NE hole (89,3) is inside the chamfered void and
# is gone; nothing replaces it, because every seat in that quadrant is inside
# 15 mm of the radiator and an M2 brass insert is METAL. The two that flank the
# corner are placed on the 15 mm circle deliberately:
#   H5 (63, 4.5)  -> 15.99 mm from the nearest radiator vertex
#   H3 (93, 32)   -> 15.44 mm
# (Both re-measured out of qreg.kicad_pcb by audit_floorplan.py on 2026-08-29.
#  This comment used to say "H3 (93, 30) -> 16.55", which is neither the
#  coordinate three lines below nor the distance the audit reports.)
# Between them the board perimeter carries NO fastener for 42.7 mm, which is
# the span the lid must bridge with a NON-METALLIC rib or snap.
# None is aimed at the cell, and none passes through the rocker's under-board
# volume (board x 45.2-58.8, y 57.1-72.3).
MOUNTING_HOLES = [(3, 3), (3, 65), (93, 32), (93, 65), (63, 4.5)]
# FID3 MOVED (93,55) -> (93,50.5) ON THE BOARD, 2026-08-28, as a consequence
# of A1'. At (93,55) the 1 mm target sat 0.2515 mm from SW3's pad 2 against a
# 0.60 mm rule and shared its solder-mask aperture with it. This table is NOT
# what the board is built from - qreg.kicad_pcb is - but a stale coordinate in
# a generator is a loaded gun, not a documentation defect: anyone who runs
# this file gets the DRC violation back, and gets it silently, because the
# board would be regenerated and the old number would look authoritative.
# Corrected here, and the whole table is now cross-checked against the
# board by test_place_matches_board.py, which runs in `just pcb-verify`.
FIDUCIALS = [(3, 45), (46, 3), (93, 50.5)]

# Reserved, both sides: a NON-METALLIC support post for the unfastened corner.
# Plastic, so the 15 mm metal rule does not apply; it is 16.6 mm out anyway.
SUPPORT_POST = (70.0, 20.0, 4.0)   # x, y, keep-clear diameter; 2.83 mm to the
# nearest courtyard (D3), 3.04 mm to the module body, 14.49 mm to the radiator.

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
            set_rot(fp, U1_ROT)   # antenna toward the NE, over the chamfer void
            # 315 deg is a NON-CARDINAL rotation and therefore a CPL
            # rotation-error class a 0/90 board does not have: confirm the
            # fab's CPL convention before release (see docs/REVB-INTERFACE.md).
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
        # An NPTH pad carries no copper, so the zone filler has nothing to
        # clear and fills flush to the barrel - 15 hole_clearance violations
        # (5 holes x 3 pour layers, actual 0.0000 mm). A local clearance on
        # the pad is what makes the pours respect the drill.
        for pad in fp.Pads():
            pad.SetLocalClearance(mm(0.3))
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
    print(f'wrote {out}: {len(PLACE)} footprints + {len(MOUNTING_HOLES)} holes')
    print('REMINDER: this board is UNROUTED. Pipeline steps 2-9 in the module')
    print('docstring are still ahead of you, and qreg.kicad_pro netclasses must')
    print('be restored after every SaveBoard.')
    if unmatched:
        print('PADS WITHOUT NET (review):', unmatched)


if __name__ == '__main__':
    main()
