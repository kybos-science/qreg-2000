"""Pre-fab board surgery, 2026-08-29. One script, six edits, all-or-nothing.

Run with KiCad's bundled python:
    <kicad python> schematics/add_prefab_pads.py [--dry-run] [--inject-N]
then schematics/restore_qreg_pro.py (SaveBoard clobbers the netclasses), then
`just pcb-verify`.

EVERY target is matched exactly and the script exits 2 with "REFUSING:" if any
one of them does not match, leaving the board byte-identical. A half-applied
edit here would leave a net broken or a mechanical layer half-drawn, and this
repository's whole failure history is steps that did part of their job quietly.

WHAT IT DOES

 1. REVISION. Three names were in play for one article: the silkscreen
    said "rev G", every document said rev B, and qreg-job.gbrjob declared
    "rev?" because the board file carried no title block at all. One of
    those is printed in ink on the thing that arrives and another is what
    the fab files the job under. All three now say rev B: the silk text is
    rewritten and the board's title block gains Title and Revision, which
    is where KiCad takes the gbrjob's ProjectId.Revision from.

 2. "NO SCREW" AT H4, on BOTH sides. Four identical corner M2 clearance
    holes and one of them can never take a screw: SW3's Kailh Choc body sits
    over H4 and H4 is a plain support boss in the base (case.scad holes3 =
    H1,H2,H3). That invariant lived only in prose in REVB-INTERFACE.md,
    which is not present at the moment someone is holding a screwdriver.
    F.SilkS carries it rotated 90 deg up the east margin - the ONLY strip
    near H4 that is not under the 15 mm switch body, and therefore the only
    place it is still readable once SW3 is fitted. B.SilkS carries it beside
    the hole itself, where nothing covers it at all.

 3. FIVE TEST PADS, AND THEY ARE TP10/11/12/14/15. TP10/11/12 put an
    exposed pad on each of channel B's three sensitive nodes, which channel A
    already had and channel B did not - see docs/CHANNEL-SYMMETRY.md; this is
    a symmetry repair, not an addition. TP14/TP15 bring UART0 out: module
    pads 30/31 were entirely unrouted and USB-CDC was the only console on
    the board.

    THERE IS NO TP13 ON THIS BOARD, and this comment named one until
    2026-08-29 - six pads listed under the word "five". TP13 was planned as
    EU-COMPLIANCE 4.7.9's first-article acceptance measurement (eFuse current
    limit, via the ILM monitor) and was NOT PLACED: the board's reference
    list is TP1-TP12, TP14, TP15. The only TP13 in this file is the
    fault-injection row under --inject-2 below, which is deliberately a pad
    on a net that does not exist.

    The measurement is still available, and docs/BRING-UP.md 6.3 already
    says how: measure ACROSS R64, the ILM resistor. ILM is a current monitor
    and pins to its clamp in current limit, so the eFuse's state is readable
    with a multimeter and no pad. docs/PRE-ORDER-INDEPENDENT-CHECK.md logged
    this as "the TP13 ghost"; this is it being fixed rather than logged again.

    Seats and routes were checked BEFORE any copper was drawn, by a
    polygon-exact sweep against every foreign-net feature on the layer
    (schematics/audit_route_corridor.py). Worst clearance in the whole set
    is 0.278 mm against a 0.15 mm minimum, and every seat clears
    every COURTYARD too - the first attempt did not, because the sweep used
    the 1.5 mm pad radius where TestPoint_Pad_D1.5mm's courtyard is actually
    2.593 mm square. DRC found all four overlaps; the sweep was corrected
    until it found the same four independently. DRC is the second, independent
    statement of the same thing.

 4. DEAD COPPER. 8 dangling vias and 2 dangling tracks, all warning-severity
    and all invisible to the old `just pcb-verify`. Removed BY UUID, taken
    from the DRC report itself, so the script cannot remove the wrong one.

 5. THE MECHANICAL LAYER. Eurocircuits clip pads that sit inside the
    board-edge exclusion zone "unless ... the pads are marked as 'up to the
    board edge' in a separate mechanical layer" (copper-and-the-board-edge,
    fetched 2026-08-29). U1's 15 GND pads overhang by 0.05 mm and the clip
    would be 37-43%, over their 25% threshold, so their published action is
    to stop and email. ORDER-REMARKS item 1 answers the question in prose;
    this draws the artefact their process actually keys off. Each pad's TRUE
    polygon is emitted on User.1, plus a legend.

WHAT IT DELIBERATELY DOES NOT DO

    U12's /FLT to a spare GPIO. Assessed and rejected on measured geometry,
    not on preference - see the NO_CONNECTS comment in gen_qreg_sch.py and
    the docstring of audit_route_corridor.py, which names the sweeps that
    reproduce the finding.
"""
import os
import sys

