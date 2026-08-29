#!/usr/bin/env python3
"""AC test of the +5VA analogue rail filter, in ngspice. Runs in ~1 second.

    sim_5va.py [netlist.net]

The network is read from qreg.net, never typed:
    +5V0_UI --R66-- +5VA_REG --FB1-- +5VA
    with C24 on +5VA_REG, and C2 / C14 / C8 on +5VA.

WHAT THIS TEST IS ALLOWED TO CLAIM
----------------------------------
It bounds the LUMPED NETWORK. It says nothing about the board. Above roughly
60-80 dB the isolation a real PCB achieves is set by ground impedance and
stray coupling across the filter, none of which is in a lumped deck, so the
figure the product publishes stays the conservative single-pole 75.8 dB in
docs/VALIDATION.md. Every printed number here carries that scope.

REVIEW: docs/DESIGN-TESTS.md proposed ">= 70 dB at 2 MHz". That is 50 dB below
what the network delivers, and it is green on every single-element failure in
this filter INCLUDING its own listed fault injection (C2 10 uF -> 100 nF gives
84.7 dB and passes). The thresholds here are set from a measured sensitivity
box instead - see MODEL_BOX - and the 648.15 kHz assertion, which the original
scope introduced and which does work, is kept.

THE BEAD. FB1's inductance is DERIVED from its own nameplate in the netlist
(600 R at 100 MHz -> ~0.955 uH), not invented, and the assertions must survive
a 0.7-1.5x box around it. Two things were measured and both matter:
  * the bead's RESISTIVE value is irrelevant here - 300 R to 1200 R moves the
    2 MHz result by less than 0.05 dB, because at 2 MHz the bead is far below
    resonance and is simply an inductor;
  * removing FB1 entirely still leaves 94 dB at 2 MHz and 71 dB at 648 kHz,
    so NO attenuation assertion at these frequencies can guard it.
FB1 earns its keep at VHF, above where this filter is being asked about. It is
therefore guarded by a component assertion, not an AC one - and that is also
why the vendor impedance curve docs/DESIGN-TESTS.md budgeted half a day for is
NOT needed: no pass condition here depends on it.
"""
import os
import re
import subprocess
import sys
import tempfile

from dt_lib import Netlist, Missing, Suite, die

NGSPICE = 'ngspice'
NGSPICE_PIN = '47'          # an unpinned simulator is an unpinned result

F_PUMP = 648.15e3           # the Dickson clock, on this board deliberately
F_LM2775 = 2.0e6            # the LM2775's switching frequency

# The parameters that are NOT in the netlist, declared where they can be seen.
# Nominal first; the rest of each tuple is the plausibility box the assertions
# are required to survive, so a threshold cannot be quietly set inside the
# uncertainty of an invented model.
# FB1's inductance is NOT invented: it is derived from the bead's own
# nameplate in the netlist. A part rated |Z| = 600 R at 100 MHz has
# L ~ Z/(2*pi*f) = 0.955 uH in its inductive region, and real beads sit within
# roughly 0.7-1.5x of that below their resistive peak. Deriving the box from
# the nameplate rather than guessing it is the difference between a threshold
# set outside the model's uncertainty and one set inside it.
def _bead_box(nl):
    m = re.fullmatch(r'FB_(\d+)R@(\d+)MHz', nl.value('FB1'))
    if not m:
        raise Missing(f'FB1 = {nl.value("FB1")!r} does not declare its rated '
                      f'impedance and frequency, so its inductance cannot be '
                      f'derived and no assertion here is evaluable')
    z, f = float(m.group(1)), float(m.group(2)) * 1e6
    l_nom = z / (2 * 3.141592653589793 * f)
    return l_nom, [0.7 * l_nom, l_nom, 1.5 * l_nom], z


MODEL_BOX = {
    # C2's retention under DC bias. Class-II ceramics lose capacitance with
    # applied volts; the repo's HV-rail doctrine is ~half at the HV rail's
    # 19.87 V (the comment said 17.7 V until 2026-08-29 - rev A's deleted
    # boost rail), and at 5 V a 10 uF X5R typically keeps 50-80 %. Only the
    # 5 V figure is used here; the HV number is cited for context.
    'c2eff': (0.70, [0.50, 0.70, 1.00]),
    'rfb':   (600.0, [300.0, 600.0, 1200.0]),   # measured irrelevant, swept anyway
}
ESR = {'u': 5e-3, 'n': 25e-3}       # bulk vs bypass ceramic ESR, order-of
ESL = {'u': 0.6e-9, 'n': 0.4e-9}


