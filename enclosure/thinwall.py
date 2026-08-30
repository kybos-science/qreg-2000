#!/usr/bin/env python3
"""Wall-thickness measurement for the Kybos enclosure STLs.

WHY THIS EXISTS. JLC3DP's SLA quoter paints a thin-wall heatmap over an
uploaded plate -- red under 0.5 mm, yellow 0.5-1.2 -- and it painted this
enclosure's rims, the tile's edge and the whole die red. A heatmap is a
picture; a fit-test order is a decision. This measures the geometry.

THE METHOD, and its limits.
  A part is cut into parallel sections in all three axes at `--step` mm and
  each section is rasterised at `--px` mm/pixel. In a section, material is
  "thinner than t" exactly where a disc of radius t/2 does not fit -- the
  morphological OPENING, which is the same test the analysers use, run
  exactly rather than sampled by ray casts.

  A section measures thickness IN ITS OWN PLANE. A wall sliced across its
  face reads its true thickness; a wall sliced along it reads infinity. That
  is why all three axes are run: a feature is only genuinely thin if it is
  thin in the axis that crosses it, and taking the MINIMUM over the three
  families would invent thinness that is not there. So each axis is reported
  separately and read by what it is looking at:
     z sections  -> vertical walls, ribs, posts, bosses  (thickness in x,y)
     x, y sections -> floors, plates, skins, bevels      (thickness in z too)

  READING THE CURVE IS THE POINT, not any single number. A wall of constant
  thickness w contributes NOTHING below w and its whole area at w: a step.
  A feather edge -- a 45 deg facet dying into a rim, a V-groove's root --
  ramps to zero smoothly and contributes a little area at every threshold.
  So: a step in the curve is a real wall; a ramp is an edge. The two are
  printed side by side below and the step column is the one that matters.
"""
import sys, struct, argparse
import numpy as np
from scipy import ndimage


def read_stl(path):
    d = open(path, 'rb').read()
    if d[:5] == b'solid' and b'facet normal' in d[:2000]:
        v = [float(x) for ln in d.decode('utf8', 'replace').split('\n')
             if 'vertex' in ln for x in ln.split()[1:4]]
        return np.array(v, dtype=np.float64).reshape(-1, 3, 3)
    n = struct.unpack('<I', d[80:84])[0]
    a = np.frombuffer(d[84:84 + 50 * n], dtype=np.uint8).reshape(n, 50)
    return a[:, 12:48].copy().view('<f4').reshape(n, 3, 3).astype(np.float64)


def section_mask(tris, axis, c, lo, hi, px):
    """Raster of the solid's cross-section at <axis> = c, by scanline fill."""
    u, v = [i for i in range(3) if i != axis]
    # Each triangle that straddles the plane crosses it on exactly two of its
    # three edges. Collect BOTH crossings OF THE SAME TRIANGLE -- pairing
    # crossings by edge instead of by triangle silently stitches the section
    # out of segments that were never connected.
    d = tris[:, :, axis] - c
    hit = np.zeros((len(tris), 3), dtype=bool)
    pt = np.zeros((len(tris), 3, 2))
    for i in range(3):
        j = (i + 1) % 3
        d0, d1 = d[:, i], d[:, j]
        m = ((d0 <= 0) & (d1 > 0)) | ((d1 <= 0) & (d0 > 0))
        hit[:, i] = m
        if m.any():
            t = (d0[m] / (d0[m] - d1[m]))[:, None]
            e0 = tris[m][:, i][:, [u, v]]
            e1 = tris[m][:, j][:, [u, v]]
            pt[m, i] = e0 + t * (e1 - e0)
    keep = hit.sum(1) == 2
    if not keep.any():
        return None
    idx = np.nonzero(hit[keep])[1].reshape(-1, 2)
    rows = np.arange(keep.sum())
    pts = np.stack([pt[keep][rows, idx[:, 0]], pt[keep][rows, idx[:, 1]]], 1)
    nu = int(np.ceil((hi[0] - lo[0]) / px)) + 2
    nv = int(np.ceil((hi[1] - lo[1]) / px)) + 2
    grid = np.zeros((nv, nu), dtype=np.int8)
    # scanline parity fill along u, one raster row per v
    p0, p1 = pts[:, 0, :], pts[:, 1, :]
    vs = (np.arange(nv) + 0.5) * px + lo[1]
    y0, y1 = p0[:, 1], p1[:, 1]
    for j, yv in enumerate(vs):
        m = ((y0 <= yv) & (y1 > yv)) | ((y1 <= yv) & (y0 > yv))
        if not m.any():
            continue
        t = (yv - y0[m]) / (y1[m] - y0[m])
        xs = p0[m][:, 0] + t * (p1[m][:, 0] - p0[m][:, 0])
        xs = np.sort((xs - lo[0]) / px)
        for k in range(0, len(xs) - 1, 2):
            i0 = max(0, int(np.ceil(xs[k] - 0.5)))
            i1 = min(nu, int(np.ceil(xs[k + 1] - 0.5)))
            if i1 > i0:
                grid[j, i0:i1] = 1
    return grid.astype(bool)


