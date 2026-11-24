#!/usr/bin/env python3
"""Transient test of the 7-stage Dickson HV pump, in ngspice.

    sim_pump.py [netlist.net]

WHY THIS TEST LOOKS NOTHING LIKE THE ONE THAT WAS SCOPED
--------------------------------------------------------
docs/DESIGN-TESTS.md proposed asserting the loaded rail at 18.0-21.0 V. That
assertion cannot be built, and the reason is measured rather than argued:

    four published 1N4148 model cards, one identical deck, settled:
        ngspice default D()          27.4 V
        Philips/NXP-style  (CJO 7.0p) 22.5 V
        Fairchild/onsemi   (CJO 4.0p) 25.9 V
        Vishay-style       (CJO 0.9p) 28.0 V

A 24 % spread against a +-8 % band. The scope's claim that "the 1N4148 model
is public-domain and identical across every SPICE distribution" is false, and
this circuit is the worst place for it to be false: the flying caps are 68 pF
and the diodes' own junction capacitance ranges over 0.9-7 pF across those
cards, so 1-10 % of the charge is lost per stage and compounded seven times.
The part fitted is 1N4148W in SOD-123, whose junction capacitance is not the
DO-35 part's, and none of those cards is for it.

So an absolute rail voltage here is a measurement OF THE MODEL. What this test
asserts instead is what the model spread cannot swamp - measured, not assumed:

  1. LADDER UNIFORMITY. Every interior stage adds the same voltage, because
     every stage is the same circuit. Measured across all four cards the
     interior steps are uniform to <= 10 %, while a wrong clock phase, a
     reversed diode, a flying cap tied to the wrong node or a 10x cap error
     all break uniformity by 20 % or more. This is a genuine, model-
     independent topology test, and it is the one thing here that arithmetic
     on the netlist cannot do.
  2. OUTPUT IMPEDANCE against the closed form N/(f*C_fly), both sides derived
     from the netlist. Two independent statements of one intent.
  3. THE SHRINK TRICK'S OWN VALIDITY - see below.

NO ZENER MODEL IS USED. The load is a plain resistor, so the only model in the
deck is the diode, and the diode's spread is exactly what the assertions are
required to survive. The 9.75 V zener node in the original scope came from a
fabricated model and must not be quoted; nothing here depends on it.

THE SHRINK TRICK, AND ITS ACTUAL SELF-CHECK
-------------------------------------------
Settling the real 9.4 uF of smoothing against a ~150 kOhm source impedance is
tau ~ 1.4 s, about 37 minutes of wall time. Shrinking the smoothing capacitors
finds the same DC answer in ~1 s. That is sound HERE, and the condition under
which it silently is not is worth stating: shrinking enlarges the ripple, and a
NONLINEAR load rectifies ripple, so the mean current at a given mean voltage
moves (Jensen). Measured on this circuit at three smoothing values the answer
converges - 26.32 V at 100 pF, 25.89 V at 1 nF, 25.80 V at 10 nF - so 1 nF
costs about +0.4 %. It would NOT be sound with a curved load, with any feedback
loop, or if the question were "does the pump start", which the small-cap run
cannot answer at all.

REVIEW: the original scope claimed run 2 checks run 1 - "if the primed values
were wrong, the node drifts instead of holding". Do the arithmetic: over a
500 us window against tau = 1.9 s a priming error drifts by only 2.6e-4 of
itself, so it takes a 3.8 V error to break a 1 mV ripple assertion. That check
cannot see a 1 V mistake. It is replaced here by running the DC solve at TWO
shrink factors and asserting they agree, which measures the one error the
technique can actually introduce.
"""
import itertools
import os
import re
import subprocess
import sys
import tempfile

from dt_lib import Missing, Netlist, Suite, die

NGSPICE, NGSPICE_PIN = 'ngspice', '47'
F_CLK = 648.15e3            # RC_FAST_CLK / 27, gen_qreg_sch.py
V_DRIVE_NET = '+3V3P'       # the ladder's own source rail
V_OUT_NET = '+HV_RAW'       # the ladder's output
V_DRIVE = 3.3

