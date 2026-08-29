"""Generate schematics/kybos.kicad_sym - the symbols KiCad 10 does not ship.

Everything else in this design uses official library symbols embedded verbatim
(gen_bench_sch.embed / flatten). These two have no upstream symbol, so they are
generated here rather than hand-drawn, for the same reason the rest of the
board is generated: a hand-drawn symbol is a place for a pin number to be
wrong, and a wrong pin number on a battery protector is not a cosmetic defect.

Pin data is transcribed from the manufacturers' own datasheets:
  PCA9955B  - NXP, Rev. 2.3, 27 Sep 2024, Table 3 + Figure 2, HTSSOP28
              (SOT1172-3). EP is pad 29 and is internally connected to VSS.
  S-8240A   - ABLIC, Rev. 3.3_00, Table 7 + Figure 2, SOT-23-6 (MP006-A).
              NOTE the SNT-6A and HSNT-6 packages have a DIFFERENT pin order
              (NC=1, CO=2, DO=3, VSS=4, VDD=5, VM=6) - this symbol is
              SOT-23-6 ONLY and must not be reused across packages.
  TPS259531 - TI SLVSE57C (June 2017, rev April 2018), Pin Functions table
              and the WSON-8 (DSG) package drawing. 1=dVdt 2=EN/UVLO 3,4=IN
              5=OUT 6=FLT 7=ILM 8=GND, PAD=9. The x1 suffix is AUTO-RETRY
              with an ACTIVE-HIGH enable and a 5.7 V output clamp; the x0
              (latch-off), x3 (active-LOW enable, and pin 2 becomes OVLO)
              and x5 (pin 6 becomes QOD, not FLT) variants are NOT drop-in
              and two of them change what a pin does. This symbol is the
              x1 only.
  DMG9926UDM - Diodes DS31770 Rev. 4-2, SOT-26 pin table: 1=S1 2=D 3=S2
              4=G2 5=D 6=G1. The library Q_Dual_NMOS_S1G1D2S2G2D1 symbol the
              old Q5 (DMG1024UV) used has a DIFFERENT order, which is why
              this symbol exists. WARNING: the MCC SIL2300 alternate has
              MIRRORED gate assignments (4=G1, 6=G2) and is NOT drop-in.

Run:  python3 schematics/gen_kybos_syms.py
"""

import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kybos.kicad_sym')

