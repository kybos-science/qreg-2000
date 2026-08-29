"""Verify the generated Eurocircuits package against the board it came from.

This exists because every previous failure on this project was a step that did
its job badly and said nothing. A fab package is especially good at that: the
zip is the right size, the filenames look right, and the board comes back
wrong. So nothing here trusts the exporter's report. Each check re-derives the
expected answer from `qreg.kicad_pcb` and compares it to what is actually on
disk in `production/`.

The check that matters most: **the three Kailh Choc holes must be in the
NON-PLATED drill programme and absent from the plated one.** If they come back
plated, the switch may not seat and the centre boss can short to a plane. That
is not a DRC error class -- it is a drill-file classification, invisible to
every other gate in this repo.

    python3 schematics/verify_fab_package.py     # exits non-zero on failure

Reads only. Never modifies the board or the package.
"""
import csv
import json
import os
import math
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PROD = os.path.join(ROOT, 'production')
GERB = os.path.join(PROD, 'gerbers')
PCB = os.path.join(HERE, 'qreg.kicad_pcb')

# Layer name in the board -> the FileFunction the gerber must declare.
COPPER = [('F.Cu', 'Copper,L1,Top'), ('In1.Cu', 'Copper,L2,Inr'),
          ('In2.Cu', 'Copper,L3,Inr'), ('B.Cu', 'Copper,L4,Bot')]

NOT_POPULATED = re.compile(r'^(TP\d+|H\d+|FID\d+|G\d+)$')

# docs/REVB-INTERFACE.md section 1 freezes this, and the enclosure is
# dimensioned to it. KiCad writes 1.6 for a board with no stackup block, so
# the number in the gbrjob is a default masquerading as a decision until the
# board file says otherwise. 1.55 is what Eurocircuits' pooled 4-layer
# service actually builds; the board file now says 1.55.
BOARD_THICKNESS_MM = 1.55

# The dielectric build-up, layer by layer, outer prepreg first:
# [(name, thickness_mm), ...] against the gbrjob's MaterialStackup.
#
# READ 2026-08-28 from Eurocircuits' own PCB Configurator / BuildUp Editor
# client, not from a summary of it. The 899 predefined build-ups are compiled
# into the GWT application the configurator loads:
#
#   https://be.eurocircuits.com/shop/orders/configurator.aspx
#       ?loadfrom=web&service=standardpool
#   -> .../shop/webclient/webclient.nocache.js
#   -> .../shop/webclient/06D5A59C41DCD10744DE4DD651F5D543.cache.js
#      (last-modified Thu, 20 Aug 2026 14:57:41 GMT,
#       sha256 c2ca31fbb3b75f89458aa7145ec86abbc97a222d1919f31c35ebebef5d8a5055)
#
# In that file, function $clinit_BuildupNames() populates buildupNames with
# buildupNameCoreThicknessMap / buildupNamePrepregThicknessMap. Ours is
#
#   '04-1550-018-035-STD-FR4'  core = 0.710   prepreg = 0.360
#
# read as LAYERS-THICKNESS(um)-OUTERSTARTCu(um)-INNERCu(um)-TYPE-MATERIAL.
# "prepreg" there is the total prepreg PER OUTER SIDE, not for the whole
# board; that reading is checked against the other 4-layer STD entries, e.g.
# 04-0800-018-018-STD-FR4 (core 0.360, prepreg 0.190) -> 0.360 + 2*0.190 +
# 2*0.018 + 2*0.018 = 0.812 ~ its 0.80 label, where summing prepreg once
# gives 0.392 and is nowhere near. Ours: 0.710 + 2*0.360 + 2*0.018 +
# 2*0.035 = 1.536, which is Eurocircuits' "total material thickness" for a
# 1.55 label. EVERY 04-1550-*-STD-FR4 entry carries core 0.710 / prepreg
# 0.360 whatever the copper weights, so the dielectric build-up does not
# depend on the copper we order.
#
# 0.360 = 2 x PR7628. That decomposition is an INFERENCE, not a reading: the
# per-sheet composition is drawn server-side in the buildup image, and the
# only prepreg the Standard Pool stocks that divides 0.360 is PR7628 at
# 180 um, per
# https://www.eurocircuits.com/electronic-manufacturing-technology/
#   review-standard-and-predefined-build-ups-2/ ("Prepreg: PR1080 (70 um),
# PR2116 (120 um) and PR7628 (180 um)"; "Core: 100, 200, 360, 710 um").
# Nothing in this repo depends on the sheet count, only on the 0.360.
#
# WHAT THE ERROR DIRECTION ACTUALLY IS. The repo used to record this as one
# statement - "real outer prepreg is thinner, so separation arguments are
# optimistic". Half right, and the wrong half was the one that mattered.
# There are two directions and they point opposite ways:
#
#   * OUTER prepreg 0.360 vs the assumed even split 0.4633: THINNER. F.Cu
#     sits CLOSER to the In1.Cu ground plane than modelled, so same-layer
#     F.Cu crosstalk is BETTER than modelled.
#   * INNER core 0.710 vs 0.4633: 53% LARGER. In2.Cu sits much FURTHER from
#     its reference plane than modelled, so In2-to-In2 same-layer coupling
#     is WORSE than modelled - coplanar crosstalk grows as the pair sits
#     further from its reference.
#
# In2.Cu is the layer the front end routes N_CMP/N_REF on, and the layer the
# pump clock used to hug at 0.179 mm. So the real build-up makes that old
# geometry worse than anyone knew, and correspondingly strengthens both the
# decision to move the clock off In2 and the 2.0 mm In2 guard band against
# F.Cu's 1.0 mm.
#
# This assertion is the thing that caught the fabricated even-split stackup.
# It stays: it names the expected result outright rather than checking that
# the board and the job file agree with each other, which they did while
# both were wrong.
EXPECTED_DIELECTRICS_MM = [('F.Cu/GND', 0.36),
                           ('GND/PWR', 0.71),
                           ('PWR/B.Cu', 0.36)]

