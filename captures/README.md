# Reference captures

The conditioned-output captures behind [`docs/VALIDATION.md`](../docs/VALIDATION.md).
500 kB each, 100 kHz sampling, one per transport. Committed so every result
in the record is verifiable from a bare clone:

```sh
uv run host/validate.py --file captures/usb.bin --file captures/ble.bin
```

## Two kinds of file here

**`usb.bin` and `ble.bin` are living files.** `uv run host/validate.py -t both`
overwrites them with a fresh capture from whatever device is connected. They
always hold the most recent validation run.

**Everything named after a hardware generation is an archive.** Those are
snapshots, never overwritten, kept so a superseded result stays checkable
after the living files have moved on. Git history alone is not enough for
this: a binary blob replaced ten times is technically recoverable and
practically invisible.

| File | Hardware | Date | What it backs |
|---|---|---|---|
| `bench-20260807-usb.bin` | breadboard, XIAO ESP32-C6, 2×9 V | 2026-08-07 | "Confirmation, 100 kHz" |
| `bench-20260807-ble.bin` | same, **radio-quiet** (see below) | 2026-08-07 | same |
| `reva-20260821-usb.bin` | **assembled rev A board**, USB power | 2026-08-21 | "Live radio" USB baseline |
| `reva-20260821-ble.bin` | **assembled rev A board**, battery, **radio live** | 2026-08-21 | "Live radio" BLE run 3 |
| `arduino-20260822-{usb,ble}.bin` | assembled rev A board, **USB**, no cell | 2026-08-22 | Arduino-firmware control for the ESP-IDF port |
| `idf-20260822-usb.bin` | same board, same session, **ESP-IDF firmware** | 2026-08-22 | "Native ESP-IDF firmware" USB column |
| `idf-20260822-ble.bin` | same, over BLE (= run 4) | 2026-08-22 | same, BLE run 4 |
| `idf-20260822-ble-run{1..4}.bin` | same, all four BLE runs | 2026-08-22 | the four BLE columns, incl. run 1's flag |

> **`bench-20260807-ble.bin` is not an RF-interference test.** It was captured
> with the BLE stack running but the antenna path disabled by a firmware bug —
> GPIO3 was driven for `HV_EN`, which on the XIAO is `WIFI_ENABLE` (fixed in
> a58aced). It is a valid capture of the BLE *transport* and a genuinely useful
> radio-quiet reference. It is not evidence about a transmitting radio.
>
> For that, use **`reva-20260821-ble.bin`** — captured on the product board,
> on battery, through the board's own boost, with the transmitter actually
> radiating 25 mm from the avalanche nodes.

Anything else written into this directory — sweeps, scratch sessions,
intermediate runs like the `boost-*` and `baseline-9v-*` files behind the
2026-08-09 gating experiment — is gitignored.

## Naming

`<generation>-<YYYYMMDD>-<transport>.bin`. Add a new pair rather than
overwriting an old one whenever a capture backs a conclusion that the record
will still be citing after the next hardware revision.
