<a href="https://kybos.science"><img src="brand/kybos-github.png" width="56" alt="Kybos"></a>

# Kybos QREG-2000

An open hardware **Quantum Random Event Generator** for exploring physical
randomness. The QREG-2000 samples two avalanche noise sources at 100 kHz
and delivers conditioned bytes over USB-C or Bluetooth LE.

How much of that signal is quantum noise? The electronics also pick up
thermal noise and interference. We haven’t measured the quantum contribution
separately. [Output tests](https://kybos.science/#measurements) check for
patterns in the bytes, but cannot tell us where the randomness came from.

<p align="center">
  <a href="docs/img/qreg2000.webp"><img src="docs/img/qreg2000.webp" width="680" alt="QREG-2000 Rev B enclosure with illuminated pips and a side rocker"></a>
</p>

**Rev B** · 96 × 68 mm four-layer PCB · ESP32-C6 · 100 kHz sampling · ~25 kbit/s over USB-C or BLE

| [PCB layout](schematics/qreg.kicad_pcb) | [Full schematic](docs/img/schematic.svg) |
|:---:|:---:|
| [![Rev B component side](docs/img/pcb-front.png)](docs/img/pcb-front.png) | [![Rev B electrical schematic](docs/img/schematic-preview.png)](docs/img/schematic.svg) |

[KiCad project](schematics/qreg.kicad_pro) · [Component placement](docs/img/revb-placement.svg) · [Enclosure](enclosure/README.md) · [Firmware](firmware/README.md) · [Build guide](#quickstart) · [Bench results](https://kybos.science/#measurements)

The 107.4 × 79.4 × 24.60 mm enclosure is a render. Check the fit gauges
before committing to a full print. Most of the [validation record](docs/VALIDATION.md)
comes from Rev A, which used different hardware and conditioning.

> **Prototype hardware.** Before fabrication or battery use, read the
> [bring-up procedure](docs/BRING-UP.md) and [design test notes](docs/DESIGN-TESTS.md).
> The electrical model flags an R64 short-to-ground fault and a charger
> cold-limit tolerance issue. Passing the design checks does not resolve
> those findings or establish product compliance.

## Start here

| Task | Source | Guide or check |
|---|---|---|
| Inspect the electronics | [KiCad 10 project](schematics/qreg.kicad_pro) · [schematic](schematics/qreg.kicad_sch) · [PCB](schematics/qreg.kicad_pcb) | [Board guide](schematics/README.md) |
| Fabricate and assemble | [PCBWay package](production/pcbway/) · [assembly notes](production/pcbway/ASSEMBLY-NOTES.txt) | [Manufacturing](production/README.md) · [First power-up](docs/BRING-UP.md) |
| Print the enclosure | [OpenSCAD](enclosure/case.scad) · [STLs](enclosure/stl/) | [Assembly](enclosure/README.md) · [Print profile](docs/print-profile.md) |
| Build the firmware | [ESP-IDF](firmware/kybos_qreg_idf/main/) | [Firmware guide](firmware/README.md) |
| Read bytes from a device | [Python tools](host/) | [USB and BLE protocol](docs/PROTOCOL.md) |
| Reproduce the measurements | [Reference captures](captures/README.md) | [Validation](docs/VALIDATION.md) |
| Work on the build | [Justfile](Justfile) · [Python dependencies](pyproject.toml) | [Quickstart](#quickstart) · [Repository layout](#repository-layout) |

## How it works

Each channel uses a reverse-biased MMSZ5240B diode. At its nominal 10 V
breakdown voltage, impact ionisation produces avalanche noise. A band-pass
amplifier and comparator turn the fluctuations into a stream of bits.
The firmware combines the two streams by XOR and applies von Neumann
debiasing. A pair of identical samples is discarded. The two possible
unequal pairs encode opposite bits.

The output depends on the physical circuit. Interference, bias and
correlations can affect the measurements. We have not isolated the
quantum contribution from other sources of noise.

```
zener avalanche ──▶ band-pass amp ──▶ comparator ──┐
  (channel A)          self-tracking ref           │
                                                   ├──▶ XOR ──▶ Von Neumann
zener avalanche ──▶ band-pass amp ──▶ comparator ──┘            debiasing
  (channel B)                                                      │
                                                                   ▼
                                                      ~25 kbit/s over USB-C or BLE
```

The Rev B path includes no pseudorandom expansion. Rev A applied an
additional XOR with a xorshift stream, which could [mask a stalled
source](docs/VALIDATION.md). Both revisions expose raw statistics.

Press the button on the face and the five pips roll like a die. The winning bit
is a real conditioned bit, diverted from the stream at the moment you let go —
never reused, never streamed, and counted in the status JSON so a formal capture
can prove none were taken.

## Status

**Rev B is in prototype testing.** The first board tested passed 15 of 15
self-test checks. Its initial statistical runs scored 16/16 over USB and
15/16, 16/16 and 16/16 over BLE. These results describe the samples tested.
See [validation](docs/VALIDATION.md) for the limits of the measurements.

| | rev A — first prototype | rev B — the current design |
|---|---|---|
| Board | 70 × 50 mm, 2-layer, JLCPCB-assembled | **96 × 68 mm, 4-layer**, chamfered NE corner, ENIG, PCBWay |
| MCU | ESP32-C6-MINI-1 (RISC-V, native USB + BLE) | unchanged |
| Output | ~25 kbit/s conditioned — 3,156 B/s at 100 kHz | ~25 kbit/s, von Neumann only, no PRNG |
| Avalanche rail | TPS61040 boost, 18 V | **7-stage Dickson charge pump, 19.87 V** — no inductor, no switching near-field |
| Charger | TP4056 | **MCP73833** |
| Cell | fitted by the builder | **none supplied**; JST-PH socket only, owner fits their own |
| Enclosure | 3D printed, 76.6 × 57.4 × 20.7 mm, lid + tub | **107.4 × 79.4 × 24.60 mm**, split on the board plane, 5 printed parts + 3 fit gauges |

## Measuring the output

The [Rev B USB sample](captures/revb-server-usb.bin) contains 16 separate
8,192-byte draws from one board running the dark server profile. It passed
all 16 checks in the project's SP 800-22-based battery. See the
[capture notes](captures/README.md) for collection details and a replay
command. This single sample cannot establish entropy or certify the device.

The [validation log](docs/VALIDATION.md) covers earlier hardware, including
the pre-XOR logic analyser measurements and failed controls. Run
`host/prexor.py` on a PulseView recording to inspect the two channels
before conditioning.

## The board

| [Board floorplan](docs/img/revb-floorplan.svg) | Solder side |
|---|---|
| ![Rev B floorplan](docs/img/revb-floorplan.svg) | ![PCB back](docs/img/pcb-back.png) |

`D1` and `D2`, top left beside `TP1`, are the noise sources. `U2` is the dual
comparator; `U1` is the radio module, deliberately overhanging the east edge so
its antenna radiates into free air instead of over the ground pour. The shield
zone is silkscreened because a copper-foil lid grounds to `TP8`/`TP9`.

Fourteen test points bring out every stage on **both** channels — `TP1`/`TP10`
the two avalanche nodes, `TP4` and `TP5` the two raw channel bits, `TP6` the
avalanche rail (18 V on rev A, **19.87 V on rev B**), and `TP14`/`TP15` the
serial console. The pre-XOR measurement above is just a logic analyser on `TP4`
and `TP5`. They are `TP1`–`TP12`, `TP14`, `TP15`; there is no `TP13`. Full map
in [`docs/BRING-UP.md`](docs/BRING-UP.md) §4.

Full schematic: [`docs/img/schematic.svg`](docs/img/schematic.svg) · KiCad 10
sources in [`schematics/`](schematics/)

> These are renders of rev B. A real rev A board is silkscreened `REV G`, from an
> older numbering.

## Quickstart

Install [just](https://github.com/casey/just)
and [uv](https://docs.astral.sh/uv/). The host tools use Python 3.12.
The test suite is a Git submodule, so a ZIP download lacks that dependency.

```sh
git clone --recurse-submodules https://github.com/kybos-science/qreg-2000.git
cd qreg-2000
uv sync --locked
just                   # list the available recipes
just verify            # run statistical tests on the reference captures
just replay            # view a recording in the terminal, Ctrl-C to stop
```

For electrical design checks, first [supply the pinned vendor documents](docs/datasheets/README.md).

**With a board**, start with [bring-up](docs/BRING-UP.md). Check the device
selected by `just port` before flashing. A firmware build uses Docker and the
ESP-IDF image in [Justfile](Justfile). The image uses a release branch tag,
so record the image digest when reproducing a specific build.

```sh
just doctor            # check tools, USB and the submodule
just build revb        # compile only
just flash revb        # build and write the connected Rev B board
just status            # read health and operating state over USB
just watch             # view live output
```

`just validate` and `just validate ble` replace the tracked USB and BLE
captures respectively. Use [the capture guide](captures/README.md) to
preserve a generation before recording new measurements.

For CAD work, use KiCad 10 and OpenSCAD. The [Justfile](Justfile) defaults
to the macOS KiCad bundle. Override `KICAD`, `KPY` (Python with the KiCad
bindings) and `OPENSCAD` with `just --set NAME PATH RECIPE` as needed.

## Building one

[`production/pcbway/`](production/pcbway/) is the package the boards were ordered
with: gerbers, parts list, placement file and the note to the assembler. Packages
for Eurocircuits and JLCPCB sit beside it as alternatives, and
[`production/README.md`](production/README.md) explains the traps they share.
**Everything there is generated except the notes — never hand-edit it.**

When the boards come back, [`docs/BRING-UP.md`](docs/BRING-UP.md) is what to do
next: what to inspect before applying power, the rail checks in a safe order,
the two first-article measurements, and flashing the right firmware profile. It
stops where `docs/VALIDATION.md` starts.

**Measure every cell's polarity before you plug it in.** Four have arrived here
reversed, two of them from a listing that named its connector. How to tell the
connector families apart is in the rev A notes,
[`archive/docs/sourcing.md`](archive/docs/sourcing.md); its cell and case
dimensions do not apply to rev B.

[`enclosure/`](enclosure/) is parametric OpenSCAD — five printed parts plus three
fit gauges, no supports, and a two-colour scheme made entirely of filament swaps at named
print heights. How to print it: [`docs/print-profile.md`](docs/print-profile.md).

| | |
|---|---|
| ![Face](docs/img/qreg2000-face.png) | ![Edge](docs/img/qreg2000-edge.png) |

## Repository layout

Four kinds of file live here, and mixing them up is how this project has lost
its most expensive days:

| | meaning |
|---|---|
| 🟢 **SOURCE** | edit this. It is what everything else is derived from |
| ⚙️ **GENERATED** | **never hand-edit.** A command rebuilds it; your edit will be silently overwritten |
| 📜 **RECORD** | a past decision, kept on purpose. Read it for *why*, never as *what to do now* |

### Design references

| Question | Source of truth |
|---|---|
| What is on the board? | `schematics/qreg.kicad_pcb` — the board file itself, not any table describing it |
| Where can the enclosure put things? | [`docs/REVB-INTERFACE.md`](docs/REVB-INTERFACE.md) — every number measured from the board by script |
| Why is the case shaped like this? | [`enclosure/SPEC.md`](enclosure/SPEC.md) |
| How do I print it? | [`docs/print-profile.md`](docs/print-profile.md) |
| What compliance work remains? | [`docs/EU-COMPLIANCE.md`](docs/EU-COMPLIANCE.md) |

### Directories

| Path | | Contents |
|---|---|---|
| `schematics/` | 🟢⚙️ | KiCad 10 board and schematic — **the board file is the source of truth for the design**. Also the generators, the audits, and the routing pipeline. See the warning below |
| `firmware/` | 🟢 | `kybos_qreg_idf/` is the firmware: native ESP-IDF, profiles `revb` (just default) / `server` / `reva` / `bench` / `benchpins` |
| `host/` | 🟢 | Bench tools: `validate.py` (the gate), `capture.py`, `monitor.py`, `prexor.py`, `stlcheck.py` |
| `enclosure/` | 🟢 | `case.scad` is the geometry, `SPEC.md` argues it interface by interface |
| `enclosure/stl/` | ⚙️ | Rebuilt by `just stl` from `case.scad` |
| `enclosure/img/` | ⚙️ | Rebuilt by `./render_views.sh` |
| `enclosure/occupants.scad` | ⚙️ | Rebuilt by `just occupants` **from the board** — this is how the case learns where the parts are |
| `production/` | ⚙️ | Fabrication packages. **`pcbway/` is the one that was ordered.** `README.md`, `ORDER-REMARKS.md` and `pcbway/ASSEMBLY-NOTES.txt` are hand-written |
| `docs/` | mixed | See the table below |
| `docs/datasheets/` | 🟢 | [Manufacturer document manifest and setup](docs/datasheets/README.md) for the electrical design tests |
| `docs/img/` | ⚙️ | `schematic.svg`, `revb-floorplan.svg`, `revb-placement.svg` are plotted from the board. `pcb-*.png` and `qreg2000-*.png` are renders of rev B |
| `archive/` | 📜 | Rev A documents, closed reviews and early concepts. Never build from these |
| `captures/` | 🟢📜 | `usb.bin`/`ble.bin` are living files overwritten by each validation run; anything named after a hardware generation is a frozen archive |
| `brand/` | 🟢 | Marks, fonts, palette. Separately licensed — see its README |
| `tools/` | 🟢 | Blender render pipeline for marketing images |
| `LICENSES/`, `Justfile`, `pyproject.toml`, `uv.lock` | 🟢 | Project plumbing. **`just` on its own lists every command** |
| `randomness_testsuite/` | 🟢 | Git submodule — the NIST SP 800-22 implementation. Not our code |
| `logs/` | ⚙️ | Router logs, git-ignored |

### Documents in `docs/` and `enclosure/`

| File | | Note |
|---|---|---|
| `docs/EU-COMPLIANCE.md` | 🟢 | Compliance planning and remaining checks |
| `docs/REVB-INTERFACE.md` | 🟢 | Board → enclosure contract. Beats `SPEC.md` on any board number |
| `docs/print-profile.md` | 🟢 | How to print rev B |
| `docs/BRING-UP.md` | 🟢 | **How to power a new rev B board for the first time without destroying it.** Sits between the fab package and `VALIDATION.md` |
| `docs/VALIDATION.md` | 🟢📜 | The measurement record. Rev A silicon; its own final section lists what rev B invalidates |
| `docs/SW3-SOURCING.md` | 🟢 | Why the keyswitch is a Kailh Choc, and how it is fitted |
| `docs/DESIGN-TESTS-REVIEW.md` | 🟢 | Beats `DESIGN-TESTS.md` where they differ |
| `docs/HEALTH-TESTS.md` | 🟢 | Specification only — **no code has been written** |
| `enclosure/SPEC.md`, `enclosure/README.md` | 🟢 | Rev B case: why, and how to print and assemble |
| `enclosure/print-profiles/*.json` | 🟢 | Slicer profiles, **untested** — `print-profile.md` is canon |
| `docs/DESIGN.md` | 📜 | Rev A design language. Partly superseded; `SPEC.md` wins |
| `docs/DESIGN-TESTS.md` | 📜 | Superseded in part by its review |
| `docs/FIRMWARE-IDF.md` | 📜🟢 | Written for rev A; the rev B profile is described in `BRING-UP.md` §8 |

### ⚠️ Scripts in `schematics/` that rewrite the board

The board file is the source of truth, and several scripts overwrite it in
place. **Do not run any of these to "see what it does":**

| Script | What happens if you run it |
|---|---|
| `route_pipeline.sh` | **Destroys the current routing** and re-routes from scratch, non-deterministically. Everything hand-fixed since the last run is lost |
| `gen_qreg_pcb.py` | Same, but it refuses without `--force` |
| `gen_qreg_sch.py` | Overwrites the schematic **and** `qreg_components.json` with no guard |
| `fix_finepitch_shorts.py` | Adds four tracks with no idempotency check — a second run stacks duplicate copper |
| `route_qreg.py` | Imports whatever `.ses` is lying in `/tmp` into the live board |

Safe to run any time: everything named `audit_*`, `test_*`, `verify_*`, and
`just pcb-verify`, which runs them all.

## Licensing

- **Hardware** — [CERN-OHL-P 2.0](LICENSES/CERN-OHL-P-2.0.txt)
- **Firmware & host software** — [Apache-2.0](LICENSES/Apache-2.0.txt)
- **Documentation** — [CC-BY 4.0](LICENSES/CC-BY-4.0.txt)

These licenses cover original project contributions. Third-party material,
including [fonts](brand/fonts/licenses/), manufacturer datasheets and the
[randomness test suite](.gitmodules), retains its own terms.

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
mating housing explicitly. See [`archive/docs/sourcing.md`](archive/docs/sourcing.md) and
[`enclosure/SPEC.md`](enclosure/SPEC.md) §8.

Rev B moves both of those from warnings into hardware — a reverse-polarity
P-FET and an on-board over-discharge cut-off — because a safety property that
depends on the user reading a paragraph is not a safety property. Rev B also
ships **no cell**: the socket is fitted, the cell is the owner's. See
[`docs/EU-COMPLIANCE.md`](docs/EU-COMPLIANCE.md) §4.
