#!/usr/bin/env python3
"""Generate enclosure/occupants.scad from schematics/qreg.kicad_pcb.

Why this exists (KYB fit test, 2026-08-25): occ_components() in case.scad
was a hand-typed list of boxes.  It passed every fitcheck run while missing
three real things the first physical assembly found in one evening:

  * nothing below the board at all -> J4's through-hole solder joints,
    which land on the rocker body and jack the board up;
  * no rocker terminals or their soldered wires;
  * U1's extent copied as 73.50 when the PCB silkscreen says 73.65.

A hand-maintained model of a file that already exists is a model that
drifts.  This reads the board.

BODY EXTENT = pads union F.SilkS.  Deliberately NOT F.Fab or F.CrtYd:
U1's are a 31.6 x 43.2 mm ANTENNA KEEP-OUT rectangle, not the module, and
using them would have the module swallowing half the case.

HEIGHTS are the one thing the PCB does not contain.  They live in HEIGHTS
below, carried over from the old hand list, and every one of them is
UNVERIFIED -- see the warning this script prints.  head_h (5.1) rests
entirely on JST_MATED being right.
"""
import math, re, sys, pathlib

HERE = pathlib.Path(__file__).resolve().parent
PCB  = HERE.parent / "schematics" / "qreg.kicad_pcb"
OUT  = HERE / "occupants.scad"

# --- the numbers the PCB cannot tell us -------------------------------
# Carried from the old hand-typed occ_components().  NOT MEASURED.
JST_MATED = 5.75    # RE-DERIVED 2026-08-27. THE REPO DISAGREED WITH
                    # ITSELF: this constant said 5.0 ("measured by the
                    # owner on the real mated pair, 2026-08-25") while
                    # docs/REVB-INTERFACE.md 4 and 7 both budget 5.75 and
                    # size the case headroom on it. NEITHER HAS A JST
                    # DRAWING ON DISK: docs/datasheets/ holds eleven PDFs
                    # (DMG9926UDM, ESP32-C6-MINI-1, LM2775, LM393,
                    # MCP73833-4, PCA9955B, PMEG2010AEH, RS601HL-rocker,
                    # S-8240A, TLV755P, TPS2595) and not one of them is a
                    # connector drawing. This comment said "holds exactly
                    # one file, the rocker drawing" until 2026-08-29 -- true
                    # when written, false since ten PDFs landed, and wrong
                    # in the direction that matters: it told the next reader
                    # not to bother looking in a directory that is now
                    # populated. The finding is unchanged; the reason given
                    # for it was not. For a COLLISION gate
                    # the larger number is the safe one: an occupant that
                    # is too tall reports a false failure, an occupant
                    # that is too short reports a false PASS, and this
                    # project has already shipped one of those. Taking
                    # 5.75 until a caliper or a JST drawing settles it.
                    # ACTION: measure a mated S2B-PH-SM4-TB + PHR-2, or
                    # put the JST drawing in docs/datasheets/.
HEIGHTS = {
    "U1": 2.6, "J2": 3.3, "J3": JST_MATED, "J4": JST_MATED, "J5": 1.5,
    "SW1": 4.3, "SW2": 4.3, "SW3": 3.5,
}
DEFAULT_H  = 2.0    # the old "everything-else blanket"
THT_DROP   = 1.8    # THE SPECIFIED MAXIMUM, not the unspecified one.
                    # SW3's lead protrusion is a CONTROLLED DIMENSION as of
                    # 2026-08-28 -- trimmed to <= 1.5 mm before soldering
                    # (enclosure/SPEC.md 6.3a, and REVB-INTERFACE.md's SW3
                    # row) -- so the modelled drop is 1.5 + 0.3 for a bead
                    # at the tip. The gate checks the product as specified.
                    #
                    # WITHOUT that spec the figure is 2.8 (below), and 2.8
                    # DOES NOT CLEAR: at 2.8 the joints reach z 9.90 and the
                    # east rocker's wire corridor tops out at 10.00, which
                    # `internal` reports as a 0.21 mm3 collision. That is not
                    # a modelling artefact, it is the spec earning its keep --
                    # the one number the requirement exists to bound. If the
                    # spec is ever withdrawn, put 2.8 back and the gate will
                    # say so out loud instead of leaving it to a paragraph.
                    #
                    # RAISED 2026-08-28 from 2.0 (an owner estimate) to the
                    # WORST CASE A SPECIFICATION ALLOWS, because the east
                    # rocker seat's tightest clearance is against exactly
                    # this dimension and an estimate is not something to
                    # design a shipping product against.
                    #   IPC-A-610 class 2/3, supported holes: maximum lead
                    #   protrusion 2.5 mm  +  0.3 mm for a solder bead at
                    #   the lead tip                        = 2.8
                    # UNVERIFIED against a copy of the standard -- docs/
                    # datasheets/ holds eleven component PDFs and NO COPY OF
                    # IPC-A-610 (it is a paid standard; see the JST note
                    # above for the file list, and note that this comment
                    # also claimed "exactly one file" until 2026-08-29)
                    # -- so this is cited, not confirmed, and is
                    # flagged like every other height here. It is the
                    # conservative direction: if the real limit is tighter,
                    # the gate is merely stricter than it needs to be.
                    # ACTION: confirm against IPC-A-610.