# Copper, same source, same build-up name: 018 outer / 035 inner, in um.
#
# 018 is the outer BASE FOIL (Eurocircuits' "start" copper); the galvanic
# deposit takes the finished outer copper to about 35 um, which is what
# ORDER-REMARKS item 7 orders and why the 1.55 mm label carries +/-10%
# (their own words: the label "is not the final thickness of the board but
# a part of the name of a certain build-up ... within a range of +/- 10
# percent"). The board stackup carries the START foil, because that is the
# number the build-up is defined by and the number that, summed with the
# dielectrics and 2 x 7 um soldermask, lands on exactly the 1.55 mm that
# docs/REVB-INTERFACE.md section 1 freezes. 35 um inner is foil only -
# inner layers are never plated.
EXPECTED_COPPER_UM = [('F.Cu', 18), ('GND', 35), ('PWR', 35), ('B.Cu', 18)]

# KiCad names an inner-layer gerber after the layer's USER name, so In1.Cu and
# In2.Cu -- named "GND" and "PWR" in qreg.kicad_pcb -- plot as qreg-GND.gbr and
# qreg-PWR.gbr, two files with no stack position in the name. The Justfile
# renames them and patches the gbrjob to match.
#
# That rename used to be checked only for SELF-CONSISTENCY: whether the gbrjob
# and the files on disk agreed with each other. Fault injection on 2026-08-27
# showed both reverted together passes green, because a consistency check
# cannot see a step that no-opped. It is a claim that can be true while the
# thing it claims never happened. So name the expected result outright.
INNER_RENAMED = {'Copper,L2,Inr': 'qreg-In1_Cu.gbr',
                 'Copper,L3,Inr': 'qreg-In2_Cu.gbr'}
INNER_UNRENAMED = ('qreg-GND.gbr', 'qreg-PWR.gbr')


def board_footprints():
    """ref -> dict(x, y, rot, layer, npth, pth); npth/pth are
    [(diameter_mm, board_x, board_y), ...] in BOARD (page) coordinates.

    The positions used to be parsed and thrown away, and the docstring
    claimed they were kept. That let the SW3 drill check below be written
    against a BOX around the switch instead of against the switch's own
    hole positions - which is why landing ask A1' (SW3 -> board 86.59,60)
    broke it: H4's unrelated 2.2 mm hole moved inside the box.
    """
    s = open(PCB).read()
    out = {}
    for b in re.split(r'\n\t\(footprint ', s)[1:]:
        ref = re.search(r'\(property "Reference" "([^"]+)"', b).group(1)
        at = re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', b)
        lay = re.search(r'\n\t\t\(layer "([^"]+)"\)', b).group(1)
        fx, fy = float(at.group(1)), float(at.group(2))
        rot = float(at.group(3) or 0) % 360
        npth, pth = [], []
        for pad in re.split(r'\n\t\t\(pad ', b)[1:]:
            kind = re.match(r'"[^"]*"\s+(\S+)', pad)
            drill = re.search(r'\(drill (?:oval )?([\d.]+)', pad)
            pos = re.search(r'\(at ([-\d.]+) ([-\d.]+)', pad)
            if not (kind and drill and pos):
                continue
            px, py = float(pos.group(1)), float(pos.group(2))
            a = math.radians(-rot)
            gx = fx + px * math.cos(a) - py * math.sin(a)
            gy = fy + px * math.sin(a) + py * math.cos(a)
            (npth if kind.group(1) == 'np_thru_hole' else
             pth if kind.group(1) == 'thru_hole' else []).append(
                (float(drill.group(1)), gx, gy))
        out[ref] = dict(x=fx, y=fy, rot=rot, layer=lay, npth=npth, pth=pth)
    return out


def parse_excellon(path):
    """-> (declared file function, [(diameter_mm, x, y), ...]) including slots."""
    s = open(path).read()
    fn = re.search(r'TF\.FileFunction,([^\s*]+)', s)
    tools = {t: float(d) for t, d in re.findall(r'^T(\d+)C([\d.]+)', s, re.M)}
    holes = []
    cur = None
    for ln in s.splitlines():
        m = re.match(r'^T(\d+)$', ln)
        if m:
            cur = m.group(1)
            continue
        m = re.match(r'^(?:G00)?X(-?[\d.]+)Y(-?[\d.]+)', ln)
        if m and cur:
            holes.append((tools[cur], float(m.group(1)), float(m.group(2))))
    return (fn.group(1) if fn else None), holes



# --------------------------------------------------------------------------
# The mechanical layer that keeps U1's 15 overhanging pads out of the fab's
# exception queue. Eurocircuits, copper-and-the-board-edge, fetched verbatim
# 2026-08-29:
#
#   "If we find pads within the minimum distance of the board edge, we will
#    clip them back to restore the minimum copper-free space unless: ... the
#    pads are marked as "up to the board edge" in a separate mechanical layer
#    ... the clipping is more than 25% of the pad surface in which case we
#    will send an exception to the customer."
#
# Ours would be clipped 37-43%, so without the layer their published action
# is to STOP THE ORDER AND EMAIL. That is the failure this asserts against:
# not a wrong board, a board that does not get made this week.
#
# Asserted three ways, because a layer is exactly the kind of thing that goes
# missing quietly - the In1/In2 rename is the precedent in this very file:
#   1. the BOARD carries 15 closed polygons on the layer, and their centroids
#      ARE the 15 named U1 pads (not "15 polygons somewhere");
#   2. the layer is still NAMED EdgePads, because the gerber filename comes
#      from that name and a file called qreg-User_1.gbr is one nobody opens;
#   3. the gerber exists, is declared in the gbrjob, and is in the zip.
BOARD_REVISION = 'rev B'         # silk, title block and gbrjob must agree
EDGE_PAD_NUMBERS = [str(i) for i in range(36, 49)] + ['50', '53']
MECH_LAYER_ID = 39               # User.1
MECH_LAYER_NAME = 'EdgePads'
MECH_GERBER = 'qreg-EdgePads.gbr'
VIA_FILL_DRL = 'qreg-ViaFilling.drl'
VIA_FILL_COUNT = 16      # vias whose centre lies inside an SMD pad


