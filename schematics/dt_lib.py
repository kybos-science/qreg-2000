"""Shared plumbing for the design-test suite: netlist reading, datasheet
pinning, and an assertion recorder that cannot pass by staying silent.

WHY THIS FILE EXISTS, AND WHAT IT REFUSES TO DO
-----------------------------------------------
Three rules are enforced here rather than left to each test:

1. **Every assertion has a stable ID and every ID must be exercised.** The
   runner fails if a test finishes having recorded zero assertions, and
   `inject_design_tests.py` names the ID it expects to go red. A corruption
   that turns the WRONG assertion red is a failure, not a pass - the same
   reason `just pcb-verify` asserts the SHAPE of its 15 DRC exceptions and
   never the count.

2. **A datasheet constant that cannot be sourced FAILS. It never defaults.**
   `constant()` refuses to return a number unless the PDF is on disk with the
   recorded SHA-256. There is no fallback path, because a remembered number
   that looks citable is how this project got "AS7805ADTR-E1, 1,523 in stock".

3. **Nothing here compares two repo artefacts to each other.** Every threshold
   is stated outright against a figure with a document behind it.
   `verify_fab_package.py` went green when both halves of the gerber rename
   reverted together; a consistency check cannot see a step that never ran.

This module deliberately does NOT import pcbnew, so it runs on modern system
python3 (f-strings, `X | None`) rather than KiCad's old bundled interpreter.
The design tests never touch the board.
"""
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NETLIST = os.path.join(HERE, 'qreg.net')
DATASHEETS = os.path.join(ROOT, 'docs', 'datasheets')


# --------------------------------------------------------------------------
# Netlist
# --------------------------------------------------------------------------
class Netlist:
    """A KiCad .net file, read for values and connectivity.

    Everything a test needs comes from here. No test hard-codes a component
    value, a net membership or a current budget - the 695 mA figure in the
    original scope was a typed constant that stopped following R43 and R54,
    and that is precisely a check that passes by not looking.
    """

    def __init__(self, path=NETLIST):
        self.path = path
        with open(path) as fh:
            self.text = fh.read()
        self.values = dict(re.findall(
            r'\(ref "([^"]+)"\)\s*\(value "([^"]+)"\)', self.text))
        self.nets = {}          # net name -> set of (ref, pin)
        self.pin_net = {}       # (ref, pin) -> net name
        self.pin_fn = {}        # (ref, pin) -> pin function, e.g. 'K', 'A'
        for name, nodes in self._net_blocks():
            self.nets[name] = set((r, p) for r, p, _ in nodes)
            for r, p, fn in nodes:
                self.pin_net[(r, p)] = name
                # KiCad writes the function as NAME_NUMBER when a symbol's
                # pin names would otherwise collide; the name is the function.
                self.pin_fn[(r, p)] = (fn[:-len(p) - 1]
                                       if fn.endswith('_' + p) else fn)
        if len(self.values) < 50 or len(self.nets) < 50:
            die(f'{path}: parsed {len(self.values)} components and '
                f'{len(self.nets)} nets - the netlist format has changed and '
                f'this reader is now blind. Refusing to report results.')

    def _net_blocks(self):
        i = self.text.find('(nets')
        if i < 0:
            die(f'{self.path}: no (nets ...) section')
        body = self.text[i:]
        for m in re.finditer(r'\(net\n', body):
            depth = 0
            for j in range(m.start(), len(body)):
                if body[j] == '(':
                    depth += 1
                elif body[j] == ')':
                    depth -= 1
                    if depth == 0:
                        blk = body[m.start():j + 1]
                        break
            else:
                continue
            nm = re.search(r'\(name "([^"]*)"\)', blk)
            nodes = re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)'
                               r'(?:\s*\(pinfunction "([^"]*)"\))?', blk)
            yield (nm.group(1) if nm else '?'), nodes

    # -- accessors that fail loudly rather than returning None --------------
    def value(self, ref):
        if ref not in self.values:
            raise Missing(f'{ref} is not in {os.path.basename(self.path)}')
        return self.values[ref]

    def present(self, ref):
        return ref in self.values

    def ohms(self, ref):
        """Resistor value in ohms. Rejects anything that is not a plain
        resistance, so a swap to a part number or a tolerance suffix fails
        rather than silently parsing as something else."""
        return parse_ohms(self.value(ref), ref)

    def farads(self, ref):
        return parse_farads(self.value(ref), ref)

    def net_of(self, ref, pin):
        rp = (ref, str(pin))
        if rp not in self.pin_net:
            raise Missing(f'{ref} pin {pin} is on no net')
        return self.pin_net[rp]

    def net_of_fn(self, ref, fn):
        """Net of the one pin of `ref` whose pin function is `fn`.

        Polarity is read from the symbol's own pin names (K, A), never from
        pin numbers: Device:D numbers the cathode 1, and a test that assumes
        otherwise simulates the mirror image of the board."""
        pins = [p for (r, p), f in self.pin_fn.items() if r == ref and f == fn]
        if len(pins) != 1:
            raise Missing(f'{ref} has {len(pins)} connected pin(s) with '
                          f'function {fn!r}; expected exactly one')
        return self.pin_net[(ref, pins[0])]

    def has_fn(self, ref, *fns):
        """True if `ref` has exactly one connected pin for each function."""
        got = sorted(f for (r, _), f in self.pin_fn.items() if r == ref)
        return got == sorted(fns)

    def refs_on(self, net):
        return sorted({r for r, _ in self.nets.get(net, ())})