def topology(nl):
    """Read the filter out of the netlist. Fails if it is not the shape this
    test knows how to reason about, rather than silently modelling something
    else - a deck typed by hand drifts from the board, which is the whole
    premise of the suite."""
    chain = [('R66', '+5V0_UI', '+5VA_REG'), ('FB1', '+5VA_REG', '+5VA')]
    for ref, a, b in chain:
        got = {nl.net_of(ref, 1), nl.net_of(ref, 2)}
        if got != {a, b}:
            raise Missing(f'{ref} bridges {sorted(got)}, expected {[a, b]}')
    shunts = {'+5VA_REG': [], '+5VA': []}
    for ref in nl.values:
        if not ref.startswith('C'):
            continue
        try:
            n1, n2 = nl.net_of(ref, 1), nl.net_of(ref, 2)
        except Missing:
            continue
        if n2 == 'GND' and n1 in shunts:
            shunts[n1].append(ref)
    if not shunts['+5VA_REG'] or not shunts['+5VA']:
        raise Missing(f'no shunt capacitance found: {shunts}')
    return shunts


def deck(nl, shunts, lfb, rfb, c2eff):
    L = ['* +5VA filter, topology read from qreg.net', 'Vin in 0 dc 5 ac 1',
         f'R66 in reg {nl.ohms("R66")}']
    for node, name in (('reg', '+5VA_REG'), ('va', '+5VA')):
        for i, ref in enumerate(sorted(shunts[name])):
            c = nl.farads(ref)
            band = 'u' if c >= 1e-6 else 'n'
            # Class-II ceramics lose capacitance under DC bias. The whole
            # HV-rail 50 V 1206 doctrine exists for this; apply it here too
            # rather than in one deck and not the other.
            eff = c * (c2eff if c >= 1e-6 else 1.0)
            L += [f'C{i}{node} {node} a{i}{node} {eff:g}',
                  f'R{i}{node} a{i}{node} b{i}{node} {ESR[band]:g}',
                  f'L{i}{node} b{i}{node} 0 {ESL[band]:g}']
    L += [f'Rfbdc reg fb {0.3}', f'Lfb fb va {lfb:g}', f'Rfb fb va {rfb:g}']
    # The analogue rail's own load: everything with a pin on +5VA.
    load = 0.0
    for ref in nl.refs_on('+5VA'):
        if ref.startswith('R'):
            try:
                load += 1.0 / nl.ohms(ref)
            except Missing:
                pass
    L += [f'Rload va 0 {1.0/load if load else 1e12:g}']
    L += ['.control', 'ac dec 200 1k 100meg',
          'let att = db(mag(v(in))) - db(mag(v(va)))',
          f'meas ac a_pump  find att at={F_PUMP:g}',
          f'meas ac a_2meg  find att at={F_LM2775:g}',
          'let g = -att', 'meas ac gpeak MAX g from=1k to=100meg',
          'print a_pump a_2meg gpeak', '.endc', '.end']
    return '\n'.join(L) + '\n'


def run(text):
    """Run one deck. A missing .meas is a FAILURE, never an absent value:
    ngspice exits 0 on a non-convergent run and prints the failure to stdout.
    No head, no tail, no grep deciding the exit status."""
    with tempfile.NamedTemporaryFile('w', suffix='.cir', delete=False) as fh:
        fh.write(text)
        p = fh.name
    try:
        out = subprocess.run([NGSPICE, '-b', p], capture_output=True,
                             text=True, timeout=180).stdout
    finally:
        os.unlink(p)
    vals = {}
    for m in re.finditer(r'^(a_pump|a_2meg|gpeak)\s*=\s*(-?[\d.eE+-]+)', out, re.M):
        vals[m.group(1)] = float(m.group(2))
    missing = {'a_pump', 'a_2meg', 'gpeak'} - set(vals)
    if missing:
        raise Missing(f'ngspice produced no value for {sorted(missing)} - '
                      f'treating a missing measurement as failure, not as zero')
    return vals


