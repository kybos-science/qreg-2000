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
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, 'qreg.kicad_pcb')
SOFT_AREAS = {'AnalogCore', 'HVPump'}   # net-blind: policed by qreg.kicad_dru
PLANE_LAYER = 'GND'                     # In1.Cu's name on this board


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

    # SECOND DSN DEFECT, and this one is worse than the rule areas.
    # KiCad writes EVERY copper layer as "(type signal)", including In1.Cu,
    # which this design defines as a SOLID UNBROKEN GND REFERENCE with no
    # routing on it at all. Freerouting believes the file, not the docstring,
    # and treats the reference plane as a free layer: the first routed rev B
    # came back with 128 segments and 698 mm of track across 36 non-GND nets
    # on In1 - including USB_DM/USB_DP and the front end's own N_AV, N_CMP and
    # N_REF - while B.Cu got 14 segments. That is a carved-up reference plane
    # under the analogue section, i.e. the classic radiated-emissions failure
    # the four-layer stack existed to avoid, and DRC says nothing about it
    # because nothing is technically violated.
    # Retyping the layer to "power" is what actually stops the router.
    text = open(out).read()
    before = text
    text = re.sub(r'(\(layer ' + re.escape(PLANE_LAYER) + r'\s*\n\s*\(type )signal(\))',
                  r'\1power\2', text, count=1)
    if text == before:
        raise SystemExit(f'could not retype layer {PLANE_LAYER!r} to power in {out}')
    open(out, 'w').write(text)

    print(f'exported {out}; dropped soft rule areas: {dropped or "none"}; '
          f'retyped {PLANE_LAYER} -> power (no routing on the reference plane)')
    print('board on disk unchanged (no SaveBoard) - the .dru rules still apply '
          'to whatever the router hands back.')


if __name__ == '__main__':
    main()