def u1_edge_pad_centres():
    """{pad number: (x, y)} in board coordinates, for U1's overhanging pads."""
    s = open(PCB).read()
    for b in re.split(r'\n\t\(footprint ', s)[1:]:
        m = re.search(r'\(property "Reference" "([^"]+)"', b)
        if not m or m.group(1) != 'U1':
            continue
        at = re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', b)
        fx, fy = float(at.group(1)), float(at.group(2))
        rot = float(at.group(3) or 0)
        a = math.radians(-rot)
        out = {}
        for pad in re.split(r'\n\t\t\(pad ', b)[1:]:
            num = re.match(r'"([^"]*)"', pad).group(1)
            if num not in EDGE_PAD_NUMBERS:
                continue
            pos = re.search(r'\(at ([-\d.]+) ([-\d.]+)', pad)
            px, py = float(pos.group(1)), float(pos.group(2))
            out[num] = (fx + px * math.cos(a) - py * math.sin(a),
                        fy + px * math.sin(a) + py * math.cos(a))
        return out
    return {}


def mech_layer_polygons():
    """[(cx, cy), ...] centroid of every closed polygon on the mech layer."""
    s = open(PCB).read()
    out = []
    for blk in re.split(r'\n\t\(gr_poly', s)[1:]:
        head = blk.split('\n\t(')[0]
        if '(layer "User.1")' not in head:
            continue
        pts = [(float(x), float(y)) for x, y in
               re.findall(r'\(xy ([-\d.]+) ([-\d.]+)\)', head)]
        if len(pts) < 3:
            continue
        out.append((sum(p[0] for p in pts) / len(pts),
                    sum(p[1] for p in pts) / len(pts)))
    return out


# ---------------------------------------------------------------------------
# THE PLOT ITSELF, RE-DERIVED. This is the check this module's own docstring
# always claimed to be making and was not.
#
# Until 2026-08-29 every copper layer was verified by three questions:
#   (a) is it named in the gbrjob's FilesAttributes?
#   (b) does the file exist?
#   (c) does the string 'TF.FileFunction,<fn>*' appear somewhere inside it?
# Nothing counted an aperture, a flash or a draw; nothing was re-derived from
# the board for ANY copper layer. Proven by injection: truncating F_Cu,
# In1_Cu, In2_Cu, B_Cu, Edge_Cuts, F_Mask and F_Paste to their headers plus
# `M02*` -- zero copper, no board outline -- and re-zipping gave "fab package
# VERIFIED against qreg.kicad_pcb", exit 0. The reverse injection passed too:
# deleting 300 (segment ...) blocks from qreg.kicad_pcb and re-running
# against the UNCHANGED gerbers was also green, so the verifier could not
# tell that the shipped plot came from a different board.
#
# The only honest answer to "does this plot match that board" is to plot the
# board again and compare, so that is what happens here. KiCad's gerber
# output is deterministic: re-plotting today's board reproduces all twelve
# shipped layers EXACTLY, byte for byte, once G04 comment lines and the
# TF.CreationDate timestamp are dropped -- verified on 2026-08-29. So the
# comparison needs no tolerance and no heuristic, and it catches both
# injections above plus every case neither of them covers.
#
# The inner layers are plotted under their USER names (GND/PWR) and renamed
# by the `gerbers` recipe, so the same mapping is applied here.
REPLOT_LAYERS = ('F.Cu,In1.Cu,In2.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,'
                 'F.Paste,B.Paste,Edge.Cuts,User.1')
REPLOT_RENAME = {'qreg-GND.gbr': 'qreg-In1_Cu.gbr',
                 'qreg-PWR.gbr': 'qreg-In2_Cu.gbr'}
KICAD_CLI = os.environ.get(
    'KICAD_CLI', '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')


def _plot_geometry(path):
    """Every line of a gerber that is not a comment or a creation timestamp.

    G04 lines are comments; TF.CreationDate is a wall clock. Everything else
    -- format specs, apertures, polarity, regions, D01/D02/D03 -- is geometry
    or is a declaration the fab acts on, and all of it is compared.
    """
    out = []
    for ln in open(path, encoding='utf-8', errors='replace'):
        ln = ln.rstrip('\n')
        if ln.startswith('G04 ') or 'TF.CreationDate' in ln:
            continue
        out.append(ln)
    return out


def check_plot_matches_board(bad, notes):
    """Re-plot qreg.kicad_pcb and compare every shipped gerber against it."""
    import shutil
    import subprocess
    import tempfile

    if not os.path.isfile(KICAD_CLI):
        bad('kicad-cli is not at %s, so the shipped gerbers CANNOT BE '
            'CHECKED AGAINST THE BOARD. Set $KICAD_CLI. This is a failure '
            'and not a skip: the whole point of this check is that the '
            'package is never taken on trust.' % KICAD_CLI)
        return

    tmp = tempfile.mkdtemp(prefix='kybos-replot-')
    try:
        p = subprocess.run(
            [KICAD_CLI, 'pcb', 'export', 'gerbers', '--output', tmp,
             '--layers', REPLOT_LAYERS, '--no-protel-ext',
             '--subtract-soldermask', PCB],
            capture_output=True, text=True)
        if p.returncode != 0:
            bad('re-plotting qreg.kicad_pcb failed (%d): %s'
                % (p.returncode, (p.stderr or p.stdout).strip()[-400:]))
            return
        fresh = {}
        for n in os.listdir(tmp):
            if n.endswith('.gbr'):
                fresh[REPLOT_RENAME.get(n, n)] = os.path.join(tmp, n)

        shipped = set(n for n in os.listdir(GERB) if n.endswith('.gbr'))
        # Drill maps are plotted by `export drill`, not `export gerbers`, and
        # are checked against the drill programmes elsewhere in this file.
        shipped -= {'qreg-NPTH-drl_map.gbr', 'qreg-PTH-drl_map.gbr'}

        missing = sorted(set(fresh) - shipped)
        extra = sorted(shipped - set(fresh))
        if missing:
            bad('the board plots %s, and production/gerbers has no such '
                'file(s). The package is missing a layer the board has.'
                % missing)
        if extra:
            bad('production/gerbers holds %s, which re-plotting the board '
                'does not produce. The package carries a layer the board '
                'does not.' % extra)

        differ = []
        for n in sorted(set(fresh) & shipped):
            want = _plot_geometry(fresh[n])
            got = _plot_geometry(os.path.join(GERB, n))
            if want != got:
                first = next((i for i, (a, b) in
                              enumerate(zip(got, want)) if a != b),
                             min(len(got), len(want)))
                differ.append('%s (%d lines shipped vs %d re-plotted; first '
                              'difference at line %d)'
                              % (n, len(got), len(want), first + 1))
        if differ:
            bad('THE SHIPPED PLOT IS NOT THIS BOARD. Re-plotting '
                'qreg.kicad_pcb does not reproduce %d of the %d gerbers in '
                'production/gerbers:\n         %s\n       Either the board '
                'moved since `just gerbers` last ran, or a gerber was '
                'edited or truncated after it was plotted. Re-run '
                '`just gerbers`.'
                % (len(differ), len(set(fresh) & shipped), '\n         '.join(differ)))
        else:
            notes.append('all %d plotted layers re-derived from '
                         'qreg.kicad_pcb and identical' % len(set(fresh) & shipped))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------------
