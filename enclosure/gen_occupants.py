#!/usr/bin/env python3
"""Generate enclosure/occupants.scad from schematics/qreg.kicad_pcb.

Run as `python3 enclosure/gen_occupants.py`. Emits OCC_TOP (top-side bodies),
OCC_BOT (one box per through-hole solder joint, below the board) and
OCC_ANCHOR (footprint centres, both sides), all in the board frame, for the
fit-check gates in case.scad.

Body extent is pads union F.SilkS, not F.Fab or F.CrtYd: U1's F.Fab is a
31.6 x 43.2 mm antenna keep-out rectangle rather than the module body.

Heights are the one thing the PCB does not contain. They live in HEIGHTS below
and are all unverified; head_h in case.scad rests on JST_MATED.
"""
import math, re, sys, pathlib

HERE = pathlib.Path(__file__).resolve().parent
PCB  = HERE.parent / "schematics" / "qreg.kicad_pcb"
OUT  = HERE / "occupants.scad"

# --- the numbers the PCB cannot tell us -------------------------------
# UNMEASURED. No JST drawing is on disk; docs/REVB-INTERFACE.md 4 and 7 budget
# the case headroom on 5.75. For a collision gate the larger figure is the safe
# one: too tall reports a false failure, too short reports a false pass.
# ACTION: measure a mated S2B-PH-SM4-TB + PHR-2, or put the JST drawing in
# docs/datasheets/.
JST_MATED = 5.75
HEIGHTS = {
    "U1": 2.6, "J2": 3.3, "J3": JST_MATED, "J4": JST_MATED, "J5": 1.5,
    "SW1": 5.0, "SW2": 5.0,
    # Kailh Choc v1, drawing CPG135001D01: 5.00 housing + 0.50 rim.
    "SW3": 5.5,
}
DEFAULT_H  = 2.0    # blanket height for parts with no entry in HEIGHTS

# Modelled lead protrusion below the board, in mm: 1.5 mm of lead, trimmed
# before soldering per enclosure/SPEC.md 6.3a, plus 0.3 mm for a bead at the
# tip. Withdrawing that spec puts the figure at IPC-A-610 class 2/3's 2.5 mm
# maximum + 0.3 = 2.8, which does not clear the east rocker's wire corridor.
# UNVERIFIED against a copy of IPC-A-610. ACTION: confirm against the standard.
THT_DROP   = 1.8

# Moulded posts that pass through the board's non-plated holes, by reference:
# {drill diameter: post diameter}, and how far they stand below the board.
# Kailh Choc v1, drawing CPG135001D01: posts 2.65 mm below the seating plane,
# through a board of 1.44 mm at its thinnest.
POSTS = {"SW3": {3.45: 3.20, 1.90: 1.80}}
POST_DROP = 2.65 - 1.44

# Edge.Cuts origin -> board (0,0). Edge.Cuts vertices (40,40) (110,40)
# (136,66) (136,108) (40,108) are board (0,0) (70,0) (96,26) (96,68) (0,68).
X0, Y0 = 40.0, 40.0


def blocks(s, tag):
    i = 0
    while True:
        j = s.find("(" + tag + " ", i)
        if j < 0:
            return
        d, k = 0, j
        while True:
            if s[k] == "(":
                d += 1
            elif s[k] == ")":
                d -= 1
                if d == 0:
                    break
            k += 1
        yield s[j:k + 1]
        i = k + 1


def rot_pts(pts, fx, fy, rot):
    r = math.radians(-rot)
    c, sn = math.cos(r), math.sin(r)
    return [(fx + px * c - py * sn - X0, fy + px * sn + py * c - Y0)
            for px, py in pts]


