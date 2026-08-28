# Kybos QREG-2000

**A pocket-sized quantum random event generator.** Two independent avalanche
noise sources, sampled at 100 kHz, conditioned in firmware, streamed over USB-C
or Bluetooth LE. Open hardware — board, firmware, enclosure, and the measurement
record that says it works.

![The Kybos QREG-2000](docs/img/qreg2000-hero.png)

## What it actually is

Reverse-bias a zener diode past its breakdown voltage and it avalanches: a
carrier crossing the junction is accelerated hard enough to knock others loose,
each of those may knock loose more, and the cascade is stochastic. Whether any
given carrier ionises is probabilistic — not determined by anything that came
before it. That randomness is physical, not computed: there is no seed and no
algorithm behind it.

Being precise about which quantum effect, because this class of device attracts
the "everything is quantum at the bottom" criticism and it deserves a real
answer. The diode is an MMSZ5240B, 10 V, biased from a 17.7 V rail. Breakdown
below about 5 V is Zener tunnelling; above about 7 V it is avalanche
multiplication by impact ionisation. **At 10 V this is an avalanche source, and
tunnelling contributes essentially nothing.** The randomness is quantum in the
sense the QRNG literature accepts for electronic sources — discrete carriers,
stochastic generation, probabilistic ionisation — and it is *not* the stronger
claim a photonic or vacuum-fluctuation QRNG can make, where one quantum event
maps to one output bit. Avalanche is chosen because it is far noisier than the
tunnelling regime, which is quiet enough to make good voltage references and
poor noise sources.

The QREG-2000 does this **twice, independently**, and XORs the two channels.
Environmental interference — mains hum, RF, a switching converter — arrives at
both channels as common mode and cancels. The quantum noise doesn't, because the
two junctions know nothing about each other.

```
zener avalanche ──▶ band-pass amp ──▶ comparator ──┐
  (channel A)          self-tracking ref           │
                                                   ├──▶ XOR ──▶ Von Neumann ──▶ light
zener avalanche ──▶ band-pass amp ──▶ comparator ──┘            debiasing      whitening
  (channel B)                                                                      │
                                                                                   ▼
                                                        ~25 kbit/s over USB-C or BLE
```

**Deliberately no hashing.** A SHA-based whitener makes any source look perfect,
including a broken one. The conditioning here is a Von Neumann debiaser plus a
light XOR against a xorshift PRNG — enough to remove bias, not enough to hide a
fault. The raw statistics stay inspectable, and comparable with classic REG
instruments.

Press the button on the face and the five pips roll like a die. The winning bit
is a real conditioned bit, diverted from the stream at the moment you let go —
never reused, never streamed, and counted in the status JSON so a formal capture
can prove none were taken.

## Status

**The first prototype is alive.** Boards fabricated and assembled August 2026,
firmware running, entropy validated on real hardware over both transports.

| | |
|---|---|
| Board | rev A, 70 × 50 mm, 2-layer, JLCPCB-assembled |
| MCU | ESP32-C6-MINI-1 (RISC-V, native USB + BLE) |
| Output | ~25 kbit/s conditioned — 3,156 B/s at 100 kHz |
| Power | single LiPo cell, USB-C charging, TPS61040 boost to an 18 V avalanche rail |
| Enclosure | 3D printed, four parts, prints support-free |

## Does it actually produce randomness?

The full record is [`docs/VALIDATION.md`](docs/VALIDATION.md) — every capture,
every caveat, including two conclusions that were withdrawn once they turned out
to be wrong.

Headline: **16/16 pass** on a NIST SP 800-22-style battery, on the product board,
over USB and over BLE, on battery, with the radio actively transmitting.

The part worth reading is the caveat, because it applies to every RNG project
that publishes a NIST table: **the battery runs on the conditioned stream, after
the XOR.** That XOR exists to cancel anything common to both channels — which is
exactly what interference would be. A perfect score is structurally incapable of
proving that nothing is coupling in.

So we measured upstream too. A logic analyser on the two raw channel bits, before
any conditioning, across three power and radio conditions:

- Interval distributions are clean exponentials — a Poisson process, which is
  what threshold crossings of shot noise should be — with no spike at any
  converter period.
- Spectral peaks sit at chance level for the largest of 2²¹ draws.
- **No frequency appears in both channels**, which is the finding that would
  matter, because common-mode is precisely what the XOR hides.

`host/prexor.py` runs that analysis on any PulseView capture.

## The board

| Front | Back |
|---|---|
| ![PCB front](docs/img/pcb-front.png) | ![PCB back](docs/img/pcb-back.png) |

`D1` and `D2`, top left beside `TP1`, are the noise sources. `U2` is the dual
comparator; `U1` is the radio module, deliberately overhanging the east edge so
its antenna radiates into free air instead of over the ground pour. The shield
zone is silkscreened because a copper-foil lid grounds to `TP8`/`TP9`.

