"""Generate schematics/kybos_bench.kicad_sch from the rev-F netlist.

HISTORICAL - this generates the rev A BREADBOARD reference circuit
(kybos_bench.*), not the product board. It is the schematic behind
docs/bench-guide.html and docs/VALIDATION.md's early stages. It has nothing
to do with rev B and does not touch qreg.*.

Authoritative connectivity lives in NETS below (mirrors kybos_bench.net
rev F). Symbol definitions are extracted verbatim from the installed KiCad 10
system libraries, so pin numbers/positions are exactly the official ones.
LM393 is flattened from its parent (LM2903) the way eeschema embeds derived
symbols; the transistors use Q_NPN_EBC directly (value PN2222) so the embedded
copy is byte-identical to the library and ERC's lib-symbol check stays green.

Connectivity style: every pin gets a global label at its exact pin coordinate —
no wires. Electrically complete and netlist-exact; beautify freely in eeschema.

Run:      python3 schematics/gen_bench_sch.py
Verify:   kicad-cli sch export netlist ... then compare against the .net file
          (see check_netlist.py)
"""

import re
import sys
import uuid

import os
sys.path.insert(0, os.environ.get('SEXP_PARSER_DIR',
    os.path.expanduser('~/.claude/plugins/cache/kicad-happy/kicad-happy/2.1.0/skills/kicad/scripts')))
from sexp_parser import parse, find_all, find_first

LIB_DIR = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/'
OUT = 'schematics/kybos_bench.kicad_sch'

RES_FP = 'Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal'
DISC_FP = 'Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm'

# ref -> (lib, symbol, value, footprint)
COMPONENTS = {
    'BT1':  ('Device', 'Battery', '2x9V_series_18V', ''),
    'S1':   ('Switch', 'SW_SPDT', 'SS12D00', ''),
    'LED1': ('Device', 'LED', 'LED_pilot', 'LED_THT:LED_D5.0mm'),
    'R24':  ('Device', 'R', '10k', RES_FP),
    'R1':   ('Device', 'R', '1k', RES_FP),
    'C1':   ('Device', 'C_Polarized', '100uF/25V', 'Capacitor_THT:CP_Radial_D6.3mm_P2.50mm'),
    'J1':   ('Connector_Generic', 'Conn_01x05', 'XIAO_ESP32C6', ''),
    'FB1':  ('Device', 'FerriteBead', 'FerriteBead_or_10R', RES_FP),
    'C2':   ('Device', 'C_Polarized', '100uF/10V', 'Capacitor_THT:CP_Radial_D6.3mm_P2.50mm'),
    'C14':  ('Device', 'C', '100nF', DISC_FP),
    'U2':   ('Comparator', 'LM393', 'LM393', 'Package_DIP:DIP-8_W7.62mm'),
    # channel A
    'R2':   ('Device', 'R', '1M', RES_FP),
    'D1':   ('Device', 'D_Zener', 'BZX55C10', 'Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal'),
    'C3':   ('Device', 'C', '100nF', DISC_FP),
    'R5':   ('Device', 'R', '100k', RES_FP),
    'R61':  ('Device', 'R', '10k', RES_FP),
    'R62':  ('Device', 'R', '10k', RES_FP),
    'R63':  ('Device', 'R', '5.1k', RES_FP),
    'Q2':   ('Transistor_BJT', 'Q_NPN_EBC', 'PN2222', 'Package_TO_SOT_THT:TO-92_Inline'),
    'R7':   ('Device', 'R', '5.1k', RES_FP),
    'R8':   ('Device', 'R', '1k', RES_FP),
    'R9':   ('Device', 'R', '100', RES_FP),
    'C4':   ('Device', 'C_Polarized', '10uF/10V', 'Capacitor_THT:CP_Radial_D5.0mm_P2.50mm'),
    'C5':   ('Device', 'C', '22pF', DISC_FP),
    'C6':   ('Device', 'C', '100nF', DISC_FP),
    'R10':  ('Device', 'R', '100k', RES_FP),
    'R11':  ('Device', 'R', '100k', RES_FP),
    'R12':  ('Device', 'R', '10k', RES_FP),
    'C7':   ('Device', 'C', '100nF', DISC_FP),
    'R13':  ('Device', 'R', '10k', RES_FP),
    'C8':   ('Device', 'C', '100nF', DISC_FP),
    # channel B
    'R14':  ('Device', 'R', '1M', RES_FP),
    'D2':   ('Device', 'D_Zener', 'BZX55C10', 'Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal'),
    'C9':   ('Device', 'C', '100nF', DISC_FP),
    'R15':  ('Device', 'R', '100k', RES_FP),
    'R161': ('Device', 'R', '10k', RES_FP),
    'R162': ('Device', 'R', '10k', RES_FP),
    'R163': ('Device', 'R', '5.1k', RES_FP),
    'Q3':   ('Transistor_BJT', 'Q_NPN_EBC', 'PN2222', 'Package_TO_SOT_THT:TO-92_Inline'),
    'R17':  ('Device', 'R', '5.1k', RES_FP),
    'R18':  ('Device', 'R', '1k', RES_FP),
    'R19':  ('Device', 'R', '100', RES_FP),
    'C10':  ('Device', 'C_Polarized', '10uF/10V', 'Capacitor_THT:CP_Radial_D5.0mm_P2.50mm'),
    'C11':  ('Device', 'C', '22pF', DISC_FP),
    'C12':  ('Device', 'C', '100nF', DISC_FP),
    'R20':  ('Device', 'R', '100k', RES_FP),
    'R21':  ('Device', 'R', '100k', RES_FP),
    'R22':  ('Device', 'R', '10k', RES_FP),
    'C13':  ('Device', 'C', '100nF', DISC_FP),
    'R23':  ('Device', 'R', '10k', RES_FP),
}