def thin_area(mask, r_px):
    """Pixels where a disc of radius r_px does not fit (open, then subtract)."""
    if r_px < 0.5:
        return 0
    d = ndimage.distance_transform_edt(mask)
    core = d >= r_px
    if not core.any():
        return int(mask.sum())
    keep = ndimage.distance_transform_edt(~core) <= r_px
    return int((mask & ~keep).sum())


def run(path, step, px, ladder, axes="zxy", rng=None):
    tris = read_stl(path)
    lo, hi = tris.reshape(-1, 3).min(0), tris.reshape(-1, 3).max(0)
    out = {}
    for axis in [{"x": 0, "y": 1, "z": 2}[a] for a in axes]:
        uv = [i for i in range(3) if i != axis]
        tot = 0
        thin = {t: 0 for t in ladder}
        a0 = lo[axis] if rng is None else max(lo[axis], rng[0])
        a1 = hi[axis] if rng is None else min(hi[axis], rng[1])
        cs = np.arange(a0 + step / 2, a1, step)
        for c in cs:
            m = section_mask(tris, axis, c, lo[uv], hi[uv], px)
            if m is None or not m.any():
                continue
            tot += int(m.sum())
            for t in ladder:
                thin[t] += thin_area(m, (t / 2) / px)
        out["xyz"[axis]] = (tot, thin)
    return out, lo, hi


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stl", nargs="+")
    ap.add_argument("--step", type=float, default=0.5)
    ap.add_argument("--px", type=float, default=0.03)
    ap.add_argument("--axes", default="zxy")
    ap.add_argument("--range", default=None, help="lo:hi on the section axis")
    ap.add_argument("--ladder", default=None, help="comma-separated mm")
    a = ap.parse_args()
    ladder = ([float(x) for x in a.ladder.split(",")] if a.ladder
              else [0.2, 0.3, 0.4, 0.5, 0.7, 0.9, 1.2, 1.6, 2.0])
    rng = ([float(x) for x in a.range.split(":")] if a.range else None)
    print("material thinner than t, as %% of the section area, per axis")
    print("a STEP between two columns is a wall of that thickness;")
    print("a smooth RAMP from 0 is a feather edge.\n")
    print("%-22s %-3s %s" % ("part", "ax",
          " ".join("%6.2f" % t for t in ladder)))
    for p in a.stl:
        res, lo, hi = run(p, a.step, a.px, ladder, a.axes, rng)
        name = p.split("/")[-1].replace("qreg2000-", "").replace(".stl", "")
        for ax, (tot, thin) in res.items():
            if not tot:
                continue
            print("%-22s %-3s %s" % (name, ax,
                  " ".join("%5.1f%%" % (100.0 * thin[t] / tot) for t in ladder)))
