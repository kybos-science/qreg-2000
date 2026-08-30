# Kybos QREG-2000 — task runner.
#
#   just              list every recipe
#   just doctor       is the bench wired up and talking?
#   just flash        build + upload rev A firmware
#   just watch        live entropy monitor
#   just validate     the gate: capture + NIST battery + verdict
#
# Most recipes take a transport as their first argument, defaulting to usb:
#   just capture ble      just validate both

set shell := ["bash", "-uc"]

FQBN      := "esp32:esp32:esp32c6:CDCOnBoot=cdc"
SKETCH    := "firmware/kybos_qreg"
IDF_PROJ  := "firmware/kybos_qreg_idf"
# Pinned, not `latest`: the toolchain version is part of the firmware's
# provenance. Bump this deliberately and re-run `just validate`.
IDF_IMAGE := "espressif/idf:release-v5.5"
KICAD    := "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
KPY      := "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3"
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
    if docker version >/dev/null 2>&1; then
      docker image inspect {{IDF_IMAGE}} >/dev/null 2>&1 \
        && ok "{{IDF_IMAGE}}" \
        || echo "  · {{IDF_IMAGE}} not pulled — 'just idf-build' will fetch it"
    else
      echo "  · docker not running — ESP-IDF recipes unavailable (the Arduino build is unaffected)"
    fi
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

# ----------------------------------------------------------- firmware/idf --
#
# The native ESP-IDF firmware (firmware/kybos_qreg_idf). Builds inside a pinned
# container so the toolchain is reproducible from a bare clone; flashes from
# the host with esptool, because macOS cannot pass a USB device into a
# container and an RFC2217 bridge is a moving part we do not need.

# Build the ESP-IDF firmware. Profiles: reva | bench | benchpins.
idf-build profile="reva":
    #!/usr/bin/env bash
    set -euo pipefail
    mkdir -p "$HOME/.cache/kybos-idf-ccache"
    docker run --rm -v "$PWD:/project" -w "/project/{{IDF_PROJ}}" \
      -u "$(id -u)" -e HOME=/tmp -e IDF_GIT_SAFE_DIR='*' \
      -e IDF_COMPONENT_MANAGER=0 \
      -e IDF_CCACHE_ENABLE=1 -e CCACHE_DIR=/ccache \
      -v "$HOME/.cache/kybos-idf-ccache:/ccache" \
      {{IDF_IMAGE}} \
      idf.py -B "build/{{profile}}" -DKYBOS_PROFILE={{profile}} build

# Build and flash the ESP-IDF firmware from the host.
idf-flash profile="reva": (idf-build profile)
    #!/usr/bin/env bash
    set -euo pipefail
    PORT=$(ls /dev/cu.usbmodem* 2>/dev/null | head -1)
    [ -n "$PORT" ] || { echo "no board on USB" >&2; exit 1; }
    cd "{{IDF_PROJ}}/build/{{profile}}"
    uv run --with esptool python -m esptool --chip esp32c6 -p "$PORT" -b 460800 \
      write_flash @flash_args
    echo "flashed $PORT — the port may re-enumerate; 'just port' to re-check"

# Where did the flash go? Per-component size breakdown.
idf-size profile="reva":
    docker run --rm -v "$PWD:/project" -w "/project/{{IDF_PROJ}}" \
      -u "$(id -u)" -e HOME=/tmp -e IDF_COMPONENT_MANAGER=0 {{IDF_IMAGE}} \
      idf.py -B "build/{{profile}}" size-components

# Interactive sdkconfig editor (writes sdkconfig, not sdkconfig.defaults).
idf-menuconfig profile="reva":
    # A change meant to be permanent must be written back with
    # `idf.py save-defconfig` and committed as sdkconfig.defaults.
    docker run --rm -it -v "$PWD:/project" -w "/project/{{IDF_PROJ}}" \
      -u "$(id -u)" -e HOME=/tmp -e IDF_COMPONENT_MANAGER=0 {{IDF_IMAGE}} \
      idf.py -B "build/{{profile}}" -DKYBOS_PROFILE={{profile}} menuconfig

# Every profile, from scratch. The gate before touching the firmware.
idf-check:
    #!/usr/bin/env bash
    set -euo pipefail
    # sdkconfig too, not just build/: sdkconfig.defaults is only consulted when
    # sdkconfig does not exist, so a stale one silently masks a config change.
    rm -rf "{{IDF_PROJ}}/build" "{{IDF_PROJ}}/sdkconfig"
    for p in reva bench benchpins; do
      echo "=== $p ==="
      just idf-build "$p" 2>&1 | grep -E 'error:|FAILED|binary size' || true
    done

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

# Is this unit real? Raw channels, HV-off proof, whitening bypass, verdict.
selftest *args:
    uv run host/selftest.py {{args}}

# Is a capture nothing but entropy? Guards the console-on-the-data-port bug.
purity +files:
    uv run host/purity.py {{files}}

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

# Export all enclosure STLs from case.scad, then measure them: bed contact,
# overhangs, watertightness, and each part's max z and shell count against
# the model's own manifest.
#
# An unknown part name falls through case.scad's if-chain to assembly(), so a
# typo in the list below exports the whole assembly under that part's name
# rather than failing.
# Export every enclosure STL from case.scad, then measure them.
stl:
    #!/usr/bin/env bash
    set -euo pipefail
    cd enclosure
    # THE BANNER IS DERIVED, NOT TYPED. It reads SW3's anchor out of
    # occupants.scad, which gen_occupants.py writes FROM THE BOARD, so an
    # `echo` of a literal cannot go stale here. occupants.scad's own
    # staleness is asserted separately, by case.scad.
    echo "configuration: rocker_mode=e, cap_style=tight, sw3_prop=TRUE,"
    echo "  a3_piezo=false, a4_rt1=false"
    echo ""
    python3 - <<'BANNER'
    import re, sys
    s = open('occupants.scad').read()
    m = re.search(r'\["SW3",\s*([-\d.]+),\s*([-\d.]+),\s*"F"\]', s)
    if not m:
        sys.exit('  occupants.scad carries no SW3 anchor. Run `just occupants`.')
    x, y = float(m.group(1)), float(m.group(2))
    dx, dy = 86.59 - x, 60.00 - y
    if abs(dx) < 0.005 and abs(dy) < 0.005:
        print('  A1\' HAS LANDED. occupants.scad has SW3 at (%.2f, %.2f),'
              % (x, y))
        print('  which is the only position cap_style="tight" is registered')
        print('  on. These STLs match the board you can order today.')
    else:
        print('  *** THESE STLs REQUIRE BOARD ASK A1\' (SW3 -> 86.59, 60.00).')
        print('  occupants.scad has SW3 at (%.2f, %.2f), so a cap printed'
              % (x, y))
        print('  from these files sits %.2f mm east and %.2f mm south of the'
              % (dx, dy))
        print('  switch. Move SW3, then run `just occupants`. To print')
        print('  against the board as it IS, the fallback is in SPEC 7.6:')
        print('  -D cap_style="baseline" -D sw3_prop=false')
    BANNER
    echo ""
    echo "  A4 (RT1 -> 45,37) HAS LANDED on the board too. a4_rt1 stays"
    echo "  false on purpose: its false branch READS the board, so the flag"
    echo "  is now a no-op rather than a second source of truth."
    for p in base top_print die_print cap_print tile_print gauge capgauge; do
      out=$(echo "$p" | sed 's/_print//')
      OPENSCAD_FONT_PATH={{FONTS}} {{OPENSCAD}} -o "stl/qreg2000-$out.stl" -D "part=\"$p\"" case.scad
      echo "stl/qreg2000-$out.stl"
    done
    # LIVENESS ON THE EXPORT. case.scad emits what each part's max z and
    # shell count must be; this compares the STL that just landed on disk
    # against the model's own claim.
    OPENSCAD_FONT_PATH={{FONTS}} {{OPENSCAD}} -o /tmp/kybos-manifest.stl \
      -D 'part="manifest"' case.scad 2>&1 | grep -E 'MANIFEST' \
      | sed 's/^ECHO: //;s/"//g' > /tmp/kybos-manifest.txt || true
    # `|| true` is load-bearing: part="manifest" emits echoes and NO geometry,
    # so openscad exits non-zero on an empty top-level object and `set -e`
    # killed the recipe before the check it had just written could run.
    cd .. && uv run python3 host/stlcheck.py --manifest /tmp/kybos-manifest.txt "enclosure/stl/*.stl"

