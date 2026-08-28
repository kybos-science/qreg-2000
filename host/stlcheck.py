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


# ---------------------------------------------------------------------
# MANIFEST MODE — the liveness half, added 2026-08-28 after base() was
# found to have been exporting an empty tray for the life of the file.
#
# Everything above this line measures whether a part can be PRINTED. None of
# it notices whether the part is still THERE. The bay vanished, every gate
# passed, and the STL that shipped was 12.30 mm tall where it had to be
# 12.70 — one number, visible from outside, that nobody was reading.
#
# The expected numbers are not typed here. case.scad EMITS them
# (`-D part="manifest"`), so the check compares the exported solid against
# what the model claims about itself and cannot drift from it. max z and
# shell count are pass/fail; volume is advisory, because a legitimate design
# change moves it and a check people learn to ignore is worse than none.
def shells(tris):
    """Connected components by shared vertices."""
    par = {}

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    vid = {}
    for t in tris:
        for v in t:
            if v not in vid:
                vid[v] = len(vid)
                par[vid[v]] = vid[v]
    for t in tris:
        a, b, c = (vid[v] for v in t)
        for x, y in ((a, b), (b, c)):
            rx, ry = find(x), find(y)
            if rx != ry:
                par[rx] = ry
    return len({find(i) for i in vid.values()})


def signed_volume(tris):
    s = 0.0
    for a, b, c in tris:
        s += (a[0] * (b[1] * c[2] - c[1] * b[2])
              - a[1] * (b[0] * c[2] - c[0] * b[2])
              + a[2] * (b[0] * c[1] - c[0] * b[1])) / 6.0
    return abs(s)


def check_manifest(path, files):
    want = {}
    for line in open(path):
        p = line.replace('ECHO:', '').replace('"', '').split()
        if len(p) == 4 and p[0] == 'MANIFEST':
            want[p[1]] = (float(p[2]), int(p[3]))
    if not want:
        print('manifest: no MANIFEST lines found in %s' % path)
        return 1
    by_name = {}
    for f in files:
        n = f.split('qreg2000-')[-1].rsplit('.', 1)[0]
        by_name[n] = f
    rc = 0
    print('manifest (expected values emitted by case.scad itself)')
    for name in sorted(want):
        max_z, nsh = want[name]
        f = by_name.get(name)
        if f is None:
            print('  \033[31mx\033[0m %-6s NO STL EXPORTED' % name)
            rc = 1
            continue
        tris = read_stl(f)
        got_z = max(v[2] for t in tris for v in t)
        got_s = shells(tris)
        vol = signed_volume(tris)
        bad = []
        if abs(got_z - max_z) > 0.02:
            bad.append('max z %.3f, want %.3f' % (got_z, max_z))
        if got_s != nsh:
            bad.append('%d shells, want %d' % (got_s, nsh))
        if bad:
            print('  \033[31mx\033[0m %-6s %s' % (name, '; '.join(bad)))
            rc = 1
        else:
            print('  \033[32mv\033[0m %-6s max z %7.3f  shells %d  '
                  '(volume %.0f mm3, advisory)' % (name, got_z, got_s, vol))
    print('manifest: ' + ('PASS' if rc == 0 else 'FAIL'))
    return rc


def main():
    args = sys.argv[1:]
    if args and args[0] == '--manifest':
        return sys.exit(check_manifest(args[1], sum((glob.glob(a) for a in args[2:]), [])))
    if not args:
        args = sorted(glob.glob("enclosure/stl/*.stl"))
    if not args:
        sys.exit(__doc__)
    for pattern in args:
        for path in sorted(glob.glob(pattern)) or [pattern]:
            check(path)


if __name__ == "__main__":
    main()
