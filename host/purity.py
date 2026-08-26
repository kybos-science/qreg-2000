# SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
# SPDX-License-Identifier: Apache-2.0
"""Is this capture nothing but entropy?

The one check the NIST battery cannot do for you. A conditioned capture must
contain the avalanche bit stream and NOTHING else — no boot banner, no log
line, no stack trace. The failure this guards against is real and was live in
this repo: ESP-IDF's *secondary* console defaults to the USB Serial/JTAG
peripheral, so setting only the primary console still sends every ESP_LOG out
the same port the host captures from, interleaved arbitrarily with the
entropy (see docs/FIRMWARE-IDF.md).

Two tests, both of which must report zero:

  ascii16  runs of 16+ consecutive printable bytes. In 500 kB of uniform
           bytes the chance of even one is about 1 in 90, so a single hit is
           evidence, not noise. (16 is the threshold that makes this true;
           12 would fire by chance roughly once every other capture.)
  logsig   literal ESP-IDF log and boot-ROM signatures.

Also reports monobit and a chi-square over byte values as a smoke test, so an
obviously broken capture is caught here rather than ten minutes into a battery.

    uv run host/purity.py captures/usb_500kb.bin
    uv run host/purity.py captures/*.bin
"""

import collections
import os
import re
import sys

ASCII_RUN = re.compile(rb"[\x20-\x7e]{16,}")
LOG_SIG = re.compile(rb"(?:[IWED] \(\d+\)|boot:|esp_image|cpu_start|rst:0x|ets |load:0x)")


def check(path: str) -> bool:
    with open(path, "rb") as f:
        data = f.read()
    if not data:
        print(f"{os.path.basename(path):<40} EMPTY")
        return False

    runs = ASCII_RUN.findall(data)
    sigs = LOG_SIG.findall(data)
    ones = sum(bin(b).count("1") for b in data) / (len(data) * 8)
    hist = collections.Counter(data)
    expected = len(data) / 256
    chi2 = sum((hist.get(i, 0) - expected) ** 2 / expected for i in range(256))

    ok = not runs and not sigs
    print(f"{os.path.basename(path):<40} {len(data):>8} B  "
          f"ascii16={len(runs):<4} logsig={len(sigs):<4} "
          f"ones={ones:.4f}  chi2/255={chi2 / 255:.3f}  "
          f"{'clean' if ok else 'CONTAMINATED'}")
    for hit in runs[:3]:
        print(f"    printable run: {hit[:60]!r}")
    for hit in sigs[:3]:
        print(f"    log signature: {hit!r}")
    return ok


def main() -> None:
    paths = sys.argv[1:]
    if not paths:
        print(__doc__)
        sys.exit(2)
    if not all([check(p) for p in paths]):
        print("\nCONTAMINATED — a console is attached to the entropy port. Check:")
        print("  grep ESP_CONSOLE_SECONDARY firmware/kybos_qreg_idf/build/reva/config/sdkconfig")
        print("  (and remember a stale sdkconfig masks sdkconfig.defaults)")
        sys.exit(1)
    print(f"\n{len(paths)} capture(s) clean — entropy only.")


if __name__ == "__main__":
    main()
