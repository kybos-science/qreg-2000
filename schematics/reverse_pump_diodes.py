"""Turn the eight Dickson ladder diodes D6-D13 end for end, in place.

Each footprint rotates 180 degrees about its own pad-pair centre and its two
pads swap nets, so every pad LOCATION keeps the net its copper carries and
the cathode pad (1) lands on the +HV_RAW side of each stage. No track, via or
zone is touched and the zones are not refilled.

C23's Value field is set to the schematic's 100nF/100V in the same save.

Every target is matched exactly. The script exits 2 with "REFUSING:" and
leaves the board byte-identical if any diode is missing, is not a two-pad
SOD-123 centred on its pad pair, or does not carry the source-side net on
pad 1, or if C23 does not read 100nF/50V. A board whose cathodes already
face +HV_RAW is therefore refused.

Run with KiCad's bundled python:
    <kicad python> schematics/reverse_pump_diodes.py [--dry-run] [--inject-N]
then schematics/restore_qreg_pro.py (SaveBoard clobbers the netclasses), then
`just pcb-verify`.
"""
import hashlib
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, 'qreg.kicad_pcb')
FPID = 'Diode_SMD:D_SOD-123'

DRY = '--dry-run' in sys.argv
INJECT = next((a for a in sys.argv[1:] if a.startswith('--inject')), None)

# The ladder, source to output. Diode i sits between CHAIN[i] and CHAIN[i+1].
CHAIN = ['+3V3P'] + ['N_P%d' % i for i in range(1, 8)] + ['+HV_RAW']
DIODES = ['D%d' % n for n in range(6, 14)]

# ref -> (value the board carries, value the schematic carries)
VALUES = {'C23': ('100nF/50V', '100nF/100V')}

if INJECT == '--inject-1':       # a designator the board does not carry
    DIODES[3] = 'D99'
if INJECT == '--inject-2':       # a ladder node the board does not carry
    CHAIN[4] = 'N_NO_SUCH_NET'
if INJECT == '--inject-3':       # the ladder shifted by one stage
    CHAIN = CHAIN[1:] + ['N_P8']


def copper_digest(tracks, zones):
    """Hash every track, via and zone outline with its net and layer."""
    rows = []
    for t in tracks:
        via = t.GetClass() == 'PCB_VIA'
        rows.append((t.GetClass(), t.GetNetname(), t.GetLayerName(),
                     t.GetStart().x, t.GetStart().y, t.GetEnd().x,
                     t.GetEnd().y,
                     t.GetWidth(pcbnew.F_Cu) if via else t.GetWidth(),
                     t.GetDrillValue() if via else 0))
    for z in zones:
        o = z.Outline()
        pts = tuple((o.CVertex(i).x, o.CVertex(i).y)
                    for i in range(o.TotalVertices()))
        rows.append(('ZONE', z.GetNetname(), z.GetLayerSet().FmtHex(), pts))
    return hashlib.sha256(repr(sorted(rows)).encode()).hexdigest()


def pad_map(fp):
    """Pad location -> (net, size, shape), independent of pad number."""
    return dict(((p.GetPosition().x, p.GetPosition().y),
                 (p.GetNetname(), p.GetSize(pcbnew.F_Cu).x,
                  p.GetSize(pcbnew.F_Cu).y, p.GetShape(pcbnew.F_Cu)))
                for p in fp.Pads())


def main():
    bd = pcbnew.LoadBoard(BOARD)
    problems = []

    # Snapshots are taken before any mutation; proxies break after it.
    tracks = list(bd.GetTracks())
    fps = list(bd.GetFootprints())
    zones = list(bd.Zones())
    by_ref = dict((f.GetReference(), f) for f in fps)

    work = []
    for i, ref in enumerate(DIODES):
        src, dst = CHAIN[i], CHAIN[i + 1]
        fp = by_ref.get(ref)
        if fp is None:
            problems.append('%s is not on the board' % ref)
            continue
        if fp.GetFPIDAsString() != FPID:
            problems.append('%s is %s, not %s'
                            % (ref, fp.GetFPIDAsString(), FPID))
            continue
        pads = dict((p.GetNumber(), p) for p in fp.Pads())
        if sorted(pads) != ['1', '2'] or len(list(fp.Pads())) != 2:
            problems.append('%s has pads %s, expected exactly 1 and 2'
                            % (ref, sorted(pads)))
            continue
        k, a = pads['1'], pads['2']
        c = fp.GetPosition()
        if (k.GetPosition().x + a.GetPosition().x != 2 * c.x or
                k.GetPosition().y + a.GetPosition().y != 2 * c.y):
            problems.append('%s is not centred on its pad pair' % ref)
        if (k.GetSize(pcbnew.F_Cu) != a.GetSize(pcbnew.F_Cu) or
                k.GetShape(pcbnew.F_Cu) != a.GetShape(pcbnew.F_Cu) or
                k.GetLayerSet().FmtHex() != a.GetLayerSet().FmtHex()):
            problems.append('%s pads 1 and 2 are not the same land' % ref)
        if (k.GetNetname(), a.GetNetname()) != (src, dst):
            problems.append('%s carries pad 1 = %s, pad 2 = %s; expected the '
                            'cathode on %s and the anode on %s before the turn'
                            % (ref, k.GetNetname(), a.GetNetname(), src, dst))
        for name in (src, dst):
            if bd.FindNet(name) is None:
                problems.append('net %r is not on the board' % name)
        work.append((ref, fp, src, dst))

    for ref, (old, new) in sorted(VALUES.items()):
        fp = by_ref.get(ref)
        if fp is None:
            problems.append('%s is not on the board' % ref)
        elif fp.GetValue() != old:
            problems.append('%s reads %r, expected %r'
                            % (ref, fp.GetValue(), old))

    if problems:
        for p in problems:
            print('REFUSING:', p)
        return 2
    if DRY:
        print('dry run: all %d diodes matched' % len(work))
        return 0

    # ================= mutations start here ==============================
    copper_before = copper_digest(tracks, zones)
    for ref, fp, src, dst in work:
        lands = pad_map(fp)
        fields = [(f, f.GetPosition(), f.GetTextAngle())
                  for f in fp.GetFields()]
        fp.Rotate(fp.GetPosition(), pcbnew.EDA_ANGLE(180.0, pcbnew.DEGREES_T))
        for p in fp.Pads():
            p.SetNet(bd.FindNet(dst if p.GetNumber() == '1' else src))
        # The designator and the other fields stay where they are printed.
        for f, pos, ang in fields:
            f.SetPosition(pos)
            f.SetTextAngle(ang)
        if pad_map(fp) != lands:
            raise SystemExit('%s: a pad location changed net or shape; '
                             'board NOT saved' % ref)
    for ref, (old, new) in sorted(VALUES.items()):
        by_ref[ref].SetValue(new)
    if copper_digest(tracks, zones) != copper_before:
        raise SystemExit('track/via/zone digest changed; board NOT saved')

    pcbnew.SaveBoard(BOARD, bd)
    print('turned %s: cathode (pad 1) faces +HV_RAW; tracks, vias and zones '
          'untouched (sha256 %s)' % (', '.join(DIODES), copper_before[:16]))
    print('NOW RUN restore_qreg_pro.py - SaveBoard just clobbered the netclasses.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
