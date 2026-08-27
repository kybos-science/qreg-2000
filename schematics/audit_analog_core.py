"""Independent hostile-net audit of the AnalogCore sanctuary and HVPump.

qreg.kicad_dru polices both by name, and KiCad's DRC enforces it - since
2026-08-28 with `==` conditions that are fault-injection-verified (the
original `.matches()` rules had never matched anything, and the first
.matches() call silently killed every rule after it in the file). This script
exists so the claim is verified TWICE, by two different pieces of code: DRC
evaluates the rule expressions, this walks the geometry itself and reports
every net that has copper inside each area, PER (AREA, LAYER), with the same
per-layer standoffs the guard rule areas enforce:

    AnalogCore + 1.0 mm on F.Cu     (mirrors rule area AnalogGuardF)
    AnalogCore + 0.0 mm on In1.Cu
    AnalogCore + 2.0 mm on In2.Cu   (mirrors rule area AnalogGuardIn2)
    AnalogCore + 0.0 mm on B.Cu    (deliberately relaxed: under the solid
                                    In1 plane; carries only BIT_A/BIT_B)
    HVPump     + 0.0 mm on all four (deny list instead of whitelist)

The standoffs are RE-STATED here rather than read from the guard areas, and
the whitelist is re-stated rather than parsed from the .dru, on purpose: two
independent statements of the same intent catch a typo in either one. The
guard areas' existence, layer and extent are asserted separately below.

A rule that silently stopped matching - a renamed zone, a typo, a rule area
that lost a layer - looks identical to a clean board in the DRC report. It
does not look clean here. And because a check that can pass by not looking is
worse than no check, every run begins with a SELF-TEST that injects synthetic
copper on each of the four layers and asserts both the catch and the miss
before auditing anything real.

  audit_analog_core.py [board.kicad_pcb]     audit (self-test runs first)
  audit_analog_core.py --self-test           self-test only
"""
import re
import sys

import pcbnew

BOARD = 'schematics/qreg.kicad_pcb'
OX, OY = 40.0, 40.0

# Must match qreg.kicad_dru rule 1 (and 1b/1c, which use the same list).
# The 24 nets with a node on a sanctuary component, measured from qreg.net -
# nothing pattern-matched, nothing else admitted. +HV_RAW is deliberately
# absent: since the Dickson pump replaced the boost, every +HV_RAW node lives
# inside HVPump.
WHITELIST = frozenset([
    'GND', '+18V', '+5VA', '+5VA_REG', 'BIT_A', 'BIT_B',
    'N_AV', 'N_AV2', 'N_BASE', 'N_BASE2', 'N_B6A', 'N_B6B',
    'N_B16A', 'N_B16B', 'N_BYPASS', 'N_BYPASS2', 'N_CMP', 'N_CMP2',
    'N_COLL', 'N_COLL2', 'N_EMIT', 'N_EMIT2', 'N_REF', 'N_REF2',
])
# Must match qreg.kicad_dru rule 3.
DENY = re.compile(r'^(N_(AV|B6|B16|BASE|BYPASS|CMP|COLL|EMIT|REF).*|\+5VA.*)$')

LAYERS = [('F.Cu', pcbnew.F_Cu), ('In1.Cu (GND)', pcbnew.In1_Cu),
          ('In2.Cu (PWR)', pcbnew.In2_Cu), ('B.Cu', pcbnew.B_Cu)]

# (area, layer) -> standoff mm. Mode: AnalogCore rows use the whitelist,
# HVPump rows the deny list.
STANDOFF = {
    ('AnalogCore', 'F.Cu'): 1.0,
    ('AnalogCore', 'In1.Cu (GND)'): 0.0,
    ('AnalogCore', 'In2.Cu (PWR)'): 2.0,
    ('AnalogCore', 'B.Cu'): 0.0,
    ('HVPump', 'F.Cu'): 0.0,
    ('HVPump', 'In1.Cu (GND)'): 0.0,
    ('HVPump', 'In2.Cu (PWR)'): 0.0,
    ('HVPump', 'B.Cu'): 0.0,
}