# name -> (value, datasheet, description, half_width, half_height, pins)
# pin = (number, name, type, side, offset)   side in l/r/t/b
SYMBOLS = {
    'PCA9955B': (
        'PCA9955B',
        'https://www.nxp.com/docs/en/data-sheet/PCA9955B.pdf',
        '16-channel Fm+ I2C constant-current LED driver, 57mA, 20V tolerant '
        'outputs, per-channel 8-bit current DAC and 8-bit PWM, HTSSOP28',
        15.24, 27.94,
        [('1', 'REXT', 'passive', 'l', 25.4),
         ('2', 'AD0', 'input', 'l', 22.86),
         ('3', 'AD1', 'input', 'l', 20.32),
         ('4', 'AD2', 'input', 'l', 17.78),
         ('5', '~{OE}', 'input', 'l', 12.7),
         ('25', '~{RESET}', 'input', 'l', 7.62),
         ('26', 'SCL', 'input', 'l', 2.54),
         ('27', 'SDA', 'bidirectional', 'l', 0.0),
         ('28', 'VDD', 'power_in', 't', 0.0),
         ('10', 'VSS', 'power_in', 'b', 0.0),
         ('19', 'VSS', 'passive', 'b', 0.0),
         ('24', 'VSS', 'passive', 'b', 0.0),
         ('29', 'VSS', 'passive', 'b', 0.0)]
        # LED0..LED15 appended below
        + [(n, f'LED{i}', 'open_collector', 'r', 25.4 - i * 2.54)
           for i, n in enumerate(['6', '7', '8', '9', '11', '12', '13', '14',
                                  '15', '16', '17', '18', '20', '21', '22', '23'])],
    ),
    'S-8240A': (
        'S-8240A',
        'https://www.ablic.com/en/doc/datasheet/battery_protection/S8240A_E.pdf',
        'Single-cell Li-ion protection IC, external common-drain dual N-ch '
        'MOSFET in the cell NEGATIVE leg, SOT-23-6',
        7.62, 7.62,
        [('5', 'VDD', 'power_in', 'l', 5.08),
         ('4', 'NC', 'no_connect', 'l', 0.0),
         ('6', 'VSS', 'power_in', 'l', -5.08),
         ('3', 'CO', 'output', 'r', 5.08),
         ('1', 'DO', 'output', 'r', 2.54),
         ('2', 'VM', 'input', 'r', -5.08)],
    ),
    'TPS259531': (
        'TPS259531',
        'https://www.ti.com/lit/ds/symlink/tps2595.pdf',
        'eFuse, 2.7-18 V (20 V abs max), 34 mOhm, adjustable current limit '
        '0.5-4 A via R_ILM, fixed 5.7 V output over-voltage clamp, adjustable '
        'slew rate, OTP, auto-retry, active-high enable, WSON-8 2x2',
        7.62, 10.16,
        [('1', 'dVdt', 'passive', 'l', 7.62),
         ('2', 'EN/UVLO', 'input', 'l', 2.54),
         ('7', 'ILM', 'passive', 'l', -5.08),
         ('3', 'IN', 'power_in', 't', -2.54),
         ('4', 'IN', 'passive', 't', 2.54),
         ('5', 'OUT', 'power_out', 'r', 5.08),
         ('6', '~{FLT}', 'open_collector', 'r', -2.54),
         ('8', 'GND', 'power_in', 'b', -2.54),
         ('9', 'GND', 'passive', 'b', 2.54)],
    ),
    'DMG9926UDM': (
        'DMG9926UDM',
        'https://www.diodes.com/assets/Datasheets/DMG9926UDM.pdf',
        'Dual N-channel MOSFET, common-drain wired as battery-protection '
        'pair, 20V, 32mOhm max @ VGS=2.5V, 4.2A, SOT-26. Drains on pins '
        '2 and 5.',
        7.62, 7.62,
        [('1', 'S1', 'passive', 'l', 5.08),
         ('6', 'G1', 'input', 'l', 0.0),
         ('2', 'D', 'passive', 't', -2.54),
         ('5', 'D', 'passive', 't', 2.54),
         ('3', 'S2', 'passive', 'r', 5.08),
         ('4', 'G2', 'input', 'r', 0.0)],
    ),
}

SIDE = {'l': lambda hw, hh, o: (-hw - 2.54, o, 0),
        'r': lambda hw, hh, o: (hw + 2.54, o, 180),
        't': lambda hw, hh, o: (o, hh + 2.54, 270),
        'b': lambda hw, hh, o: (o, -hh - 2.54, 90)}


def emit(name, spec):
    value, ds, desc, hw, hh, pins = spec
    props = [('Reference', 'U', 0, hh + 5.08, 'no'),
             ('Value', value, 0, hh + 2.54, 'no'),
             ('Footprint', '', 0, 0, 'yes'),
             ('Datasheet', ds, 0, 0, 'yes'),
             ('Description', desc, 0, 0, 'yes')]
    p = '\n'.join(
        f'''    (property "{k}" "{v}" (at {x} {y} 0)
      (effects (font (size 1.27 1.27)){' (hide yes)' if h == 'yes' else ''}))'''
        for k, v, x, y, h in props)
    pin_lines = []
    for num, pname, ptype, side, off in pins:
        px, py, ang = SIDE[side](hw, hh, off)
        pin_lines.append(f'''      (pin {ptype} line (at {px} {py} {ang}) (length 2.54)
        (name "{pname}" (effects (font (size 1.27 1.27))))
        (number "{num}" (effects (font (size 1.27 1.27)))))''')
    return f'''  (symbol "{name}"
    (pin_names (offset 0.508))
    (exclude_from_sim no) (in_bom yes) (on_board yes)
{p}
    (symbol "{name}_0_1"
      (rectangle (start {-hw} {hh}) (end {hw} {-hh})
        (stroke (width 0.254) (type default))
        (fill (type background))))
    (symbol "{name}_1_1"
{chr(10).join(pin_lines)}
    ))'''


def main():
    body = '\n'.join(emit(n, s) for n, s in SYMBOLS.items())
    with open(OUT, 'w') as f:
        f.write(f'''(kicad_symbol_lib (version 20231120) (generator "gen_kybos_syms.py")
{body}
)
''')
    print(f'wrote {OUT}: {len(SYMBOLS)} symbols, '
          f'{sum(len(s[5]) for s in SYMBOLS.values())} pins')


if __name__ == '__main__':
    main()
