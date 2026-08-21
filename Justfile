# Kybos QREG-2000 — task runner.
#
#   just              list every recipe
#   just doctor       is the bench wired up and talking?
#   just flash        build + upload rev A firmware
#   just watch        live entropy monitor
#   just validate     the gate: capture + NIST battery + verdict
#
# Most recipes take a transport as their first argument, defaulting to usb:
#   just watch ble        just capture ble        just validate both

set shell := ["bash", "-uc"]

FQBN     := "esp32:esp32:esp32c6:CDCOnBoot=cdc"
SKETCH   := "firmware/kybos_qreg"
KICAD    := "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
OPENSCAD := "openscad"
FONTS    := "../brand/fonts"

_default:
    @just --list --unsorted

# ---------------------------------------------------------------- bench --

# Is the bench alive? Board present, toolchain sane, submodule fetched.
doctor:
    #!/usr/bin/env bash
    set -uo pipefail
    ok(){ printf '  \033[32m✓\033[0m %s\n' "$1"; }
    no(){ printf '  \033[31m✗\033[0m %s\n' "$1"; }
    echo "board"
    p=$(ls /dev/cu.usbmodem* 2>/dev/null | head -1)
    [ -n "$p" ] && ok "serial port $p" || no "no /dev/cu.usbmodem* — plug in USB-C (data cable, not charge-only)"
    echo "toolchain"
    command -v arduino-cli >/dev/null && ok "arduino-cli $(arduino-cli version | awk '{print $3}')" || no "arduino-cli missing — brew install arduino-cli"
    arduino-cli core list 2>/dev/null | grep -q "^esp32:esp32" && ok "esp32 core $(arduino-cli core list 2>/dev/null | awk '/^esp32:esp32/{print $2}')" || no "esp32 core missing — arduino-cli core install esp32:esp32"
    command -v uv >/dev/null && ok "uv" || no "uv missing — https://docs.astral.sh/uv/"
    command -v onod3000 >/dev/null && ok "onod3000 (optional second opinion)" || echo "  · onod3000 absent — validate.py will skip it"
    echo "repo"
    [ -f randomness_testsuite/FrequencyTest.py ] && ok "randomness_testsuite submodule" || no "submodule empty — git submodule update --init"
    command -v {{OPENSCAD}} >/dev/null && ok "openscad" || echo "  · openscad absent — enclosure recipes unavailable"
    [ -x {{KICAD}} ] && ok "kicad-cli" || echo "  · kicad-cli absent — fab recipes unavailable"

# Which serial port is the board on?
port:
    @ls /dev/cu.usbmodem* 2>/dev/null | head -1 || { echo "no board found" >&2; exit 1; }

# ------------------------------------------------------------- firmware --

# Build the rev A product firmware (default), or 'bench' / 'benchpins'.
build profile="reva":
    #!/usr/bin/env bash
    set -euo pipefail
    case "{{profile}}" in
      reva)      arduino-cli compile -b {{FQBN}} --build-property "compiler.cpp.extra_flags=-DKYBOS_REV_A" {{SKETCH}} ;;
      bench)     arduino-cli compile -b esp32:esp32:XIAO_ESP32C6 {{SKETCH}} ;;
      benchpins) arduino-cli compile -b esp32:esp32:XIAO_ESP32C6 --build-property "compiler.cpp.extra_flags=-DKYBOS_REV_A -DKYBOS_BENCH_PINS" {{SKETCH}} ;;
      *) echo "profile must be reva | bench | benchpins" >&2; exit 1 ;;
    esac

# Build and upload. CDCOnBoot=cdc is mandatory on rev A — without it there is no serial device.
flash profile="reva": (build profile)
    #!/usr/bin/env bash
    set -euo pipefail
    PORT=$(ls /dev/cu.usbmodem* 2>/dev/null | head -1)
    [ -n "$PORT" ] || { echo "no board on USB" >&2; exit 1; }
    case "{{profile}}" in
      reva) B="{{FQBN}}" ;;
      *)    B="esp32:esp32:XIAO_ESP32C6" ;;
    esac
    arduino-cli upload -b "$B" -p "$PORT" {{SKETCH}}
    echo "flashed $PORT — the port may re-enumerate; 'just port' to re-check"

# Raw serial console (Ctrl-A then K to quit screen).
console:
    @screen $(just port) 115200

# --------------------------------------------------------------- entropy --

# Live monitor: bit texture, monobit z, throughput. Ctrl-C to stop.
watch transport="usb":
    uv run host/monitor.py -t {{transport}}

# Replay a capture through the same display — no device needed.
replay file="captures/usb.bin":
    uv run host/monitor.py --file {{file}}

# Capture conditioned entropy. `just capture ble 100000`
capture transport="usb" bytes="500000":
    uv run host/capture.py -t {{transport}} -n {{bytes}}