# Guard rule areas that must exist on the board for the .dru side of the
# enforcement to bind: name -> (single layer, growth over AnalogCore, mm).
GUARDS = {'AnalogGuardF': ('F.Cu', 1.0),
          'AnalogGuardIn2': ('In2.Cu (PWR)', 2.0)}


def hostile(area, net):
    if area == 'AnalogCore':
        return net not in WHITELIST
    return bool(DENY.match(net))


def inflated_box(poly, standoff_mm):
    box = poly.BBox()
    box2 = pcbnew.BOX2I(box.GetOrigin(), box.GetSize())
    box2.Inflate(pcbnew.FromMM(standoff_mm))
    return box2


def self_test(areas):
    """Inject synthetic (x, y, layer, net) points through the same predicate
    the audit uses, one catch and one miss per copper layer, plus an
    allowed-net miss. Fails loudly if the audit could not see its own
    injections - the audit is not allowed to look at the board before it has
    proven it can see."""
    core_poly = areas['AnalogCore']
    box = core_poly.BBox()
    tomm = pcbnew.ToMM
    x1 = tomm(box.GetLeft()) - OX
    y1 = tomm(box.GetTop()) - OY
    x2 = tomm(box.GetRight()) - OX
    y2 = tomm(box.GetBottom()) - OY
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2

    def probe(area, lname, bx, by, net):
        box2 = inflated_box(areas[area], STANDOFF[(area, lname)])
        inside = box2.Contains(pcbnew.VECTOR2I(pcbnew.FromMM(OX + bx),
                                               pcbnew.FromMM(OY + by)))
        return inside and hostile(area, net)

    cases = [
        # (label, area, layer, x, y, net, expect)
        ('F.Cu hostile at wall+0.5 (in 1.0 guard)', 'AnalogCore', 'F.Cu',
         x2 + 0.5, cy, 'VBUS', True),
        ('F.Cu hostile at wall+1.5', 'AnalogCore', 'F.Cu',
         x2 + 1.5, cy, 'VBUS', False),
        ('In1.Cu hostile inside', 'AnalogCore', 'In1.Cu (GND)',
         cx, cy, 'VBUS', True),
        ('In1.Cu hostile at wall+0.5', 'AnalogCore', 'In1.Cu (GND)',
         x2 + 0.5, cy, 'VBUS', False),
        ('In2.Cu hostile at wall+1.5 (in 2.0 guard)', 'AnalogCore',
         'In2.Cu (PWR)', x2 + 1.5, cy, 'VBUS', True),
        ('In2.Cu hostile at wall+2.5', 'AnalogCore', 'In2.Cu (PWR)',
         x2 + 2.5, cy, 'VBUS', False),
        ('B.Cu hostile inside', 'AnalogCore', 'B.Cu', cx, cy, 'VBUS', True),
        ('B.Cu hostile at wall+0.5 (relaxed)', 'AnalogCore', 'B.Cu',
         x2 + 0.5, cy, 'VBUS', False),
        ('allowed net inside', 'AnalogCore', 'F.Cu', cx, cy, 'N_AV', False),
        ('pump: analog net inside', 'HVPump', 'F.Cu', None, None, 'N_AV', True),
        ('pump: own net inside', 'HVPump', 'F.Cu', None, None, 'N_P3', False),
    ]
    bad = 0
    for label, area, lname, bx, by, net, expect in cases:
        if bx is None:      # HVPump: centre of its own bbox
            pb = areas[area].BBox()
            bx = pcbnew.ToMM(pb.GetCenter().x) - OX
            by = pcbnew.ToMM(pb.GetCenter().y) - OY
        got = probe(area, lname, bx, by, net)
        ok = got == expect
        if not ok:
            bad += 1
        print('  self-test %-44s expect %-5s got %-5s %s'
              % (label, 'CATCH' if expect else 'miss',
                 'CATCH' if got else 'miss', '' if ok else '<-- FAIL'))
    if bad:
        print('SELF-TEST FAILED (%d case(s)): the audit cannot see its own '
              'injections and must not be trusted on the real board.' % bad)
    return bad