Nine test points bring out every stage — `TP1` the avalanche node itself, `TP4`
and `TP5` the two raw channel bits, `TP6` the 18 V rail. The pre-XOR measurement
above is just a logic analyser on `TP4` and `TP5`.

Full schematic: [`docs/img/schematic.svg`](docs/img/schematic.svg) · KiCad 10
sources in [`schematics/`](schematics/)

> The first boards are silkscreened **REV G** — a leftover from the design's
> internal numbering before the rename to rev A. Everything else says rev A.
> Corrected for the next spin.

## Quickstart

Everything runs through [`just`](https://github.com/casey/just):

```sh
just doctor            # is the bench wired up and talking?
just flash             # build + upload firmware (finds the port itself)
just watch             # live monitor: bit texture, monobit z, throughput
just validate          # the gate: capture 500 kB, full NIST battery, verdict
just validate ble      # same, wirelessly
```

There is also a native ESP-IDF firmware, built in a pinned container so the
toolchain comes from the repository rather than from your machine — `just
idf-build`, `just idf-flash`. It is not yet validated on hardware; the Arduino
sketch remains the firmware of record. See
[`docs/FIRMWARE-IDF.md`](docs/FIRMWARE-IDF.md).

No hardware? The reference captures are committed, so the record verifies from a
bare clone:

```sh
just verify            # re-run the battery on the committed captures
just replay            # watch a capture through the live monitor
```

`just` on its own lists everything — capture, rate sweeps, pre-XOR analysis, STL
export, printability checks, fab package generation.

## Building one

[`production/`](production/) holds a complete JLCPCB order package: gerbers,
LCSC-numbered BOM, rotation-corrected placement file, and a walkthrough covering
the traps — which options to pick, why the module overhangs the board edge, and
which parts have no reliable rotation data and must be checked by eye before
approving placement.

[`docs/sourcing.md`](docs/sourcing.md) covers everything that isn't the PCB, at
some length, because most of it is judgement rather than part numbers: telling
JST connector families apart, why every LiPo cell must be metered before first
plug-in (four have arrived here reversed, including from the one listing that
named its mating connector explicitly), and which conductive-tape claims mean
what.

[`enclosure/`](enclosure/) is parametric OpenSCAD — six printed parts, no
supports, and a two-colour scheme made entirely of filament swaps at named
print heights. How to print it: [`docs/print-profile.md`](docs/print-profile.md).

| | |
|---|---|
| ![Face](docs/img/qreg2000-face.png) | ![Edge](docs/img/qreg2000-edge.png) |

## Repository layout

| Path | Contents |
|---|---|
| `schematics/` | KiCad 10 board, plus the generators that build it from netlist tables; `kybos_bench.*` is the validated breadboard reference circuit |
| `firmware/` | ESP32-C6 firmware — sampling ISR, conditioning stack, USB + BLE GATT, health monitoring. `kybos_qreg/` is the validated Arduino sketch; `kybos_qreg_idf/` is the native ESP-IDF port ([notes](docs/FIRMWARE-IDF.md)) |
| `host/` | `validate.py` (capture + battery + verdict), `capture.py`, `monitor.py` (live display), `prexor.py` (logic-analyser analysis), `stlcheck.py` (printability) |
| `enclosure/` | Parametric OpenSCAD, print-ready STLs, and a spec that argues the design interface by interface |
| `production/` | The JLCPCB order package, generated |
| `captures/` | Reference captures behind the validation record, archived per hardware generation |
| `docs/` | Measurement record, sourcing, design language, the print profile, datasheets |
| `brand/` | Visual identity (see its README for mark licensing) |

## Licensing

- **Hardware** — [CERN-OHL-P 2.0](LICENSES/CERN-OHL-P-2.0.txt)
- **Firmware & host software** — [Apache-2.0](LICENSES/Apache-2.0.txt)
- **Documentation** — [CC-BY 4.0](LICENSES/CC-BY-4.0.txt)

**The Kybos name and marks are not licensed as source identifiers.** Build the
design freely; derived or cloned products need their own name and logo. See
[`brand/README.md`](brand/README.md).

## Safety

**Rev A, as built on this bench, runs from a single rechargeable lithium cell,
and that cell is fitted by whoever builds the board — it is not supplied with
anything.** The board has **no over-discharge cut-off of its own**, so a
*protected* cell is mandatory, and polarity must be measured before the first
plug-in: four cells have arrived here with mirrored pin assignments in
identical PH 2.0 housings, including two from the one listing that named its
mating housing explicitly. See [`docs/sourcing.md`](docs/sourcing.md) and
[`enclosure/SPEC.md`](enclosure/SPEC.md) §8.

Rev B moves both of those from warnings into hardware — a reverse-polarity
P-FET and an on-board over-discharge cut-off — because a safety property that
depends on the user reading a paragraph is not a safety property. Rev B also
ships **no cell**: the socket is fitted, the cell is the owner's. See
[`docs/EU-COMPLIANCE.md`](docs/EU-COMPLIANCE.md) §4.
