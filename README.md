# Kybos QREG-2000

**A pocket-sized quantum random event generator.** Two independent avalanche
noise sources, sampled at 100 kHz, conditioned in firmware, streamed over USB-C
or Bluetooth LE. Open hardware — board, firmware, enclosure, and the measurement
record that says it works.

![The Kybos QREG-2000](docs/img/qreg2000-hero.png)

> ### Which revision is this? Read this before believing any number below.
>
> **The design in this repository is rev B.** The board is **96 × 68 mm, four
> layers**, going to **Eurocircuits**; the enclosure is **107.4 × 79.4 ×
> 24.60 mm**, split on the board plane. Rev B has **not been fabricated yet**.
>
> **Every photograph and every entropy measurement here is rev A hardware**
> (70 × 50 mm, two layers, JLCPCB) — that is real, assembled, and validated,
> and it is *not* the design you would build today. `docs/VALIDATION.md` says
> which measurements rev B invalidates and must re-run on new silicon.
>
> Where any document disagrees with another, the map in
> **[Repository layout](#repository-layout)** names which one wins.

## What it actually is

Reverse-bias a zener diode past its breakdown voltage and it avalanches: a
carrier crossing the junction is accelerated hard enough to knock others loose,
each of those may knock loose more, and the cascade is stochastic. Whether any
given carrier ionises is probabilistic — not determined by anything that came
before it. That randomness is physical, not computed: there is no seed and no
algorithm behind it.

Being precise about which quantum effect, because this class of device attracts
the "everything is quantum at the bottom" criticism and it deserves a real
answer. The diode is an MMSZ5240B, 10 V, biased from the **19.87 V** rail
(§ below; 17.7 V was rev A's deleted boost rail). Breakdown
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

| | rev A — built and measured | rev B — the current design, not yet fabricated |
|---|---|---|
| Board | 70 × 50 mm, 2-layer, JLCPCB-assembled | **96 × 68 mm, 4-layer**, chamfered NE corner, ENIG, Eurocircuits |
| MCU | ESP32-C6-MINI-1 (RISC-V, native USB + BLE) | unchanged |
| Output | ~25 kbit/s conditioned — 3,156 B/s at 100 kHz | expected unchanged; **must be re-measured** |
| Avalanche rail | TPS61040 boost, 18 V | **7-stage Dickson charge pump, 19.87 V** — no inductor, no switching near-field |
| Charger | TP4056 | **MCP73833** |
| Cell | fitted by the builder | **none supplied**; JST-PH socket only, owner fits their own |
| Enclosure | 3D printed, 76.6 × 57.4 × 20.7 mm, lid + tub | **107.4 × 79.4 × 24.60 mm**, split on the board plane, 5 printed parts + 2 gauges |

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

Fourteen test points bring out every stage on **both** channels — `TP1`/`TP10`
the two avalanche nodes, `TP4` and `TP5` the two raw channel bits, `TP6` the
avalanche rail (18 V on rev A, **19.87 V on rev B**), and `TP14`/`TP15` the
serial console. The pre-XOR measurement above is just a logic analyser on `TP4`
and `TP5`. They are `TP1`–`TP12`, `TP14`, `TP15`; there is no `TP13`. Full map
in [`docs/BRING-UP.md`](docs/BRING-UP.md) §4.

Full schematic: [`docs/img/schematic.svg`](docs/img/schematic.svg) · KiCad 10
sources in [`schematics/`](schematics/)

> The photographs above are the **rev A** boards, silkscreened **REV G** — a
> leftover from the design's internal numbering before the rename to rev A.
> Corrected in rev B. If you see "rev G" in a document or a script docstring,
> it means rev A.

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
idf-build`, `just idf-flash`. It was **validated on rev A hardware on
2026-08-22 (entropy only)**; the Arduino sketch remains the firmware of record.
Its build profiles are still rev A only. See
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

[`production/`](production/) holds the complete **Eurocircuits** order package
for rev B: gerbers, two separate drill programmes (the switch holes must come
back unplated), both BOMs, the placement file, and a walkthrough covering the
traps — which service to pick, why the module overhangs the board edge, and
which parts have no reliable rotation data and must be checked by eye before
approving placement. **Everything in that directory except its two `.md` files
is generated by `just fab` — never hand-edit it.**

When the boards come back, [`docs/BRING-UP.md`](docs/BRING-UP.md) is what to do
next: what to inspect before applying power, the rail checks in a safe order,
the two first-article measurements, and the firmware trap that there is no rev B
build profile yet. It stops where `docs/VALIDATION.md` starts.

[`docs/sourcing.md`](docs/sourcing.md) covers everything that isn't the PCB, at
some length — **but it is a rev A document and its cell and enclosure numbers no
longer apply; read its banner first**. because most of it is judgement rather than part numbers: telling
JST connector families apart, why every LiPo cell must be metered before first
plug-in (four have arrived here reversed, including from the one listing that
named its mating connector explicitly), and which conductive-tape claims mean
what.

[`enclosure/`](enclosure/) is parametric OpenSCAD — five printed parts plus two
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
| ⚰️ **DEAD** | unreferenced. Kept only until someone confirms it can go |

### The five documents that win an argument

If two files disagree, these are the ones that are right:

| Question | Source of truth |
|---|---|
| What is on the board? | `schematics/qreg.kicad_pcb` — the board file itself, not any table describing it |
| Where can the enclosure put things? | [`docs/REVB-INTERFACE.md`](docs/REVB-INTERFACE.md) — every number measured from the board by script |
| Why is the case shaped like this? | [`enclosure/SPEC.md`](enclosure/SPEC.md) |
| How do I print it? | [`docs/print-profile.md`](docs/print-profile.md) |
| Can we legally sell it? | [`docs/EU-COMPLIANCE.md`](docs/EU-COMPLIANCE.md) |

### Directories

| Path | | Contents |
|---|---|---|
| `schematics/` | 🟢⚙️ | KiCad 10 board and schematic — **the board file is the source of truth for the design**. Also the generators, the audits, and the routing pipeline. See the warning below |
| `firmware/` | 🟢 | `kybos_qreg/` is the validated Arduino sketch (firmware of record); `kybos_qreg_idf/` is the native ESP-IDF port |
| `host/` | 🟢 | Bench tools: `validate.py` (the gate), `capture.py`, `monitor.py`, `prexor.py`, `stlcheck.py` |
| `enclosure/` | 🟢 | `case.scad` is the geometry, `SPEC.md` argues it interface by interface |
| `enclosure/stl/` | ⚙️ | Rebuilt by `just stl` from `case.scad` |
| `enclosure/img/` | ⚙️ | Rebuilt by `./render_views.sh` |
| `enclosure/occupants.scad` | ⚙️ | Rebuilt by `just occupants` **from the board** — this is how the case learns where the parts are |
| `enclosure/concepts/` | 📜 | The rev A drawing-board pass. Historical |
| `production/` | ⚙️ | The Eurocircuits package, all of it rebuilt by `just fab`. **The only hand-written files are `README.md` and `ORDER-REMARKS.md`** |
| `docs/` | mixed | See the table below — this is where the stale documents live |
| `docs/datasheets/` | 🟢 | Pinned PDFs; the design tests hash them so a swapped datasheet fails a test |
| `docs/img/` | ⚙️ | `schematic.svg`, `revb-floorplan.svg`, `revb-placement.svg` are plotted from the board. The product photos are rev A |
| `captures/` | 🟢📜 | `usb.bin`/`ble.bin` are living files overwritten by each validation run; anything named after a hardware generation is a frozen archive |
| `brand/` | 🟢 | Marks, fonts, palette. Separately licensed — see its README |
| `tools/` | 🟢 | Blender render pipeline for marketing images |
| `LICENSES/`, `Justfile`, `pyproject.toml`, `uv.lock` | 🟢 | Project plumbing. **`just` on its own lists every command** |
| `randomness_testsuite/` | 🟢 | Git submodule — the NIST SP 800-22 implementation. Not our code |
| `logs/` | ⚙️ | Router logs, git-ignored |

### Documents in `docs/` and `enclosure/`

| File | | Note |
|---|---|---|
| `docs/EU-COMPLIANCE.md` | 🟢 | **The compliance document of record.** Supersedes `QREG-2000-USB.md` |
| `docs/REVB-INTERFACE.md` | 🟢 | Board → enclosure contract. Beats `SPEC.md` on any board number |
| `docs/print-profile.md` | 🟢 | How to print rev B |
| `docs/BRING-UP.md` | 🟢 | **How to power a new rev B board for the first time without destroying it.** Sits between the fab package and `VALIDATION.md` |
| `docs/VALIDATION.md` | 🟢📜 | The measurement record. Rev A silicon; its own final section lists what rev B invalidates |
| `docs/SW3-SOURCING.md` | 🟢 | Why the keyswitch is consigned, not blocked |
| `docs/DESIGN-TESTS-REVIEW.md` | 🟢 | Beats `DESIGN-TESTS.md` where they differ |
| `docs/HEALTH-TESTS.md` | 🟢 | Specification only — **no code has been written** |
| `docs/PCB-REVIEW-2026-08-29-ADVERSARIAL.md` | 🟢 | Open review findings |
| `docs/PRE-FAB-REVIEW.md` | 🟢 | Cold pre-fab review of the board and the gerbers, 2026-08-29 |
| `enclosure/SPEC.md`, `enclosure/README.md` | 🟢 | Rev B case: why, and how to print and assemble |
| `enclosure/print-profiles/*.json` | 🟢 | Slicer profiles, **untested** — `print-profile.md` is canon |
| `docs/DESIGN.md` | 📜 | Rev A design language. Partly superseded; `SPEC.md` wins |
| `docs/QREG-2000-USB.md` | 📜 | Rev A radio-free premise, abandoned. `EU-COMPLIANCE.md` wins |
| `docs/REV-B-BRIEF.md` | 📜 | The proposal that started rev B. `SPEC.md`/`REVB-INTERFACE.md` are the outcome |
| `docs/DESIGN-TESTS.md` | 📜 | Superseded in part by its review |
| `docs/print-brief.md` | 📜 | A signpost only — points at `print-profile.md` |
| `docs/print-brief-revA.md` | 📜 | ⛔ **Do not print from this.** Rev A |
| `enclosure/SPEC-revA.md`, `enclosure/FIT-TEST.md` | 📜 | Rev A case and its first-article fit test — the reason rev B exists |
| `docs/sourcing.md` | 📜 | Rev A parts and cell. Banner-marked |
| `docs/bench-guide.html` | 📜 | The rev A breadboard tutorial |
| `docs/rework-bias-resistor.md` | 📜 | A rev A bench experiment, on rev A coordinates |
| `docs/battery-rfq.md`, `docs/battery-jauch-enquiry.md` | 📜 | ⛔ **Do not send.** Rev B ships no cell |
| `docs/firmware-platform-notes.md` | 📜 | 2026-08-15 research note; its conclusion was later overtaken |
| `docs/FIRMWARE-IDF.md` | 📜🟢 | Accurate, but its build profiles are rev A only |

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