# Four published 1N4148 cards. The point is the SPREAD BETWEEN THEM, not the
# authority of any one: this test asserts only what holds across all four, and
# none of them is claimed to be correct for the 1N4148W actually fitted.
DIODE_CARDS = {
    'ngspice-default': 'D()',
    'nxp-style': 'D(IS=4.352n RS=0.6458 N=1.906 BV=110 CJO=7.048p VJ=0.869 M=0.03 TT=3.48n)',
    'onsemi-style': 'D(IS=2.52n RS=0.568 N=1.752 CJO=4p M=0.4 TT=20n BV=100)',
    'vishay-style': 'D(IS=5.84n N=1.94 RS=0.7017 CJO=0.9p M=0.5 VJ=0.75 TT=11.54n BV=100)',
}
NOMINAL_CARD = 'onsemi-style'
R_TEST_LOAD = 620e3         # a plain resistor: no zener model anywhere


def ladder(nl):
    """Walk the Dickson chain out of the netlist, source to output.

    Returns (nodes, diodes, caps, phases, ends), where ends[i] is the
    (anode net, cathode net) of diodes[i], read from the K and A pin
    functions and never from pin numbers. The walk follows connectivity
    only, so a ladder with a diode facing the wrong way is still walked,
    and the deck models it as wired. Fails rather than guessing if the
    chain is not a clean alternating ladder - a deck that quietly models a
    different circuit than the board is the whole failure this suite exists
    to prevent."""
    polar = [r for r in nl.values if r.startswith('D') and nl.has_fn(r, 'K', 'A')]
    nodes, diodes, ends = [V_DRIVE_NET], [], []
    seen = set()
    while nodes[-1] != V_OUT_NET:
        here = nodes[-1]
        cand = [d for d in polar if d not in seen and here in
                (nl.net_of_fn(d, 'A'), nl.net_of_fn(d, 'K'))]
        if len(cand) != 1:
            raise Missing(f'{here} leads on through {cand or "no"} diode(s); '
                          f'the Dickson ladder is not a simple chain here')
        d = cand[0]
        seen.add(d)
        a, k = nl.net_of_fn(d, 'A'), nl.net_of_fn(d, 'K')
        diodes.append(d)
        ends.append((a, k))
        nodes.append(k if a == here else a)
        if len(nodes) > 32:
            raise Missing('ladder walk did not terminate at ' + V_OUT_NET)
    inner = nodes[1:-1]                       # the pumped nodes N_P1..N_Pn
    caps, phases = [], []
    for n in inner:
        c = [r for r in nl.refs_on(n) if r.startswith('C')]
        if len(c) != 1:
            raise Missing(f'{n} carries {c} - expected exactly one flying cap')
        caps.append(c[0])
        far = [x for x in (nl.net_of(c[0], 1), nl.net_of(c[0], 2)) if x != n]
        if len(far) != 1:
            raise Missing(f'{c[0]} has both plates on {n}')
        phases.append(far[0])
    if len(set(phases)) != 2:
        raise Missing(f'flying caps drive {sorted(set(phases))}; a two-phase '
                      f'Dickson needs exactly two clock nets')
    return nodes, diodes, caps, phases, ends


def deck(nl, lad, card, rload, csmooth):
    nodes, diodes, caps, phases, ends = lad
    ph = sorted(set(phases))
    half = 0.5 / F_CLK
    L = ['* Dickson pump, ladder walked out of qreg.net',
         f'.model DX {DIODE_CARDS[card]}',
         f'Vcc src 0 {V_DRIVE}',
         f'V{ph[0]} ckA 0 PULSE(0 {V_DRIVE} 0 5n 5n {half:g} {2*half:g})',
         f'V{ph[1]} ckB 0 PULSE({V_DRIVE} 0 0 5n 5n {half:g} {2*half:g})']
    name = {nodes[0]: 'src', nodes[-1]: 'hv'}
    for i, n in enumerate(nodes[1:-1], 1):
        name[n] = f'n{i}'
    # ngspice D cards read "Dname anode cathode model".
    for d, (a, k) in zip(diodes, ends):
        L.append(f'{d} {name[a]} {name[k]} DX')
    for c, n, p in zip(caps, nodes[1:-1], phases):
        L.append(f'{c} {name[n]} {"ckA" if p == ph[0] else "ckB"} {nl.farads(c):g}')
    L.append(f'Cs hv 0 {csmooth:g}')
    L.append(f'Rl hv 0 {rload:g}')
    tstop = max(1.2e-3, 12.0 * 150e3 * csmooth)
    L += ['.control', f'tran 20n {tstop:g} uic']
    for i, n in enumerate(nodes[1:], 1):
        L.append(f'meas tran v{i} AVG v({name[n]}) from={tstop*0.7:g} to={tstop:g}')
    L += [f'print {" ".join("v%d" % i for i in range(1, len(nodes)))}',
          '.endc', '.end']
    return '\n'.join(L) + '\n'