# The preview plate: every printable part laid out side by side in ONE file.
#
# It had no export path until 2026-08-30 and that is how it went weeks with
# base and top INTERPENETRATING -- OpenSCAD unioned them and deleted the
# overlap, so both parts came out the wrong shape and nothing ever looked.
# So the recipe carries the check that would have caught it, and the check is
# on VOLUME, not on facet counts: a facet count is not invariant under a
# rigid transform in this exporter (the tile loses 30 sliver facets to
# rounding when it is translated -- SPEC 9 #41), but a volume is. If any two
# parts overlap, the union's volume is LESS than the sum of the parts.
#
# Export the preview plate, and prove no two parts on it share space.
plate:
    #!/usr/bin/env bash
    set -euo pipefail
    cd enclosure
    # BINARY. The plate is every part in one file; as ASCII it is 19 MB of
    # repository for a preview, against 5.6 MB binary and the same mesh.
    OPENSCAD_FONT_PATH={{FONTS}} {{OPENSCAD}} -o stl/qreg2000-plate.stl \
      --export-format binstl -D 'part="plate"' case.scad
    echo "stl/qreg2000-plate.stl"
    python3 - <<'PLATECHECK'
    import struct, sys
    def tris(p):
        d = open(p, 'rb').read()
        if d[:5] == b'solid' and b'facet normal' in d[:2000]:
            out, cur = [], []
            for ln in d.decode('utf8', 'replace').split('\n'):
                if 'vertex' in ln:
                    cur.append(tuple(float(x) for x in ln.split()[1:4]))
                    if len(cur) == 3: out.append(tuple(cur)); cur = []
            return out
        n = struct.unpack('<I', d[80:84])[0]
        return [tuple(tuple(v[3+3*k:6+3*k]) for k in range(3))
                for v in (struct.unpack('<12f', d[84+50*i:132+50*i])
                          for i in range(n))]
    def vol(t):
        return abs(sum(a[0]*(b[1]*c[2]-b[2]*c[1]) - a[1]*(b[0]*c[2]-b[2]*c[0])
                       + a[2]*(b[0]*c[1]-b[1]*c[0]) for a, b, c in t) / 6)
    parts = ["base", "top", "die", "tile", "cap", "gauge"]
    want = sum(vol(tris("stl/qreg2000-%s.stl" % n)) for n in parts)
    got  = vol(tris("stl/qreg2000-plate.stl"))
    d = got - want
    print("  parts %.3f mm3, plate %.3f mm3, difference %+.3f" % (want, got, d))
    if abs(d) > max(0.01, 1e-5 * want):
        sys.exit("  PLATE PARTS OVERLAP: the union is %.3f mm3 SHORT of the "
                 "six parts laid on it, so at least two of them are sharing "
                 "space and the union has reshaped them." % -d
                 if d < 0 else
                 "  PLATE IS BIGGER THAN ITS PARTS by %.3f mm3, which it "
                 "cannot be. The plate is not made of these six files." % d)
    print("  plate: PASS — six parts, no shared space")
    PLATECHECK

# Wall thickness, measured. JLC3DP's SLA quoter paints a thin-wall heatmap
# over an uploaded plate and it painted this enclosure's rims, the tile's edge
# and the whole die red. A heatmap is a picture. This cuts each part into
# sections in all three axes and asks, exactly, where a disc of diameter t
# does not fit -- the same test, run rather than sampled.
#
# READ THE CURVE, not one number. A wall of constant thickness w contributes
# nothing below w and its whole area at w: a STEP. A feather edge -- a 45 deg
# facet dying into a rim -- ramps smoothly to zero. Steps are walls. Ramps
# are edges, and an edge is not a defect.
#
# Measure the wall thickness of every printed part, in all three axes.
thinwall *ARGS:
    #!/usr/bin/env bash
    set -euo pipefail
    cd enclosure
    uv run python3 thinwall.py {{ARGS}} \
      stl/qreg2000-base.stl stl/qreg2000-top.stl stl/qreg2000-die.stl \
      stl/qreg2000-tile.stl stl/qreg2000-cap.stl stl/qreg2000-gauge.stl \
      stl/qreg2000-capgauge.stl

# Regenerate occupants.scad from the PCB. It is generated, never hand-edited.
occupants:
    uv run python3 enclosure/gen_occupants.py

# Re-export schematics/qreg.net from qreg.kicad_sch.
#
# qreg.net feeds audit_netlist.py, dt_lib.py and sim_pump.py. audit_netlist.py
# re-exports and compares on every run; this is what it tells you to run when
# the two differ.
# Re-export schematics/qreg.net from qreg.kicad_sch.
netlist:
    #!/usr/bin/env bash
    set -euo pipefail
    cd schematics
    {{KICAD}} sch export netlist --format kicadsexpr -o qreg.net qreg.kicad_sch
    echo "schematics/qreg.net"

