#!/usr/bin/env python3
"""Fault injection for the design-test suite. THIS is the deliverable.

    inject_design_tests.py [--list]

Every row below corrupts a COPY of qreg.net (the real one is never touched),
re-runs one test against it, and requires a NAMED assertion to go red. Not
"the test fails" - the specific assertion, by ID. A corruption that turns the
wrong assertion red is a failure here, for the same reason `just pcb-verify`
asserts the SHAPE of its 15 DRC exceptions and never the count: otherwise a
new fault can hide inside an old allowance.

Two rows deliberately require the suite to stay GREEN. An injection table made
only of red rows proves the assertions are tight; it does not prove they are
about the design. The diode-card swap is the important one - it is the direct
answer to "is the pump test measuring the board or the model?".

WHY THIS FILE IS THE DELIVERABLE AND THE TESTS ARE NOT. This repo's failure
log is four deep in checks that passed by not looking: a .dru rule that matched
nothing for months, a floorplan audit that returned 0 unconditionally AND was
read through an inverted grep, an enclosure gate that passed on a part with no
interior, and a fitcheck clearing new furniture against bare laminate. The
scoping study for this suite proposed its own injection table and one of its
rows was wrong - `C2` 10 uF -> 100 nF was said to fail a 2 MHz assertion and
in fact still measured 84.7 dB against a 70 dB floor. It went green. That row
had never been run. Every row here has.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import dt_lib                                             # noqa: E402
import sim_5va, sim_pump, test_thresholds                 # noqa: E402


# --------------------------------------------------------------------------
# Netlist surgery, on a copy
# --------------------------------------------------------------------------
def _comp_block(text, ref):
    m = re.search(r'\(comp\s*\(ref "%s"\)' % re.escape(ref), text)
    if not m:
        raise SystemExit(f'injection error: no component {ref}')
    depth = 0
    for j in range(m.start(), len(text)):
        if text[j] == '(':
            depth += 1
        elif text[j] == ')':
            depth -= 1
            if depth == 0:
                return m.start(), j + 1
    raise SystemExit(f'injection error: unterminated block for {ref}')


def set_value(ref, new):
    def f(text):
        a, b = _comp_block(text, ref)
        blk = text[a:b]
        out = re.sub(r'\(value "[^"]*"\)', f'(value "{new}")', blk, count=1)
        if out == blk:
            raise SystemExit(f'injection error: {ref} value not replaced')
        return text[:a] + out + text[b:]
    return f


def delete_comp(ref):
    def f(text):
        a, b = _comp_block(text, ref)
        text = text[:a] + text[b:]
        out = re.sub(r'\t*\(node\s*\(ref "%s"\)(?:[^()]|\([^()]*\))*\)\n'
                     % re.escape(ref), '', text)
        if out == text:
            raise SystemExit(f'injection error: {ref} nodes not removed')
        return out
    return f


def move_pin(ref, pin, to_net):
    """Move one pin onto a different net - how a rail change actually looks."""
    def f(text):
        pat = (r'\t*\(node\s*\(ref "%s"\)\s*\(pin "%s"\)'
               r'(?:[^()]|\([^()]*\))*\)\n' % (re.escape(ref), re.escape(pin)))
        m = re.search(pat, text)
        if not m:
            raise SystemExit(f'injection error: no node {ref}.{pin}')
        node = m.group(0)
        text = text[:m.start()] + text[m.end():]
        t = re.search(r'\(net\n\s*\(code "\d+"\)\s*\(name "%s"\)'
                      % re.escape(to_net), text)
        if not t:
            raise SystemExit(f'injection error: no net {to_net}')
        return text[:t.end()] + '\n' + node.rstrip('\n') + text[t.end():]
    return f


def swap_pins(ref):
    """Turn a two-pin part end for end: each pin lands on the other's net."""
    def f(text):
        pat = (r'(\(node\s*\(ref "%s"\)\s*)(\(pin "[^"]+"\)\s*'
               r'(?:\(pinfunction "[^"]*"\)\s*)?)' % re.escape(ref))
        ms = list(re.finditer(pat, text))
        if len(ms) != 2:
            raise SystemExit(f'injection error: {ref} has {len(ms)} nodes, '
                             f'expected 2')
        a, b = ms
        return (text[:a.start(2)] + b.group(2) + text[a.end(2):b.start(2)]
                + a.group(2) + text[b.end(2):])
    return f