def main():
    s = PCB.read_text()
    tops, bots, defaulted, anchors = [], [], [], []
    for f in blocks(s, "footprint"):
        m = re.search(r'\(property "Reference" "([^"]+)"', f)
        ref = m.group(1) if m else "?"
        at = re.search(r"\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", f)
        if not at:
            continue
        fx, fy, rot = float(at.group(1)), float(at.group(2)), float(at.group(3) or 0)

        # Every footprint's centre in the board frame, whichever side it is
        # on. Back-side SMT has no F.SilkS and so never reaches OCC_TOP, so
        # this is how the enclosure gets an anchor for RT1 and BZ1.
        lay = re.search(r'\(layer "([^"]+)"\)', f)
        anchors.append((ref, fx - X0, fy - Y0,
                        "B" if lay and lay.group(1).startswith("B.") else "F"))

        pads, tht_pads = [], []
        for p in re.finditer(
                r'\(pad "[^"]*" (\S+) \S+[\s\S]{0,240}?'
                r"\(at ([-\d.]+) ([-\d.]+)[^)]*\)\s*\(size ([-\d.]+) ([-\d.]+)\)", f):
            kind = p.group(1)
            px, py = float(p.group(2)), float(p.group(3))
            w, h = float(p.group(4)), float(p.group(5))
            corners = [(px - w / 2, py - h / 2), (px + w / 2, py + h / 2),
                       (px - w / 2, py + h / 2), (px + w / 2, py - h / 2)]
            pads += corners
            if kind == "thru_hole":
                tht_pads.append(corners)

        silk = []
        for g in re.finditer(r'\(fp_(?:line|rect|poly)([\s\S]{0,600}?)\(layer "F\.SilkS"', f):
            silk += [(float(a), float(b)) for a, b in
                     re.findall(r"\((?:start|end|xy) ([-\d.]+) ([-\d.]+)\)", g.group(1))]

        body = rot_pts(pads + silk, fx, fy, rot)
        if not body:
            continue
        bx0 = min(p[0] for p in body); bx1 = max(p[0] for p in body)
        by0 = min(p[1] for p in body); by1 = max(p[1] for p in body)
        h = HEIGHTS.get(ref)
        if h is None:
            # No measured height: left to the blanket in case.scad, which
            # keeps its bare zones (foam pads, LED sleeves). Emitting a box
            # per passive instead collides with the light-guide sleeves.
            defaulted.append(ref)
        else:
            tops.append((ref, bx0, by0, bx1, by1, h))

        for p in re.finditer(
                r'\(pad "[^"]*" np_thru_hole circle\s*\(at ([-\d.]+) ([-\d.]+)[^)]*\)'
                r'\s*\(size [^)]*\)\s*\(drill ([-\d.]+)\)', f):
            d = POSTS.get(ref, {}).get(float(p.group(3)))
            if d is None:
                continue
            (cx, cy), = rot_pts([(float(p.group(1)), float(p.group(2)))], fx, fy, rot)
            bots.append((ref, cx - d/2, cy - d/2, cx + d/2, cy + d/2, POST_DROP))

        # One box per through-hole pad, not one round all of them: the
        # bounding box of a footprint's pads includes the empty space between
        # the joints, which for SW3 is where the east rocker's terminals run.
        # See enclosure/SPEC.md 6.3.
        for pad in tht_pads:
            t = rot_pts(pad, fx, fy, rot)
            bots.append((ref,
                         min(p[0] for p in t), min(p[1] for p in t),
                         max(p[0] for p in t), max(p[1] for p in t), THT_DROP))

    tops.sort(); bots.sort(); anchors.sort()
    L = []
    L.append("// GENERATED by gen_occupants.py from schematics/qreg.kicad_pcb.")
    L.append("// DO NOT EDIT BY HAND -- regenerate:  python3 gen_occupants.py")
    L.append("// Body extent = pads union F.SilkS (NOT F.Fab/F.CrtYd: U1's is an")
    L.append("// antenna keep-out rectangle, not the module body).")
    L.append("// Heights are NOT in the PCB -- see HEIGHTS in the generator; all")
    L.append("// of them are unverified, and head_h depends on the JST figure.")
    L.append("")
    L.append("// [ref, x0, y0, x1, y1, height]  board frame, sitting ON the board")
    L.append("OCC_TOP = [")
    for r in tops:
        L.append("  [\"%s\", %7.3f, %7.3f, %7.3f, %7.3f, %5.2f]," % r)
    L.append("];")
    L.append("")
    L.append("// [ref, x0, y0, x1, y1, drop]  through-hole solder joints and moulded")
    L.append("// switch posts, BELOW the board.")
    L.append("OCC_BOT = [")
    for r in bots:
        L.append("  [\"%s\", %7.3f, %7.3f, %7.3f, %7.3f, %5.2f]," % r)
    L.append("];")
    L.append("")
    L.append("// [ref, x, y, side]  FOOTPRINT CENTRES, board frame, both sides.")
    L.append("// The enclosure reads its board anchors from here rather than")
    L.append("// hand-typing them -- see occ_anchor() in case.scad. Back-side SMT")
    L.append("// has no F.SilkS and so never reaches OCC_TOP, so RT1 and BZ1")
    L.append("// come from here and not from OCC_TOP.")
    L.append("OCC_ANCHOR = [")
    for r in anchors:
        L.append("  [\"%s\", %7.3f, %7.3f, \"%s\"]," % r)
    L.append("];")
    L.append("")
    OUT.write_text("\n".join(L) + "\n")

    print("wrote %s" % OUT)
    print("  %d top-side bodies, %d through-hole footprints, %d anchors"
          % (len(tops), len(bots), len(anchors)))
    print("  %d parts have NO measured height -> left to the %.1f mm blanket"
          % (len(defaulted), DEFAULT_H))
    tall = sorted([t for t in tops if t[5] > DEFAULT_H], key=lambda t: -t[5])
    print("\n  tallest (all UNMEASURED, from the old hand list):")
    for t in tall:
        print("    %-4s %.2f mm" % (t[0], t[5]))
    print("\n  through-hole, protruding %.1f mm below the board (UNMEASURED):" % THT_DROP)
    for b in bots:
        print("    %-4s board x %.2f..%.2f  y %.2f..%.2f" % (b[0], b[1], b[3], b[2], b[4]))


if __name__ == "__main__":
    main()