import pcbnew

MM = 1e6
HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, 'qreg.kicad_pcb')
FP_DIR = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'
OFF = 40.0                      # doc coords -> pcbnew coords

DRY = '--dry-run' in sys.argv
INJECT = next((a for a in sys.argv[1:] if a.startswith('--inject')), None)

# ---------------------------------------------------------------- 1. rev --
REV_OLD, REV_NEW = 'Kybos QREG rev G', 'Kybos QREG rev B'
TITLE = 'Kybos QREG-2000 product board'
REVISION = 'rev B'               # -> qreg-job.gbrjob ProjectId.Revision

# ------------------------------------------------------------ 2. NO SCREW --
# (text, x, y, layer, rotation, height)  -- doc coords
NO_SCREW = [
    ('NO SCREW', 94.90, 62.00, 'F.SilkS', 90.0, 1.0),
    ('NO SCREW', 88.30, 65.20, 'B.SilkS',  0.0, 1.0),
]

# ------------------------------------------------------------ 3. test pads --
# ref -> (net, x, y)   doc coords
PADS = {
    'TP10': ('N_AV2',        13.000,  3.500),
    'TP11': ('N_CMP2',        1.700, 29.500),
    'TP12': ('N_REF2',       10.344, 41.925),
    'TP14': ('UART0_RX',     86.750, 22.350),
    'TP15': ('UART0_TX',     89.500, 21.950),
}
# Reference-field seats. The default puts the legend centred on the pad,
# which for TP11 (1.7 mm from the west edge) and TP15 (in the chamfer corner)
# runs the text over the board outline - Eurocircuits clip legend inside
# 0.25 mm of the edge, so the designator would arrive half printed.
REF_AT = {'TP11': (4.20, 29.500), 'TP15': (87.60, 23.300)}

# pads whose net changes because the schematic now drives them
REPIN = {('U1', '30'): 'UART0_RX', ('U1', '31'): 'UART0_TX'}

# (layer, x1, y1, x2, y2, width, net)   doc coords
ROUTES = [
    ('F.Cu', 13.000,  3.500, 12.050,  4.450, 0.25, 'N_AV2'),
    ('F.Cu', 12.050,  4.450, 12.050,  3.350, 0.25, 'N_AV2'),
    ('F.Cu', 12.050,  3.350, 11.300,  2.600, 0.25, 'N_AV2'),
    ('F.Cu', 11.300,  2.600,  7.330,  2.600, 0.25, 'N_AV2'),
    ('F.Cu',  7.330,  2.600,  7.330,  3.740, 0.25, 'N_AV2'),
    ('F.Cu',  1.700, 29.500,  2.000, 29.800, 0.25, 'N_CMP2'),
    ('F.Cu',  2.000, 29.800,  4.865, 29.800, 0.25, 'N_CMP2'),
    ('F.Cu',  4.865, 29.800,  5.980, 30.915, 0.25, 'N_CMP2'),
    ('F.Cu', 10.344, 41.925, 10.344, 41.525, 0.25, 'N_REF2'),
    ('F.Cu', 10.344, 41.525,  9.944, 41.125, 0.25, 'N_REF2'),
    ('F.Cu', 83.460, 20.884, 84.026, 21.450, 0.25, 'UART0_RX'),
    ('F.Cu', 84.026, 21.450, 85.850, 21.450, 0.25, 'UART0_RX'),
    ('F.Cu', 85.850, 21.450, 86.750, 22.350, 0.25, 'UART0_RX'),
    ('F.Cu', 84.025, 20.319, 84.656, 20.950, 0.25, 'UART0_TX'),
    ('F.Cu', 84.656, 20.950, 89.050, 20.950, 0.25, 'UART0_TX'),
    ('F.Cu', 89.050, 20.950, 89.500, 21.400, 0.25, 'UART0_TX'),
    ('F.Cu', 89.500, 21.400, 89.500, 21.950, 0.25, 'UART0_TX'),
]

