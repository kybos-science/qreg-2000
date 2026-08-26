"""Export a Specctra DSN for autorouting, minus the SOFT rule areas.

WHY THIS EXISTS - a trap that cost a full routing cycle to find:

KiCad's DSN exporter writes EVERY rule area out as an unconditional Specctra
`(keepout ...)` on every layer it occupies, and it does this REGARDLESS of the
area's disallow flags. AnalogCore and HVPump both carry all their flags OFF on
purpose - they are net-blind, so switching them on would ban each section's own
tracks, and the actual policing is done by net-aware rules in qreg.kicad_dru.
KiCad's own DRC honours that distinction. The DSN export does not.

The result is silent and looks like a router failure: freerouting is forbidden
from placing copper anywhere in the analog sanctuary or the HV compartment, so
+5VA, N_AV, N_CMP, N_BASE, N_COLL, N_EMIT, +18V, +HV_RAW, N_SW and N_FB all
come back unrouted, and nothing in any log says why.

So the routing copy drops the two SOFT areas and keeps AntennaKeepout, which is
genuinely absolute - there is no legitimate copper under a radiator, and the
router must be told so.

The board on disk is NOT modified: the zones are removed from an in-memory copy
only, and this script never calls SaveBoard. The .dru rules still police the
imported result, so a route that wanders into the sanctuary is caught by DRC
rather than permitted.

Run with KiCad's bundled Python:
  export_qreg_dsn.py [out.dsn]
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, 'qreg.kicad_pcb')
SOFT_AREAS = {'AnalogCore', 'HVPump'}   # net-blind: policed by qreg.kicad_dru


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/qreg.dsn'
    b = pcbnew.LoadBoard(BOARD)

    # Law 1: snapshot before mutation. Zone proxies break after Remove(),
    # even for later fresh calls.
    zones = list(b.Zones())
    dropped = []
    for z in zones:
        if z.GetIsRuleArea() and z.GetZoneName() in SOFT_AREAS:
            dropped.append(z.GetZoneName())
            b.Remove(z)

    if not pcbnew.ExportSpecctraDSN(b, out):
        raise SystemExit(f'DSN export failed: {out}')
    print(f'exported {out}; dropped soft rule areas: {dropped or "none"}')
    print('board on disk unchanged (no SaveBoard) - the .dru rules still apply '
          'to whatever the router hands back.')


if __name__ == '__main__':
    main()
