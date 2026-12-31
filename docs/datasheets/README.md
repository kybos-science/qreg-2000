# Design-test references

The component manufacturers publish these documents separately. This directory
holds a manifest of the exact editions used for the QREG-2000 design review.
Only the first six documents are required for the electrical design tests.
You can build firmware, view the board and print the enclosure without them.

## Reproduce the electrical checks

From the repository root, use Python 3.10 or later. If you have an earlier
checkout with the original PDFs, copy the matching editions with

```sh
python3 schematics/datasheets.py --from-dir /path/to/previous/docs/datasheets
```

Otherwise, try the manufacturers' servers for missing documents.

```sh
python3 schematics/datasheets.py --fetch
```

Both modes check the file contents against the SHA-256 values in
[`test_thresholds.py`](../../schematics/test_thresholds.py) and leave any
existing local files alone. A manufacturer may block automated requests or
replace the PDF at an unchanged URL. During the release check, ABLIC matched,
Diodes and Nexperia declined automated requests, and TI and Microchip served
different bytes. For any missing file, obtain the specified edition from the
manufacturer or an authorized distributor and save it here under the exact
filename below. The Microchip source must be the 2009 DS22005B printing.
Even a later PDF of the same part can have different tables or page numbers.

```sh
python3 schematics/datasheets.py
just design-tests           # requires ngspice
just design-tests-inject
```

The check command runs offline. If a hash differs, the affected assertions
fail. Review every dependent specification before proposing a pin update.
The individual checksums also cover the five optional references listed below.
Run `(cd docs/datasheets && shasum -a 256 -c SHA256SUMS)` only if all eleven
files are present. References to local PDFs in older review notes describe the
review environment.

## Required documents

| Local filename | Original source and edition |
|---|---|
| `S-8240A_ABLIC_Rev3.3_00.pdf` | [ABLIC S-8240A, Rev 3.3_00](https://www.ablic.com/en/doc/datasheet/battery_protection/S8240A_E.pdf) |
| `DMG9926UDM_Diodes.pdf` | [Diodes DMG9926UDM, DS31770 Rev 4-2](https://www.diodes.com/datasheet/download/DMG9926UDM.pdf) |
| `TPS2595_TI.pdf` | [Texas Instruments TPS2595x, SLVSE57C](https://www.ti.com/lit/ds/symlink/tps2595.pdf) |
| `MCP73833-4_Microchip_2009.pdf` | [Microchip MCP73833/4, DS22005B](https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/DataSheets/22005b.pdf) |
| `PMEG2010AEH_Nexperia.pdf` | [Nexperia PMEG2010AEH, 8 October 2024](https://assets.nexperia.com/documents/data-sheet/PMEG2010AEH.pdf) |
| `LM393_TI.pdf` | [Texas Instruments LM393, SLCS005AH](https://www.ti.com/lit/ds/symlink/lm393.pdf) |

## Additional design references

| Local filename | Original source and edition |
|---|---|
| `ESP32-C6-MINI-1_Espressif.pdf` | [Espressif ESP32-C6-MINI-1, v1.5](https://www.espressif.com/sites/default/files/documentation/esp32-c6-mini-1_mini-1u_datasheet_en.pdf) |
| `LM2775_TI.pdf` | [Texas Instruments LM2775, SNVSA57](https://www.ti.com/lit/ds/symlink/lm2775.pdf) |
| `PCA9955B_NXP.pdf` | [NXP PCA9955B, Rev 2.3](https://www.nxp.com/docs/en/data-sheet/PCA9955B.pdf) |
| `RS601HL-rocker.pdf` | Supplier drawing RS601HL-1010011BB dated 2015-12-22. See the [dimension notes](../../enclosure/SPEC.md) for the transcription. |
| `TLV755P_TI.pdf` | [Texas Instruments TLV755P, SBVS320D](https://www.ti.com/lit/ds/symlink/tlv755p.pdf) |