def run(text, n):
    with tempfile.NamedTemporaryFile('w', suffix='.cir', delete=False) as fh:
        fh.write(text)
        p = fh.name
    try:
        out = subprocess.run([NGSPICE, '-b', p], capture_output=True,
                             text=True, timeout=900).stdout
    finally:
        os.unlink(p)
    vals = {}
    for m in re.finditer(r'^v(\d+)\s*=\s*(-?[\d.eE+-]+)', out, re.M):
        vals[int(m.group(1))] = float(m.group(2))
    missing = set(range(1, n + 1)) - set(vals)
    if missing:
        raise Missing(f'ngspice produced no value for node(s) {sorted(missing)} '
                      f'- a missing .meas is a failure, not an absent value')
    return [vals[i] for i in range(1, n + 1)]


def main(argv):
    nl = Netlist(argv[1]) if len(argv) > 1 else Netlist()
    s = Suite('sim_pump')
    ver = subprocess.run([NGSPICE, '--version'], capture_output=True, text=True)
    if f'ngspice-{NGSPICE_PIN}' not in ver.stdout:
        die(f'ngspice-{NGSPICE_PIN} is required; got {ver.stdout.splitlines()[1:2]}')
    try:
        lad = ladder(nl)
        nodes, diodes, caps, phases, ends = lad
        n_stage = len(caps)
        c_fly = nl.farads(caps[0])
        s.check('PUMP-TOPOLOGY', True,
                f'{n_stage} stages, {len(diodes)} diodes, {c_fly*1e12:.0f} pF '
                f'flying caps on {sorted(set(phases))}, chain walked from '
                f'{nodes[0]} to {nodes[-1]}')
        # These two are separate assertions rather than fatal walk errors on
        # purpose: a fatal error would mark PUMP-LADDER unevaluable, and then
        # no injection would ever exercise the ladder-uniformity assertion
        # itself. Cheap checks must not shadow the expensive one they precede.
        back = [d for d, (a, k), n in zip(diodes, ends, nodes) if a != n]
        s.check('PUMP-POLARITY', not back,
                f'every ladder diode must have its anode (pin function A) on '
                f'the {V_DRIVE_NET} side and its cathode (K) on the '
                f'{V_OUT_NET} side, so the chain conducts source -> output; '
                f'facing backwards: {back or "none"}')
        s.check('PUMP-PHASE',
                all(phases[i] != phases[i + 1] for i in range(n_stage - 1)),
                f'flying-cap clock phases must alternate; got '
                f'{[p[-1] for p in phases]}')
        s.check('PUMP-CFLY-EQUAL', len({nl.farads(c) for c in caps}) == 1,
                f'all flying caps must be one value; got '
                f'{sorted({nl.value(c) for c in caps})}')

        # --- 1. Ladder uniformity, across every model card ------------------
        spreads, rails = {}, {}
        for card in DIODE_CARDS:
            v = run(deck(nl, lad, card, R_TEST_LOAD, 1e-9), len(nodes) - 1)
            rails[card] = v[-1]
            steps = [b - a for a, b in zip(v[:-1], v[1:])]
            inner = steps[1:-1]        # exclude the input diode and output tap
            mean = sum(inner) / len(inner)
            # A ladder whose mean step is not positive is not pumping; its
            # uniformity is undefined, reported as infinite.
            spreads[card] = ((max(inner) - min(inner)) / mean if mean > 0
                             else float('inf'))
            s.note(f'{card:<16} interior steps '
                   f'{" ".join("%.2f" % x for x in inner)} V  '
                   f'spread {spreads[card]*100:.1f} %  (rail {v[-1]:.1f} V)')
        s.at_most('PUMP-LADDER', max(spreads.values()) * 100, 15.0, '%',
                  'per-stage increment uniformity, WORST of four 1N4148 cards. '
                  'Clean board measures <= 10 % on every card; a wrong clock '
                  'phase, a reversed diode, a cap on the wrong node or a 10x '
                  'cap error all exceed 20 %. Model-independent by measurement')
        s.note("rail voltages above span the four cards by design - their "
               "VALUE is not asserted, because it is a measurement of the model.")
        # The SIGN and the fact of pumping are not a property of the model:
        # every card puts a working ladder far above its own drive rail, and
        # a ladder with any diode backwards at or below it.
        s.at_least('PUMP-RAIL-SIGN', min(rails.values()), 2 * V_DRIVE, 'V',
                   f'simulated {V_OUT_NET} into {R_TEST_LOAD/1e3:.0f} k, LOWEST '
                   f'of four cards, must be positive and above twice the '
                   f'{V_DRIVE} V drive. One reversed diode blocks the chain '
                   f'and all reversed pump it negative; both land below this')

        # --- 2. Output impedance vs the closed form -------------------------
        card = NOMINAL_CARD
        voc = run(deck(nl, lad, card, 1e12, 1e-9), len(nodes) - 1)[-1]
        vld = run(deck(nl, lad, card, R_TEST_LOAD, 1e-9), len(nodes) - 1)[-1]
        if vld <= 0:
            raise Missing(f'loaded rail is {vld:.3f} V on {card}; an output '
                          f'impedance needs a rail that delivers current')
        r_sim = (voc - vld) / (vld / R_TEST_LOAD)
        r_form = n_stage / (F_CLK * c_fly)
        s.note(f'R_out: simulated {r_sim/1e3:.1f} k, closed form '
               f'N/(f*C) = {r_form/1e3:.1f} k, from N={n_stage} and '
               f'C_fly={c_fly*1e12:.0f} pF read out of the netlist')
        s.between('PUMP-ROUT', r_sim / r_form, 0.7, 1.3, 'x',
                  'the deck against the closed form - two independent '
                  'statements of one intent, banded by the measured 0.84-1.00 '
                  'model spread plus margin')

        # --- 3. The shrink trick checks itself ------------------------------
        a = run(deck(nl, lad, card, R_TEST_LOAD, 0.94e-9), len(nodes) - 1)[-1]
        b = run(deck(nl, lad, card, R_TEST_LOAD, 9.4e-9), len(nodes) - 1)[-1]
        s.note(f'shrink self-check: {a:.3f} V at 1e-4 x the real smoothing, '
               f'{b:.3f} V at 1e-3 x')
        s.at_most('PUMP-SHRINK', abs(a - b) / b * 100, 1.0, '%',
                  'two shrink factors must agree. Shrinking enlarges the ripple '
                  'and a nonlinear load would rectify it (Jensen); this measures '
                  'that error instead of assuming it away. REPLACES the scoped '
                  '"run 2 checks run 1", which could not see a 1 V mistake')
    except Missing as e:
        done = {r[0] for r in s.results}
        for aid in ('PUMP-TOPOLOGY', 'PUMP-POLARITY', 'PUMP-PHASE',
                    'PUMP-CFLY-EQUAL', 'PUMP-LADDER', 'PUMP-RAIL-SIGN',
                    'PUMP-ROUT', 'PUMP-SHRINK'):
            if aid not in done:
                s.failed(aid, e)
    return s


if __name__ == '__main__':
    print(f'== {os.path.basename(__file__)} ==')
    suite = main(sys.argv)
    sys.exit(1 if suite.report() else 0)
