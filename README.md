# Kybos QREG-2000

**Dual-Channel Quantum Avalanche Random Event Generator** — open hardware.

![Kybos QREG-2000 rev A enclosure](docs/img/qreg2000-hero.png)

Two independent avalanche-noise channels (reverse-biased zener junctions),
sampled simultaneously at 100 kHz and conditioned in firmware: channel XOR
(common-mode interference cancellation) → Von Neumann debiasing → light
XOR whitening — deliberately no hashing, so the raw physics stays
statistically inspectable. Output: ~25 kbit/s of conditioned
entropy (≈3.1 kB/s), streamed over **USB-C** or **BLE** ("Kybos QREG"), from a
battery-powered, USB-C-charged, pocketable instrument.

Validated against a NIST SP 800-22-style battery on both transports —
see [`docs/VALIDATION.md`](docs/VALIDATION.md).

## Repository layout

| Path | Contents |
|---|---|
| `firmware/kybos_qreg/` | ESP32-C6 firmware (Arduino, core 3.x): sampling ISR, conditioning stack, USB CDC + BLE GATT streaming, health monitoring |
| `schematics/` | KiCad 10 designs: `qreg.*` = the QREG-2000 product board (routed, DRC-clean, JLCPCB-ready, LCSC part numbers embedded); `kybos_bench.*` = the validated breadboard reference circuit (`kybos_bench.svg` for a no-KiCad read); `gen_*.py` = the generators that build both from netlist tables |
| `enclosure/` | Rev A printed enclosure: parametric OpenSCAD (`case.scad`, includes a `fitcheck` interference-proof part), SPEC, print-ready STLs |
| `host/` | `validate.py` — one command: capture over USB/BLE and run the full randomness battery with a verdict; `capture.py` — capture-only tool (sweeps, status, raw sessions); `monitor.py` — live terminal monitor (braille bit texture, monobit z, histogram, throughput) for watching the stream while poking at the hardware |
| `captures/` | The reference captures behind the validation record (`usb.bin`, `ble.bin`) — committed so the results are verifiable from a bare clone, overwritten by each validation run |
| `brand/` | Kybos visual identity (see its README for mark licensing) |
| `docs/` | `VALIDATION.md` — the measurement record; `DESIGN.md` — the design language (board, enclosure, brand); `firmware-platform-notes.md` — why the firmware is an Arduino sketch, and what an ESP-IDF/Zig port would cost; `img/` — renders, tracked so the repo presents without opening CAD tools (regenerable from `enclosure/case.scad` and `schematics/`) |
| `randomness_testsuite/` | NIST battery implementation (git submodule) |

## Quickstart

```sh
# firmware: open firmware/kybos_qreg/kybos_qreg.ino in Arduino IDE
# (esp32 core 3.x, ESP32-C6 board profile, "USB CDC On Boot" enabled), flash.

# validate end-to-end: capture 500 kB over USB, run the full battery, verdict
uv run host/validate.py

# same wirelessly, or both transports side-by-side
uv run host/validate.py -t ble
uv run host/validate.py -t both

# battery on an existing capture (no device needed)
uv run host/validate.py --file captures/usb.bin

# watch the live stream while you poke at the hardware (Ctrl-C to stop)
uv run host/monitor.py

# ...or replay a capture through the same display, no device needed
uv run host/monitor.py --file captures/usb.bin
```

### Optional second opinion: Onod3000

[Onod3000](https://codeberg.org/randogoth/onod3000) (MIT) is a Rust port of
the ent3000 randomness battery — an independent implementation, so it
cross-checks the NIST-style suite above. Install it once:

```sh
# needs a Rust toolchain — https://rustup.rs (or: brew install rust)
cargo install --git https://codeberg.org/randogoth/onod3000.git
```

`validate.py` detects `onod3000` on the PATH and runs it automatically after
the main battery; without it, that step is skipped with a note. It can also
be run standalone: `onod3000 -f captures/usb.bin`.

## Safety

The device contains a rechargeable LiPo cell. **Use protected cells only**
(the rev G charger has no over-discharge protection). Follow the battery
handling notes in `enclosure/SPEC.md`.

## Project tracking

Development is managed in Linear (project *Kybos QREG-2000*): issues,
milestones, and design-review records.

## Licensing

- **Hardware** (schematics, board, enclosure CAD): [CERN-OHL-P 2.0](LICENSES/CERN-OHL-P-2.0.txt)
- **Firmware & host software**: [Apache-2.0](LICENSES/Apache-2.0.txt)
- **Documentation**: [CC-BY 4.0](LICENSES/CC-BY-4.0.txt)
- **The Kybos name and marks are not licensed as source identifiers** —
  build the design freely, but derived or cloned products must use their own
  name and logo. See `brand/README.md`.