# ---------------------------------------------------------- 4. dead copper --
# UUIDs taken verbatim from `kicad-cli pcb drc --severity-all` on the board as
# it stood before this script ran. Removing by UUID rather than by coordinate
# means the script cannot delete a DIFFERENT via that happens to sit nearby.
DEAD = [
    ('b5a3c69d-bff1-4a9e-8ef6-eaf8c7e78c32', 'Track [VBUS] on B.Cu, 3.658 mm'),
    ('9d28e3bd-5e44-46de-84ac-6c809997de4e', 'Track [VBUS_SW] on F.Cu, 2.036 mm'),
    ('0ad06db6-dd35-4311-9090-3bfb70358b71', 'Via [+3V3]'),
    ('694bfcf2-6e76-4585-97d3-3eb14ef754a3', 'Via [N_CFLY_P]'),
    ('f8b4d68f-5fba-40fe-be32-13d0be4fb223', 'Via [LED_SE]'),
    ('91e69ffc-fe23-48b6-ac6e-625b54398024', 'Via [LED_NW]'),
    ('cdb911c0-3948-4d17-b6e8-477e412f9fb7', 'Via [N_RST9955]'),
    ('0e820a2a-0b4b-406c-a663-d92367eb9f91', 'Via [N_PROT_DO]'),
    ('78ed8ab9-f9ed-454b-bb26-39bb4953c3ca', 'Via [N_PROT_VM]'),
    ('420afc71-52c7-4be1-a89f-5095124ce66e', 'Via [USB_DM_C]'),
]

# ------------------------------------------------------- 5. mechanical layer --
MECH_LAYER = 'User.1'
MECH_NAME = 'EdgePads'           # gerber filename comes from this
EDGE_PADS = [str(i) for i in range(36, 49)] + ['50', '53']
MECH_NOTE = ('U1 PADS BELOW ARE UP TO THE BOARD EDGE - BUILD AS SUPPLIED, '
             'DO NOT CLIP')
MECH_NOTE_AT = (24.0, 30.0)      # doc coords, open copper-free area

# -------------------------------------------------------------- injections --
if INJECT == '--inject-1':       # a dead-copper UUID that matches nothing
    DEAD[0] = ('00000000-0000-0000-0000-000000000000', 'bogus')
if INJECT == '--inject-2':       # a net that does not exist
    PADS['TP13'] = ('N_NO_SUCH_NET', 49.300, 15.550)
if INJECT == '--inject-3':       # the silk text the board does not carry
    REV_OLD = 'Kybos QREG rev Z'
if INJECT == '--inject-4':       # a repin target pad that does not exist
    REPIN[('U1', '99')] = 'UART0_RX'
if INJECT == '--inject-5':       # a route on a net with no pad on this board
    ROUTES.append(('F.Cu', 60.0, 60.0, 61.0, 60.0, 0.25, 'N_NOT_A_NET'))


def vec(x, y):
    return pcbnew.VECTOR2I(int((x + OFF) * MM), int((y + OFF) * MM))


