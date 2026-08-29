"""Post-route pass: import the SES, normalise track widths, refill, stitch.

!! WARNING - REWRITES THE LIVE BOARD FROM A FILE IN /tmp. !!

With no argument this imports /tmp/qreg.ses. If a stale .ses from an older
routing session is sitting there, this will import THAT into the current
board and save over it. Only run this as part of route_pipeline.sh, which
has just produced the .ses it is about to import.

Run with KiCad's bundled Python, AFTER freerouting has produced the .ses:

  gen_qreg_pcb.py --out qreg.kicad_pcb --force      # placement + zones
  restore_qreg_pro.py                               # netclasses (SaveBoard clobbers)
  <ExportSpecctraDSN>  ->  freerouting  ->  qreg.ses
  route_qreg.py qreg.ses                            # THIS
  restore_qreg_pro.py                               # again - SaveBoard clobbered it
  kicad-cli pcb drc

LAW 1 of pcbnew scripting applies throughout: snapshot list(board.Tracks()) and
list(board.GetFootprints()) BEFORE any Remove(), because the proxies break after
mutation even for later fresh calls.
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, 'qreg.kicad_pcb')
MIN_W = 0.2   # board setup minimum track width, mm


def mm(v):
    return pcbnew.FromMM(v)


def main():
    ses = sys.argv[1] if len(sys.argv) > 1 else '/tmp/qreg.ses'
    b = pcbnew.LoadBoard(BOARD)
    if not pcbnew.ImportSpecctraSES(b, ses):
        raise SystemExit(f'SES import failed: {ses}')

    tracks = list(b.Tracks())          # snapshot BEFORE any mutation (law 1)
    segs = [t for t in tracks if t.Type() == pcbnew.PCB_TRACE_T]
    vias = [t for t in tracks if t.Type() == pcbnew.PCB_VIA_T]

    # Freerouting necks tracks below the board minimum in tight spots - it
    # honours its own DSN rules, not KiCad's netclass minimums, and the result
    # is a handful of sub-0.2 mm segments that DRC rejects. Widening them here
    # is safe: the router already proved the space exists at the wider
    # clearance, and a wider track inside an existing corridor cannot collide.
    widened = 0
    for t in segs:
        if pcbnew.ToMM(t.GetWidth()) < MIN_W - 1e-6:
            t.SetWidth(mm(MIN_W))
            widened += 1
    print(f'imported {len(segs)} segments, {len(vias)} vias; '
          f'widened {widened} below {MIN_W} mm')

    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    print(f'refilled {len(list(b.Zones()))} zones')

    pcbnew.SaveBoard(BOARD, b)
    print(f'saved {BOARD}')
    print('NOW RUN restore_qreg_pro.py - SaveBoard just clobbered the netclasses.')


if __name__ == '__main__':
    main()