# (ref, pin) -> net   [kybos_bench.net rev F, verbatim]
NETS = {
    ('BT1', '1'): 'BAT+', ('BT1', '2'): 'GND',
    ('S1', '2'): 'BAT+', ('S1', '1'): '+18V_SW',
    ('LED1', '2'): '+18V_SW', ('LED1', '1'): 'N_PILOT',
    ('R24', '1'): 'N_PILOT', ('R24', '2'): 'GND',
    ('R1', '1'): '+18V_SW', ('R1', '2'): '+18V',
    ('C1', '1'): '+18V', ('C1', '2'): 'GND',
    ('J1', '1'): '+5V', ('J1', '2'): 'GND', ('J1', '3'): '+3V3',
    ('J1', '4'): 'BIT_A', ('J1', '5'): 'BIT_B',
    ('FB1', '1'): '+5V', ('FB1', '2'): '+5VA',
    ('C2', '1'): '+5VA', ('C2', '2'): 'GND',
    ('C14', '1'): '+5VA', ('C14', '2'): 'GND',
    ('C8', '1'): '+5VA', ('C8', '2'): 'GND',
    ('U2', '8'): '+5VA', ('U2', '4'): 'GND',
    # channel A
    ('R2', '1'): '+18V', ('R2', '2'): 'N_AV',
    ('D1', '1'): 'N_AV', ('D1', '2'): 'GND',
    ('C3', '1'): 'N_AV', ('C3', '2'): 'N_BASE',
    ('R5', '1'): '+5VA', ('R5', '2'): 'N_BASE',
    ('R61', '1'): 'N_BASE', ('R61', '2'): 'N_B6A',
    ('R62', '1'): 'N_B6A', ('R62', '2'): 'N_B6B',
    ('R63', '1'): 'N_B6B', ('R63', '2'): 'GND',
    ('Q2', '2'): 'N_BASE', ('Q2', '3'): 'N_COLL', ('Q2', '1'): 'N_EMIT',
    ('R7', '1'): '+5VA', ('R7', '2'): 'N_COLL',
    ('R8', '1'): 'N_EMIT', ('R8', '2'): 'GND',
    ('R9', '1'): 'N_EMIT', ('R9', '2'): 'N_BYPASS',
    ('C4', '1'): 'N_BYPASS', ('C4', '2'): 'GND',
    ('C5', '1'): 'N_COLL', ('C5', '2'): 'GND',
    ('C6', '1'): 'N_COLL', ('C6', '2'): 'N_CMP',
    ('R10', '1'): '+5VA', ('R10', '2'): 'N_CMP',
    ('R11', '1'): 'N_CMP', ('R11', '2'): 'GND',
    ('R12', '1'): 'N_CMP', ('R12', '2'): 'N_REF',
    ('C7', '1'): 'N_REF', ('C7', '2'): 'GND',
    ('U2', '2'): 'N_CMP', ('U2', '3'): 'N_REF', ('U2', '1'): 'BIT_A',
    ('R13', '1'): '+3V3', ('R13', '2'): 'BIT_A',
    # channel B
    ('R14', '1'): '+18V', ('R14', '2'): 'N_AV2',
    ('D2', '1'): 'N_AV2', ('D2', '2'): 'GND',
    ('C9', '1'): 'N_AV2', ('C9', '2'): 'N_BASE2',
    ('R15', '1'): '+5VA', ('R15', '2'): 'N_BASE2',
    ('R161', '1'): 'N_BASE2', ('R161', '2'): 'N_B16A',
    ('R162', '1'): 'N_B16A', ('R162', '2'): 'N_B16B',
    ('R163', '1'): 'N_B16B', ('R163', '2'): 'GND',
    ('Q3', '2'): 'N_BASE2', ('Q3', '3'): 'N_COLL2', ('Q3', '1'): 'N_EMIT2',
    ('R17', '1'): '+5VA', ('R17', '2'): 'N_COLL2',
    ('R18', '1'): 'N_EMIT2', ('R18', '2'): 'GND',
    ('R19', '1'): 'N_EMIT2', ('R19', '2'): 'N_BYPASS2',
    ('C10', '1'): 'N_BYPASS2', ('C10', '2'): 'GND',
    ('C11', '1'): 'N_COLL2', ('C11', '2'): 'GND',
    ('C12', '1'): 'N_COLL2', ('C12', '2'): 'N_CMP2',
    ('R20', '1'): '+5VA', ('R20', '2'): 'N_CMP2',
    ('R21', '1'): 'N_CMP2', ('R21', '2'): 'GND',
    ('R22', '1'): 'N_CMP2', ('R22', '2'): 'N_REF2',
    ('C13', '1'): 'N_REF2', ('C13', '2'): 'GND',
    ('U2', '6'): 'N_CMP2', ('U2', '5'): 'N_REF2', ('U2', '7'): 'BIT_B',
    ('R23', '1'): '+3V3', ('R23', '2'): 'BIT_B',
}