X0, Y0 = 40.0, 40.0          # Edge.Cuts origin -> board (0,0). Was 50,50, which
                             # predates the 96x68 outline: every occupant was
                             # 10 mm off in BOTH axes and all three gates were
                             # checking geometry that does not exist. Verified
                             # against Edge.Cuts vertices (40,40) (110,40)
                             # (136,66) (136,108) (40,108) = board (0,0) (70,0)
                             # (96,26) (96,68) (0,68), and against U1 at
                             # (79.288, 16.712) rot -45 per REVB-INTERFACE.md 2.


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

        # ANCHORS. Every footprint's centre, in the board frame, whichever
        # side it is on. The enclosure hand-typed four of these (rt1, bz1,
        # j3, j4_built) because back-side SMT has no F.SilkS and so never
        # reached OCC_TOP -- which made them a silent drift channel: the
        # board could move RT1 and every gate would still pass, because the
        # enclosure was checking against a number in its own file rather
        # than against the board. Emitting the centres costs nothing and
        # closes it. A4 (RT1 -> 45,37) is what forced the issue.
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
            # No measured height -> do NOT invent one. These stay covered by
            # the 2.0 mm blanket in case.scad, exactly as before, including
            # its documented bare zones (foam pads, LED sleeves). Emitting a
            # 2.0 box per passive instead reported 24 phantom collisions
            # against the light-guide sleeves and the TP8/TP9 pads.
            defaulted.append(ref)
        else:
            tops.append((ref, bx0, by0, bx1, by1, h))

        # ONE BOX PER THROUGH-HOLE PAD, not one box round all of them.
        # The bounding box of a footprint's through-hole pads is not the
        # solder joints -- it is the joints plus the empty space between
        # them, and for SW3 that empty space is where the east rocker's
        # terminals run. The bbox said the terminals passed under a joint
        # with 1.075 mm to spare; the truth is that SW3's two joints sit at
        # model (85.70, 28.40) and (90.70, 26.30), the first is 1.90 mm west
        # of the terminal path entirely and the second clears the nearest
        # blade by 1.00 mm IN PLAN. A model that cannot tell those apart
        # cannot be used to judge the seat. See enclosure/SPEC.md 6.3.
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
    L.append("// [ref, x0, y0, x1, y1, drop]  through-hole solder joints, BELOW")
    L.append("// the board. The old hand model had none of these, which is how")
    L.append("// J4's joints landing on the rocker got through every gate.")
    L.append("OCC_BOT = [")
    for r in bots:
        L.append("  [\"%s\", %7.3f, %7.3f, %7.3f, %7.3f, %5.2f]," % r)
    L.append("];")
    L.append("")
    L.append("// [ref, x, y, side]  FOOTPRINT CENTRES, board frame, both sides.")
    L.append("// The enclosure reads its board anchors from here rather than")
    L.append("// hand-typing them -- see occ_anchor() in case.scad. Back-side SMT")
    L.append("// has no F.SilkS and so never reaches OCC_TOP, which is why RT1 and")
    L.append("// BZ1 were typed by hand and could have drifted from the board")
    L.append("// silently through every gate.")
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
