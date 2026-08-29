#!/usr/bin/env python3
"""Inter-transition interval histogram from a PulseView CSV export.

UNREFERENCED - no Justfile recipe and no caller. A standalone analysis tool
kept for the rev A pre-XOR investigation; host/prexor.py is the maintained
one (`just prexor`). Read-only either way.

usage:  python3 host/intervals.py capture.csv 24000000 1
        (csv file, sample rate in Hz, which column holds the channel)

Avalanche noise gives one broad smooth hump. A switching converter
leaking in gives a spike at its period and smaller ones at multiples.
"""
import math
import sys

path = sys.argv[1]
rate = float(sys.argv[2])
col  = int(sys.argv[3])
BOOST_HZ = float(sys.argv[4]) if len(sys.argv) > 4 else 1.2e6

vals = []
for line in open(path):
    line = line.strip()
    if not line or line[0] in ';#':          # PulseView comment header
        continue
    parts = line.split(',')
    if col >= len(parts):
        continue
    try:
        vals.append(1 if float(parts[col]) > 0.5 else 0)
    except ValueError:
        continue                              # the column-name row

edges = [i for i in range(1, len(vals)) if vals[i] != vals[i - 1]]
if len(edges) < 3:
    sys.exit("fewer than 3 transitions — wrong column, or the line is stuck")

us = sorted((edges[i] - edges[i - 1]) * 1e6 / rate
            for i in range(1, len(edges)))
n = len(us)
mean = sum(us) / n
print("%d edges in %.1f ms" % (len(edges) + 1, len(vals) * 1e3 / rate))
print("mean interval %.2f us  ->  %.1f k transitions/s, %.1f kHz cycle rate"
      % (mean, 1e3 / mean, 1e3 / (2 * mean)))
print("  (compare the mean interval against 10 us, the 100 kHz sample period)")
print("median %.2f us   min %.2f   max %.2f" % (us[n // 2], us[0], us[-1]))
print("duty (fraction HIGH) %.3f" % (sum(vals) / float(len(vals))))

# log-spaced histogram: smooth and wide is good, spiky is not
lo, hi = max(us[0], 1e-3), us[-1]
NB = 24
counts = [0] * NB
for v in us:
    k = int(NB * math.log(max(v, lo) / lo) / math.log(hi / lo))
    counts[min(k, NB - 1)] += 1
peak = max(counts) or 1
print("\ninterval distribution:")
for k in range(NB):
    left = lo * (hi / lo) ** (float(k) / NB)
    print("%9.2f us |%-50s %d"
          % (left, '#' * int(50 * counts[k] / peak), counts[k]))

# comb test against the converter's period
period = 1e6 / BOOST_HZ
near = sum(1 for v in us
           if v > period * 0.5
           and abs(v / period - round(v / period)) < 0.1)
print("\nintervals within +-10%% of a multiple of %.3f us: %.1f%%"
      % (period, 100.0 * near / n))
print("chance level is 20% — above ~30% is a real comb, and a finding")