# Ask the board for its status JSON (health, duty, rolls, charge state).
status:
    uv run host/capture.py --status

# THE GATE: capture + full NIST battery + verdict. usb | ble | both
validate transport="usb" bytes="500000":
    uv run host/validate.py -t {{transport}} -n {{bytes}}

# Re-run the battery on committed captures — verifiable from a bare clone.
verify:
    uv run host/validate.py --file captures/usb.bin --file captures/ble.bin

# Sample-rate sweep. Rates: 20 40 60 80 100 kHz.
sweep transport="usb":
    uv run host/capture.py -t {{transport}} --sweep 20,40,60,80,100

# Archive the current living captures under a generation name.
# `just archive reva-20260821` -> captures/reva-20260821-{usb,ble}.bin
archive name:
    #!/usr/bin/env bash
    set -euo pipefail
    for t in usb ble; do
      [ -f "captures/$t.bin" ] && cp "captures/$t.bin" "captures/{{name}}-$t.bin" && echo "captures/{{name}}-$t.bin"
    done

# ------------------------------------------------------- pre-XOR / stage 11 --

# Analyse a PulseView .sr: interval histogram + spectral peaks vs local background.
# Looks for a converter comb in the RAW channels, upstream of the XOR.
prexor file:
    uv run python3 host/prexor.py {{file}}

# ------------------------------------------------------------- enclosure --

# Export all enclosure STLs from case.scad.
stl:
    #!/usr/bin/env bash
    set -euo pipefail
    cd enclosure
    for p in base lid_print die cap plate; do
      out=$(echo "$p" | sed 's/_print//')
      OPENSCAD_FONT_PATH={{FONTS}} {{OPENSCAD}} -o "stl/qreg2000-$out.stl" -D "part=\"$p\"" case.scad
      echo "stl/qreg2000-$out.stl"
    done

# The interference gate. MUST report `Volumes: 1`. Slow (minutes).
fitcheck:
    #!/usr/bin/env bash
    set -euo pipefail
    cd enclosure
    OPENSCAD_FONT_PATH={{FONTS}} {{OPENSCAD}} -o /tmp/kybos-fit.stl -D 'part="fitcheck"' case.scad 2>&1 | grep -i "volume" || true

# Measure the exported STLs: bed contact, overhangs, watertightness.
# Guards the KYB-26 class of bug — a part that cannot print face-down.
stl-check:
    uv run python3 host/stlcheck.py enclosure/stl/*.stl

# Regenerate every image in docs/img from the current sources. Slow.
render:
    #!/usr/bin/env bash
    set -euo pipefail
    cd enclosure
    for spec in "hero:38,28.7,10,62,0,28,230" "face:38,28.7,10,0,0,0,190" "edge:38,28.7,10,78,0,0,215"; do
      n=${spec%%:*}; cam=${spec#*:}
      OPENSCAD_FONT_PATH={{FONTS}} {{OPENSCAD}} -o "../docs/img/qreg2000-$n.png" \
        --imgsize=1600,1100 --camera=$cam --colorscheme=Tomorrow -D 'part="assembly"' case.scad
    done
    cd ../schematics
    {{KICAD}} pcb render -o ../docs/img/pcb-front.png --side top -w 1800 -h 1300 \
        --quality high --background opaque --zoom 1.05 qreg.kicad_pcb
    {{KICAD}} pcb render -o ../docs/img/pcb-back.png --side bottom -w 1800 -h 1300 \
        --quality high --background opaque --zoom 1.05 qreg.kicad_pcb
    {{KICAD}} sch export svg -o /tmp/kybos-sch --exclude-drawing-sheet qreg.kicad_sch
    cp /tmp/kybos-sch/qreg.svg ../docs/img/schematic.svg
    echo "docs/img refreshed"

# ------------------------------------------------------------------ fab --

# Regenerate BOM + CPL + rotation audit from the board.
bom:
    uv run python3 schematics/gen_production.py

# Re-export gerbers and drill, then zip for JLCPCB.
gerbers:
    #!/usr/bin/env bash
    set -euo pipefail
    cd schematics
    {{KICAD}} pcb export gerbers --output ../production/gerbers \
        --layers "F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts" \
        --no-protel-ext --subtract-soldermask qreg.kicad_pcb
    {{KICAD}} pcb export drill --output ../production/gerbers/ --format excellon \
        --drill-origin absolute --excellon-zeros-format decimal \
        --excellon-oval-format route --excellon-units mm \
        --excellon-separate-th --generate-map --map-format gerberx2 qreg.kicad_pcb
    cd ../production/gerbers && rm -f ../qreg_gerbers.zip && zip -j ../qreg_gerbers.zip *.gbr *.drl *.gbrjob >/dev/null
    echo "production/qreg_gerbers.zip"

# Everything JLCPCB needs.
fab: bom gerbers