def chain(*fs):
    def f(text):
        for g in fs:
            text = g(text)
        return text
    return f


def corrupt_datasheet(name):
    """Not a netlist edit: hide a PDF, so a constant loses its citation."""
    def f(text):
        return text
    f.hide_pdf = name
    return f


# --------------------------------------------------------------------------
# The table
# --------------------------------------------------------------------------
RED, GREEN = 'RED', 'GREEN'
ROWS = [
    # (label, module, mutator, expectation)
    # --- the protection network -------------------------------------------
    ('Q5 -> DMG1024UV (the rev-B defect, 0.9 Ohm)', test_thresholds,
     set_value('Q5', 'DMG1024UV'), {'THR-Q5-TRIP-CHG', 'THR-Q5-TRIP-DIS'}),
    ('Q5 -> an MPN the R_DS(on) table does not know', test_thresholds,
     set_value('Q5', 'DMN2075U'), {'THR-Q5-PS1', 'THR-Q5-TRIP-CHG'}),
    ('Q5 -> a "better" 6 mOhm pair (looks like an upgrade)', test_thresholds,
     set_value('Q5', 'INJECTION-ONLY-6mOhm'), {'THR-Q5-PS1-MARGIN'}),
    ('R53 470 -> 100 (the VM divider "optimised out")', test_thresholds,
     set_value('R53', '100'), {'THR-R53'}),
    ('U9 -> S-8240ACS (V_DIOV 0.200 V)', test_thresholds,
     set_value('U9', 'S-8240ACS'), {'THR-U9-VARIANT'}),
    # --- the reversed cell ------------------------------------------------
    ('R52 1k -> 330 (ABLIC\'s own typical)', test_thresholds,
     set_value('R52', '330'), {'THR-R52-FAULT', 'THR-R52-C29'}),
    ('R52 1k -> 4.7k ("safer", outside ABLIC\'s range)', test_thresholds,
     set_value('R52', '4.7k'), {'THR-R52-RANGE'}),
    ('D14 deleted', test_thresholds,
     delete_comp('D14'), {'THR-D14-PRESENT'}),
    ('D14 PMEG2010AEH -> 1N4148W (same land, same net)', test_thresholds,
     set_value('D14', '1N4148W'), {'THR-D14-PART'}),
    # --- the eFuse --------------------------------------------------------
    ('R64 1.78k -> 4.42k (throttles a BLE burst)', test_thresholds,
     set_value('R64', '4.42k'), {'THR-EFUSE-ILIM-MIN'}),
    ('R64 1.78k -> 487 (input leaves PS1)', test_thresholds,
     set_value('R64', '487'), {'THR-EFUSE-PS1'}),
    ('R64 1.78k -> 1.5k (off TI\'s tabulated points)', test_thresholds,
     set_value('R64', '1.5k'), {'THR-EFUSE-RILM-TABULATED'}),
    ('R65/R67 EN divider swapped', test_thresholds,
     chain(set_value('R65', '43.2k'), set_value('R67', '100k')),
     {'THR-EN-ABSMAX'}),
    # --- the derived budget: the whole point of deriving it ----------------
    ('R54 3.0k -> 1.2k (pips brighter; NOTHING else sees this)',
     test_thresholds, set_value('R54', '1.2k'), {'THR-EFUSE-ILIM-MIN'}),
    ('R43 4.02k -> 2.0k (charge current up)', test_thresholds,
     set_value('R43', '2.0k'), {'THR-CHG-IREG', 'THR-EFUSE-ILIM-MIN'}),
    # --- the JEITA window --------------------------------------------------
    ('RT1 10k_B3380 -> 100k_B3380', test_thresholds,
     set_value('RT1', '100k_B3380'), {'THR-JEITA-COLD'}),
    ('RT1 -> "10k" (beta no longer declared)', test_thresholds,
     set_value('RT1', '10k'), {'THR-JEITA-NTC'}),
    ('R59 150k -> 15k (window ceases to exist)', test_thresholds,
     set_value('R59', '15k'), {'THR-JEITA-COLD', 'THR-JEITA-HOT'}),
    # --- the logic rail ----------------------------------------------------
    ('R13 pull-up moved +3V3 -> +5VA (5 V on GPIO12)', test_thresholds,
     move_pin('R13', '1', '+5VA'), {'THR-LOGIC-BIT_A'}),
    ('U2 V+ moved +5VA -> +3V3', test_thresholds,
     move_pin('U2', '8', '+3V3'), {'THR-LOGIC-U2-RAIL'}),
    # --- cite the document, not the number ---------------------------------
    ('the S-8240A datasheet removed from docs/datasheets/', test_thresholds,
     corrupt_datasheet('S-8240A_ABLIC_Rev3.3_00.pdf'),
     {'THR-Q5-PS1', 'THR-VCU-VREG', 'THR-R52-FAULT'}),
    # --- the filter --------------------------------------------------------
    ('C2 10uF -> 100nF (the scoped row that used to go green)', sim_5va,
     set_value('C2', '100nF'), {'FLT-648K'}),
    ('C24 deleted', sim_5va, delete_comp('C24'), {'FLT-2M'}),
    ('R66 47 -> 1R', sim_5va, set_value('R66', '1'), {'FLT-2M'}),
    ('FB1 -> a 0 Ohm link', sim_5va,
     set_value('FB1', 'FB_0R@100MHz'), {'FLT-FB1-PART'}),
    # --- the pump ----------------------------------------------------------
    ('C42 moved to the wrong clock phase', sim_pump,
     move_pin('C42', '1', 'PUMP_B'), {'PUMP-PHASE', 'PUMP-LADDER'}),
    ('C42 68pF -> 680pF (one flying cap only)', sim_pump,
     set_value('C42', '680pF'), {'PUMP-CFLY-EQUAL', 'PUMP-LADDER'}),
    ('one Dickson stage removed (D9 deleted)', sim_pump,
     delete_comp('D9'), {'PUMP-TOPOLOGY'}),
    # --- and two that MUST STAY GREEN --------------------------------------
    ('D10 turned end for end (one ladder diode backwards)', sim_pump,
     swap_pins('D10'), {'PUMP-POLARITY', 'PUMP-RAIL-SIGN'}),
    ('D6-D13 all turned end for end (cathodes facing the source)', sim_pump,
     chain(*[swap_pins('D%d' % n) for n in range(6, 14)]),
     {'PUMP-POLARITY', 'PUMP-RAIL-SIGN'}),
    ('C14 100nF -> 220nF (a legitimate bypass change)', sim_5va,
     set_value('C14', '220nF'), GREEN),
    ('the 1N4148 model card swapped to another published one', sim_pump,
     None, GREEN),
]


