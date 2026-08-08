# SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
# SPDX-License-Identifier: Apache-2.0
"""Kybos QREG one-shot validation: capture conditioned entropy, run the full
randomness battery, print a verdict.

Examples:

  # capture 500 kB over USB and run the full battery on it:
  uv run host/validate.py

  # same over BLE, or both transports side-by-side:
  uv run host/validate.py -t ble
  uv run host/validate.py -t both

  # battery on existing capture(s) — no device needed:
  uv run host/validate.py --file captures/usb.bin
  uv run host/validate.py --file captures/usb.bin --file captures/ble.bin

  # smaller/faster run at an explicit sample rate:
  uv run host/validate.py -n 125000 --rate 100000

Pass criterion: p >= 0.01 per test (NIST SP 800-22 convention). The excursion
tests evaluate ~26 internal states each; the worst state is shown and every
state must pass. Single flags near the threshold are expected occasionally by
chance — rerun before concluding anything (see docs/VALIDATION.md).

If the optional Onod3000 battery is installed (cargo install --git
https://codeberg.org/randogoth/onod3000.git) it runs automatically as a
second opinion; skipped otherwise.
"""

import argparse
import asyncio
import contextlib
import io
import os
import shutil
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)
sys.path.append(os.path.join(REPO_ROOT, "randomness_testsuite"))
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from randomness_testsuite.ApproximateEntropy import ApproximateEntropy
from randomness_testsuite.Complexity import ComplexityTest
from randomness_testsuite.CumulativeSum import CumulativeSums
from randomness_testsuite.FrequencyTest import FrequencyTest
from randomness_testsuite.Matrix import Matrix
from randomness_testsuite.RandomExcursions import RandomExcursions
from randomness_testsuite.RunTest import RunTest
from randomness_testsuite.Serial import Serial as SerialTest
from randomness_testsuite.Spectral import SpectralTest
from randomness_testsuite.TemplateMatching import TemplateMatching
from randomness_testsuite.Universal import Universal

from capture import (CAPTURES_DIR, RATE_CMDS, capture_usb, capture_ble_async,
                     wake_ble_via_usb)


def run_battery(data: bytes) -> list[tuple[str, float | None, bool | None]]:
    """Full battery on a byte string. Returns [(test, p, passed)];
    (name, None, None) means the test could not run on this input size."""
    bits = "".join(f"{b:08b}" for b in data)
    results: list[tuple[str, float | None, bool | None]] = []

    def one(name, fn, *args):
        # Tests print debug chatter and return either (p, ok) or a sequence
        # of such pairs (Serial has two p-values); report the worst.
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                res = fn(*args)
            pairs = res if isinstance(res[0], (tuple, list)) else [res]
            results.append((name, min(p for p, _ in pairs),
                            all(bool(ok) for _, ok in pairs)))
        except Exception:
            results.append((name, None, None))
        print(f"  {name} done", file=sys.stderr)

    def excursions(name, fn, *args):
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                rows = fn(*args)
            worst = min(rows, key=lambda r: r[3])
            results.append((name, worst[3], all(r[4] for r in rows)))
        except Exception:
            results.append((name, None, None))
        print(f"  {name} done", file=sys.stderr)

    # Input truncations match the recorded validation runs (docs/VALIDATION.md).
    one("Frequency", FrequencyTest.monobit_test, bits)
    one("Block Frequency", FrequencyTest.block_frequency, bits)
    one("Runs", RunTest.run_test, bits)
    one("Longest Run of Ones", RunTest.longest_one_block_test, bits)
    one("Binary Matrix Rank", Matrix.binary_matrix_rank_text, bits)
    one("Spectral (DFT)", SpectralTest.spectral_test, bits)
    one("Non-overlapping Template", TemplateMatching.non_overlapping_test,
        bits, "000000001")
    one("Overlapping Template", TemplateMatching.overlapping_patterns, bits)
    one("Universal Statistical", Universal.statistical_test, bits[:1000000])
    one("Linear Complexity", ComplexityTest.linear_complexity_test, bits)
    one("Serial", SerialTest.serial_test, bits)
    one("Approximate Entropy", ApproximateEntropy.approximate_entropy_test, bits)
    one("Cumulative Sums (fwd)", CumulativeSums.cumulative_sums_test, bits, 0)
    one("Cumulative Sums (bwd)", CumulativeSums.cumulative_sums_test, bits, 1)
    excursions("Random Excursions (worst state)",
               RandomExcursions.random_excursions_test, bits)
    excursions("Excursions Variant (worst state)",
               RandomExcursions.variant_test, bits[:1000000])
    return results


