"""The generator's placement tables must not contradict the board.

`qreg.kicad_pcb` is TRUTH. `gen_qreg_pcb.py` is not run any more, because
running it destroys the routing - and that is exactly what makes a stale
coordinate in it dangerous rather than merely untidy: the file still READS as
authoritative, and the next person to regenerate gets a board that was
correct in August and is not correct now, silently.

This has bitten twice.  `FIDUCIALS` still carried FID3 at (93, 55) after the
board moved it to (93, 50.5) - the position whose 0.2515 mm to `SW3` pad 2,
and shared solder-mask aperture, is why it moved.  `PLACE` still carried
`SW3` at (82.5, 55.0) and `RT1` at (50, 45) after A1' and A4 landed.

"The PLACE table is stale, treat it as non-authoritative" was the standing
doctrine.  Measured on 2026-08-29 it was stale in THREE entries out of 140 -
and two of those three were the two frozen rows the enclosure depends on.  A
doctrine that says "assume it is all wrong" is not usable, and it let the
three that actually were wrong sit unnoticed.  So: fix them, and assert it.

  test_place_matches_board.py [board.kicad_pcb]     exit 1 on any divergence

J2 is the one deliberate exception and it is asserted BY NAME with its
reason, not skipped: the generator anchors J2's north face to Edge.Cuts
after placement (see `gen_qreg_pcb.py`, `if ref == 'J2'`), so its PLACE entry
is a seed rather than a result.  The test still requires J2 to be within
2.0 mm of the seed - close enough that a wrong seed cannot hide, far enough
that the anchoring is allowed to do its job.
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
TOL = 0.005                       # mm; the tables are exact, not approximate
ANCHORED = {'J2': 2.0}            # ref -> how far the anchoring may move it


class _NS(object):
    pass


def _load_generator():
    """Read the source and exec it. NOT importlib.

    The importlib version of this was caught using a stale
    __pycache__/gen_qreg_pcb.*.pyc during its own fault-injection run: the
    test reported a divergence that the source on disk no longer had. A
    verification tool that can read a file other than the one on disk is the
    failure this repository keeps finding, one level up. exec() of the text
    cannot do that.
    """
    src = os.path.join(HERE, 'gen_qreg_pcb.py')
    ns = _NS()
    g = {'__file__': src, '__name__': 'gen_qreg_pcb_under_test'}
    with open(src) as fh:
        code = fh.read()
    try:
        exec(compile(code, src, 'exec'), g)
    except SystemExit:            # the generator's __main__ guard
        pass
    for k, v in g.items():
        setattr(ns, k, v)
    return ns


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'qreg.kicad_pcb')
    gen = _load_generator()
    bd = pcbnew.LoadBoard(path)
    board = {}
    for f in bd.GetFootprints():
        p = f.GetPosition()
        board[f.GetReference()] = (pcbnew.ToMM(p.x) - 40.0, pcbnew.ToMM(p.y) - 40.0)

    want = {}
    for ref, v in gen.PLACE.items():
        want[ref] = (float(v[0]), float(v[1]))
    for i, (x, y) in enumerate(gen.MOUNTING_HOLES, 1):
        want['H%d' % i] = (float(x), float(y))
    for i, (x, y) in enumerate(gen.FIDUCIALS, 1):
        want['FID%d' % i] = (float(x), float(y))

    bad = 0
    for ref in sorted(want):
        if ref not in board:
            print('  %-6s in the generator, NOT ON THE BOARD' % ref)
            bad += 1
            continue
        wx, wy = want[ref]
        bx, by = board[ref]
        d = ((bx - wx) ** 2 + (by - wy) ** 2) ** 0.5
        lim = ANCHORED.get(ref, TOL)
        if d > lim:
            print('  %-6s generator (%.3f, %.3f) vs board (%.3f, %.3f) - '
                  '%.3f mm apart, limit %.3f' % (ref, wx, wy, bx, by, d, lim))
            bad += 1
    # A footprint on the board that the generator does not know about would
    # come back as a MISSING FOOTPRINT the moment anyone regenerated, so it is
    # a divergence in the other direction and is reported as one. G1 (the
    # silkscreen logo) is placed by a separate branch of the generator and is
    # the one legitimate absence.
    for ref in sorted(board):
        if ref not in want and ref != 'G1':
            print('  %-6s ON THE BOARD, not in the generator tables' % ref)
            bad += 1

    print('PLACE/MOUNTING_HOLES/FIDUCIALS vs board: %s (%d divergences, '
          '%d refs checked)' % ('MATCH' if not bad else 'DIVERGED', bad, len(want)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