def _setseed_guard(sources=None):
    """The meta-injection this repo's history most demands, kept alive even
    though the seeded-stimulus test was cut.

    VERIFIED 2026-08-29 by experiment: an ngspice deck using trrandom with no
    `setseed` produces DIFFERENT output on two runs of the identical file;
    with `setseed 12345` the two runs are byte-identical. ngspice's default
    seed is not fixed, so a deck without setseed still runs, still prints
    numbers, and is silently non-deterministic. Nothing in the suite uses
    trrandom today - this guard exists so that if anyone ever adds one it
    cannot be silently non-deterministic, and the probe below proves the
    guard fires rather than trusting that it would.
    """
    if sources is None:
        sources = {}
        for fn in ('sim_5va.py', 'sim_pump.py', 'test_thresholds.py',
                   'dt_lib.py', 'inject_design_tests.py'):
            sources[fn] = open(os.path.join(HERE, fn)).read()
    bad = []
    for fn, src in sources.items():
        body = src.split('"""', 2)[-1]        # ignore the module docstring
        if 'trrandom' in body and 'setseed' not in body:
            bad.append(fn)
    return sorted(bad)


def run_one(module, mutator, netlist_src, workdir):
    """Run one test module against a corrupted netlist; return its red IDs."""
    hide = getattr(mutator, 'hide_pdf', None) if mutator else None
    target = os.path.join(workdir, 'qreg.net')
    text = open(netlist_src).read()
    if mutator and not hide:
        text = mutator(text)
    open(target, 'w').write(text)
    dt_lib.Datasheet.forget_all()
    stash = None
    if hide:
        real = os.path.join(dt_lib.DATASHEETS, hide)
        stash = os.path.join(workdir, hide)
        shutil.move(real, stash)
    try:
        suite = module.main(['x', target])
        return suite.red_ids(), suite
    finally:
        if stash:
            shutil.move(stash, os.path.join(dt_lib.DATASHEETS, hide))