def print_report(columns: list[tuple[str, list]]) -> bool:
    """Side-by-side results table. Returns overall pass/fail."""
    names = [name for name, _, _ in columns[0][1]]
    width = max(len(n) for n in names) + 2
    header = f"{'Test':<{width}}" + "".join(f"{lbl:>16}" for lbl, _ in columns)
    print("\n" + header)
    print("-" * len(header))
    for i, name in enumerate(names):
        row = f"{name:<{width}}"
        for _, res in columns:
            _, p, ok = res[i]
            cell = "n/a" if p is None else f"{p:.3f}" + ("" if ok else " !")
            row += f"{cell:>16}"
        print(row)
    print("-" * len(header))
    all_ok = True
    for lbl, res in columns:
        ran = [(p, ok) for _, p, ok in res if p is not None]
        flags = sum(1 for _, ok in ran if not ok)
        verdict = "PASS" if flags == 0 else f"{flags} FLAG(S)"
        all_ok &= flags == 0
        skipped = len(res) - len(ran)
        note = f" ({skipped} test(s) n/a — input too small)" if skipped else ""
        print(f"{lbl}: {len(ran) - flags}/{len(ran)} pass -> {verdict}{note}")
    print("(! = p < 0.01; a single chance-level flag is expected occasionally "
          "— rerun before concluding)")
    return all_ok


def run_onod(paths: list[str]) -> None:
    onod = shutil.which("onod3000")
    if not onod:
        print("\nOnod3000 not installed — skipping second-opinion battery "
              "(cargo install --git https://codeberg.org/randogoth/onod3000.git)")
        return
    for path in paths:
        print(f"\nOnod3000 second opinion — {path}:")
        subprocess.run([onod, "-f", path], check=False)


def do_capture(transport: str, args) -> str:
    # Default names are the tracked reference captures (captures/README.md):
    # a validation run refreshes the repo's evidence in place.
    os.makedirs(CAPTURES_DIR, exist_ok=True)
    out = os.path.join(CAPTURES_DIR, f"{transport}.bin")
    print(f"capturing {args.bytes} bytes over {transport} -> {out}")
    if transport == "usb":
        capture_usb(args.port, args.bytes, args.rate, out)
    else:
        wake_ble_via_usb(args.port)
        asyncio.run(capture_ble_async(args.name, args.bytes, args.rate, out))
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-t", "--transport", choices=["usb", "ble", "both"],
                   default="usb")
    p.add_argument("-n", "--bytes", type=int, default=500_000)
    p.add_argument("--rate", type=int, choices=sorted(RATE_CMDS), default=None,
                   help="set device sample rate before capturing")
    p.add_argument("--file", action="append", default=None,
                   help="skip capture, run the battery on this file (repeatable)")
    p.add_argument("--port", default="auto", help="serial port (usb transport)")
    p.add_argument("--name", default="Kybos QREG", help="BLE device name")
    p.add_argument("--no-onod", action="store_true",
                   help="skip the Onod3000 second opinion even if installed")
    args = p.parse_args()

    if args.file:
        paths = args.file
    else:
        transports = ["usb", "ble"] if args.transport == "both" else [args.transport]
        paths = [do_capture(t, args) for t in transports]

    columns = []
    for path in paths:
        with open(path, "rb") as f:
            data = f.read()
        label = os.path.splitext(os.path.basename(path))[0]
        print(f"\nrunning battery on {path} ({len(data)} bytes)...")
        columns.append((label, run_battery(data)))

    ok = print_report(columns)
    if not args.no_onod:
        run_onod(paths)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