# THE MECHANICAL GATES. Slow (minutes), with a real exit code.
#
#   fitcheck  shell vs occupant      PASS = Volumes: 1
#   internal  occupant vs occupant   PASS = Volumes: 1
#   probes    every bay feature is present, counted by witness cube
#   captravel cap clears the shell at rest AND at full press
#   minclear  same cut, occupants grown by clear_margin (0.3) — DIAGNOSTIC,
#             not pass/fail: intended contacts (boss tops against the board
#             underside) legitimately show up here.
#
# These prove GEOMETRY, not force. They say nothing about cell compression
# under lid clamping load, lead survival across a reassembly cycle, or insert
# pull-out over repeated openings. Those stay physical tests.
# The mechanical gates: fit, internal clearance, liveness, cap travel.
gates:
    #!/usr/bin/env bash
    set -uo pipefail
    cd enclosure
    rc=0
    # THE SHIPPING CONFIGURATION. cap_style="tight" ships and is registered
    # only on board ask A1', so sw3_prop is pinned TRUE: the flag records
    # that the shipping face depends on that switch position, and a silent
    # revert fails here rather than re-registering the keycap against
    # nothing. a3_piezo is false: A3 is withdrawn and BZ1 has not moved.
    #
    # THIS GATE CANNOT SEE SW3's own pads and courtyard against the board
    # edge; those live in the PCB. SPEC 6.5 carries that arithmetic.
    GATECFG=(-D sw3_prop=true -D a3_piezo=false -D 'cap_style="tight"')
    #
    # EVERY SEAT that is legal against the as-built board. "sw" is absent:
    # without ask A3 the piezo vent runs through its aperture, and case.scad
    # asserts on that rather than drawing it. "se" is absent: A1' brings the
    # collapse key's Ø7.0 reaction post south to model y 17.50 and a
    # south-wall rocker needs 16.70 mm of intrusion, a 2.70 mm lap into the
    # terminal band (SPEC 6.5). "e" leads because it is the shipping seat and
    # the diagnostics below run on whichever seat leads the list; "c" keeps
    # the south-wall geometry gated.
    # Override with e.g. SEATS="c".
    SEATS=${SEATS:-"e c"}
    run(){ p=$1; m=$2; OPENSCAD_FONT_PATH={{FONTS}} {{OPENSCAD}} -o "/tmp/kybos-$p-$m.stl" \
             "${GATECFG[@]}" -D "rocker_mode=\"$m\"" -D "part=\"$p\"" "${@:3}" case.scad 2>&1 \
             | awk '/Volumes:/{print $2}' | tail -1 > "/tmp/kybos-$p-$m.vol"; }
    # THE SAME RUN AT A DELIVERED BOARD THICKNESS. The case is cut at ONE
    # number; the board is not. board_t_as puts a real board inside a
    # nominal case without moving the case with it.
    runt(){ p=$1; t=$2; g=${TAG:-}; OPENSCAD_FONT_PATH={{FONTS}} {{OPENSCAD}} -o "/tmp/kybos-$p-t$t$g.stl" \
             "${GATECFG[@]}" -D "rocker_mode=\"$TOLSEAT\"" -D "part=\"$p\"" \
             -D "board_t_as=$t" "${@:3}" case.scad 2>&1 \
             | awk '/Volumes:/{print $2}' | tail -1 > "/tmp/kybos-$p-t$t$g.vol"; }
    # seats are independent, so run them at once rather than end to end
    for m in $SEATS; do for g in fitcheck internal; do run $g $m & done; done
    wait
    for m in $SEATS; do
      for g in fitcheck internal; do
        v=$(cat "/tmp/kybos-$g-$m.vol" 2>/dev/null)
        if [ "$v" = "1" ]; then printf '  \033[32m✓\033[0m %-9s rocker=%-3s Volumes: 1\n' "$g" "$m"
        else printf '  \033[31m✗\033[0m %-9s rocker=%-3s Volumes: %s — %s enclosed collision volume(s), see /tmp/kybos-%s-%s.stl\n' "$g" "$m" "${v:-?}" "$(( ${v:-1} - 1 ))" "$g" "$m"; rc=1; fi
      done
    done
    # LIVENESS. Every check above is a PRESENCE test - does A collide with B -
    # and OpenSCAD's failure mode is ABSENCE, so an emptier model scores
    # better. probes() is the converse: one witness cube inside each piece of
    # bay furniture, each derived from the same variable (or transform) as the
    # feature it witnesses. N probes => N+1 Nef volumes. Fewer means something
    # is gone.
    m0=$(echo $SEATS | awk '{print $1}')
    OPENSCAD_FONT_PATH={{FONTS}} {{OPENSCAD}} -o /tmp/kybos-manifest.stl \
      "${GATECFG[@]}" -D "rocker_mode=\"$m0\"" -D 'part="manifest"' case.scad 2>&1 \
      | grep -E 'MANIFEST|PROBES' | sed 's/^ECHO: //;s/"//g' > /tmp/kybos-manifest.txt
    np=$(awk '/^PROBES/{print $2}' /tmp/kybos-manifest.txt)
    run probes $m0
    pv=$(cat /tmp/kybos-probes-$m0.vol 2>/dev/null)
    if [ "$pv" = "$(( np + 1 ))" ]; then
      printf '  \033[32m✓\033[0m %-9s rocker=%-3s %s/%s features present\n' probes "$m0" "$np" "$np"
    else
      printf '  \033[31m✗\033[0m %-9s rocker=%-3s Volumes: %s, want %s — %s bay feature(s) MISSING, see /tmp/kybos-probes-%s.stl\n' \
        probes "$m0" "${pv:-?}" "$(( np + 1 ))" "$(( np + 1 - ${pv:-1} ))" "$m0"; rc=1
    fi
    # THE TRAVEL GATE. Asserts that THE SWITCH bottoms out on its own stop,
    # never the enclosure: it intersects the cap AT REST and the cap PUSHED
    # ALL THE WAY DOWN with the shells, and both must be empty. This is a
    # shell-versus-shell check, so it sees what fitcheck cannot - fitcheck
    # intersects the union of the shells with the OCCUPANTS, and cap()
    # against top() is not in that.
    #
    # THE COUNT IS TRIANGLES, NOT `Volumes:`. OpenSCAD prints the Volumes
    # block only when the result goes down the CGAL Nef path, and a lone
    # witness cube does not. 12 facets = the witness alone = PASS.
    rm -f /tmp/kybos-captravel-$m0.stl
    OPENSCAD_FONT_PATH={{FONTS}} {{OPENSCAD}} -o "/tmp/kybos-captravel-$m0.stl" \
      "${GATECFG[@]}" -D "rocker_mode=\"$m0\"" -D 'part="captravel"' \
      case.scad >/dev/null 2>&1 || true
    ct=$(grep -c "facet normal" "/tmp/kybos-captravel-$m0.stl" 2>/dev/null || echo 0)
    if [ "$ct" = "12" ]; then
      printf '  \033[32m✓\033[0m %-9s rocker=%-3s cap clears the shell at rest AND at full travel\n' captravel "$m0"
    elif [ "$ct" -gt 12 ] 2>/dev/null; then
      printf '  \033[31m✗\033[0m %-9s rocker=%-3s %s facets where 12 is the witness — THE ENCLOSURE IS THE TRAVEL STOP, see /tmp/kybos-captravel-%s.stl\n' \
        captravel "$m0" "$ct" "$m0"; rc=1
    else
      printf '  \033[31m✗\033[0m %-9s rocker=%-3s %s facets — the WITNESS is gone, so this did not build\n' \
        captravel "$m0" "$ct"; rc=1
    fi
    # =================================================================
    # THE TOLERANCE EXTREMES. Everything above this line ran a NOMINAL
    # board in a NOMINAL case, and that is how a keycap defect survived
    # weeks of green gates: the plug's guide engagement tracked board
    # thickness 1:1 and sat exactly on its own 1.40 mm minimum at nominal,
    # so it failed on every board thinner than nominal — roughly half of
    # any real run, because no fabricator delivers the midpoint. JLCPCB
    # publish +-10 % above 1.0 mm; Beta LAYOUT +-0.13 mm.
    # MANUFACTURING-OPTIONS A.3.1.
    #
    # So the extremes are gated, not sampled. The engagement arithmetic is
    # asserted over the whole range inside case.scad on every run; these
    # are the GEOMETRIC checks, which no assertion can stand in for.
    # =================================================================
    TOLSEAT=$m0
    TOLS=${TOLS:-"1.44 1.76"}
    for t in $TOLS; do for g in fitcheck internal; do runt $g $t & done; done
    wait
    for t in $TOLS; do
      for g in fitcheck internal; do
        v=$(cat "/tmp/kybos-$g-t$t.vol" 2>/dev/null)
        if [ "$v" = "1" ]; then printf '  \033[32m✓\033[0m %-9s board=%-5s Volumes: 1\n' "$g" "$t"
        else printf '  \033[31m✗\033[0m %-9s board=%-5s Volumes: %s — %s collision volume(s) at a %s mm board, see /tmp/kybos-%s-t%s.stl\n' "$g" "$t" "${v:-?}" "$(( ${v:-1} - 1 ))" "$t" "$g" "$t"; rc=1; fi
      done
    done
    # -----------------------------------------------------------------
    # FAULT INJECTION, because a tolerance gate that only ever runs the
    # midpoint would be the eighth check in this repo that was green while
    # not checking. Two defects go in and both must come back out.
    # -----------------------------------------------------------------
    # 1. THE ARITHMETIC. Restore the exact number A.3.1 found — the old
    #    cap_guide_z0 = 20.60 — and the model must REFUSE TO BUILD.
    inj=$(OPENSCAD_FONT_PATH={{FONTS}} {{OPENSCAD}} -o /tmp/kybos-inj.stl \
            "${GATECFG[@]}" -D "rocker_mode=\"$m0\"" -D 'part="cap"' \
            -D 'cap_guide_z0=20.60' case.scad 2>&1 | grep -c 'THE PLUG COCKS' || true)
    if [ "$inj" -ge 1 ]; then
      printf '  \033[32m✓\033[0m %-9s the old cap_guide_z0=20.60 is REJECTED (worst-case 1.24 mm)\n' faultinj
    else
      printf '  \033[31m✗\033[0m %-9s cap_guide_z0=20.60 BUILT. The engagement assertion is not checking.\n' faultinj; rc=1
    fi
    # 2. THE GEOMETRY, and specifically that the EXTREME RUN sees what the
    #    nominal run cannot. z_pil is the clamp pillars' underside; it is
    #    referenced to the thickest board for exactly this reason. Put it
    #    back on the nominal board (14.38) and fitcheck must stay clean at
    #    1.60 and go dirty at 1.76. A pass at BOTH ends means the extreme
    #    run is not reaching the geometry and the whole block above is
    #    decoration.
    TAG=-inj runt fitcheck 1.60 -D z_pil=14.38 &
    TAG=-inj runt fitcheck 1.76 -D z_pil=14.38 &
    wait
    n60=$(cat /tmp/kybos-fitcheck-t1.60-inj.vol 2>/dev/null)
    n76=$(cat /tmp/kybos-fitcheck-t1.76-inj.vol 2>/dev/null)
    if [ "$n60" = "1" ] && [ "${n76:-1}" != "1" ]; then
      printf '  \033[32m✓\033[0m %-9s a pillar 0.08 mm too low is INVISIBLE at 1.60 (Volumes 1) and CAUGHT at 1.76 (Volumes %s)\n' faultinj "$n76"
    else
      printf '  \033[31m✗\033[0m %-9s injected pillar: 1.60 gave Volumes %s (want 1), 1.76 gave %s (want >1). The extreme run is not reaching the geometry.\n' faultinj "${n60:-?}" "${n76:-?}"; rc=1
    fi
    # minclear is a diagnostic, not a verdict, so it runs on the first seat only
    run minclear $m0
    printf '  \033[33m·\033[0m %-9s rocker=%-3s Volumes: %s (diagnostic — intended contacts appear here too)\n' minclear "$m0" "$(cat /tmp/kybos-minclear-$m0.vol 2>/dev/null)"
    [ $rc -eq 0 ] && echo "gates: PASS" || echo "gates: FAIL"
    exit $rc