def main():
    if '--list' in sys.argv:
        for i, (label, mod, _, exp) in enumerate(ROWS, 1):
            want = 'must stay GREEN' if exp is GREEN else ', '.join(sorted(exp))
            print(f'{i:2d}. [{mod.__name__:<16}] {label}\n    -> {want}')
        return 0

    src = os.path.join(HERE, 'qreg.net')
    baseline = {}
    print('== baseline: every test must be GREEN on the real netlist ==')
    fails = 0
    with tempfile.TemporaryDirectory() as wd:
        for mod in (test_thresholds, sim_5va, sim_pump):
            red, suite = run_one(mod, None, src, wd)
            baseline[mod.__name__] = red
            ok = not red
            print(f'  {"PASS" if ok else "FAIL"}  {mod.__name__:<16} '
                  f'{len(suite.results)} assertions, '
                  f'{len(red) or "no"} red{" " + str(sorted(red)) if red else ""}')
            if not ok:
                fails += 1
        if fails:
            print('\nBaseline is not green. Injection results would be '
                  'meaningless; stopping.')
            return 1

        print('\n== the setseed guard ==')
        bad = _setseed_guard()
        print(f'  {"PASS" if not bad else "FAIL"}  DT-SETSEED           '
              f'no deck uses trrandom without setseed'
              f'{"" if not bad else " - offenders: %s" % bad}')
        fails += bool(bad)
        # ...and prove the guard can fire, rather than trusting that it would.
        fired = _setseed_guard({
            'probe-no-setseed.py': 'Vn n 0 trrandom(2 1u 0 1m)\n'})
        quiet = _setseed_guard({
            'probe-with-setseed.py': 'setseed 12345\nVn n 0 trrandom(2 1u 0 1m)\n'})
        ok = bool(fired) and not quiet
        print(f'  {"PASS" if ok else "FAIL"}  DT-SETSEED-INJECT    '
              f'the guard fires on a trrandom deck with no setseed, and does '
              f'not fire when setseed is present')
        fails += not ok

        print(f'\n== {len(ROWS)} injections ==')
        for i, (label, mod, mut, exp) in enumerate(ROWS, 1):
            if mut is None and exp is GREEN:
                ok, detail = _diode_card_row(src, wd)
            else:
                try:
                    red, _ = run_one(mod, mut, src, wd)
                except SystemExit as e:
                    ok, detail, red = False, f'injection failed: {e}', set()
                else:
                    if exp is GREEN:
                        ok = not red
                        detail = ('stayed green' if ok else
                                  f'went red on {sorted(red)}')
                    else:
                        ok = exp <= red
                        detail = (f'red: {sorted(red)}' if ok else
                                  f'expected {sorted(exp)} red, got {sorted(red)}')
            print(f'  {"PASS" if ok else "FAIL"}  {i:2d}. {label}\n'
                  f'          [{mod.__name__}] {detail}')
            fails += not ok

    print(f'\n{len(ROWS)} injections + 2 meta: '
          f'{"ALL ROWS BEHAVED AS DECLARED" if not fails else "%d FAILED" % fails}')
    return 1 if fails else 0


def _diode_card_row(src, wd):
    """Swap the pump deck's nominal diode model to another published card and
    require the suite to stay green. If an assertion moves, it was measuring
    the model."""
    was = sim_pump.NOMINAL_CARD
    try:
        for card in sim_pump.DIODE_CARDS:
            sim_pump.NOMINAL_CARD = card
            red, _ = run_one(sim_pump, None, src, wd)
            if red:
                return False, f'{card} turned {sorted(red)} red'
        return True, ('green on all %d cards - the assertions are about the '
                      'design, not the model' % len(sim_pump.DIODE_CARDS))
    finally:
        sim_pump.NOMINAL_CARD = was


if __name__ == '__main__':
    sys.exit(main())
