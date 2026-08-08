#!/usr/bin/env python3
"""Generate kybos_logo.kicad_mod — the Superposition Five mark as a KiCad 10
silkscreen footprint (F.SilkS), sized so the outer square is 12 mm.

Geometry mirrors brand/kybos-mark-mono.svg (viewBox 0 0 200 200, center 100,100).
Run:  python3 gen_kybos_logo_mod.py
"""

import math
from pathlib import Path

S = 12.0 / 144.0  # mm per SVG unit: 144-unit outer square -> 12 mm


def mm(v):
    return round(v * S, 4)


def pt(x_svg, y_svg):
    return mm(x_svg - 100), mm(y_svg - 100)


lines = [
    '(footprint "kybos_logo"',
    "\t(version 20260206)",
    '\t(generator "gen_kybos_logo_mod")',
    '\t(generator_version "10.0")',
    '\t(layer "F.SilkS")',
    "\t(attr board_only exclude_from_pos_files exclude_from_bom)",
    '\t(property "Reference" "G***"',
    "\t\t(at 0 8 0)",
    '\t\t(layer "F.SilkS")',
    "\t\t(hide yes)",
    "\t\t(effects (font (size 1 1) (thickness 0.15)))",
    "\t)",
    '\t(property "Value" "kybos_logo"',
    "\t\t(at 0 -8 0)",
    '\t\t(layer "F.Fab")',
    "\t\t(hide yes)",
    "\t\t(effects (font (size 1 1) (thickness 0.15)))",
    "\t)",
]


def stroke(width, fill="no", layer="F.SilkS"):
    return (
        f"\t\t(stroke (width {round(width, 4)}) (type solid))\n"
        f"\t\t(fill {fill})\n"
        f'\t\t(layer "{layer}")'
    )


def circle(cx, cy, r, width=0.12, fill="yes"):
    x, y = pt(cx, cy)
    lines.append(
        f"\t(fp_circle (center {x} {y}) (end {round(x + mm_r(r), 4)} {y})\n"
        + stroke(width, fill)
        + "\n\t)"
    )


def mm_r(r_svg):
    return r_svg * S


def seg(x1, y1, x2, y2, width_svg):
    ax, ay = pt(x1, y1)
    bx, by = pt(x2, y2)
    lines.append(
        f"\t(fp_line (start {ax} {ay}) (end {bx} {by})\n"
        + stroke(width_svg * S)
        + "\n\t)"
    )


def arc(sx, sy, mx, my, ex, ey, width_svg):
    ax, ay = pt(sx, sy)
    bx, by = pt(mx, my)
    cx, cy = pt(ex, ey)
    lines.append(
        f"\t(fp_arc (start {ax} {ay}) (mid {bx} {by}) (end {cx} {cy})\n"
        + stroke(width_svg * S)
        + "\n\t)"
    )


# --- rounded square: x,y in [28,172], corner radius 26, stroke 7 -----------
LO, HI, R, W_SQ = 28.0, 172.0, 26.0, 7.0
d = R * (1 - 1 / math.sqrt(2))  # sagitta offset for arc midpoints
seg(LO + R, LO, HI - R, LO, W_SQ)  # top
seg(HI, LO + R, HI, HI - R, W_SQ)  # right
seg(HI - R, HI, LO + R, HI, W_SQ)  # bottom
seg(LO, HI - R, LO, LO + R, W_SQ)  # left
arc(LO, LO + R, LO + d, LO + d, LO + R, LO, W_SQ)  # top-left
arc(HI - R, LO, HI - d, LO + d, HI, LO + R, W_SQ)  # top-right
arc(HI, HI - R, HI - d, HI - d, HI - R, HI, W_SQ)  # bottom-right
arc(LO + R, HI, LO + d, HI - d, LO, HI - R, W_SQ)  # bottom-left

# --- corner pips (filled) ---------------------------------------------------
for cx, cy in [(63, 63), (137, 63), (63, 137), (137, 137)]:
    circle(cx, cy, 11)

# --- orbit ellipses: rx=30 ry=11.5 rotated +/-58 deg, stroke 2.6 -----------
for theta_deg in (58, -58):
    theta = math.radians(theta_deg)
    pts = []
    n = 64
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 30 * math.cos(t)
        y = 11.5 * math.sin(t)
        xr = x * math.cos(theta) - y * math.sin(theta)
        yr = x * math.sin(theta) + y * math.cos(theta)
        pts.append(f"(xy {mm(xr + 0)} {mm(yr + 0)})")
    lines.append(
        "\t(fp_poly\n\t\t(pts\n\t\t\t"
        + " ".join(pts)
        + "\n\t\t)\n"
        + stroke(2.6 * S)
        + "\n\t)"
    )

# --- electron dots + center pip (filled) -----------------------------------
circle(114.9, 74.5, 4)
circle(85.1, 125.5, 4)
circle(100, 100, 7.5)

lines.append(")")

out = Path(__file__).parent / "kybos_logo.kicad_mod"
out.write_text("\n".join(lines) + "\n")
print(f"wrote {out} ({out.stat().st_size} bytes)")