def main():
    bd = pcbnew.LoadBoard(BOARD)
    problems = []

    # LAW 1: snapshot everything BEFORE any mutation. Proxies break after
    # Remove(), including proxies obtained from a later fresh call.
    tracks = list(bd.GetTracks())
    fps = list(bd.GetFootprints())
    drawings = list(bd.GetDrawings())

    # Nets this script is ALLOWED to create, named explicitly. Anything else
    # missing means the board and qreg.net have diverged and the run must
    # stop, rather than quietly inventing a net that connects to nothing.
    NEW_NETS = ('UART0_RX', 'UART0_TX')
    nets = {}
    for name in sorted(set(v[0] for v in PADS.values()) |
                       set(r[6] for r in ROUTES) | set(REPIN.values())):
        net = bd.FindNet(name)
        if net is None and name not in NEW_NETS:
            problems.append('net %r is not on the board and is not in '
                            'NEW_NETS - board vs qreg.net divergence' % name)
        nets[name] = net

    # --- 1. revision ------------------------------------------------------
    rev_items = [d for d in drawings
                 if d.GetClass() == 'PCB_TEXT' and d.GetText() == REV_OLD]
    if len(rev_items) != 1:
        problems.append('expected exactly 1 %r silk text, found %d'
                        % (REV_OLD, len(rev_items)))

    # --- 3. footprints already present? -----------------------------------
    have = set(f.GetReference() for f in fps)
    for ref in PADS:
        if ref in have:
            problems.append('%s is already on the board' % ref)
    u1 = next((f for f in fps if f.GetReference() == 'U1'), None)
    if u1 is None:
        problems.append('U1 not found')
    repin_pads = {}
    for (ref, num), netname in sorted(REPIN.items()):
        fp = next((f for f in fps if f.GetReference() == ref), None)
        pad = None if fp is None else next(
            (p for p in fp.Pads() if p.GetNumber() == num), None)
        if pad is None:
            problems.append('%s.%s not found for repin' % (ref, num))
        else:
            repin_pads[(ref, num)] = pad

    # --- 4. dead copper ---------------------------------------------------
    by_uuid = {t.m_Uuid.AsString(): t for t in tracks}
    dead_items = []
    for uid, what in DEAD:
        t = by_uuid.get(uid)
        if t is None:
            problems.append('dead copper %s (%s) not found by uuid' % (uid, what))
        else:
            dead_items.append((t, what))

    # --- 5. mechanical layer ----------------------------------------------
    mech_id = bd.GetLayerID(MECH_LAYER)
    if mech_id < 0:
        problems.append('layer %s does not exist' % MECH_LAYER)
    mech_pads = []
    if u1 is not None:
        got = dict((p.GetNumber(), p) for p in u1.Pads())
        for num in EDGE_PADS:
            if num not in got:
                problems.append('U1 pad %s not found for the mechanical layer'
                                % num)
            else:
                mech_pads.append(got[num])
    already = [d for d in drawings if d.GetLayer() == mech_id]
    if already:
        problems.append('%s already carries %d objects' % (MECH_LAYER, len(already)))

    if problems:
        for p in problems:
            print('REFUSING:', p)
        return 2

    if DRY:
        print('dry run: all %d targets matched' % (
            1 + len(PADS) + len(ROUTES) + len(DEAD) + len(mech_pads) + len(REPIN)))
        return 0

    # ================= mutations start here ==============================
    for name in sorted(nets):
        if nets[name] is None:
            ni = pcbnew.NETINFO_ITEM(bd, name)
            bd.Add(ni)
            nets[name] = bd.FindNet(name)
            if nets[name] is None:
                raise SystemExit('could not create net %r' % name)

    rev_items[0].SetText(REV_NEW)
    tb = bd.GetTitleBlock()
    tb.SetTitle(TITLE)
    tb.SetRevision(REVISION)
    bd.SetTitleBlock(tb)

    for text, x, y, layer, rot, h in NO_SCREW:
        t = pcbnew.PCB_TEXT(bd)
        t.SetText(text)
        t.SetPosition(vec(x, y))
        t.SetLayer(bd.GetLayerID(layer))
        t.SetTextSize(pcbnew.VECTOR2I(int(h * MM), int(h * MM)))
        t.SetTextThickness(int(0.15 * MM))
        t.SetTextAngle(pcbnew.EDA_ANGLE(rot, pcbnew.DEGREES_T))
        if layer.startswith('B.'):
            t.SetMirrored(True)
        bd.Add(t)

    for ref, (netname, x, y) in sorted(PADS.items()):
        fp = pcbnew.FootprintLoad('%s/TestPoint.pretty' % FP_DIR,
                                  'TestPoint_Pad_D1.5mm')
        if fp is None:
            raise SystemExit('TestPoint_Pad_D1.5mm not found')
        fp.SetReference(ref)
        fp.SetValue(netname)
        fp.SetFPID(pcbnew.LIB_ID('TestPoint', 'TestPoint_Pad_D1.5mm'))
        fp.SetPosition(vec(x, y))
        bd.Add(fp)
        if ref in REF_AT:
            fp.Reference().SetPosition(vec(*REF_AT[ref]))
        for pad in fp.Pads():
            pad.SetNet(nets[netname])

    for (ref, num), netname in sorted(REPIN.items()):
        repin_pads[(ref, num)].SetNet(nets[netname])

    for layer, x1, y1, x2, y2, w, netname in ROUTES:
        t = pcbnew.PCB_TRACK(bd)
        t.SetStart(vec(x1, y1))
        t.SetEnd(vec(x2, y2))
        t.SetWidth(int(w * MM))
        t.SetLayer(bd.GetLayerID(layer))
        t.SetNet(nets[netname])
        bd.Add(t)

    for t, what in dead_items:
        bd.Remove(t)

    # mechanical layer: every marked pad's TRUE polygon, plus a legend
    for pad in mech_pads:
        ps = pcbnew.SHAPE_POLY_SET()
        pad.TransformShapeToPolygon(ps, pcbnew.F_Cu, 0, 5000,
                                    pcbnew.ERROR_INSIDE)
        for i in range(ps.OutlineCount()):
            ol = ps.Outline(i)
            sh = pcbnew.PCB_SHAPE(bd)
            sh.SetShape(pcbnew.SHAPE_T_POLY)
            pts = pcbnew.VECTOR_VECTOR2I()
            for k in range(ol.PointCount()):
                pts.append(pcbnew.VECTOR2I(ol.CPoint(k).x, ol.CPoint(k).y))
            sh.SetPolyPoints(pts)
            sh.SetLayer(mech_id)
            sh.SetWidth(int(0.10 * MM))
            sh.SetFilled(False)
            bd.Add(sh)
    note = pcbnew.PCB_TEXT(bd)
    note.SetText(MECH_NOTE)
    note.SetPosition(vec(*MECH_NOTE_AT))
    note.SetLayer(mech_id)
    note.SetTextSize(pcbnew.VECTOR2I(int(1.5 * MM), int(1.5 * MM)))
    note.SetTextThickness(int(0.2 * MM))
    bd.Add(note)

    # name the layer so the gerber filename says what it is. The In1/In2
    # rename incident is the precedent: a layer whose file is called
    # "User_1.gbr" is a layer nobody at the fab opens.
    bd.SetLayerName(mech_id, MECH_NAME)

    pcbnew.ZONE_FILLER(bd).Fill(bd.Zones())
    pcbnew.SaveBoard(BOARD, bd)
    print('rev G -> rev B; +%d NO SCREW texts; +%d test pads, +%d segments; '
          '-%d dead copper; %s: %d pad outlines + legend'
          % (len(NO_SCREW), len(PADS), len(ROUTES), len(DEAD),
             MECH_NAME, len(mech_pads)))
    print('NOW RUN restore_qreg_pro.py - SaveBoard just clobbered the netclasses.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
