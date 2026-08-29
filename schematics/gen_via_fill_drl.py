"""Write production/gerbers/qreg-ViaFilling.drl - the subset of vias to resin-fill.

Run with KiCad's bundled python (needs pcbnew):
    <kicad python> schematics/gen_via_fill_drl.py

WHY THIS FILE EXISTS

Eurocircuits open the solder mask over EVERY hole regardless of the board's
tenting setting. From their soldermask guideline, fetched verbatim 2026-08-29:

    "To avoid to these potential issues, we always open all holes (NPTH, PTH
     and Via Holes) to be free of SM. In case a hole has no defined Soldermask
     opening we will define one to be equal to the TOOSIZE used to drill the
     hole."
    "Tented Via Holes  This where the copper pad and hole of the Via is to be
     covered with SM. This is ONLY possible in conjunction with Via Filling."

qreg.kicad_pcb carries `(tenting (front yes) (back yes))`. That instruction
will be discarded. For the 148 vias in open copper that is cosmetic. For the
16 that sit INSIDE AN SMD PAD it is not: each becomes an open 0.25-0.30 mm
barrel underneath solder paste at reflow. Nine of them are the thermal fields
under U10, U11 and U12's exposed pads, where the barrel is doing a thermal
and a ground-return job; U11 and U12 are 2 x 2 mm WSON parts whose 1.44 mm2
exposed pad carries only ~0.93 mm2 of paste in two apertures.

Eurocircuits' own assembly guidance treats such a pad as unpasteable - "No
Solder Paste data will be generated for any flashed SMD pad which has a hole
in it except, resin filled holes" - which is a statement about what their
process thinks of this geometry, not just about the paste data they generate.

THE REMEDY, AND WHY A SUBSET FILE

From their via-filling guideline, verbatim, same date:

    "IMPORTANT The type Resin we use is suitable for Via-in-Pad application."
    "We use the TAIYO THP-100 DX1 thermally curable permanent hole filling
     material."
    "TOOLSIZE / ENDSIZE (mm)  Min 0.20 / 0.10   Max 0.60 / 0.50"
    "Material Thickness (mm)  Min 1.00  Max 2.40"
    "Outer Start Copper Thickness (um)  Min 12"
    "IPC-4761 Via Protection type VII - Filled and Capped"
    "ONLY PTH holes can be filled (PTH hole = hole with copper pad on TOP and
     BOT side)."
    "ONLY through hole vias can be filled, so Blind Via Holes can NOT be
     filled."

This board is inside every one of those bounds: 0.40 / 0.30 mm tool/endsize,
1.55 mm material, 18 um outer start foil, and all 164 vias are through vias
F.Cu -> B.Cu with pads on both faces.

And for filling a subset, verbatim:

    "Specific Via Holes must be Filled ... Separate Data File/layer (preferred
     option) - Provide a specific data file that contains only the vias holes
     that are to be filled and use an appropriate file name (e.g., Via
     Filling)."

So: this file, named qreg-ViaFilling.drl.

WHAT IS *NOT* CLAIMED HERE. No price. Eurocircuits publish the option on the
PCB proto service ("Via Fill with resin (optional)", "Extra options: Via
Filling with resin") but publish NO figure for it on any static page - only
the configurator quotes it. Question Q4 in production/ORDER-REMARKS.md asks
for the number rather than assuming one.

FORMAT. Excellon 2, metric, decimal, absolute origin, Y negated - byte-for-byte
the same frame as qreg-PTH.drl, because it must overlay it exactly. The
coordinates are ASSERTED against qreg-PTH.drl: every hole this file names must
already exist in the plated programme at the same coordinate, or the script
refuses. A fill file that names a hole the fab will not drill is worse than no
fill file.
"""
import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BOARD = os.path.join(HERE, 'qreg.kicad_pcb')
GERB = os.path.join(ROOT, 'production', 'gerbers')
OUT = os.path.join(GERB, 'qreg-ViaFilling.drl')
PTH = os.path.join(GERB, 'qreg-PTH.drl')

MM = 1e6
EXPECTED = 16                    # via-in-pad count, re-derived below
EXPECTED_DRILL = 0.30

INJECT = next((a for a in sys.argv[1:] if a.startswith('--inject')), None)


