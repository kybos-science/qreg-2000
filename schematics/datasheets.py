#!/usr/bin/env python3
"""Check or acquire exact PDF inputs for the board design tests."""
# SPDX-License-Identifier: Apache-2.0
import argparse
import hashlib
from pathlib import Path
import tempfile
from urllib.request import urlopen

from dt_lib import DATASHEETS
from test_thresholds import ABLIC, DIODES, MCHP, NEXP, TI2595, TILM393

# The pins live in test_thresholds.py and are shared with the design gate.
SOURCES = {
    ABLIC: ["https://www.ablic.com/en/doc/datasheet/battery_protection/S8240A_E.pdf"],
    DIODES: ["https://www.diodes.com/datasheet/download/DMG9926UDM.pdf",
             "https://www.diodes.com/assets/Datasheets/DMG9926UDM.pdf"],
    MCHP: ["https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/DataSheets/22005b.pdf",
           "https://ww1.microchip.com/downloads/en/DeviceDoc/22005B.pdf"],
    NEXP: ["https://assets.nexperia.com/documents/data-sheet/PMEG2010AEH.pdf"],
    TI2595: ["https://www.ti.com/lit/ds/symlink/tps2595.pdf"],
    TILM393: ["https://www.ti.com/lit/ds/symlink/lm393.pdf"],
}


def install(sheet, path, data, source):
    digest = hashlib.sha256(data).hexdigest()
    if digest != sheet.sha256:
        print(f"Rejected {source} (SHA-256 {digest})")
        return False
    with tempfile.NamedTemporaryFile(dir=path.parent) as temp:
        temp.write(data)
        temp.flush()
        # Link only when the path is still absent. Never replace local files.
        path.hardlink_to(temp.name)
    return True


def download(sheet, path):
    for url in SOURCES[sheet]:
        try:
            with urlopen(url, timeout=20) as response:
                data = response.read(16 * 1024 * 1024)
            if install(sheet, path, data, url):
                return
        except OSError as err:
            print(f"{url} — {err}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--from-dir", type=Path, help="copy missing PDFs from an existing reference folder")
    options.add_argument("--fetch", action="store_true", help="request missing PDFs from the manufacturers")
    args = parser.parse_args()
    failed = False
    for sheet in SOURCES:
        path = Path(DATASHEETS) / sheet.filename
        if (args.fetch or args.from_dir) and not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            if args.fetch:
                download(sheet, path)
            else:
                source = args.from_dir / sheet.filename
                if source.is_file():
                    install(sheet, path, source.read_bytes(), source)
        result = sheet.check()
        if result is True:
            print("OK", sheet.filename)
        else:
            failed = True
            print(f"FAIL {result}\n     Required {sheet.title}\n     SHA-256 {sheet.sha256}")
    if failed:
        print("See docs/datasheets/README.md for manual setup.")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
