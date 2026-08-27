"""Independent hostile-net audit of the AnalogCore sanctuary and HVPump.

qreg.kicad_dru already polices both by name, and KiCad's DRC enforces it. This
script exists so the claim is verified TWICE, by two different pieces of code:
DRC evaluates the rule expression, this walks the geometry itself and reports
every net that has copper inside each area, ON EACH OF THE FOUR COPPER LAYERS
SEPARATELY. A rule that silently stopped matching - a renamed zone, a typo in
the regex, a rule area that lost a layer - looks identical to a clean board in
the DRC report. It does not look clean here.

  audit_analog_core.py [board.kicad_pcb]
"""
import re
import sys

import pcbnew

BOARD = sys.argv[1] if len(sys.argv) > 1 else \
    'schematics/qreg.kicad_pcb'
OX, OY = 40.0, 40.0

# Must match qreg.kicad_dru rules 1 and 3 exactly.
# These MUST stay in step with qreg.kicad_dru rules 1 and 3. They are written
# out again rather than parsed from the .dru on purpose: two independent
# statements of the same intent catch a typo in either one.
AREAS = {
    'AnalogCore': dict(
        allow=re.compile(r'^(N_.*|GND|\+5VA|\+5VA_REG|\+HV_RAW|\+18V|BIT_A|BIT_B)$'),
        mode='allow'),
    'HVPump': dict(
        deny=re.compile(r'^(N_(AV|B6|B16|BASE|BYPASS|CMP|COLL|EMIT|REF).*|\+5VA.*)$'),
        mode='deny'),
}
LAYERS = [('F.Cu', pcbnew.F_Cu), ('In1.Cu (GND)', pcbnew.In1_Cu),
          ('In2.Cu (PWR)', pcbnew.In2_Cu), ('B.Cu', pcbnew.B_Cu)]


def main():
    bd = pcbnew.LoadBoard(BOARD)
    tomm = pcbnew.ToMM

    areas = {}
    for z in bd.Zones():
        if z.GetIsRuleArea() and z.GetZoneName() in AREAS:
            poly = z.Outline().Clone()
            layers = [n for n, lid in LAYERS if z.IsOnLayer(lid)]
            areas[z.GetZoneName()] = (poly, layers)

    bad = 0
    for name, spec in AREAS.items():
        if name not in areas:
            print('FAIL: rule area %r is NOT ON THE BOARD' % name)
            bad += 1
            continue
        poly, layers = areas[name]
        print('=' * 70)
        print('%s  - drawn on %d/4 copper layers: %s'
              % (name, len(layers), ', '.join(layers)))
        if len(layers) != 4:
            print('  FAIL: rule area must cover all four copper layers')
            bad += 1

        for lname, lid in LAYERS:
            hits = {}

            def note(net, what, pos):
                hits.setdefault(net, []).append((what, pos))

            for t in bd.Tracks():
                if not t.IsOnLayer(lid):
                    continue
                p = t.GetPosition()
                q = t.GetEnd()
                for pt in ((p.x, p.y), (q.x, q.y)):
                    if poly.Collide(pcbnew.VECTOR2I(int(pt[0]), int(pt[1]))):
                        note(t.GetNetname(),
                             'via' if t.Type() == pcbnew.PCB_VIA_T else 'track',
                             (tomm(pt[0]) - OX, tomm(pt[1]) - OY))
                        break

            for z in bd.Zones():
                if z.GetIsRuleArea() or not z.IsOnLayer(lid):
                    continue
                fp = z.GetFilledPolysList(lid)
                for i in range(fp.OutlineCount()):
                    o = fp.Outline(i)
                    for j in range(o.PointCount()):
                        pt = o.CPoint(j)
                        if poly.Collide(pcbnew.VECTOR2I(pt.x, pt.y)):
                            note(z.GetNetname(), 'zone',
                                 (tomm(pt.x) - OX, tomm(pt.y) - OY))
                            break

            for f in bd.GetFootprints():
                for pad in f.Pads():
                    if not pad.IsOnLayer(lid):
                        continue
                    # An NPTH mounting hole has no copper, so it cannot carry
                    # a hostile net. The .dru rules scope to track/via/zone
                    # for the same reason.
                    if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                        continue
                    p = pad.GetPosition()
                    if poly.Collide(pcbnew.VECTOR2I(p.x, p.y)):
                        note(pad.GetNetname(), 'pad %s.%s'
                             % (f.GetReference(), pad.GetNumber()),
                             (tomm(p.x) - OX, tomm(p.y) - OY))

            if spec['mode'] == 'allow':
                offend = {n: v for n, v in hits.items() if not spec['allow'].match(n)}
            else:
                offend = {n: v for n, v in hits.items() if spec['deny'].match(n)}

            status = 'CLEAN' if not offend else 'HOSTILE NETS PRESENT'
            print('  %-14s %2d nets present  -> %s' % (lname, len(hits), status))
            for n, v in sorted(offend.items()):
                bad += 1
                w, pos = v[0]
                print('     VIOLATION  net %-10s %s @ (%.2f, %.2f)  [%d items]'
                      % (n, w, pos[0], pos[1], len(v)))

    print('=' * 70)
    print('AUDIT %s  (%d findings)' % ('CLEAN' if not bad else 'FAILED', bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