def main(argv):
    nl = Netlist(argv[1]) if len(argv) > 1 else Netlist()
    s = Suite('sim_5va')
    ver = subprocess.run([NGSPICE, '--version'], capture_output=True, text=True)
    if f'ngspice-{NGSPICE_PIN}' not in ver.stdout:
        die(f'ngspice-{NGSPICE_PIN} is required; got {ver.stdout.splitlines()[1:2]}')
    try:
        shunts = topology(nl)
        s.check('FLT-TOPOLOGY', True,
                f'+5VA_REG shunts {sorted(shunts["+5VA_REG"])}, '
                f'+5VA shunts {sorted(shunts["+5VA"])}, read from the netlist')
        # FB1 cannot be guarded by attenuation at these frequencies (see the
        # module docstring), so it is guarded as a component.
        fb = nl.value('FB1')
        s.check('FLT-FB1-PART', fb.startswith('FB_') and '600R' in fb,
                f'FB1 = {fb!r} must remain a 600 R-class bead. Removing it '
                f'still leaves 94 dB at 2 MHz, so NO assertion here can see '
                f'it - it is load-bearing at VHF, above what this test asks')
        l_nom, l_box, z_rated = _bead_box(nl)
        s.note(f'FB1 inductance derived from its own nameplate: '
               f'{z_rated:.0f} R at 100 MHz -> {l_nom*1e6:.2f} uH nominal, '
               f'box {l_box[0]*1e6:.2f}-{l_box[-1]*1e6:.2f} uH')
        nom = {k: v[0] for k, v in MODEL_BOX.items()}
        base = run(deck(nl, shunts, lfb=l_nom, **nom))
        s.note(f'nominal: {base["a_2meg"]:.1f} dB at 2 MHz, '
               f'{base["a_pump"]:.1f} dB at {F_PUMP/1e3:.2f} kHz, '
               f'peak gain {base["gpeak"]:+.2f} dB')

        # Sweep the box of parameters that are NOT in the netlist, and assert
        # the WORST corner. A threshold that only holds at the nominal value of
        # an invented model is a threshold set inside its own uncertainty.
        worst = dict(base)
        import itertools
        for lfb, rfb, c2 in itertools.product(l_box, MODEL_BOX['rfb'][1],
                                              MODEL_BOX['c2eff'][1]):
            r = run(deck(nl, shunts, lfb=lfb, rfb=rfb, c2eff=c2))
            for k in ('a_pump', 'a_2meg'):
                worst[k] = min(worst[k], r[k])
            worst['gpeak'] = max(worst['gpeak'], r['gpeak'])
        s.note(f'worst corner of the invented-model box '
               f'(FB1 {l_box[0]*1e6:.2f}-{l_box[-1]*1e6:.2f} uH, 300-1200 R; '
               f'C2 50-100 % of nameplate): '
               f'{worst["a_2meg"]:.1f} dB at 2 MHz, {worst["a_pump"]:.1f} dB '
               f'at {F_PUMP/1e3:.2f} kHz')

        s.at_least('FLT-648K', worst['a_pump'], 60.0, 'dB',
                   f'the Dickson clock, at the worst model corner. NEW - '
                   f'nothing had ever checked the pump\'s own frequency, and '
                   f'this is the assertion that catches a gutted C2')
        s.at_least('FLT-2M', worst['a_2meg'], 95.0, 'dB',
                   f'the LM2775\'s switching frequency, at the worst model '
                   f'corner. BOUNDS THE LUMPED NETWORK, NOT THE BOARD - the '
                   f'published figure stays 75.8 dB (VALIDATION.md)')
        s.at_most('FLT-NOPEAK', worst['gpeak'], 0.0, 'dB',
                  '1 kHz-100 MHz: a ferrite bead into a ceramic capacitor is '
                  'an LC that can peak. Catches a substitution that turns the '
                  'filter into a resonator')
    except Missing as e:
        for aid in ('FLT-TOPOLOGY', 'FLT-FB1-PART', 'FLT-648K', 'FLT-2M',
                    'FLT-NOPEAK'):
            s.failed(aid, e)
    return s


if __name__ == '__main__':
    print(f'== {os.path.basename(__file__)} ==')
    suite = main(sys.argv)
    sys.exit(1 if suite.report() else 0)