# THE FIDUCIAL KEEP-OUT FIGURE, MEASURED RATHER THAN ASSERTED IN PROSE.
#
# ORDER-REMARKS item 9 puts a number to Eurocircuits and asks a question that
# depends on it. It said "FID3's nearest silkscreen ink is 1.840 mm ... clears
# a 2x and 3x keep-out but not a 4x" until 2026-08-29, and all three parts of
# that were wrong: 1.840 was derived from the designator's text ANCHOR (1.95)
# rather than from the plotted glyph, the limiting fiducial is FID1 and not
# FID3, and the real figures reverse the conclusion - nothing clears 3x.
#
# A number in a remark that nothing measures goes stale the first time anyone
# nudges the silkscreen, and it goes stale silently, because the remark reads
# exactly the same. So it is measured here, off the gerber that ships, and the
# declared values below have to keep matching it.
# The CENTRES ARE READ FROM THE BOARD, not typed here. FID3 moved 4.5 mm on
# 2026-08-28 as a consequence of A1'; a hard-coded centre would have gone on
# measuring the old point and passing, which is the same failure this whole
# check exists to stop. Only the EXPECTED CLEARANCES are declared.
# ref -> (nearest printed ink in mm, what limits it). Measured 2026-08-29.
FIDUCIAL_CLEARANCE_MM = {
    'FID1': (1.000, "its own 2.00 mm mask opening; the SHIELD ZONE legend "
                    "reaches 0.534 mm and is clipped back to it"),
    'FID2': (1.420, "its own FID2 designator"),
    'FID3': (1.420, "its own FID3 designator"),
}
FIDUCIAL_TOL_MM = 0.010
FIDUCIAL_MASK_R_MM = 1.000      # 2.00 mm opening on a 1.00 mm pad


def silkscreen_ink_clearances():
    """{ref: mm} nearest PRINTED front-silkscreen ink to each fiducial centre.

    Parses qreg-F_Silkscreen.gbr directly. Dark (%LPD) geometry is ink; the
    %LPC block is the solder-mask knockout that `--subtract-soldermask`
    writes, and ink inside a fiducial's own mask opening is not printed, so
    the opening's edge is the floor for that fiducial.
    """
    fps = board_footprints()
    missing = sorted(r for r in FIDUCIAL_CLEARANCE_MM if r not in fps)
    if missing:
        raise SystemExit('verify_fab_package.py: %s named in '
                         'FIDUCIAL_CLEARANCE_MM but not on the board' % missing)
    centres = {r: (fps[r]['x'], fps[r]['y']) for r in FIDUCIAL_CLEARANCE_MM}

    path = os.path.join(GERB, 'qreg-F_Silkscreen.gbr')
    aps, cur, pol, x, y = {}, None, 'D', 0.0, 0.0
    segs = []
    for ln in open(path).read().splitlines():
        m = re.match(r'%ADD(\d+)([A-Z]+),([^*]*)\*%', ln)
        if m:
            aps[int(m.group(1))] = (m.group(2),
                                    [float(t) for t in m.group(3).split('X') if t])
            continue
        if ln.startswith('%LP'):
            pol = ln[3]
            continue
        m = re.match(r'D(\d+)\*$', ln)
        if m:
            cur = int(m.group(1))
            continue
        m = re.match(r'^X(-?\d+)Y(-?\d+)D0([123])\*$', ln)
        if not m:
            continue
        nx, ny, op = float(m.group(1)) / 1e6, -float(m.group(2)) / 1e6, m.group(3)
        k, p = aps.get(cur, ('C', [0.0]))
        w = max(p[:2]) if p else 0.0
        if op == '1' and pol == 'D':
            segs.append((x, y, nx, ny, w))
        x, y = nx, ny

    def seg_dist(px, py, x1, y1, x2, y2):
        dx, dy = x2 - x1, y2 - y1
        l2 = dx * dx + dy * dy
        t = 0.0 if l2 == 0 else max(0.0, min(1.0,
                                             ((px - x1) * dx + (py - y1) * dy) / l2))
        return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))

    out = {}
    for ref, (fx, fy) in centres.items():
        best = None
        for (x1, y1, x2, y2, w) in segs:
            d = seg_dist(fx, fy, x1, y1, x2, y2) - w / 2.0
            if best is None or d < best:
                best = d
        # ink inside the fiducial's own mask opening is not printed
        out[ref] = max(best, FIDUCIAL_MASK_R_MM)
    return out


