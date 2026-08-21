#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
# SPDX-License-Identifier: Apache-2.0
"""Pre-XOR channel analysis from a PulseView .sr capture — bench guide stage 11.

Every entropy result in docs/VALIDATION.md runs on the *conditioned* stream,
downstream of BIT_A XOR BIT_B. That XOR exists to cancel whatever is common to
both channels — which is exactly what converter or RF coupling would be. So no
amount of passing downstream can show that nothing reaches the analog front
end. This looks upstream of the cancellation.

    uv run python3 host/prexor.py capture.sr

Clip CH0 to TP4 (BIT_A), CH1 to TP5 (BIT_B), ground to TP8/TP9, and capture at
24 MHz. Reads .sr directly — do not export CSV, 800 ms at 24 MHz is ~19 M
samples and would be a ~400 MB text file.

Two tests:

  Interval histogram — avalanche noise gives one broad hump with a smooth
  exponential tail (a Poisson process). A switching converter leaking in puts a
  spike at its period and smaller ones at multiples.

  Spectral, against a LOCAL background — the raw channels are random telegraph
  signals with a ~1 us correlation time, so the spectrum is Lorentzian and rolls
  off. Comparing peaks to a *global* median manufactures ratios of thousands in
  the low-frequency region and means nothing. The reference is the maximum of N
  exponential draws, which is Gumbel with mean ln(N) + gamma.

The finding that matters is a frequency appearing in BOTH channels: common-mode
disturbance lands at the same frequency in each, and that is precisely what
makes it invisible downstream.
"""
import sys
import zipfile

import numpy as np

TOP_N = 6
FFT_SAMPLES = 1 << 22   # ~175 ms at 24 MHz; resolves ~6 Hz
BLOCK = 2048            # local-background averaging window, FFT bins


def load(path):
    """Return (samples uint8, samplerate Hz) from an srzip capture."""
    z = zipfile.ZipFile(path)
    meta = z.read("metadata").decode()
    rate = None
    for line in meta.splitlines():
        if line.strip().startswith("samplerate"):
            v = line.split("=", 1)[1].strip()
            mult = {"khz": 1e3, "mhz": 1e6, "ghz": 1e9}.get(v[-3:].lower(), 1)
            rate = float(v[:-3].strip() if mult > 1 else v) * mult
    if rate is None:
        sys.exit("no samplerate in metadata — is this an srzip capture?")
    chunks = sorted((n for n in z.namelist() if n.startswith("logic-1-")),
                    key=lambda s: int(s.rsplit("-", 1)[1]))
    return np.frombuffer(b"".join(z.read(n) for n in chunks), dtype=np.uint8), rate


def intervals(bits, rate):
    edges = np.flatnonzero(np.diff(bits))
    if len(edges) < 3:
        return None
    return np.diff(edges) * 1e6 / rate       # microseconds


def decay_per_bin(iv, width=0.25, span=8):
    """Mean bin-to-bin ratio after the peak. Exponential => constant ratio."""
    h, _ = np.histogram(iv, bins=np.arange(0, span + width, width))
    pk = int(np.argmax(h))
    r = [h[i + 1] / h[i] for i in range(pk, min(pk + 8, len(h) - 1)) if h[i] > 0]
    return (float(np.mean(r)), h, width) if r else (float("nan"), h, width)


def spectral(bits, rate, floor_hz=200.0):
    """Top peaks as a ratio to the locally-averaged background."""
    n = min(FFT_SAMPLES, 1 << int(np.log2(len(bits))))
    x = bits[:n].astype(np.float32)
    x -= x.mean()
    power = np.abs(np.fft.rfft(x)) ** 2
    freq = np.fft.rfftfreq(n, 1 / rate)
    nb = len(power) // BLOCK
    local = np.repeat(power[:nb * BLOCK].reshape(nb, BLOCK).mean(axis=1), BLOCK)
    ratio = power[:nb * BLOCK] / local
    freq = freq[:nb * BLOCK]
    lo = np.searchsorted(freq, floor_hz)
    idx = np.argsort(ratio[lo:])[-TOP_N:][::-1]
    return [(float(freq[lo:][i]), float(ratio[lo:][i])) for i in idx], n


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    data, rate = load(path)
    print(f"{path}: {len(data):,} samples at {rate/1e6:.0f} MHz "
          f"= {len(data)/rate*1e3:.1f} ms\n")

    peaks = {}
    for ch, name in ((0, "BIT_A (TP4)"), (1, "BIT_B (TP5)")):
        bits = (data >> ch) & 1
        if bits.min() == bits.max():
            print(f"{name}: stuck {'HIGH' if bits[0] else 'LOW'} "
                  f"— wrong channel, or the clip is off\n")
            continue
        iv = intervals(bits, rate)
        dec, hist, w = decay_per_bin(iv)
        tops, n = spectral(bits, rate)
        peaks[name] = tops

        print(f"=== {name} ===")
        print(f"  duty {bits.mean():.4f}   {len(iv)+1:,} edges   "
              f"mean interval {iv.mean():.3f} us  "
              f"({1e3/iv.mean():.0f} k transitions/s)")
        print(f"  median {np.median(iv):.3f}  min {iv.min():.3f}  "
              f"max {iv.max():.3f} us")
        print(f"  interval decay {dec:.3f} per {w} us bin "
              f"({'exponential — Poisson, as expected' if 0.6 < dec < 0.9 else 'NOT a clean exponential — look closer'})")
        peak = hist.max()
        for b, c in enumerate(hist):
            if c * 60 // peak or b < 20:
                print(f"    {b*w:5.2f} us |{'#' * (c * 60 // peak)} {c}")
        print(f"  top spectral peaks (vs local background):")
        for f, r in tops:
            print(f"    {f/1e3:10.2f} kHz  {r:5.1f}x")
        print()

    if len(peaks) == 2:
        a, b = ({round(f, -1) for f, _ in v} for v in peaks.values())
        shared = sorted(a & b)
        gum = np.log(FFT_SAMPLES // 2) + 0.5772
        print(f"chance reference: max of {FFT_SAMPLES//2:,} exponential draws "
              f"is Gumbel, mean {gum:.1f}x, sigma 1.28x")
        print(f"shared frequencies between channels: "
              f"{[f'{f/1e3:.1f} kHz' for f in shared] if shared else 'NONE'}")
        print()
        print("  A frequency in BOTH channels is the finding that matters —"
              "\n  common-mode coupling is what the XOR hides downstream.")


if __name__ == "__main__":
    main()