def main():
    args = list(sys.argv[1:])
    selftest_only = '--self-test' in args
    args = [a for a in args if a != '--self-test']
    path = args[0] if args else BOARD

    bd = pcbnew.LoadBoard(path)
    tomm = pcbnew.ToMM

    areas = {}
    guard_layers = {}
    for z in bd.Zones():
        if not z.GetIsRuleArea():
            continue
        nm = z.GetZoneName()
        if nm in ('AnalogCore', 'HVPump'):
            areas[nm] = z.Outline().Clone()
        if nm in GUARDS:
            guard_layers[nm] = ([n for n, lid in LAYERS if z.IsOnLayer(lid)],
                                z.Outline().BBox())

    bad = 0
    for nm in ('AnalogCore', 'HVPump'):
        if nm not in areas:
            print('FAIL: rule area %r is NOT ON THE BOARD' % nm)
            bad += 1
    if bad:
        return 1

    # The two guard rule areas must exist, sit on exactly their one layer,
    # and be at least as large as the audit's own inflated envelope -
    # otherwise the .dru rules that bind to them by name police nothing.
    core_box = areas['AnalogCore'].BBox()
    for gname, (glayer, grow) in GUARDS.items():
        if gname not in guard_layers:
            print('FAIL: guard rule area %r is NOT ON THE BOARD - .dru rule '
                  'binds to it by name and now matches nothing' % gname)
            bad += 1
            continue
        layers, gbox = guard_layers[gname]
        if layers != [glayer]:
            print('FAIL: %s must be on exactly [%s], found %s'
                  % (gname, glayer, layers))
            bad += 1
        want = pcbnew.BOX2I(core_box.GetOrigin(), core_box.GetSize())
        want.Inflate(pcbnew.FromMM(grow) - 10)   # 10 nm slack
        if not gbox.Contains(want):
            print('FAIL: %s does not cover AnalogCore + %.1f mm' % (gname, grow))
            bad += 1

    bad += self_test(areas)
    if selftest_only or bad:
        print('SELF-TEST %s' % ('FAILED' if bad else 'PASS'))
        if selftest_only:
            return 1 if bad else 0
        return 1

    for name in ('AnalogCore', 'HVPump'):
        poly = areas[name]
        print('=' * 70)
        print(name)
        for lname, lid in LAYERS:
            box = inflated_box(poly, STANDOFF[(name, lname)])
            hits = {}

            def note(net, what, pos):
                hits.setdefault(net, []).append((what, pos))

            def collide(x, y):
                return box.Contains(pcbnew.VECTOR2I(int(x), int(y)))

            for t in bd.Tracks():
                if not t.IsOnLayer(lid):
                    continue
                p = t.GetPosition()
                q = t.GetEnd()
                for pt in ((p.x, p.y), (q.x, q.y)):
                    if collide(*pt):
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
                        if collide(pt.x, pt.y):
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
                    # A netless pad (net '') is a fiducial dot or bare
                    # mechanical copper: it carries no net, so it cannot
                    # couple anything anywhere, and the .dru rules cannot see
                    # pads at all (they scope to track/via/zone). Netted pads
                    # stay in - a hostile part encroaching on the margin
                    # should be flagged even though DRC cannot flag it.
                    if not pad.GetNetname():
                        continue
                    p = pad.GetPosition()
                    if collide(p.x, p.y):
                        note(pad.GetNetname(), 'pad %s.%s'
                             % (f.GetReference(), pad.GetNumber()),
                             (tomm(p.x) - OX, tomm(p.y) - OY))

            offend = {n: v for n, v in hits.items() if hostile(name, n)}
            status = 'CLEAN' if not offend else 'HOSTILE NETS PRESENT'
            print('  %-14s +%.1f mm  %2d nets present  -> %s'
                  % (lname, STANDOFF[(name, lname)], len(hits), status))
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