class Missing(Exception):
    """A part or connection the test needs is absent. Always a FAILURE -
    never a skip. A deleted D14 must not read as 'nothing to check'."""


_SUFFIX = {'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3, '': 1.0,
           'k': 1e3, 'K': 1e3, 'M': 1e6, 'meg': 1e6, 'G': 1e9}


def _parse(raw, ref, unit, allowed):
    s = raw.strip()
    s = re.sub(r'/\d+\s*V$', '', s)          # "4.7uF/50V" -> "4.7uF"
    s = re.sub(unit + r'$', '', s, flags=re.I)
    m = re.fullmatch(r'(\d+(?:\.\d+)?)\s*([a-zA-Z]*)', s)
    if not m:
        raise Missing(f'{ref} value {raw!r} is not a plain {unit} value')
    mant, suf = m.group(1), m.group(2)
    if suf not in allowed:
        raise Missing(f'{ref} value {raw!r}: unknown suffix {suf!r}')
    return float(mant) * allowed[suf]


def parse_ohms(raw, ref='?'):
    s = raw.strip()
    m = re.fullmatch(r'(\d+)([RkKM])(\d+)', s)     # 4k7 style
    if m:
        return float(f'{m.group(1)}.{m.group(3)}') * _SUFFIX[m.group(2).replace('R', '')]
    return _parse(s, ref, r'(ohm|R)', {'': 1.0, 'R': 1.0, 'k': 1e3, 'K': 1e3, 'M': 1e6})


def parse_farads(raw, ref='?'):
    return _parse(raw, ref, r'F', {'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'µ': 1e-6})


# --------------------------------------------------------------------------
# Datasheet constants
# --------------------------------------------------------------------------
class Datasheet:
    """A constant is only usable if its PDF is on disk with the right hash.

    Cite the document, not the number. If the file is missing or its hash has
    moved, `constant()` raises - the test goes RED. It does not skip, it does
    not warn, and it does not fall back to the value in this table. The value
    is here so a human can read it; the hash is here so the machine can tell
    you it has no right to.
    """

    ALL = []

    def __init__(self, filename, sha256, title):
        self.filename, self.sha256, self.title = filename, sha256, title
        self._ok = None
        Datasheet.ALL.append(self)

    @staticmethod
    def forget_all():
        """Drop every cached hash result. The injection harness calls this
        before each run: caching the answer across runs is how the
        'datasheet removed' injection silently did nothing the first time
        this table was executed."""
        for d in Datasheet.ALL:
            d._ok = None

    def check(self):
        if self._ok is None:
            path = os.path.join(DATASHEETS, self.filename)
            if not os.path.exists(path):
                self._ok = f'{self.filename} is not in docs/datasheets/'
            else:
                h = hashlib.sha256(open(path, 'rb').read()).hexdigest()
                self._ok = (True if h == self.sha256 else
                            f'{self.filename} sha256 is {h[:16]}..., '
                            f'expected {self.sha256[:16]}...')
        return self._ok

    def constant(self, name, value, cite):
        st = self.check()
        if st is not True:
            raise Missing(f'{name}: {st} - cannot cite {self.title}')
        return value

    def __repr__(self):
        return f'<{self.title} {self.filename}>'


# --------------------------------------------------------------------------
# Assertion recorder
# --------------------------------------------------------------------------
class Suite:
    def __init__(self, name):
        self.name, self.results, self.notes = name, [], []

    def check(self, aid, ok, detail):
        self.results.append((aid, bool(ok), detail))
        return ok

    def between(self, aid, value, lo, hi, unit, why):
        ok = lo <= value <= hi
        return self.check(aid, ok, f'{value:.4g} {unit} in [{lo:.4g}, {hi:.4g}] - {why}')

    def at_least(self, aid, value, lo, unit, why):
        return self.check(aid, value >= lo, f'{value:.4g} {unit} >= {lo:.4g} - {why}')

    def at_most(self, aid, value, hi, unit, why):
        return self.check(aid, value <= hi, f'{value:.4g} {unit} <= {hi:.4g} - {why}')

    def failed(self, aid, exc):
        """A part or a datasheet the assertion needed was missing. RED."""
        self.results.append((aid, False, f'UNEVALUABLE: {exc}'))

    def note(self, text):
        self.notes.append(text)

    def report(self, quiet=False):
        bad = [r for r in self.results if not r[1]]
        if not quiet:
            for aid, ok, detail in self.results:
                print(f'  {"PASS" if ok else "FAIL"}  {aid:<22} {detail}')
            for n in self.notes:
                print(f'  ....  {n}')
        if not self.results:
            print(f'{self.name}: recorded ZERO assertions. A test that '
                  f'checks nothing reports success; treating as FAILURE.')
            return 1
        return len(bad)

    def red_ids(self):
        return {aid for aid, ok, _ in self.results if not ok}


def die(msg):
    print(f'FATAL: {msg}', file=sys.stderr)
    sys.exit(2)