# Export the render groups (black body / cyan / lit pips) for Blender.
render-parts:
    #!/usr/bin/env bash
    set -euo pipefail
    rm -rf /tmp/kybos-render && mkdir -p /tmp/kybos-render
    cd enclosure
    # Nine exports, in parallel. One file per Blender material: the four
    # black shells stay separate because a union of base + top + die + cap is
    # minutes of CGAL for a mesh Cycles shades identically, and "rocker",
    # "rockerpad" and "rockerink" are the bought part's three finishes
    # (textured tool, polished tool, pad-printed ink). Their union is
    # case.scad's rocker_art(), which is RENDER-ONLY - no gate may read it.
    # The gates measure occ_rocker(), a bigger, blunter box.
    for g in base top die cap cyan pips rocker rockerpad rockerink; do
      case $g in base|top|die|cap) out="black-$g" ;; *) out="$g" ;; esac
      ( OPENSCAD_FONT_PATH={{FONTS}} {{OPENSCAD}} -o "/tmp/kybos-render/$out.stl" \
          -D "group=\"$g\"" render_parts.scad >/dev/null 2>&1 \
        && echo "  /tmp/kybos-render/$out.stl" ) &
    done
    wait
    ls /tmp/kybos-render/*.stl >/dev/null

# THE MARKETING SET. No shot is hand-tuned: every camera, light rig and
# material lives in tools/render.py and every mesh is generated, so a
# geometry change is re-shot with one command.
#
#   just marketing                 the whole set
#   just marketing "hero face"     just those
#   SAMPLES=512 just marketing     print quality
# The marketing render set. `just marketing "hero face"` for a subset.
marketing views="": render-parts
    #!/usr/bin/env bash
    set -euo pipefail
    OUT=enclosure/img/marketing
    mkdir -p "$OUT"
    V="{{views}}"
    [ -z "$V" ] && V="hero three-quarter face die-key seam east key"
    # Three ways for a dead view to fail loudly: the log goes to a FILE so
    # grep cannot eat blender's exit code, the target PNG is DELETED FIRST so
    # a stale one cannot impersonate a fresh render, and the file must exist
    # and be non-empty afterwards.
    fail=0
    for v in $V; do
      echo "  -> $OUT/$v.png"
      rm -f "$OUT/$v.png"
      log=$(mktemp)
      if blender -b -P tools/render.py -- --view "$v" --out "$OUT/$v.png" \
           --samples "${SAMPLES:-192}" --width "${WIDTH:-2200}" >"$log" 2>&1
      then
        grep -E "^\[render\]|Error|Traceback" "$log" || true
      else
        echo "  !! blender exited $? on view \"$v\" -- last 20 lines:" >&2
        tail -20 "$log" >&2
        fail=1
      fi
      rm -f "$log"
      if [ ! -s "$OUT/$v.png" ]; then
        echo "  !! view \"$v\" wrote no image to $OUT/$v.png" >&2
        fail=1
      fi
    done
    [ "$fail" -eq 0 ] || { echo "marketing: one or more views FAILED" >&2; exit 1; }
    echo "  all views regenerated:"
    for v in $V; do printf '    %s  %s\n' "$(date -r "$OUT/$v.png" +%H:%M:%S)" "$OUT/$v.png"; done

# SPEC 12 names this recipe as what reopens the bevel_back ruling; 0.80 ships.
#
# The decision sheet for the cyan hairline on the deck's face bevel: the face at
# bevel_back 0.70 / 0.80 / 0.90, same camera, same light, product scale.
# The bevel_back decision sheet: the face at 0.70 / 0.80 / 0.90 side by side.
hairline:
    #!/usr/bin/env bash
    set -euo pipefail
    OUT=enclosure/img/decisions
    mkdir -p "$OUT"
    # ONLY THE CYAN GROUP MOVES, and it moves by 0.10 mm. The black shells,
    # the pips and the rocker are byte-identical across all three, so they
    # are exported ONCE and shared by symlink -- otherwise this is three
    # full render-parts runs (and three CGAL passes over the base) to
    # change one frustum.
    [ -f /tmp/kybos-render/black-base.stl ] || just render-parts
    for b in 0.70 0.80 0.90; do
      d=/tmp/kybos-hair-$b
      rm -rf "$d"; mkdir -p "$d"
      for f in /tmp/kybos-render/*.stl; do ln -sf "$f" "$d/$(basename "$f")"; done
      rm -f "$d/cyan.stl"
      ( cd enclosure && OPENSCAD_FONT_PATH={{FONTS}} {{OPENSCAD}} \
          -o "$d/cyan.stl" -D 'group="cyan"' -D "bevel_back=$b" \
          render_parts.scad >/dev/null 2>&1 )
      rm -f "$OUT/hairline-$b.png"
      log=$(mktemp)
      if ! blender -b -P tools/render.py -- --view face --parts "$d" \
           --out "$OUT/hairline-$b.png" --samples "${SAMPLES:-192}" \
           --width "${WIDTH:-1800}" >"$log" 2>&1; then
        echo "  !! blender failed on bevel_back=$b:" >&2; tail -20 "$log" >&2
        exit 1
      fi
      rm -f "$log"
      [ -s "$OUT/hairline-$b.png" ] || { echo "  !! no image for $b" >&2; exit 1; }
      printf '  %s  %s\n' "$(date -r "$OUT/hairline-$b.png" +%H:%M:%S)" "$OUT/hairline-$b.png"
    done
    uv run --with pillow python3 tools/contact_sheet.py \
      --out "$OUT/decision-cyan-hairline.png" \
      --title "THE CYAN LINE ROUND THE FACE - DECIDED" \
      --note "DECIDED 2026-08-29: the middle one ships. It comes free with the cyan lettering and cannot be removed - only made thinner or thicker. Same camera, same light, product scale." \
      --caption "Not taken. Almost invisible; the lettering's cyan is a little muted." \
      --caption "CHOSEN. The lettering is solid cyan and the line reads as deliberate." \
      --caption "Not taken. Solid cyan lettering too, but the line clearly reads as a line." \
      "NOT TAKEN - THINNEST::$OUT/hairline-0.70.png" \
      "CHOSEN - MIDDLE::$OUT/hairline-0.80.png" \
      "NOT TAKEN - THICKEST::$OUT/hairline-0.90.png"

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
    {{ KICAD }} pcb export svg --layers F.Cu,B.Cu,F.SilkS,B.SilkS,F.Fab,Edge.Cuts \
        --page-size-mode 2 --exclude-drawing-sheet -o ../docs/img/revb-placement.svg qreg.kicad_pcb
    # revb-floorplan.svg needs KiCad's OWN python -- pcbnew is not in .venv.
    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 \
        render_floorplan.py && cp /tmp/revb-floorplan.svg ../docs/img/revb-floorplan.svg
    echo "docs/img refreshed"

# --------------------------------------------------------- design tests --

# Re-derive every safety-critical operating point from qreg.net, and simulate
# the two circuits where a deck beats arithmetic. ~9 s, deterministic, no
# vendor SPICE model of any kind.
#
# Sits BESIDE `just gates` (does it fit) and `just pcb-verify` (is it legal),
# not inside either; this one asks whether the VALUES are right. All three
# should pass before a fab order, and this is the only one that does not need
# KiCad installed.
#
# It is NOT a substitute for `just validate` and the NIST battery. Nothing
# here says anything about randomness - see docs/DESIGN-TESTS-REVIEW.md.
# Re-derive every safety-critical operating point from qreg.net, and simulate.
design-tests:
    #!/usr/bin/env bash
    set -euo pipefail
    cd schematics
    # No head, no tail, no grep in the pipeline: ngspice exits 0 on a
    # non-convergent run and prints the failure to stdout, so the harness
    # parses .meas output itself and treats a MISSING measurement as a
    # failure rather than an absent value. Exit status is the result.
    python3 test_thresholds.py
    python3 sim_5va.py
    python3 sim_pump.py

# 30 deliberate corruptions of a COPY of qreg.net, each of which must turn a
# NAMED assertion red - plus two that must leave the suite GREEN, because a
# table made only of red rows proves the assertions are tight without proving
# they are about the design. ~35 s. Run it whenever an assertion or a
# threshold changes.
# Fault-inject the design tests: 30 corruptions that must each turn a row red.
design-tests-inject:
    #!/usr/bin/env bash
    set -euo pipefail
    cd schematics
    python3 inject_design_tests.py

# ------------------------------------------------------------ board bar --

# The rev B verification bar in one command. Anything that changes the board
# must leave this green; it exits non-zero on any failure, so it is usable as
# a gate and not just as a report.
#
# The 15 copper_edge_clearance errors on U1's GND pads are a documented
# exception: Espressif's land pattern leaves 0.30 mm between the last pad row
# and the antenna keep-out, which cannot hold both a 0.30 mm edge clearance
# and a 0.20 mm outline tolerance. Resolved at the fab with Eurocircuits'
# "copper up to board edge" option; reasoned in schematics/qreg.kicad_dru 2b.
# The rev B board verification bar, in one command.
pcb-verify:
    #!/usr/bin/env bash
    set -uo pipefail
    cd schematics
    fail=0
    echo "== netclasses survived the last SaveBoard =="
    {{KPY}} restore_qreg_pro.py --check 2>&1 | grep -v stdpbase || fail=1
    echo "== ERC at ALL severities: the SHAPE of every violation, asserted =="
    # ONE pass at --severity-all, asserting the exact multiset. KiCad files
    # most connectivity faults at WARNING severity and qreg.kicad_pro carries
    # no ERC severity overrides, so --severity-error cannot see them: a
    # one-character label typo that splits the eFuse enable net is 0 errors
    # and 18 warnings.
    #
    # The assertion is deliberately NOT a must-be-zero list of type names -
    # such a list fails open on any class it forgot to name. Anything not in
    # ALLOWED fails, by construction.
    #
    # Delete the JSON first: if kicad-cli fails, a leftover report from a
    # previous run would be read and the gate would pass on stale evidence.
    rm -f /tmp/kybos-erc.json
    {{KICAD}} sch erc --severity-all --format json \
        -o /tmp/kybos-erc.json qreg.kicad_sch 2>&1 | grep -E "^Found"
    {{KPY}} - <<'PY' || fail=1
    import collections, json, sys
    d = json.load(open('/tmp/kybos-erc.json'))
    v = [x for s in d.get('sheets', []) for x in s.get('violations', [])]
    byt = collections.Counter(x['type'] for x in v)

    # THE ONE ACCEPTED CLASS, at its exact count. The 15 off-grid endpoints
    # are the Dickson ladder: C40-C46 and D6-D13, whose pin 1 sits on a
    # 0.2159/0.4826 mm sub-grid rather than the 1.27 mm connection grid. Every
    # one is a real wire endpoint on the pin.
    ALLOWED = {'endpoint_off_grid': 15}
    # ...and the exact 15, by name, so a NEW off-grid pin cannot hide inside
    # the allowance of an old one. This is the same discipline as the DRC
    # block's EDGE_SILK set.
    NAMED = {'Symbol %s Pin 1 [%s]' % (r, k) for r, k in
             [('C%d' % n, 'Passive, Line') for n in range(40, 47)] +
             [('D%d' % n, 'K, Passive, Line') for n in range(6, 14)]}

    shape = []
    # 1. no ERRORS at all. Asserted on severity, not on a type list.
    errs = [x for x in v if x['severity'] == 'error']
    shape.append(('no error-severity violation (%d)' % len(errs), not errs))
    # 2. NOTHING outside the accounted set. This is the clause that makes the
    #    gate closed rather than open: a class nobody anticipated fails here.
    stray = sorted(t for t in byt if t not in ALLOWED)
    shape.append(('no violation class outside %s (stray: %s)'
                  % (sorted(ALLOWED), stray or 'none'), not stray))
    # 3. the allowed class at its exact count, in BOTH directions - fixing
    #    these is allowed, fixing them and not saying so is not.
    for t, n in sorted(ALLOWED.items()):
        shape.append(('%s == %d (got %d)' % (t, n, byt.get(t, 0)),
                      byt.get(t, 0) == n))
    # 4. and by name
    got = {i.get('description', '?') for x in v
           if x['type'] == 'endpoint_off_grid' for i in x['items']}
    shape.append(('endpoint_off_grid names exactly the C40-C46 / D6-D13 '
                  'ladder (%s)' % (sorted(got ^ NAMED) or 'exact'),
                  got == NAMED))

    print('  %d violations at ALL severities: %s'
          % (len(v), dict(sorted(byt.items()))))
    for name, good in shape:
        print('    %s  %s' % ('ok ' if good else 'BAD', name))
    ok = all(g for _, g in shape)
    print('  ERC %s' % ('OK - only the documented off-grid set' if ok
                        else 'FAILED'))
    sys.exit(0 if ok else 1)
    PY
    echo "== DRC at ALL severities: 15 U1 pad-to-edge + 2 SW3/H4 courtyard =="
    # ONE unfiltered run. qreg.kicad_pro demotes 29 rule classes below error
    # (hole_to_hole, copper_sliver, isolated_copper, connection_width,
    # via_dangling, track_dangling, padstack, starved_thermal and all three
    # silk classes among them), so a --severity-error run cannot see them and
    # its "no other violation type" clause asserts nothing about those classes.
    # hole_to_hole is the only clearance constraint that is not net-scoped:
    # two same-net vias with 0.0184 mm of laminate between their drills
    # satisfy every other test on the board.
    rm -f /tmp/kybos-drc.json          # never read a stale report
    {{KICAD}} pcb drc --severity-all --format json \
        -o /tmp/kybos-drc.json qreg.kicad_pcb 2>&1 | grep -E "^Found"
    {{KPY}} - <<'PY' || fail=1
    import collections, json, sys
    d = json.load(open('/tmp/kybos-drc.json'))
    v = d['violations']
    byt = collections.Counter(x['type'] for x in v)

    # Item descriptions come in four shapes and all four must parse. A shape
    # matching none returns '?', which equals no designator, so an unparsed
    # description fails rather than vanishing into an empty set.
    #   'Pad 36 [GND] of U1 on F.Cu'   -> U1       (' of ' form)
    #   'NPTH pad of H4'               -> H4       (' of ' form)
    #   'Footprint SW3'                -> SW3      ('Footprint ' form)
    #   'Segment on Edge.Cuts'         -> <edge>   (the board outline)
    def owners(x):
        out = set()
        for i in x['items']:
            t = i.get('description', '')
            head = t.split(' on ')[0].strip()
            if ' of ' in head:
                out.add(head.rsplit(' of ', 1)[1].split(' ')[0])
            elif head.startswith('Footprint '):
                out.add(head.split(' ', 1)[1].split(' ')[0])
            elif t.endswith('Edge.Cuts'):
                out.add('<edge>')
            else:
                out.add('?')
        return frozenset(out)

    # 1. THE TWO ERROR-SEVERITY EXCEPTION CLASSES, asserted as sets of refs
    #    rather than as counts, so an overlap between any other two parts
    #    fails even though the count still reads 1.
    #
    #  a. 15 copper_edge_clearance, every item on U1. Espressif's land pattern
    #     vs the antenna keep-out; resolved at the fab with Eurocircuits'
    #     "copper up to board edge" (qreg.kicad_dru rule 2b).
    #  b. exactly ONE courtyards_overlap and ONE npth_inside_courtyard, both
    #     naming exactly the pair {SW3, H4}. Board ask A1' puts the Kailh
    #     Choc's 15.5 mm courtyard over H4's mounting hole. It is legal ONLY
    #     because H4 carries no screw and no lid pillar - the SE closure screw
    #     is off the board (case.scad holes3 = H1,H2,H3) and H4 is a plain
    #     support boss in the base, under the board. See qreg.kicad_dru 2c.
    #     >>> IF A SCREW OR PILLAR IS EVER RESTORED AT H4, A1' IS DEAD. <<<
    grp = collections.defaultdict(list)
    for x in v:
        grp[x['type']].append(x)
    edge = grp.get('copper_edge_clearance', [])
    cyov = grp.get('courtyards_overlap', [])
    npth = grp.get('npth_inside_courtyard', [])
    refs = collections.Counter(r for x in edge for r in owners(x))
    shape = []
    shape.append(('15 copper_edge_clearance, every one a U1 pad vs the outline',
                  len(edge) == 15
                  and all(owners(x) == frozenset(('U1', '<edge>')) for x in edge)))
    shape.append(('1 courtyards_overlap, exactly {SW3,H4}',
                  len(cyov) == 1 and owners(cyov[0]) == frozenset(('SW3', 'H4'))))
    shape.append(('1 npth_inside_courtyard, exactly {SW3,H4}',
                  len(npth) == 1 and owners(npth[0]) == frozenset(('SW3', 'H4'))))
    # ...and nothing else may be an error, asserted on severity rather than on
    # a type list, so a new error class cannot pass by not being named.
    stray_err = sorted({x['type'] for x in v if x['severity'] == 'error'}
                       - {'copper_edge_clearance', 'courtyards_overlap',
                          'npth_inside_courtyard'})
    shape.append(('no error-severity violation outside those three (%s)'
                  % (stray_err or 'none'), not stray_err))

    # 2. THE CLASSES THAT MUST BE EMPTY. Each is demoted below error in
    #    qreg.kicad_pro and each can describe a board the fab will not build
    #    or will build wrong. Zero, asserted outright - not "no unexpected
    #    type", which passes when the type is expected for the wrong reason.
    MUST_BE_ZERO = (
        'hole_to_hole', 'holes_co_located',
        'via_dangling', 'track_dangling',
        'copper_sliver', 'isolated_copper',
        'connection_width', 'padstack',
        'net_conflict', 'shorting_items',
        'duplicate_footprints', 'extra_footprint', 'missing_footprint',
        'footprint_symbol_mismatch', 'footprint_symbol_field_mismatch',
        'lib_footprint_mismatch', 'lib_footprint_issues',
        'mirrored_text_on_front_layer', 'nonmirrored_text_on_back_layer',
        'solder_mask_bridge', 'starved_thermal', 'drill_out_of_range',
        'annular_width', 'clearance', 'hole_clearance', 'creepage',
        'invalid_outline', 'malformed_courtyard', 'items_not_allowed',
        'item_on_disabled_layer', 'pth_inside_courtyard', 'text_height',
        'text_thickness', 'track_width', 'via_diameter', 'zones_intersect',
        'unresolved_variable', 'assertion_failure',
    )
    zeros = [('%s: 0' % t, False) for t in MUST_BE_ZERO if byt.get(t, 0)]
    shape += zeros or [('all %d must-be-zero classes are empty'
                        % len(MUST_BE_ZERO), True)]

    # 3. THE COSMETIC SILK CLASSES, held at the numbers measured today.
    #    49 + 45 footprint outlines touching their own pads, which the fab
    #    clips; 4 silk features inside the edge exclusion. These are
    #    deliberately counts: enumerating them by shape is not readable, and
    #    what matters is that the number cannot GROW without somebody looking
    #    at why. Moving silkscreen is allowed; moving it and not noticing is
    #    not.
    #
    #    WAS 199 + 199 (402 silk items) until 2026-08-30. 304 of those were
    #    the board's own 96 LCSC properties: they sat on F.SilkS with no
    #    (hide yes), so KiCad PLOTTED the supplier order codes onto the front
    #    silkscreen at 1.27 mm - on a board intended for sale. Hiding them
    #    removed 17,702 of 29,050 front-silk draw operations. Measured, not
    #    inferred: the two gerbers were plotted and their aperture flashes
    #    counted. See schematics/gen_jlcpcb_package.py.
    SILK = {'silk_overlap': 49, 'silk_over_copper': 45,
            'silk_edge_clearance': 4}
    for t, n in sorted(SILK.items()):
        shape.append(('%s == %d (cosmetic, clipped by the fab)' % (t, n),
                      byt.get(t, 0) == n))
    # and the four edge-clearance items are named, so a NEW one cannot hide
    # inside the allowance of an old one
    EDGE_SILK = {
        "PCB text 'SHIELD ZONE - FIT FOIL LID  TP8+TP9 = GND' on F.Silkscreen",
        'Segment of U1 on F.Silkscreen',
        'Reference field of H1',
    }
    got = set()
    for x in v:
        if x['type'] == 'silk_edge_clearance':
            for i in x['items']:
                dsc = i.get('description', '?')
                if 'Edge.Cuts' not in dsc:
                    got.add(dsc)
    shape.append(('silk_edge_clearance names exactly %s' % sorted(EDGE_SILK),
                  got == EDGE_SILK))

    # 4. NOTHING OUTSIDE THE ACCOUNTED SET. The clause that makes the gate
    #    closed rather than open: a class nobody anticipated fails here.
    ACCOUNTED = set(MUST_BE_ZERO) | set(SILK) | {
        'copper_edge_clearance', 'courtyards_overlap', 'npth_inside_courtyard'}
    stray = sorted(t for t in byt if t not in ACCOUNTED)
    shape.append(('no violation class outside the accounted set (%s)'
                  % (stray or 'none'), not stray))

    # 5. UNCONNECTED ITEMS, split. A SIGNAL net left unrouted is a failure. A
    #    GND zone-to-zone ratsnest line is not: KiCad draws one between fill
    #    regions not joined ON THAT LAYER even when both drop a via into the
    #    solid In1 plane. audit_gnd_continuity.py checks that property
    #    properly - it fails on floating copper, which the ratsnest does not
    #    distinguish. The zone-to-zone count is asserted at 2 as the
    #    cross-check on it: a third island, or one of the two being fixed,
    #    changes this number. KiCad gives these items no owner (both
    #    descriptions are the bare string 'Zone [GND] on F.Cu'), so the shape
    #    of the exception is stated in audit_gnd_continuity.py's
    #    DECLARED_ORPHANS, which names the pad in each floating region.
    unc = d.get('unconnected_items', [])
    zone_zone = [u for u in unc
                 if all('Zone [GND]' in i.get('description', '')
                        for i in u.get('items', []))]
    sig = len(unc) - len(zone_zone)
    shape.append(('exactly 2 GND zone-to-zone ratsnest (U10.24, U1.51 - see '
                  'audit_gnd_continuity.py DECLARED_ORPHANS)',
                  len(zone_zone) == 2))

    print('  %d violations at ALL severities: %s'
          % (len(v), dict(sorted(byt.items()))))
    print('  edge-clearance by ref: %s' % dict(refs))
    for name, good in shape:
        print('    %s  %s' % ('ok ' if good else 'BAD', name))
    ok = all(g for _, g in shape) and sig == 0
    print('  %d unconnected: %d signal, %d GND zone-to-zone ratsnest'
          % (len(unc), sig, len(zone_zone)))
    print('  DRC %s' % ('OK - only the documented exceptions' if ok else
                        'FAILED (%d SIGNAL nets unrouted)' % sig if sig else
                        'FAILED'))
    sys.exit(0 if ok else 1)
    PY
    echo "== netlist vs qreg.net =="
    {{KPY}} audit_netlist.py 2>&1 | grep -v stdpbase | tail -3 || fail=1
    echo "== AnalogCore / HVPump hostile-net audit, per layer =="
    {{KPY}} audit_analog_core.py 2>&1 | grep -v stdpbase | tail -14 || fail=1
    echo "== GND is electrically whole =="
    {{KPY}} audit_gnd_continuity.py 2>&1 | grep -v stdpbase | tail -5 || fail=1
    echo "== In1.Cu is a solid GND reference =="
    {{KPY}} audit_plane.py 2>&1 | grep -v stdpbase | tail -6 || fail=1
    echo "== floorplan geometry: courtyards, outline, clearances =="
    # GATES ON THE EXIT STATUS, NOT ON THE GREP. A grep of "faults:" matches
    # "faults: 3" as happily as "faults: 0"; the grep here only prints.
    {{KPY}} audit_floorplan.py > /tmp/kybos-floorplan.txt 2>&1; fp=$?
    grep -v stdpbase /tmp/kybos-floorplan.txt \
        | grep -E "faults:|overlaps:|retreat|VIOLATION|EXCEPTION|stale"
    [ "$fp" = 0 ] || fail=1
    echo
    [ "$fail" = 0 ] && echo "BAR GREEN" || echo "BAR RED"
    exit "$fail"

# ------------------------------------------------------------------ fab --

# Regenerate the two BOMs, the CPL and the placement checklist from the board.
# Exits non-zero on an unsourced part or an unresolved distributor number.
#   exit 0  complete
#   exit 2  written, but one or more designators are BLOCKED with a recorded
#           reason - not orderable for assembly (production/README.md)
#   exit 1  something is wrong that nobody wrote down
# Regenerate the BOMs, CPL and placement checklist from the board.
bom:
    #!/usr/bin/env bash
    set -uo pipefail
    uv run python3 schematics/test_gen_production.py || exit 1
    uv run python3 schematics/gen_production.py
    exit $?

# Re-export the 4-layer gerbers and the two drill programmes, then zip.
# PTH and NPTH are SEPARATE Excellon files: the three Kailh Choc mounting
# holes must come back unplated (see production/README.md).
#
# User.1 is NOT optional. Named "EdgePads" in the board, it plots as
# qreg-EdgePads.gbr and carries the true polygon of each of U1's 15
# overhanging GND pads plus a legend. Eurocircuits clip pads inside the
# board-edge exclusion zone "unless ... the pads are marked as 'up to the
# board edge' in a separate mechanical layer"; the clip here would be 37-43%
# against their 25% threshold, so without this layer their published action is
# to stop the order and email. verify_fab_package.py asserts the file exists,
# is in the zip, and contains 15 closed regions.
# Re-export the gerbers and drill programmes, then zip the fab package.
gerbers:
    #!/usr/bin/env bash
    set -euo pipefail
    cd schematics
    rm -rf ../production/gerbers && mkdir -p ../production/gerbers
    {{KICAD}} pcb export gerbers --output ../production/gerbers \
        --layers "F.Cu,In1.Cu,In2.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,F.Paste,B.Paste,Edge.Cuts,User.1" \
        --no-protel-ext --subtract-soldermask qreg.kicad_pcb
    {{KICAD}} pcb export drill --output ../production/gerbers/ --format excellon \
        --drill-origin absolute --excellon-zeros-format decimal \
        --excellon-oval-format route --excellon-units mm \
        --excellon-separate-th --generate-map --map-format gerberx2 qreg.kicad_pcb
    # KiCad names an inner-layer gerber after the layer's USER name, so In1/In2
    # plot as "GND.gbr"/"PWR.gbr" - two files with no stack position in the
    # name. Renames them and patches the job file to match.
    #
    # REFUSES rather than skips when neither name is present. Guarded by a
    # bare `if os.path.exists` this step would silently do nothing the moment
    # anyone renamed the In1/In2 layer user-names, and verify_fab_package.py
    # would not catch it: it checks that the gbrjob and the files on disk
    # agree WITH EACH OTHER, which they would.
    uv run python3 - <<'PY'
    import json, os, sys
    d = '../production/gerbers'
    ren = {'qreg-GND.gbr': 'qreg-In1_Cu.gbr', 'qreg-PWR.gbr': 'qreg-In2_Cu.gbr'}
    for a, b in ren.items():
        src, dst = os.path.join(d, a), os.path.join(d, b)
        if os.path.exists(src):
            os.rename(src, dst)
        elif not os.path.exists(dst):
            sys.exit('neither %s nor %s exists in %s: KiCad did not name the '
                     'inner layer as expected, so the rename would have '
                     'silently done nothing. Check the In1/In2 layer '
                     'user-names in qreg.kicad_pcb (they are "GND"/"PWR", and '
                     'that is what KiCad names the file after).' % (a, b, d))
    p = os.path.join(d, 'qreg-job.gbrjob')
    j = json.load(open(p))
    for f in j['FilesAttributes']:
        f['Path'] = ren.get(f['Path'], f['Path'])
    json.dump(j, open(p, 'w'), indent=1)
    PY
    # The via-filling subset: "a specific data file that contains only the
    # vias holes that are to be filled". 16 of this board's vias sit inside
    # SMD pads, including the thermal fields under U10/U11/U12, and
    # Eurocircuits open the mask over every hole regardless of tenting, so
    # those 16 are open barrels under solder paste unless filled. The
    # generator REFUSES rather than writing a partial file, and asserts every
    # hole it names against qreg-PTH.drl.
    {{KPY}} gen_via_fill_drl.py
    cd ../production/gerbers && rm -f ../qreg_gerbers.zip && zip -j ../qreg_gerbers.zip *.gbr *.drl *.gbrjob >/dev/null
    echo "production/qreg_gerbers.zip"

# Re-derive every claim the package makes from the board and check it.
fab-verify:
    uv run python3 schematics/verify_fab_package.py

# The whole Eurocircuits package, verified end to end.
# Exit 2 means "built and self-consistent, but not orderable for assembly" -
# a state that has to be distinguishable from both success and breakage,
# because the bare-board half of the order is unaffected by it.
# The whole Eurocircuits package, built and verified end to end.
fab:
    #!/usr/bin/env bash
    set -uo pipefail
    just bom; b=$?
    [ "$b" -le 2 ] || exit "$b"
    just gerbers || exit 1
    just fab-verify || exit 1
    if [ "$b" -eq 2 ]; then
      echo
      echo "PACKAGE BUILT AND VERIFIED - but NOT ORDERABLE FOR ASSEMBLY."
      echo "Blocked designators are listed above and in production/README.md."
      echo "Bare-board fabrication is unaffected."
      exit 2
    fi
    echo "PACKAGE COMPLETE"
