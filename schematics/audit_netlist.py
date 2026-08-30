"""Compare every board pad's net against schematics/qreg.net.

DRC's schematic-parity check runs against the netlist embedded in the board;
this diffs against qreg.net pad by pad, so a board that drifted from the
schematic cannot pass by agreeing with itself. qreg.net is itself re-derived
from qreg.kicad_sch first - see check_net_is_the_schematics_export().

Exits 1 on any finding, or if qreg.net is stale.

  audit_netlist.py [board.kicad_pcb]
"""
import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'qreg.kicad_pcb')
NET = os.path.join(HERE, 'qreg.net')

# Pads the generator nets deliberately, with the reason. Anything else that
# differs from qreg.net is a real finding.
INTENTIONAL = {
    ('U1', '54'): 'GND',    # module EP, absent from this footprint
}


SCH = os.path.join(HERE, 'qreg.kicad_sch')
KICAD_CLI = os.environ.get(
    'KICAD_CLI', '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')

# Minted fresh on every export and electrically meaningless: the date, the
# instance UUIDs, and the absolute path of the schematic (which is the checkout
# directory, so it differs per clone). Everything else in the file is content.
_VOLATILE = (re.compile(r'\(date "[^"]*"\)'),
             re.compile(r'\(source "/[^"]*"\)'),   # absolute path only
             re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-'
                        r'[0-9a-f]{4}-[0-9a-f]{12}'))


def _stable(text):
    for rx in _VOLATILE:
        text = rx.sub('<volatile>', text)
    return text


def check_net_is_the_schematics_export():
    """Re-export qreg.kicad_sch and check it reproduces the committed qreg.net.

    KiCad's netlist export is deterministic apart from the volatile fields
    normalised by _stable(), so the comparison is exact. Returns 1 if qreg.net
    is stale, or if kicad-cli is unavailable to say either way.
    """
    import subprocess
    import tempfile

    if not os.path.isfile(KICAD_CLI):
        print('  CANNOT RE-EXPORT: kicad-cli is not at %s. qreg.net is being '
              'taken on trust, which is the exact thing this check exists to '
              'stop. Set $KICAD_CLI.' % KICAD_CLI)
        return 1
    with tempfile.TemporaryDirectory(prefix='kybos-net-') as tmp:
        out = os.path.join(tmp, 'fresh.net')
        p = subprocess.run([KICAD_CLI, 'sch', 'export', 'netlist',
                            '--format', 'kicadsexpr', '-o', out, SCH],
                           capture_output=True, text=True)
        if p.returncode != 0:
            print('  CANNOT RE-EXPORT: kicad-cli failed (%d): %s'
                  % (p.returncode, (p.stderr or p.stdout).strip()[-300:]))
            return 1
        fresh = _stable(open(out).read())
    have = _stable(open(NET).read())
    if fresh == have:
        print('  qreg.net IS the current export of qreg.kicad_sch '
              '(re-exported and compared, date/UUIDs normalised)')
        return 0
    fl, hl = fresh.splitlines(), have.splitlines()
    i = next((k for k, (a, b) in enumerate(zip(hl, fl)) if a != b),
             min(len(hl), len(fl)))
    print('  qreg.net IS STALE: re-exporting qreg.kicad_sch does not '
          'reproduce it (%d lines committed vs %d exported; first difference '
          'at line %d).' % (len(hl), len(fl), i + 1))
    for k in range(max(0, i - 1), min(len(hl), i + 2)):
        print('     committed %5d: %s' % (k + 1, hl[k]))
    for k in range(max(0, i - 1), min(len(fl), i + 2)):
        print('     exported  %5d: %s' % (k + 1, fl[k]))
    print('     Everything downstream of qreg.net - this audit, dt_lib.py, '
          'sim_pump.py - is validating a schematic that no longer exists. '
          'Re-export with `just netlist`.')
    return 1


def main():
    stale = check_net_is_the_schematics_export()
    text = open(NET).read()
    want = {}
    for m in re.finditer(r'\(net\s*\(code "[^"]*"\)\s*\(name "([^"]+)"\)(.*?)'
                         r'(?=\(net\s*\(code|\Z)', text, re.S):
        name, body = m.group(1), m.group(2)
        for n in re.finditer(r'\(node\s*\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', body):
            want[(n.group(1), n.group(2))] = name

    bd = pcbnew.LoadBoard(BOARD)
    got = {}
    for f in bd.GetFootprints():
        for pad in f.Pads():
            got[(f.GetReference(), pad.GetNumber())] = pad.GetNetname()

    mismatch, missing, extra = [], [], []
    for k, v in sorted(want.items()):
        if k not in got:
            missing.append((k, v))
        elif got[k] != v:
            mismatch.append((k, v, got[k]))

    allowed_extra = {'', 'GND'}
    for k, v in sorted(got.items()):
        if k not in want and v not in allowed_extra:
            extra.append((k, v))

    print('qreg.net nodes: %d   board pads: %d' % (len(want), len(got)))
    for (r, p), v in missing:
        print('  MISSING  %s.%s expected %s - pad not on the board' % (r, p, v))
    for (r, p), v, g in mismatch:
        print('  MISMATCH %s.%s  net=%s  expected %s' % (r, p, g, v))
    for (r, p), v in extra:
        print('  EXTRA    %s.%s carries %s, not in qreg.net' % (r, p, v))

    bad = len(missing) + len(mismatch) + len(extra)
    print('NETLIST %s (%d findings)%s'
          % ('MATCHES' if not bad else 'DIFFERS', bad,
             '' if not stale else ' - AND qreg.net IS NOT THE SCHEMATIC'))
    return 1 if (bad or stale) else 0


if __name__ == '__main__':
    sys.exit(main())