def via_in_pad(bd):
    """[(x_mm, y_mm, drill_mm, 'REF.PAD', net), ...] for every via whose
    centre lies inside an SMD pad's true polygon."""
    smd = []
    for f in bd.GetFootprints():
        for p in f.Pads():
            if p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            lay = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
            ps = pcbnew.SHAPE_POLY_SET()
            p.TransformShapeToPolygon(ps, lay, 0, 5000, pcbnew.ERROR_INSIDE)
            smd.append(('%s.%s' % (f.GetReference(), p.GetNumber() or 'EP'),
                        p.GetNetname(), ps))
    out = []
    for t in bd.GetTracks():
        if t.GetClass() != 'PCB_VIA':
            continue
        c = t.GetStart()
        for name, net, ps in smd:
            if ps.Contains(c):
                out.append((c.x / MM, c.y / MM, t.GetDrill() / MM, name, net))
                break
    return sorted(out)


def main():
    bd = pcbnew.LoadBoard(BOARD)
    hits = via_in_pad(bd)

    if INJECT == '--inject-1':          # a hole the PTH programme has not got
        hits.append((10.0, 10.0, 0.30, 'FAKE.1', 'GND'))
    if INJECT == '--inject-2':          # a drill outside the resin envelope
        hits[0] = hits[0][:2] + (0.70,) + hits[0][3:]

    problems = []
    if len(hits) != EXPECTED and INJECT is None:
        problems.append('found %d via-in-pad, expected %d. The set changed: '
                        'look at what moved before shipping a fill file that '
                        'describes a different board.' % (len(hits), EXPECTED))
    for x, y, d, name, net in hits:
        # Eurocircuits: fillable ENDSIZE 0.10-0.50 mm, TOOLSIZE 0.20-0.60 mm.
        if not 0.10 <= d <= 0.50:
            problems.append('%s: %.3f mm finished hole is outside the resin '
                            'fill envelope (0.10-0.50 mm ENDSIZE)' % (name, d))

    # Every hole named here MUST already be in the plated programme, at the
    # same coordinate. Two artefacts derived from one board can still agree
    # with each other while both are wrong - so this compares the fill file
    # against the DRILL FILE THE FAB WILL ACTUALLY USE.
    pth = {}
    if os.path.isfile(PTH):
        for ln in open(PTH):
            m = re.match(r'^X(-?[\d.]+)Y(-?[\d.]+)\s*$', ln)
            if m:
                pth[(round(float(m.group(1)), 3),
                     round(float(m.group(2)), 3))] = ln.strip()
    else:
        problems.append('no %s - run `just gerbers` first' % PTH)
    literals = []
    for x, y, d, name, net in hits:
        key = (round(x, 3), round(-y, 3))
        if pth and key not in pth:
            problems.append('%s at %s is not a hole in qreg-PTH.drl. A fill '
                            'file that names a hole the fab will not drill is '
                            'worse than no fill file.' % (name, key))
        else:
            # Emit the PTH programme's OWN coordinate string, character for
            # character, rather than re-formatting the same number. Two files
            # that round differently describe two different holes to a CAM
            # system that compares them literally - and the first version of
            # this script did exactly that (%.4g gave 48.48 for 48.4757).
            literals.append(pth.get(key, 'X%.3fY%.3f' % (key[0], key[1])))

    if problems:
        for p in problems:
            print('REFUSING:', p)
        return 2

    with open(OUT, 'w') as f:
        f.write('M48\n')
        f.write('; Kybos QREG-2000 rev B - VIA FILLING SUBSET\n')
        f.write('; %d via holes to be filled with resin (IPC-4761 type VII,\n'
                '; filled and capped). These and ONLY these.\n' % len(hits))
        f.write('; They are the vias that sit inside an SMD pad, where an\n'
                '; open barrel under solder paste is a yield problem:\n')
        for x, y, d, name, net in hits:
            f.write(';   %-8s %-9s X%.4f Y%.4f  %.2f mm finished\n'
                    % (name, net, x, -y, d))
        f.write('; Every coordinate below also appears in qreg-PTH.drl, which\n'
                '; remains the drill programme. This file adds no holes.\n')
        f.write('FMAT,2\nMETRIC\n')
        f.write('T1C%.3f\n' % EXPECTED_DRILL)
        f.write('%\nG90\nG05\nT1\n')
        for lit in literals:
            f.write('%s\n' % lit)
        f.write('T0\nM30\n')
    print('wrote %s: %d holes, all %.2f mm, all present in qreg-PTH.drl'
          % (os.path.relpath(OUT, ROOT), len(hits), EXPECTED_DRILL))
    return 0


if __name__ == '__main__':
    sys.exit(main())