NO_CONNECTS = [('S1', '3')]
PWR_FLAG_NETS = ['GND', '+5V', '+5VA', '+3V3', '+18V']

# layout: (ref, unit) -> grid position; None unit = 1
SP = 22.86  # x pitch (18 * 1.27)
ROWS = {
    38.1:  ['BT1', 'S1', 'LED1', 'R24', 'R1', 'C1', 'J1', 'FB1', 'C2', 'C14', 'C8', ('U2', 3)],
    88.9:  ['R2', 'D1', 'C3', 'R5', 'R61', 'R62', 'R63', 'Q2', 'R7', 'R8', 'R9', 'C4'],
    127.0: ['C5', 'C6', 'R10', 'R11', 'R12', 'C7', ('U2', 1), 'R13'],
    177.8: ['R14', 'D2', 'C9', 'R15', 'R161', 'R162', 'R163', 'Q3', 'R17', 'R18', 'R19', 'C10'],
    215.9: ['C11', 'C12', 'R20', 'R21', 'R22', 'C13', ('U2', 2), 'R23'],
}
HEADERS = [
    (25.4, 27.94, 'POWER: XIAO 5V -> FB1 -> +5VA  |  2x9V -> S1(+LED1 pilot) -> R1/C1 -> +18V'),
    (25.4, 78.74, 'CHANNEL A: zener avalanche -> band-pass amp -> comparator w/ self-tracking ref'),
    (25.4, 167.64, 'CHANNEL B: identical, XORed with A in firmware (firmware/kybos_qreg/kybos_qreg.ino)'),
]


