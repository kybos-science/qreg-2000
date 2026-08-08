# Reference captures

`usb.bin` and `ble.bin` are the conditioned-output captures behind the
results in [`docs/VALIDATION.md`](../docs/VALIDATION.md): 500 kB each,
100 kHz sampling, one per transport. They are committed so the validation
record is verifiable from a bare clone:

```sh
uv run host/validate.py --file captures/usb.bin --file captures/ble.bin
```

They are living files — `uv run host/validate.py -t both` overwrites them
with a fresh capture from the connected device, and each design revision's
captures get committed over the previous ones (git history keeps every
generation). Anything else written into this directory (sweeps, scratch
sessions) is gitignored.
