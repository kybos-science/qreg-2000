# SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
# SPDX-License-Identifier: Apache-2.0
"""Benchmark synthetic QREG markers without opening any hardware."""

import argparse
from statistics import median, quantiles
from time import perf_counter_ns
from timeit import repeat
from uuid import uuid4

from lsl_draw import encode_marker


def encode_pair():
    encode_marker("benchmark", True, 1, "draw_requested")
    encode_marker("benchmark", True, 2, "draw_completed")


def loopback():
    import pylsl as lsl

    source_id = f"kybos.bench.{uuid4().hex}"
    info = lsl.StreamInfo("Kybos.Benchmark", "Markers", 1, lsl.IRREGULAR_RATE,
                          lsl.cf_string, source_id)
    outlet = lsl.StreamOutlet(info)
    streams = lsl.resolve_byprop("source_id", source_id, timeout=5)
    if not streams:
        raise RuntimeError("Could not resolve local benchmark outlet")
    inlet = lsl.StreamInlet(streams[0], recover=False)
    timings = []
    try:
        inlet.open_stream(timeout=3)
        if not outlet.wait_for_consumers(3):
            raise RuntimeError("Local inlet failed to subscribe")
        for i in range(525):
            for seq, event in enumerate(("draw_requested", "draw_completed"), 1):
                start = perf_counter_ns()
                timestamp = lsl.local_clock()
                row = [encode_marker("benchmark", True, seq, event)]
                outlet.push_sample(row, timestamp=timestamp)
                received, received_at = inlet.pull_sample(timeout=1)
                elapsed = perf_counter_ns() - start
                if received != row or received_at != timestamp:
                    raise RuntimeError(f"Incorrect or missing marker in pair {i + 1}")
                if i >= 25:  # Skip warmup.
                    timings.append(elapsed / 1000)
    finally:
        inlet.close_stream()
    print(f"LSL loopback ({len(timings)} markers): median {median(timings):.1f} µs, "
          f"p95 {quantiles(timings, n=100)[94]:.1f} µs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lsl", action="store_true",
                        help="also advertise a synthetic stream and measure local delivery")
    args = parser.parse_args()
    pairs = 10_000
    seconds = median(repeat(encode_pair, number=pairs, repeat=5)) / pairs
    print(f"JSON encoding (5 × {pairs} pairs): median {seconds * 1e9:.0f} ns/pair, "
          f"{2 / seconds:.0f} markers/s")
    if args.lsl:
        loopback()


if __name__ == "__main__":
    main()