def extract_symbol(lib: str, name: str) -> str:
    """Raw s-expr text of a top-level symbol block from a system library."""
    text = open(f'{LIB_DIR}{lib}.kicad_sym').read()
    marker = f'(symbol "{name}"'
    i = text.index(marker)
    depth, j, in_str = 0, i, False
    while True:
        ch = text[j]
        if ch == '"' and text[j - 1] != '\\':
            in_str = not in_str
        elif not in_str:
            if ch == '(':
                depth += 1
            elif ch == ')':
                depth -= 1
                if depth == 0:
                    return text[i:j + 1]
        j += 1


def block(text: str, marker: str) -> str:
    """Balanced-paren block starting at marker, or '' if absent."""
    i = text.find(marker)
    if i == -1:
        return ''
    depth, j, in_str = 0, i, False
    while True:
        ch = text[j]
        if ch == '"' and text[j - 1] != '\\':
            in_str = not in_str
        elif not in_str:
            if ch == '(':
                depth += 1
            elif ch == ')':
                depth -= 1
                if depth == 0:
                    return text[i:j + 1]
        j += 1


def flatten(lib: str, name: str, parent: str) -> str:
    """Embed a derived symbol as its flattened parent under the derived name.
    The derived definition's property blocks (value, position, effects) replace
    the parent's wholesale — that's how eeschema flattens for embedding."""
    raw = extract_symbol(lib, parent)
    raw = raw.replace(f'(symbol "{parent}"', f'(symbol "{lib}:{name}"', 1)
    raw = raw.replace(f'(symbol "{parent}_', f'(symbol "{name}_')
    derived_raw = extract_symbol(lib, name)
    for prop in find_all(parse(derived_raw), 'property'):
        marker = f'(property "{prop[1]}"'
        old = block(raw, marker)
        new = block(derived_raw, marker)
        if old and new:
            raw = raw.replace(old, new, 1)
    return raw


def embed(lib: str, name: str) -> str:
    raw = extract_symbol(lib, name)
    return raw.replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1)


def pin_map(embedded: str) -> dict:
    """unit -> [(pin_number, x, y, angle)] from an embedded symbol definition."""
    doc = parse(embedded)
    units = {}
    for sub in find_all(doc, 'symbol'):
        m = re.search(r'_(\d+)_\d+$', sub[1])
        if not m:
            continue
        unit = int(m.group(1))
        for p in find_all(sub, 'pin'):
            at = find_first(p, 'at')
            num = find_first(p, 'number')[1]
            units.setdefault(unit, []).append(
                (num, float(at[1]), float(at[2]), int(float(at[3]))))
    return units


def u() -> str:
    return str(uuid.uuid4())


