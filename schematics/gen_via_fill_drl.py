"""Write production/gerbers/qreg-ViaFilling.drl - the subset of vias to resin-fill.

Run with KiCad's bundled python (needs pcbnew):
    <kicad python> schematics/gen_via_fill_drl.py

Eurocircuits open the solder mask over every hole regardless of the board's
tenting setting, so the board's `(tenting (front yes) (back yes))` is
discarded. For a via inside an SMD pad that leaves an open barrel under solder
paste at reflow, which resin fill (IPC-4761 type VII, filled and capped) closes.
Eurocircuits take the subset to fill as a separate file, named Via Filling.

Their resin fill envelope: TOOLSIZE 0.20-0.60 mm, ENDSIZE 0.10-0.50 mm,
material 1.00-2.40 mm, outer start copper >= 12 um, through-hole PTH vias only.
This board is 0.40/0.30 mm, 1.55 mm material, 18 um foil, all vias through
F.Cu -> B.Cu with pads on both faces. Price is not assumed anywhere: see
question Q4 in production/ORDER-REMARKS.md.

Format is Excellon 2, metric, decimal, absolute origin, Y negated - the same
frame as qreg-PTH.drl, which it must overlay exactly. Every hole named here is
asserted to exist in qreg-PTH.drl at the same coordinate; the script exits 2
rather than write a fill file naming a hole the fab will not drill.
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

    # Compares against the drill file the fab will use, not against the board:
    # two artefacts derived from one board can agree while both are wrong.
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
            # Emits the PTH programme's own coordinate string character for
            # character: a CAM system compares the two literally, so files that
            # round differently describe different holes.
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
