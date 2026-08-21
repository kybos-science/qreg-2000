#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
# SPDX-License-Identifier: Apache-2.0
"""Printability check for the enclosure STLs — guards the KYB-26 class of bug.

    uv run python3 host/stlcheck.py enclosure/stl/*.stl

SPEC, the enclosure README and the print brief all claimed the parts printed
support-free. For the lid that was false for eight design rounds: face-down it
rested on the 17 x 17 mm die plateau while 3,073 mm2 of face — 79% of the part —
floated 0.9 mm in the air. Nobody had sliced it. A print bureau caught it.

Nothing in CAD shows this. It only appears when something tries to lay plastic
into the shape. So: measure it.

Reports, per file:

  bed contact   downward-facing area at the lowest Z. A part resting on a small
                pad while most of its area floats above cannot bridge — bridging
                needs anchors on both sides.

  floating      downward-facing horizontal area ABOVE the bed, bucketed by
                height. Narrow spans between anchors are fine (debossed text
                prints cleanly as 1-1.5 mm bridges); large areas are not.

  overhangs     sloped faces steeper than 45 degrees. Exact-45 chamfers read as
                ~45.1 through OpenSCAD's eps-hull idiom, so a tolerance applies.

  manifold      every edge used exactly twice. Slicers usually repair small
                violations silently, but not every toolchain is tolerant.
"""
import glob
import sys
from collections import Counter, defaultdict

FLAT_TOL = 0.01       # mm, height span below which a facet counts as horizontal
BED_TOL = 0.01        # mm, distance from the minimum Z that counts as on the bed
STEEP = 0.7071        # cos(45deg); normals below -this face down harder than 45
STEEP_TOL = 0.71      # tolerance so exact-45 chamfers do not all trip


def read_stl(path):
    """Return list of (v1, v2, v3). Handles ASCII and binary."""
    with open(path, "rb") as f:
        head = f.read(84)
        f.seek(0)
        raw = f.read()
    if not raw.lstrip()[:5].lower().startswith(b"solid") or b"facet" not in raw[:512]:
        import struct
        n = struct.unpack("<I", head[80:84])[0]
        if len(raw) == 84 + n * 50:
            tris = []
            for i in range(n):
                off = 84 + i * 50
                v = struct.unpack("<12f", raw[off:off + 48])
                tris.append((v[3:6], v[6:9], v[9:12]))
            return tris
    tris, vs = [], []
    for line in raw.decode("utf-8", "replace").splitlines():
        s = line.strip()
        if s.startswith("vertex"):
            vs.append(tuple(float(x) for x in s.split()[1:4]))
            if len(vs) == 3:
                tris.append(tuple(vs))
                vs = []
    return tris


def area_and_normal(t):
    (x1, y1, z1), (x2, y2, z2), (x3, y3, z3) = t
    ax, ay, az = x2 - x1, y2 - y1, z2 - z1
    bx, by, bz = x3 - x1, y3 - y1, z3 - z1
    cx = ay * bz - az * by
    cy = az * bx - ax * bz
    cz = ax * by - ay * bx
    n = (cx * cx + cy * cy + cz * cz) ** 0.5
    return n / 2, cz, (cz / n if n else 0.0)


def check(path):
    tris = read_stl(path)
    if not tris:
        print(f"{path}: no triangles")
        return
    zs = [v[2] for t in tris for v in t]
    xs = [v[0] for t in tris for v in t]
    ys = [v[1] for t in tris for v in t]
    zmin = min(zs)

    bed = 0.0
    floating = defaultdict(float)
    steep = 0.0
    vol = 0.0
    edges = Counter()

    for t in tris:
        a, cz, nz = area_and_normal(t)
        (x1, y1, z1), (x2, y2, z2), (x3, y3, z3) = t
        vol += (x1 * (y2 * z3 - y3 * z2) - x2 * (y1 * z3 - y3 * z1)
                + x3 * (y1 * z2 - y2 * z1)) / 6.0
        zt = [z1, z2, z3]
        flat = max(zt) - min(zt) < FLAT_TOL
        if flat and cz < 0:
            if abs(min(zt) - zmin) < BED_TOL:
                bed += a
            else:
                floating[round(min(zt) - zmin, 2)] += a
        elif not flat and nz < -STEEP_TOL:
            steep += a
        for i in range(3):
            p, q = t[i], t[(i + 1) % 3]
            edges[(p, q) if p < q else (q, p)] += 1

    counts = Counter(edges.values())
    manifold = set(counts) == {2}
    total_float = sum(floating.values())

    print(f"{path}")
    print(f"  {len(tris):,} tris   bbox {max(xs)-min(xs):.2f} x "
          f"{max(ys)-min(ys):.2f} x {max(zs)-zmin:.2f} mm   "
          f"volume {abs(vol)/1000:.3f} cm3")
    print(f"  bed contact   {bed:9.1f} mm2")
    if floating:
        print(f"  floating      {total_float:9.1f} mm2 above the bed:")
        for h in sorted(floating):
            flag = "  <-- LARGE" if floating[h] > 200 else ""
            print(f"       Z+{h:6.2f}  {floating[h]:8.1f} mm2{flag}")
    else:
        print("  floating            0.0 mm2")
    print(f"  overhangs >45 {steep:9.1f} mm2")
    print(f"  manifold      {'clean' if manifold else 'NON-MANIFOLD ' + str(dict(counts))}")

    if bed and total_float > bed:
        print("  ** more area floats than rests on the bed — this needs supports **")
    print()


def main():
    args = sys.argv[1:]
    if not args:
        args = sorted(glob.glob("enclosure/stl/*.stl"))
    if not args:
        sys.exit(__doc__)
    for pattern in args:
        for path in sorted(glob.glob(pattern)) or [pattern]:
            check(path)


if __name__ == "__main__":
    main()