def main() -> None:
    # ---- gather library symbols ----
    libsyms, pins = {}, {}
    needed = sorted({(lib, sym) for lib, sym, _, _ in COMPONENTS.values()})
    for lib, sym in needed:
        if sym == 'LM393':
            raw = flatten(lib, sym, 'LM2903')
        else:
            raw = embed(lib, sym)
        libsyms[f'{lib}:{sym}'] = raw
        pins[f'{lib}:{sym}'] = pin_map(raw)
    libsyms['power:PWR_FLAG'] = embed('power', 'PWR_FLAG')
    pins['power:PWR_FLAG'] = pin_map(libsyms['power:PWR_FLAG'])

    root = u()
    body = []

    def place(ref, lib_id, value, fp, x, y, unit, hide_val=False):
        sym_pins = pins[lib_id].get(unit, [])
        # power-unit placements of multi-unit parts still list only their pins
        pin_lines = '\n'.join(f'    (pin "{n}" (uuid "{u()}"))' for n, *_ in sym_pins)
        hv = ' (hide yes)' if hide_val else ''
        body.append(f'''  (symbol (lib_id "{lib_id}") (at {x} {y} 0) (unit {unit})
    (in_bom yes) (on_board yes) (dnp no)
    (uuid "{u()}")
    (property "Reference" "{ref}" (at {x} {y - 7.62} 0)
      (effects (font (size 1.27 1.27))))
    (property "Value" "{value}" (at {x} {y + 7.62} 0)
      (effects (font (size 1.27 1.27)){hv}))
    (property "Footprint" "{fp}" (at {x} {y} 0)
      (effects (font (size 1.27 1.27)) (hide yes)))
    (property "Datasheet" "" (at {x} {y} 0)
      (effects (font (size 1.27 1.27)) (hide yes)))
{pin_lines}
    (instances (project "kybos_bench"
      (path "/{root}" (reference "{ref}") (unit {unit})))))''')
        # global labels / no-connects at exact pin coordinates
        for num, px, py, pang in sym_pins:
            ax, ay = round(x + px, 4), round(y - py, 4)
            net = NETS.get((ref, num))
            if net is None:
                if (ref, num) in NO_CONNECTS:
                    body.append(f'  (no_connect (at {ax} {ay}) (uuid "{u()}"))')
                elif ref.startswith('#'):
                    pass  # PWR_FLAG pin gets its label from the caller
                else:
                    raise SystemExit(f'no net for {ref}.{num}')
                continue
            out = (pang + 180) % 360
            justify = 'left' if out in (0, 90) else 'right'
            body.append(f'''  (global_label "{net}" (shape passive) (at {ax} {ay} {out})
    (effects (font (size 1.27 1.27)) (justify {justify}))
    (uuid "{u()}"))''')

    for y, row in ROWS.items():
        for i, item in enumerate(row):
            ref, unit = item if isinstance(item, tuple) else (item, 1)
            lib, sym, value, fp = COMPONENTS[ref]
            place(ref, f'{lib}:{sym}', value, fp, 25.4 + i * SP, y, unit)

    # PWR_FLAGs: place, then label their single pin with the rail name
    for i, net in enumerate(PWR_FLAG_NETS):
        x, y = 302.26 + i * 20.32, 38.1
        ref = f'#FLG0{i + 1}'
        place(ref, 'power:PWR_FLAG', 'PWR_FLAG', '', x, y, 1, hide_val=True)
        body.append(f'''  (global_label "{net}" (shape passive) (at {x} {y} 270)
    (effects (font (size 1.27 1.27)) (justify right))
    (uuid "{u()}"))''')

    for x, y, txt in HEADERS:
        body.append(f'''  (text "{txt}" (at {x} {y} 0)
    (effects (font (size 2 2) (bold yes)) (justify left))
    (uuid "{u()}"))''')

    libsym_block = '\n'.join(libsyms.values())
    out = f'''(kicad_sch (version 20231120) (generator "gen_bench_sch.py")
  (uuid "{root}")
  (paper "A3")
  (title_block
    (title "kybos_bench — Kybos QREG bench circuit, bench build (rev F)")
    (date "2026-08-07")
    (comment 1 "conditioning: two independent channels XORed in firmware, Von Neumann + light whitening")
    (comment 2 "matches kybos_bench.net rev F; generated by gen_bench_sch.py"))
  (lib_symbols
{libsym_block}
  )
{chr(10).join(body)}
  (sheet_instances (path "/" (page "1")))
)
'''
    with open(OUT, 'w') as f:
        f.write(out)
    print(f'wrote {OUT}: {len(COMPONENTS)} components, {len(NETS)} pin-net entries')


if __name__ == '__main__':
    main()