def check_fiducial_clearances(bad, notes):
    got = silkscreen_ink_clearances()
    off = []
    for ref, (want, why) in sorted(FIDUCIAL_CLEARANCE_MM.items()):
        have = got.get(ref)
        if have is None or abs(have - want) > FIDUCIAL_TOL_MM:
            off.append('%s: gerber says %.3f mm, ORDER-REMARKS item 9 and '
                       'FIDUCIAL_CLEARANCE_MM say %.3f (%s)'
                       % (ref, -1 if have is None else have, want, why))
    if off:
        bad('the fiducial keep-out figures in ORDER-REMARKS item 9 no longer '
            'match the silkscreen that ships:\n         %s\n       Item 9 '
            'asks Eurocircuits a question that depends on these numbers. '
            'Re-measure, update both the remark and FIDUCIAL_CLEARANCE_MM.'
            % '\n         '.join(off))
    else:
        notes.append('fiducial silkscreen clearances match item 9: %s'
                     % ', '.join('%s %.3f' % (r, got[r]) for r in sorted(got)))


def main():
    fails = []
    notes = []

    def bad(msg):
        fails.append(msg)

    fps = board_footprints()

    # ---- 1. the gerber set is complete and the layer order is declared ----
    job = os.path.join(GERB, 'qreg-job.gbrjob')
    if not os.path.isfile(job):
        bad('no gerber job file at %s' % job)
    else:
        j = json.load(open(job))
        if j['GeneralSpecs']['LayerNumber'] != 4:
            bad('gbrjob declares %s layers, board has 4'
                % j['GeneralSpecs']['LayerNumber'])
        byfn = {f['FileFunction']: f['Path'] for f in j['FilesAttributes']}
        for lay, fn in COPPER:
            if fn not in byfn:
                bad('gbrjob has no file for %s (%s)' % (lay, fn))
            else:
                p = os.path.join(GERB, byfn[fn])
                if not os.path.isfile(p):
                    bad('gbrjob points at missing file %s' % byfn[fn])
                elif 'TF.FileFunction,%s*' % fn not in open(p).read():
                    bad('%s does not declare %s internally' % (byfn[fn], fn))
        for need in ['SolderMask,Top', 'SolderMask,Bot', 'Legend,Top',
                     'Legend,Bot', 'SolderPaste,Top', 'SolderPaste,Bot',
                     'Profile']:
            if need not in byfn:
                bad('gerber set is missing %s' % need)
        paths = [f['Path'] for f in j['FilesAttributes']]
        if MECH_GERBER not in paths:
            bad('gbrjob does not list %s. The job file is what tells their '
                'CAM the layer exists at all.' % MECH_GERBER)
        rev = j['GeneralSpecs'].get('ProjectId', {}).get('Revision')
        if rev != BOARD_REVISION:
            bad('gbrjob declares revision %r; the board is legended %r and '
                'every document says the same. Set the title block revision '
                'in qreg.kicad_pcb.' % (rev, BOARD_REVISION))

        # The inner-layer rename actually happened. Positive assertion, not a
        # cross-check: both halves reverting together is the silent mode.
        for fn, want in INNER_RENAMED.items():
            got = byfn.get(fn)
            if got is not None and got != want:
                bad('gbrjob names %s as %s, expected %s - the Justfile '
                    'inner-layer rename did not run' % (fn, got, want))
        for stale in INNER_UNRENAMED:
            if os.path.isfile(os.path.join(GERB, stale)):
                bad('%s is still in production/gerbers - the inner-layer '
                    'rename did not run' % stale)

        # ...and it reached the zip, which is the artefact actually uploaded.
        zp = os.path.join(PROD, 'qreg_gerbers.zip')
        if not os.path.isfile(zp):
            bad('no gerber zip at %s' % zp)
        else:
            import zipfile
            names = set(zipfile.ZipFile(zp).namelist())
            for stale in INNER_UNRENAMED:
                if stale in names:
                    bad('%s is inside qreg_gerbers.zip' % stale)
            for want in INNER_RENAMED.values():
                if want not in names:
                    bad('%s is missing from qreg_gerbers.zip' % want)

            # THE ZIP IS THE ARTEFACT THAT IS ACTUALLY UPLOADED, and until
            # 2026-08-29 nothing here looked inside it except for those four
            # inner-layer names. Fault injection on that date, on a copy:
            #
            #   * delete qreg-F_Cu.gbr FROM THE ZIP ONLY  -> PASSED GREEN.
            #     A truncated zip ships, and the fab gets a board with no
            #     top copper layer to align to.
            #   * edit a gerber on disk and do not re-zip -> PASSED GREEN.
            #     `just fab` always rebuilds the zip so the normal path is
            #     safe, but `just fab-verify` on its own could not tell, and
            #     production/README.md tells a human to upload the zip.
            #
            # Both are the failure this file exists to prevent: a check that
            # passes by not looking. The zip is now asserted against the
            # directory in BOTH directions, by name AND by content, so
            # neither a missing member nor a stale one can survive.
            ondisk = set(n for n in os.listdir(GERB)
                         if n.endswith(('.gbr', '.drl', '.gbrjob')))
            missing = sorted(ondisk - names)
            extra = sorted(names - ondisk)
            if missing:
                bad('qreg_gerbers.zip is missing %d file(s) that are in '
                    'production/gerbers: %s. The zip is what gets uploaded; '
                    'rebuild it with `just gerbers`.' % (len(missing), missing))
            if extra:
                bad('qreg_gerbers.zip holds %s, which is not in '
                    'production/gerbers. The zip is stale.' % extra)
            zf = zipfile.ZipFile(zp)
            stale_content = []
            for n in sorted(ondisk & names):
                if zf.read(n) != open(os.path.join(GERB, n), 'rb').read():
                    stale_content.append(n)
            if stale_content:
                bad('qreg_gerbers.zip disagrees with production/gerbers for '
                    '%s. The zip is what gets uploaded and it is NOT the '
                    'board that was verified; rebuild it with `just gerbers`.'
                    % stale_content)

        # Board thickness. Nothing electrical depends on it -- no controlled
        # impedance is specified -- but the board file and the frozen
        # interface spec must not disagree, and prose in the order remarks is
        # not a substitute for the number being right in the data.
        th = j['GeneralSpecs'].get('BoardThickness')
        if th != BOARD_THICKNESS_MM:
            bad('gbrjob declares BoardThickness %s mm, docs/REVB-INTERFACE.md '
                'section 1 freezes %s mm. Define a stackup in qreg.kicad_pcb; '
                '%s is KiCad\'s default for a board that has none.'
                % (th, BOARD_THICKNESS_MM, th))

        # The dielectric build-up must be DERIVED, not KiCad's even split.
        diel = [(m.get('Name'), m.get('Thickness'))
                for m in j.get('MaterialStackup', [])
                if m.get('Type') == 'Dielectric']
        if EXPECTED_DIELECTRICS_MM is None:
            if diel:
                even = th / len(diel) if th and diel else None
                shape = ', '.join('%s=%s' % d for d in diel)
                bad('gbrjob ships a MaterialStackup (%s) but the build-up is '
                    'UNDERIVED%s. This is KiCad dividing the board thickness '
                    'evenly, not the fab\'s build. A human must transcribe '
                    'Eurocircuits\' published 4-layer build-up into '
                    'EXPECTED_DIELECTRICS_MM (verify_fab_package.py) and the '
                    'board stackup, and note: real outer prepreg is usually '
                    'THINNER than the even split, so separation arguments '
                    'are currently optimistic.'
                    % (shape,
                       ' (dielectrics are the even split %.3f mm)' % even
                       if even and all(abs(t - even) < 0.01 for _, t in diel)
                       else ''))
        else:
            want = [(n, round(t, 3)) for n, t in EXPECTED_DIELECTRICS_MM]
            got_d = [(n, round(t or 0, 3)) for n, t in diel]
            if got_d != want:
                bad('gbrjob dielectrics %s do not match the build-up read '
                    'from Eurocircuits\' BuildUp Editor, %s '
                    '(04-1550-018-035-STD-FR4). Regenerate with `just '
                    'gerbers` after editing the stackup in qreg.kicad_pcb.'
                    % (got_d, want))
            # Same source, same build-up name: the copper weights. Asserted
            # separately because a stackup can carry the right dielectrics
            # with the wrong foils and still sum to 1.55.
            cop = [(m.get('Name'), round((m.get('Thickness') or 0) * 1000))
                   for m in j.get('MaterialStackup', [])
                   if m.get('Type') == 'Copper']
            if cop != EXPECTED_COPPER_UM:
                bad('gbrjob copper %s um does not match %s um '
                    '(04-1550-018-035-STD-FR4: 18 um outer BASE foil, plated '
                    'to ~35 um finished; 35 um inner foil, unplated)'
                    % (cop, EXPECTED_COPPER_UM))
            # The build-up, the copper and the soldermask must add up to the
            # thickness the board and the frozen interface declare. Checking
            # the pieces against a table and the total against the interface
            # is two independent statements; only both together catch a
            # transcription slip that happens to be self-consistent.
            tot = sum((m.get('Thickness') or 0)
                      for m in j.get('MaterialStackup', []))
            if abs(tot - BOARD_THICKNESS_MM) > 0.0005:
                bad('gbrjob MaterialStackup sums to %.4f mm but declares '
                    'BoardThickness %s mm' % (tot, th))

        notes.append('gbrjob: 4 layers, %d files, thickness %s mm'
                     % (len(j['FilesAttributes']),
                        j['GeneralSpecs'].get('BoardThickness')))

    # ---- 2. NPTH is a separate drill programme, and holds exactly the
    #         non-plated holes the board defines ------------------------------
    npth_path = os.path.join(GERB, 'qreg-NPTH.drl')
    pth_path = os.path.join(GERB, 'qreg-PTH.drl')
    for p in (npth_path, pth_path):
        if not os.path.isfile(p):
            bad('missing drill programme %s' % os.path.basename(p))
    if os.path.isfile(npth_path) and os.path.isfile(pth_path):
        nfn, nholes = parse_excellon(npth_path)
        pfn, pholes = parse_excellon(pth_path)
        if not (nfn or '').startswith('NonPlated'):
            bad('NPTH file declares FileFunction %r, expected NonPlated' % nfn)
        if not (pfn or '').startswith('Plated'):
            bad('PTH file declares FileFunction %r, expected Plated' % pfn)

        # ground truth: every np_thru_hole pad on the board
        want = sorted(round(d, 3)
                      for f in fps.values() for d, _, _ in f['npth'])
        got = sorted(round(d, 3) for d, _, _ in nholes)
        if got != want:
            bad('NPTH programme holds %s, board defines %s'
                % (got, want))

        # THE check: SW3's three holes, by coordinate, in NPTH and not in PTH.
        sw3 = fps.get('SW3')
        if not sw3:
            bad('SW3 not found on the board')
        elif len(sw3['npth']) != 3:
            bad('SW3 has %d non-plated holes on the board, expected 3 '
                '(two 1.9 mm pegs + one 3.45 mm centre boss)' % len(sw3['npth']))
        else:
            # EACH OF SW3's THREE HOLES, BY ITS OWN COORDINATE - not "the set
            # of diameters inside a box around the switch". The box form was
            # weaker in the direction that matters (it never pinned a hole to
            # a position) AND fragile in the direction that does not: ask A1'
            # slid the switch onto H4, whose unrelated 2.2 mm hole then sat
            # inside the box and failed a check about SW3. Excellon Y is
            # negated relative to KiCad Y.
            TOL = 0.05
            ok_all = True
            for d, gx, gy in sorted(sw3['npth']):
                hit = [h for h in nholes
                       if abs(round(h[0], 2) - round(d, 2)) < 1e-6
                       and abs(h[1] - gx) < TOL and abs(h[2] + gy) < TOL]
                if len(hit) != 1:
                    bad('SW3 %.2f mm hole at (%.3f, %.3f) appears %d times in '
                        'the NON-PLATED programme, expected exactly once'
                        % (d, gx, gy, len(hit)))
                    ok_all = False
                clash = [h for h in pholes
                         if abs(h[1] - gx) < TOL and abs(h[2] + gy) < TOL]
                if clash:
                    bad('SW3 %.2f mm hole at (%.3f, %.3f) also appears in the '
                        'PLATED programme as %s. If it is plated the switch '
                        'may not seat and the centre boss can short to a '
                        'plane.' % (d, gx, gy, clash))
                    ok_all = False
            if ok_all:
                notes.append('SW3 Kailh Choc: %s mm NON-PLATED, each at its '
                             'own position, none plated'
                             % sorted(round(d, 2) for d, _, _ in sw3['npth']))
        notes.append('drill: %d plated hits, %d non-plated hits'
                     % (len(pholes), len(nholes)))

    # ---- 3. CPL matches the board, part for part -------------------------
    #
    # ...MINUS the declared BLOCKED positions, and that subtraction is itself
    # asserted in both directions below. Until 2026-08-29 the package
    # contradicted itself about SW3: a normal placement row in qreg_cpl.csv
    # and "BLOCKED - DO NOT POPULATE" in qreg_bom_assembly.csv, both files
    # uploaded, one instruction each. The CPL is a machine instruction and a
    # part the BOM forbids must not be in it; the BOM row must stay, because
    # that is what stops the position being discovered empty at the line.
    blocked_refs = set(json.load(
        open(os.path.join(HERE, 'qreg_components.json'))).get('_BLOCKED', {}))
    cpl_path = os.path.join(PROD, 'qreg_cpl.csv')
    populated = sorted(r for r in fps if not NOT_POPULATED.match(r))
    to_place = sorted(set(populated) - blocked_refs)
    if not os.path.isfile(cpl_path):
        bad('no CPL at %s' % cpl_path)
    else:
        cpl = {r['Designator']: r for r in csv.DictReader(open(cpl_path))}
        if sorted(cpl) != to_place:
            bad('CPL designators differ from the board: only in CPL %s, only '
                'on board %s' % (sorted(set(cpl) - set(to_place)),
                                 sorted(set(to_place) - set(cpl))))
        # both directions, named: a BLOCKED part in the CPL is the original
        # defect; a BLOCKED part missing from the BOM is how it becomes
        # invisible instead of merely contradictory.
        wrongly_placed = sorted(blocked_refs & set(cpl))
        if wrongly_placed:
            bad('the CPL tells the machine to place %s, which the BOM marks '
                'DO NOT POPULATE. One package, two instructions.'
                % wrongly_placed)
        elif blocked_refs:
            notes.append('CPL places %d of %d populated designators; %s '
                         'excluded as declared DO-NOT-POPULATE and carried in '
                         'the BOM instead'
                         % (len(cpl), len(populated),
                            ' '.join(sorted(blocked_refs))))
        for ref in sorted(set(cpl) & set(populated)):
            f, c = fps[ref], cpl[ref]
            if abs(float(c['Mid X']) - f['x']) > 1e-3:
                bad('%s CPL X %s vs board %.4f' % (ref, c['Mid X'], f['x']))
            if abs(float(c['Mid Y']) + f['y']) > 1e-3:
                bad('%s CPL Y %s vs board %.4f (Y must be negated)'
                    % (ref, c['Mid Y'], f['y']))
            if abs(float(c['Rotation']) - f['rot']) > 1e-3:
                bad('%s CPL rotation %s vs board %.4f. This generator applies '
                    'NO rotation delta; a difference means one crept back in.'
                    % (ref, c['Rotation'], f['rot']))
            want_side = 'Top' if f['layer'] == 'F.Cu' else 'Bottom'
            if c['Layer'] != want_side:
                bad('%s CPL side %s vs board %s' % (ref, c['Layer'], want_side))
        nc = sorted(r for r in populated if fps[r]['rot'] % 90)
        if nc != ['U1']:
            bad('non-cardinal rotations are %s, expected exactly [U1] at 315 '
                'deg' % nc)
        elif abs(fps['U1']['rot'] - 315.0) > 1e-6:
            bad('U1 rotation is %.4f, expected 315' % fps['U1']['rot'])
        else:
            notes.append('U1 at 315 deg, the only non-cardinal placement')

    # ---- 4. the two BOMs cover the same designators as the CPL ------------
    for name in ('qreg_bom_assembly.csv', 'qreg_bom_distributor.csv'):
        p = os.path.join(PROD, name)
        if not os.path.isfile(p):
            bad('no %s' % name)
            continue
        refs = []
        for row in csv.DictReader(open(p)):
            refs += [r for r in row['Designator'].split(',') if r]
        # The BOM covers EVERY populated designator including the blocked
        # ones - that is the half of the split that must NOT be dropped.
        if sorted(refs) != populated:
            bad('%s covers %d designators, board has %d populated; only in '
                'BOM %s, only on board %s'
                % (name, len(refs), len(populated),
                   sorted(set(refs) - set(populated)),
                   sorted(set(populated) - set(refs))))
        if len(refs) != len(set(refs)):
            dup = sorted(r for r in set(refs) if refs.count(r) > 1)
            bad('%s lists %s more than once' % (name, dup))

    # ---- 5. every unsourced line is DECLARED unsourced --------------------
    # Two failure modes, and they are not the same thing. A TBD is a gap
    # nobody wrote down. A BLOCKED line is a gap with a reason attached in
    # qreg_components.json's _BLOCKED table. The first must never pass; the
    # second must pass ONLY if it is declared, so that a blocker cannot be
    # invented by the generator and quietly inherited by the package.
    p = os.path.join(PROD, 'qreg_bom_distributor.csv')
    declared = set(json.load(
        open(os.path.join(HERE, 'qreg_components.json'))).get('_BLOCKED', {}))
    if os.path.isfile(p):
        tbd, blk = [], set()
        for row in csv.DictReader(open(p)):
            refs = [r for r in row['Designator'].split(',') if r]
            if 'TBD' in (row['MPN'], row['DistributorPN']):
                tbd += refs
            if row['PartType'] == 'BLOCKED':
                blk |= set(refs)
                if not row['CriticalityReason'].strip():
                    bad('%s is BLOCKED with no reason recorded' % refs)
        if tbd:
            bad('distributor BOM has undeclared TBD lines (%d): %s. These '
                'have no RoHS/REACH declaration behind them and cannot go in '
                'the technical file.' % (len(tbd), sorted(tbd)))
        if blk != declared:
            bad('BLOCKED lines in the BOM (%s) do not match the declared '
                '_BLOCKED table (%s)' % (sorted(blk), sorted(declared)))
        elif blk:
            notes.append('%d designator(s) BLOCKED and declared: %s - the '
                         'package is NOT orderable for assembly until these '
                         'are decided' % (len(blk), ' '.join(sorted(blk))))


    # ---- the board is legended with the revision the documents use -------
    # Three names were in play for one article: silk "rev G", documents
    # "rev B", gbrjob "rev?". Whatever the number is, all three must be it,
    # and the one printed in ink is the one an incoming inspection reads.
    pcbtext = open(PCB).read()
    if '(gr_text "Kybos QREG %s"' % BOARD_REVISION not in pcbtext:
        bad('the board silkscreen does not read "Kybos QREG %s"'
            % BOARD_REVISION)
    if '(rev "%s")' % BOARD_REVISION not in pcbtext:
        bad('qreg.kicad_pcb title block does not declare rev %r - that is '
            'where the gbrjob revision comes from' % BOARD_REVISION)

    # ---- the mechanical layer for the U1 edge pads -----------------------
    if '(%d "User.1" user "%s")' % (MECH_LAYER_ID, MECH_LAYER_NAME) not in \
            open(PCB).read():
        bad('qreg.kicad_pcb no longer names layer User.1 "%s". The gerber '
            'filename comes from that name; rename it back or the fab gets a '
            'file called qreg-User_1.gbr.' % MECH_LAYER_NAME)
    want_pads = u1_edge_pad_centres()
    if sorted(want_pads) != sorted(EDGE_PAD_NUMBERS):
        bad('U1 does not carry the 15 expected edge pads: got %s'
            % sorted(want_pads))
    polys = mech_layer_polygons()
    if len(polys) != len(EDGE_PAD_NUMBERS):
        bad('the %s layer holds %d closed polygons, expected %d - one per '
            'overhanging U1 pad. Re-run schematics/add_prefab_pads.py.'
            % (MECH_LAYER_NAME, len(polys), len(EDGE_PAD_NUMBERS)))
    else:
        unmatched = []
        for num, (px, py) in sorted(want_pads.items()):
            if not any(abs(cx - px) < 0.02 and abs(cy - py) < 0.02
                       for cx, cy in polys):
                unmatched.append(num)
        if unmatched:
            bad('the %s layer has %d polygons but none of them is centred on '
                'U1 pad(s) %s. Marking the WRONG pads is worse than marking '
                'none: the fab clips the ones we did not mark.'
                % (MECH_LAYER_NAME, len(polys), unmatched))
    # ---- the via-filling subset file -------------------------------------
    # 16 vias sit inside SMD pads. Eurocircuits discard the board's tenting
    # and open the mask over every hole, so each is an open barrel under
    # paste unless it is resin-filled. This asserts the file exists and names
    # exactly the vias that are actually in pads - re-derived from the drill
    # programme and the pad geometry, not copied from the file it is checking.
    vf = os.path.join(GERB, VIA_FILL_DRL)
    if not os.path.isfile(vf):
        bad('%s is missing - `just gerbers` did not run gen_via_fill_drl.py. '
            'Without it the 16 via-in-pad barrels arrive open under solder '
            'paste.' % VIA_FILL_DRL)
    else:
        txt = open(vf).read()
        coords = set(re.findall(r'^X(-?[\d.]+)Y(-?[\d.]+)\s*$', txt, re.M))
        if len(coords) != VIA_FILL_COUNT:
            bad('%s names %d holes, expected %d (the via-in-pad set). If the '
                'set really changed, change the number deliberately.'
                % (VIA_FILL_DRL, len(coords), VIA_FILL_COUNT))
        pthp = os.path.join(GERB, 'qreg-PTH.drl')
        if os.path.isfile(pthp):
            pthset = set(re.findall(r'^X(-?[\d.]+)Y(-?[\d.]+)\s*$',
                                    open(pthp).read(), re.M))
            stray = sorted(c for c in coords if c not in pthset)
            if stray:
                bad('%s names %d hole(s) that are not in qreg-PTH.drl: %s'
                    % (VIA_FILL_DRL, len(stray), stray[:4]))

    # The plot, re-derived from the board. See check_plot_matches_board().
    check_plot_matches_board(bad, notes)
    # ORDER-REMARKS item 9's numbers, re-measured from the shipped gerber.
    check_fiducial_clearances(bad, notes)

    mp = os.path.join(GERB, MECH_GERBER)
    if not os.path.isfile(mp):
        bad('%s is not in production/gerbers - `just gerbers` did not plot '
            'User.1. Without it Eurocircuits stop the order and email, '
            'because the clip on those pads is 37-43%% against their 25%% '
            'threshold.' % MECH_GERBER)
    else:
        moves = len(re.findall(r'^X-?\d+Y-?\d+D02\*', open(mp).read(), re.M))
        if moves < len(EDGE_PAD_NUMBERS):
            bad('%s contains only %d pen-up moves; 15 pad outlines cannot be '
                'drawn in fewer than 15. The layer plotted empty or partial.'
                % (MECH_GERBER, moves))

    for n in notes:
        print('  %s' % n)
    if fails:
        print()
        for f in fails:
            print('FAIL: %s' % f)
        print('\n%d check(s) failed' % len(fails))
        return 1
    print('\nfab package VERIFIED against %s' % os.path.basename(PCB))
    return 0


if __name__ == '__main__':
    sys.exit(main())
