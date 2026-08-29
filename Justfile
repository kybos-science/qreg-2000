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

# Export all enclosure STLs from case.scad.
# The part list was STALE: it asked for "lid_print", which case.scad has not
# had since the rev B split renamed it "top_print", and for "die", which is
# the die in ASSEMBLY position rather than the printable one. An unknown
# part name falls through case.scad's if-chain to assembly(), so `just stl`
# was quietly writing the whole assembly into stl/qreg2000-lid.stl -- and
# never exporting the die plateau at all, which is why stl/ has no die.
stl:
    #!/usr/bin/env bash
    set -euo pipefail
    cd enclosure
    # CORRECTED TWICE, and both corrections are the point.
    # 2026-08-28 (first): this text used to claim the export was the
    #   PROPOSAL when it was not.
    # 2026-08-28 (second): it then claimed "these STLs match the board you
    #   can order today", and the keycap ruling made that FALSE. The owner
    #   chose cap_style="tight", which is only registered at A1', so the
    #   shipping export now REQUIRES A1' and is deliberately ahead of
    #   qreg.kicad_pcb. Saying so here is not a disclaimer, it is the whole
    #   reason this banner exists: the failure it was written to prevent is
    #   exactly the one we are now knowingly carrying.
    # CORRECTED A THIRD TIME, 2026-08-28, and the third correction is the
    # one that stops there being a fourth: THE BANNER IS NOW DERIVED, NOT
    # TYPED. Every previous version was a hard-coded sentence about
    # qreg.kicad_pcb, and every one of them went stale the moment the board
    # moved. This one asserted "qreg.kicad_pcb still has SW3 at (82.5,55)"
    # and "a cap printed from these files sits 4.09 mm east and 5.00 mm
    # south of the switch" -- both FALSE from the moment ask A1' landed on
    # the board, and neither could ever have gone quiet on its own, because
    # an `echo` of a literal is not a check. The enclosure docs promised
    # this banner "goes quiet on its own once the move lands"; it could not,
    # and that promise is what this edit actually repairs.
    #
    # It now reads SW3's anchor out of occupants.scad, which gen_occupants.py
    # writes FROM THE BOARD, so the only way it can lie is if occupants.scad
    # is stale -- and case.scad asserts on staleness separately, from the
    # other side.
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
    # against the model's own claim. The empty-tray bug was one number --
    # base topping out at 12.30 where it had to be 12.70 -- sitting in a
    # shipped file for weeks with nothing reading it.
    OPENSCAD_FONT_PATH={{FONTS}} {{OPENSCAD}} -o /tmp/kybos-manifest.stl \
      -D 'part="manifest"' case.scad 2>&1 | grep -E 'MANIFEST' \
      | sed 's/^ECHO: //;s/"//g' > /tmp/kybos-manifest.txt || true
    # `|| true` is load-bearing: part="manifest" emits echoes and NO geometry,
    # so openscad exits non-zero on an empty top-level object and `set -e`
    # killed the recipe before the check it had just written could run.
    cd .. && uv run python3 host/stlcheck.py --manifest /tmp/kybos-manifest.txt "enclosure/stl/*.stl"

# Regenerate occupants.scad from the PCB. It is generated, never hand-edited.
occupants:
    uv run python3 enclosure/gen_occupants.py

# Re-export schematics/qreg.net from qreg.kicad_sch.
#
# THIS RECIPE DID NOT EXIST UNTIL 2026-08-29 and that was the whole problem.
# qreg.net is what audit_netlist.py diffs the board against, and what
# dt_lib.py and sim_pump.py feed the design tests from - three consumers of
# a file that nothing regenerated. It was hand-carried, so its agreement
# with the schematic was asserted by nobody: a schematic defect that ERC
# filed as a warning (see the ERC gate in pcb-verify) never reached the
# netlist, and every downstream gate stayed green against a schematic that
# no longer existed. audit_netlist.py now re-exports and compares on every
# run; this is the command it tells you to run when they differ.
netlist:
    #!/usr/bin/env bash
    set -euo pipefail
    cd schematics
    {{KICAD}} sch export netlist --format kicadsexpr -o qreg.net qreg.kicad_sch
    echo "schematics/qreg.net"

# THE MECHANICAL GATES. All three, with a real exit code. Slow (minutes).
#
# Until the 2026-08-25 fit test there was one gate, and it passed a case
# the board could not physically be inserted into. It intersected the
# SHELLS with a hand-typed occupant model, so it could not see a clearance
# that was merely too small, never simulated an insertion path, and could
# not see one occupant hitting another — which is what J4's solder joints
# do to the rocker body. Hence three gates, and a generated occupant model.
#
#   fitcheck  shell vs occupant      PASS = Volumes: 1
#   internal  occupant vs occupant   PASS = Volumes: 1
#   minclear  same cut, occupants grown by clear_margin (0.3) — DIAGNOSTIC,
#             not pass/fail: intended contacts (boss tops against the board
#             underside) legitimately show up here.
#
# These prove GEOMETRY, not force. They do not show the cell is
# uncompressed under lid clamping load, that leads survive a reassembly
# cycle, or that insert pull-out holds over repeated openings. Those stay
# physical tests — and the last one matters now the case is user-openable.

# The three mechanical gates: shell/occupant, occupant/occupant, clearance.
gates:
    #!/usr/bin/env bash
    set -uo pipefail
    cd enclosure
    rc=0
    # THE GATES RUN THE SHIPPING CONFIGURATION, and as of the 2026-08-28
    # keycap ruling that is no longer the same thing as "the board as built".
    # cap_style="tight" ships and it REQUIRES board ask A1', so sw3_prop is
    # pinned TRUE here. A1' LANDED on the board 2026-08-28, so sw3_move is
    # now a no-op and this gate is simply the board as built -- but the pin
    # STAYS, because the flag is what records that the shipping FACE depends
    # on that switch position. A silent revert should fail here, loudly,
    # rather than quietly re-registering the keycap against nothing.
    # It was honest evidence before A1' landed too, because case.scad [11]
    # moves SW3's OCCUPANT by the same rigid translation (sw3_move) -- with
    # the aperture, the guide skirt and the reaction post moved and the
    # switch left where the PCB has it, fitcheck would clear the new
    # furniture against bare laminate and prove nothing. a3_piezo stays
    # false: A3 is withdrawn and BZ1 has not moved.
    #
    # WHAT THIS GATE STILL CANNOT PROVE: SW3's own pads and courtyard
    # against the board edge, because those live in the PCB and not here.
    # SPEC 6.5 has that arithmetic (1.66 mm east, 0.25 mm south); it is
    # checked by hand and it is the board's gate to run, not this one.
    GATECFG=(-D sw3_prop=true -D a3_piezo=false -D 'cap_style="tight"')
    #
    # AND IT RUNS EVERY SEAT, not one. This gate previously checked a single
    # rocker seat, and on 2026-08-28 that seat was found to have become an
    # unbuildable collision (rk_x 87.0 against H4's boss after x_off moved)
    # while being the one thing the gate was looking at. A seat that nothing
    # gates is a seat nobody has checked. SEATS lists every seat that is
    # legal against the as-built board -- "sw" is absent because without ask
    # A3 the piezo vent runs through its aperture, and case.scad asserts on
    # exactly that rather than drawing it.
    # "e" first: it is the SHIPPING seat (owner ruling 2026-08-28) and the
    # diagnostic below runs on whichever seat leads the list, so the seat
    # that ships is the one that gets it. The south seats stay in the list
    # because they are the documented fallback and because keeping them
    # gated is what caught the "se" collision in the first place.
    #
    # "se" IS GONE, AND THE GATE IS WHAT FOUND IT. The moment sw3_prop
    # became the shipping default this list went red on "se": A1' brings the
    # collapse key's Ø7.0 reaction post south to model y 17.50, its south
    # face to 14.00, and a south-wall rocker needs 16.70 mm of intrusion --
    # a 2.70 mm lap into the terminal band, where the as-built SW3 cleared
    # by 2.30. That is a REAL COST OF A1' and it is recorded as one (SPEC
    # 6.5); case.scad now asserts on the combination by name rather than
    # emitting two collision volumes for someone else to diagnose, so
    # leaving "se" here would error the recipe, not fail it informatively.
    # The shipping seat "e" is untouched, and "c" still exercises a south
    # seat so the south-wall geometry does not go ungated.
    # Override with e.g. SEATS="c".
    SEATS=${SEATS:-"e c"}
    run(){ p=$1; m=$2; OPENSCAD_FONT_PATH={{FONTS}} {{OPENSCAD}} -o "/tmp/kybos-$p-$m.stl" \
             "${GATECFG[@]}" -D "rocker_mode=\"$m\"" -D "part=\"$p\"" case.scad 2>&1 \
             | awk '/Volumes:/{print $2}' | tail -1 > "/tmp/kybos-$p-$m.vol"; }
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
    # LIVENESS. Everything above this point is a PRESENCE test -- does A
    # collide with B -- and OpenSCAD's failure mode is ABSENCE, so an emptier
    # model scores better. base() exported an empty tray for the life of the
    # file and every fitcheck above passed it. probes() is the converse: one
    # witness cube inside each piece of bay furniture, each derived from the
    # same variable (or the same transform) as the feature it witnesses.
    # N probes present => N+1 Nef volumes. Fewer means something is gone.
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
    # THE TRAVEL GATE. The keycap is the product's only control and the
    # thing that has to be true of it is that THE SWITCH bottoms out on its
    # own stop, never the enclosure -- which is exactly what the old cap got
    # wrong (0.00 mm of rest gap against 3.00 mm of Choc travel). captravel
    # intersects the cap AT REST and the cap PUSHED ALL THE WAY DOWN with
    # the shells; both must be empty, i.e. Volumes: 1.
    #
    # It is a shell-versus-shell check and that is the point: fitcheck
    # intersects the UNION of the shells with the occupants, so cap()
    # against top() was outside every gate this repo had, and 320.68 mm3 of
    # keycap sat inside the face plate for as long as that was true.
    # THE COUNT IS TRIANGLES, NOT `Volumes:`. OpenSCAD only prints the
    # Volumes block when the result goes down the CGAL Nef path, and a lone
    # witness cube does not -- so parsing Volumes here read a correct model
    # as "did not build" and went red. The exported mesh is what the two
    # branches actually differ in. 12 = the witness alone = PASS.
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
    # minclear is a diagnostic, not a verdict, so it runs on the first seat only
    run minclear $m0
    printf '  \033[33m·\033[0m %-9s rocker=%-3s Volumes: %s (diagnostic — intended contacts appear here too)\n' minclear "$m0" "$(cat /tmp/kybos-minclear-$m0.vol 2>/dev/null)"
    [ $rc -eq 0 ] && echo "gates: PASS" || echo "gates: FAIL"
    exit $rc

# Just the shell-vs-occupant gate, on its own. MUST report `Volumes: 1`.
fitcheck:
    #!/usr/bin/env bash
    set -euo pipefail
    cd enclosure
    OPENSCAD_FONT_PATH={{FONTS}} {{OPENSCAD}} -o /tmp/kybos-fit.stl -D 'part="fitcheck"' case.scad 2>&1 | grep -i "volume" || true

# Measure the exported STLs: bed contact, overhangs, watertightness.
# Guards the KYB-26 class of bug — a part that cannot print face-down.
stl-check:
    uv run python3 host/stlcheck.py enclosure/stl/*.stl

# Export the render groups (black body / cyan / lit pips) for Blender.
render-parts:
    #!/usr/bin/env bash
    set -euo pipefail
    rm -rf /tmp/kybos-render && mkdir -p /tmp/kybos-render
    cd enclosure
    # Eight exports, run in PARALLEL. The four black ones are separate files
    # on purpose (render_parts.scad says why): a single union of base + top
    # + die + cap is minutes of CGAL for a mesh Cycles shades identically.
    # "rocker", "rockerpad" and "rockerink" are the BOUGHT part: the bezel
    # moulding, the paddle moulding, and the two IEC symbols pad-printed on
    # the paddle. Three files because they are three finishes -- textured
    # tool, polished tool, and ink -- and Blender gives one material per
    # STL. Their union is case.scad's rocker_art(), which is render-only:
    # no gate reads it and none may. The gates measure occ_rocker(), which
    # is a bigger, blunter box on purpose.
    for g in base top die cap cyan pips rocker rockerpad rockerink; do
      case $g in base|top|die|cap) out="black-$g" ;; *) out="$g" ;; esac
      ( OPENSCAD_FONT_PATH={{FONTS}} {{OPENSCAD}} -o "/tmp/kybos-render/$out.stl" \
          -D "group=\"$g\"" render_parts.scad >/dev/null 2>&1 \
        && echo "  /tmp/kybos-render/$out.stl" ) &
    done
    wait
    ls /tmp/kybos-render/*.stl >/dev/null

# THE MARKETING SET. Cheap to re-run on purpose: three open items could
# still move geometry (the cap's skirt engagement, the dot-vs-ring, the
# corner's diagonal gap), so no shot is hand-tuned -- every camera, light
# rig and material lives in tools/render.py and every mesh is generated.
# Re-running after a geometry change is one command, not an afternoon.
#
#   just marketing                 the whole set
#   just marketing "hero face"     just those
#   SAMPLES=512 just marketing     print quality
marketing views="": render-parts
    #!/usr/bin/env bash
    set -euo pipefail
    OUT=enclosure/img/marketing
    mkdir -p "$OUT"
    V="{{views}}"
    [ -z "$V" ] && V="hero three-quarter face die-key seam east key"
    # THE RECIPE USED TO SWALLOW A FAILED VIEW. The body was one pipeline,
    # `blender ... | grep -E ... || true`: the `|| true` is needed because
    # grep exits 1 when a render prints nothing matchable, but under
    # `set -o pipefail` it also discards BLENDER's status, so a view that
    # died left the previous PNG in place and the recipe exited 0. It
    # silently skipped east.png on a full-set run and nobody knew until the
    # image was reviewed and found to be the old one.
    #
    # Now: the log goes to a file so grep cannot eat the exit code, the
    # target is DELETED FIRST so a stale PNG cannot impersonate a fresh
    # one, and the file has to exist and be non-empty afterwards. Three
    # ways to fail loudly instead of one way to pass quietly.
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

# THE DECISION SHEETS. Renders whose only job is to let a choice be made by
# LOOKING, because the alternative -- three numbers in a document -- has
# already failed once: "when you present options, you need to adjust your
# language to the right audience and make it easy to decide, not bleed
# technicalities until the question is barely perceived amid a sea of words."
#
#   just hairline      the cyan ring on the deck bevel, 0.70 / 0.80 / 0.90
#                      — ANSWERED 2026-08-29: the owner took the middle,
#                      bevel_back = 0.80. The recipe stays because it is
#                      what would reopen the question, and the board it
#                      writes now says the decision is made.
# One board of the finished keycap, from frames `just marketing` already
# made. No new renders: face, the SE corner, and the hero, side by side at
# product scale, which is how the decision was asked for and is how it
# should come back.
plug-sheet:
    #!/usr/bin/env bash
    set -euo pipefail
    M=enclosure/img/marketing
    OUT=enclosure/img/decisions
    mkdir -p "$OUT"
    for v in face key hero; do
      [ -s "$M/$v.png" ] || { echo "  !! $M/$v.png missing — run \`just marketing\`" >&2; exit 1; }
    done
    uv run --with pillow python3 tools/contact_sheet.py \
      --out "$OUT/decision-keycap-plug.png" \
      --title "THE BUTTON YOU CHOSE" \
      --note "It sits flat in the face and slides inside its own hole. The line around it is the gap it needs to move." \
      --caption "Straight on, at the size it really is." \
      --caption "The corner it is registered to, and the line around it." \
      --caption "In the whole object." \
      "THE FACE::$M/face.png" "THE CORNER::$M/key.png" "THE OBJECT::$M/hero.png"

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

# ------------------------------------------------------------ board bar --

# The rev B verification bar, all five gates, in one command. Anything that
# changes the board must leave this green. Exits non-zero on any failure, so
# it is usable as a gate and not just as a report.
#
# The 15 copper_edge_clearance errors on U1's GND pads are the ONE documented
# exception - Espressif's land pattern leaves 0.30 mm between the last pad row
# and the antenna keep-out, which cannot hold both a 0.30 mm edge clearance
# and a 0.20 mm outline tolerance. Resolved at the fab with Eurocircuits'

# --------------------------------------------------------- design tests --

# Re-derive every safety-critical operating point from qreg.net, and simulate
# the two circuits where a deck beats arithmetic. ~9 s, deterministic, no
# vendor SPICE model of any kind.
#
# WHERE THIS SITS: BESIDE `just gates` and `just pcb-verify`, not inside
# either. `gates` is the enclosure asking "does it fit"; `pcb-verify` is the
# board asking "is it legal"; this is the schematic asking "are the values
# right". They fail for unrelated reasons and a maintainer needs to know
# which one went red, so they stay three recipes. All three should pass
# before a fab order; `just design-tests` is the only one of the three that
# does not need KiCad installed.
#
# It is NOT a substitute for `just validate` and the NIST battery. Nothing
# here says anything about randomness - see docs/DESIGN-TESTS-REVIEW.md.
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

# The primary deliverable: 30 deliberate corruptions of a COPY of qreg.net,
# each of which must turn a NAMED assertion red - plus two that must leave
# the suite GREEN, because a table made only of red rows proves the
# assertions are tight without proving they are about the design.
# ~35 s. Run this whenever an assertion or a threshold changes.
design-tests-inject:
    #!/usr/bin/env bash
    set -euo pipefail
    cd schematics
    python3 inject_design_tests.py

# "copper up to board edge" option; reasoned in schematics/qreg.kicad_dru 2b.
pcb-verify:
    #!/usr/bin/env bash
    set -uo pipefail
    cd schematics
    fail=0
    echo "== netclasses survived the last SaveBoard =="
    {{KPY}} restore_qreg_pro.py --check 2>&1 | grep -v stdpbase || fail=1
    echo "== ERC at ALL severities: the SHAPE of every violation, asserted =="
    # THE HOLE THIS CLOSES, and it is the ERC twin of the DRC one below.
    # This gate used to be one line:
    #
    #   kicad-cli sch erc --severity-error ... | grep -E "^Found" || fail=1
    #
    # which asserted NOTHING. `grep "^Found"` matches "Found 0 violations" and
    # "Found 99 violations" alike, `--exit-code-violations` was thrown away by
    # the pipe, and /tmp/kybos-erc.json was written and never opened by
    # anybody. The whole ERC bar was the word "Found".
    #
    # It was also filtered. KiCad files most connectivity faults at WARNING
    # severity by default and qreg.kicad_pro carries NO erc severity overrides
    # at all, so `--severity-error` cannot see them. Proof, on this board:
    # changing ONE CHARACTER at qreg.kicad_sch:6811 - global label
    # "N_EFUSE_EN" -> "N_EFUSE_En" - splits the eFuse enable net so U12's
    # enable pin is no longer driven. At --severity-error that is "Found 0
    # violations" and `just pcb-verify` prints BAR GREEN. At --severity-all it
    # is 18: two similar_labels and one isolated_pin_label. A board that can
    # never turn its input protection on, and a green bar.
    #
    # So: ONE pass, at --severity-all, and the assertion is the exact multiset.
    # Deliberately NOT a MUST_BE_ZERO list of type names - a list like that
    # fails open on any class it forgot to name, and forgetting is the whole
    # failure mode here. Anything not in ALLOWED fails, by construction.
    # Delete first: if kicad-cli fails, a leftover JSON from a previous run
    # would be read instead and the gate would pass on stale evidence.
    rm -f /tmp/kybos-erc.json
    {{KICAD}} sch erc --severity-all --format json \
        -o /tmp/kybos-erc.json qreg.kicad_sch 2>&1 | grep -E "^Found"
    {{KPY}} - <<'PY' || fail=1
    import collections, json, sys
    d = json.load(open('/tmp/kybos-erc.json'))
    v = [x for s in d.get('sheets', []) for x in s.get('violations', [])]
    byt = collections.Counter(x['type'] for x in v)

    # THE ONE ACCEPTED CLASS, at its exact count. The 15 off-grid endpoints
    # are the Dickson ladder: C40-C46 and D6-D13, whose pin 1 sits on the
    # 0.2159/0.4826 mm sub-grid the pump's hand placement put it on. They are
    # connected - every one is a real wire endpoint on the pin - and KiCad
    # calls them out only because they are not on the 1.27 mm connection grid.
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
    echo "== DRC (15 U1 pad-to-edge + 2 SW3/H4 courtyard: the documented set) =="
    rm -f /tmp/kybos-drc.json          # never read a stale report
    {{KICAD}} pcb drc --severity-error --format json \
        -o /tmp/kybos-drc.json qreg.kicad_pcb 2>&1 | grep -E "^Found"
    {{KPY}} - <<'PY' || fail=1
    import collections, json, sys
    d = json.load(open('/tmp/kybos-drc.json'))
    v = d['violations']
    # THE SHAPE OF EVERY EXPECTED EXCEPTION, ASSERTED OUTRIGHT - never a count
    # and never a "type is allowed" list. Two exception classes now:
    #
    #  1. 15 copper_edge_clearance, EVERY item on U1. Espressif's land pattern
    #     vs the antenna keep-out; resolved at the fab with Eurocircuits'
    #     "copper up to board edge" (qreg.kicad_dru rule 2b).
    #  2. exactly ONE courtyards_overlap and ONE npth_inside_courtyard, both
    #     naming EXACTLY the pair {SW3, H4}. Board ask A1' (2026-08-28) puts
    #     the Kailh Choc's 15.5 mm courtyard over H4's mounting hole. It is
    #     legal ONLY because H4 carries no screw and no lid pillar - the SE
    #     closure screw came off the board (case.scad "FEASIBILITY FINDING",
    #     holes3 = H1,H2,H3) and H4 is a plain support boss in the BASE,
    #     under the board. See qreg.kicad_dru rule 2c.
    #     >>> IF A SCREW OR PILLAR IS EVER RESTORED AT H4, A1' IS DEAD. <<<
    #
    # Pairs are compared as SETS OF REFS, so a courtyard overlap between any
    # other two parts fails even though the count still reads 1.
    # Item descriptions come in three shapes and ALL THREE must parse, or a
    # missed shape reads as an empty set and the assertion passes by NOT
    # LOOKING - the exact failure this gate exists to prevent:
    #   'Pad 36 [GND] of U1 on F.Cu'   -> owner U1   (' of ' form)
    #   'NPTH pad of H4'               -> owner H4   (' of ' form)
    #   'Footprint SW3'                -> owner SW3  ('Footprint ' form)
    #   'Segment on Edge.Cuts'         -> no owner; it is the board outline
    # A shape that matches none of these is returned as '?', which cannot
    # equal any designator, so an unparsed description FAILS rather than
    # vanishing.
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
    byt = collections.defaultdict(list)
    for x in v:
        byt[x['type']].append(x)
    edge = byt.pop('copper_edge_clearance', [])
    cyov = byt.pop('courtyards_overlap', [])
    npth = byt.pop('npth_inside_courtyard', [])
    other = [x for t in byt for x in byt[t]]
    refs = collections.Counter(r for x in edge for r in owners(x))
    shape = []
    shape.append(('15 copper_edge_clearance, every one a U1 pad vs the outline',
                  len(edge) == 15
                  and all(owners(x) == frozenset(('U1', '<edge>')) for x in edge)))
    shape.append(('1 courtyards_overlap, exactly {SW3,H4}',
                  len(cyov) == 1 and owners(cyov[0]) == frozenset(('SW3', 'H4'))))
    shape.append(('1 npth_inside_courtyard, exactly {SW3,H4}',
                  len(npth) == 1 and owners(npth[0]) == frozenset(('SW3', 'H4'))))
    shape.append(('no other violation type',
                  not other))
    print('  %d errors, %d unconnected; edge-clearance by ref: %s'
          % (len(v), len(d.get('unconnected_items', [])), dict(refs)))
    for name, good in shape:
        print('    %s  %s' % ('ok ' if good else 'BAD', name))
    if other:
        print('    unexpected: %s' % sorted(set(x['type'] for x in other)))
    # Unconnected items are split. A SIGNAL net left unrouted is a failure.
    # A GND zone-to-zone ratsnest line is not: KiCad draws one between fill
    # regions not joined ON THAT LAYER, even when both drop a via into the
    # solid In1 plane and are therefore connected through it. That property is
    # checked properly by audit_gnd_continuity.py below, which is a stronger
    # test than the ratsnest count - it fails on floating copper, which the
    # ratsnest does not distinguish.
    #
    # The zone-to-zone count is now ALSO asserted, at 2. KiCad gives these
    # items no owner - both descriptions are the bare string
    # 'Zone [GND] on F.Cu' - so the SHAPE of the exception cannot be stated
    # here; it is stated in audit_gnd_continuity.py's DECLARED_ORPHANS, which
    # names the pad in each floating region and fails in both directions.
    # This number is the cross-check on that: a THIRD island appearing, or one
    # of the two being fixed, changes it and has to be looked at. Before
    # 2026-08-29 there were three, and the third was U7.2 - the only ground
    # pin of the USB ESD array - which nothing here or in the audit noticed.
    unc = d.get('unconnected_items', [])
    zone_zone = [u for u in unc
                 if all('Zone [GND]' in i.get('description', '')
                        for i in u.get('items', []))]
    sig = len(unc) - len(zone_zone)
    shape.append(('exactly 2 GND zone-to-zone ratsnest (U10.24, U1.51 - see '
                  'audit_gnd_continuity.py DECLARED_ORPHANS)',
                  len(zone_zone) == 2))
    ok = all(g for _, g in shape) and sig == 0
    print('  %d unconnected: %d signal, %d GND zone-to-zone ratsnest'
          % (len(unc), sig, len(zone_zone)))
    print('  DRC %s' % ('OK - only the documented exception' if ok else
                        'FAILED (%d SIGNAL nets unrouted)' % sig if sig else
                        'FAILED'))
    sys.exit(0 if ok else 1)
    PY
    echo "== DRC at WARNING severity: the 29 classes the bar could not see =="
    # THE HOLE THIS CLOSES. The block above runs `--severity-error`, and
    # qreg.kicad_pro demotes 29 rule classes below error - hole_to_hole,
    # copper_sliver, isolated_copper, connection_width, via_dangling,
    # track_dangling, padstack, starved_thermal's neighbours and all three
    # silk classes among them. Those violations never enter the JSON the
    # block above reads, so its final clause, "no other violation type", was
    # a claim it was STRUCTURALLY INCAPABLE OF CHECKING.
    #
    # That is not hypothetical. On 2026-08-29 two VBUS_SW vias sat 0.3184 mm
    # centre to centre - 0.0184 mm of laminate between two 0.30 mm drills,
    # 13x inside this board's own declared minimum. Both vias were on the
    # SAME NET, so every net-scoped clearance test was correctly satisfied;
    # hole_to_hole is the one constraint that is not net-scoped, and KiCad 10
    # files it as a warning. The bar was GREEN with a defect on the board that
    # the fab would have rejected.
    #
    # So: run DRC again with NO severity filter and assert the SHAPE of what
    # comes back. Errors are re-checked here too, by exclusion, so a new error
    # class cannot slip through the gap between the two passes.
    rm -f /tmp/kybos-drc-all.json      # never read a stale report
    {{KICAD}} pcb drc --severity-all --format json \
        -o /tmp/kybos-drc-all.json qreg.kicad_pcb 2>&1 | grep -E "^Found"
    {{KPY}} - <<'PY' || fail=1
    import collections, json, sys
    d = json.load(open('/tmp/kybos-drc-all.json'))
    v = d['violations']
    byt = collections.Counter(x['type'] for x in v)

    # 1. THE CLASSES THAT MUST BE EMPTY. Every one of these is demoted below
    #    error in qreg.kicad_pro and every one of them can describe a board
    #    the fab will not build or will build wrong. Zero, asserted outright -
    #    not "no unexpected type", which passes when the type is expected for
    #    the wrong reason.
    MUST_BE_ZERO = (
        'hole_to_hole',          # the 0.0184 mm pair. THIS is why this exists
        'holes_co_located',
        'via_dangling', 'track_dangling',   # dead copper, cleared 2026-08-29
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
    shape = [('%s: 0' % t, byt.get(t, 0) == 0) for t in MUST_BE_ZERO
             if byt.get(t, 0)]
    if not shape:
        shape = [('all %d must-be-zero classes are empty' % len(MUST_BE_ZERO), True)]

    # 2. THE COSMETIC SILK CLASSES, held at the numbers measured today.
    #    199 + 199 footprint outlines touching their own pads, which
    #    Eurocircuits clip; 4 silk features inside the edge exclusion. These
    #    are counts and they are DELIBERATELY counts: enumerating 402 items
    #    by shape is not readable, and what matters is that the number cannot
    #    GROW without somebody looking at why. Moving silkscreen is allowed;
    #    moving it and not noticing is not.
    SILK = {'silk_overlap': 199, 'silk_over_copper': 199,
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

    # 3. THE DOCUMENTED ERRORS, re-asserted here by exclusion so that the two
    #    passes together account for EVERY violation the board produces.
    ACCOUNTED = set(MUST_BE_ZERO) | set(SILK) | {
        'copper_edge_clearance', 'courtyards_overlap', 'npth_inside_courtyard'}
    stray = sorted(t for t in byt if t not in ACCOUNTED)
    shape.append(('no violation class outside the accounted set (%s)'
                  % (stray or 'none'), not stray))

    print('  %d violations at ALL severities: %s'
          % (len(v), dict(sorted(byt.items()))))
    for name, good in shape:
        print('    %s  %s' % ('ok ' if good else 'BAD', name))
    ok = all(g for _, g in shape)
    print('  warning-severity DRC %s' % ('OK' if ok else 'FAILED'))
    sys.exit(0 if ok else 1)
    PY
    echo "== the generator's placement tables still describe the board =="
    # The board is TRUTH and the generator is not run - which is exactly why a
    # stale coordinate in it is dangerous rather than untidy. FID3 sat at
    # (93,55) in FIDUCIALS for a day after the board moved it to (93,50.5) to
    # escape SW3's pad; PLACE carried SW3 and RT1 at their pre-A1'/pre-A4
    # seats. All four are corrected and this is what keeps them corrected.
    {{KPY}} test_place_matches_board.py 2>&1 | grep -v stdpbase || fail=1
    echo "== netlist vs qreg.net =="
    {{KPY}} audit_netlist.py 2>&1 | grep -v stdpbase | tail -3 || fail=1
    echo "== AnalogCore / HVPump hostile-net audit, per layer =="
    {{KPY}} audit_analog_core.py 2>&1 | grep -v stdpbase | tail -14 || fail=1
    echo "== GND is electrically whole =="
    {{KPY}} audit_gnd_continuity.py 2>&1 | grep -v stdpbase | tail -5 || fail=1
    echo "== In1.Cu is a solid GND reference =="
    {{KPY}} audit_plane.py 2>&1 | grep -v stdpbase | tail -6 || fail=1
    echo "== floorplan geometry: courtyards, outline, clearances =="
    # GATE ON THE EXIT STATUS, NOT ON THE GREP. This used to be
    #   audit_floorplan.py | grep -E "faults:|overlaps:|..." || fail=1
    # which fails only when the grep matches NOTHING - so "faults: 3" passed,
    # because the word "faults:" was there. audit_floorplan.py also returned 0
    # unconditionally, so both halves were blind at once. Fixed 2026-08-28
    # while landing A1'/A4, found by fault injection, not by reading.
    {{KPY}} audit_floorplan.py > /tmp/kybos-floorplan.txt 2>&1; fp=$?
    grep -v stdpbase /tmp/kybos-floorplan.txt \
        | grep -E "faults:|overlaps:|retreat|VIOLATION|EXCEPTION|stale"
    [ "$fp" = 0 ] || fail=1
    echo
    [ "$fail" = 0 ] && echo "BAR GREEN" || echo "BAR RED"
    exit "$fail"

# ------------------------------------------------------------------ fab --

# Regenerate the two BOMs, the CPL and the placement checklist from the board.
# Exits non-zero on an unsourced part or an unresolved distributor number -
# a fab package that is quietly incomplete is the failure mode this repo has.
#   exit 0  complete
#   exit 2  written, but one or more designators are BLOCKED with a recorded
#           reason - not orderable for assembly (production/README.md)
#   exit 1  something is wrong that nobody wrote down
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
# User.1 is in the layer list and is NOT optional. It is named "EdgePads" in
# the board, so it plots as qreg-EdgePads.gbr, and it carries the true
# polygon of each of U1's 15 overhanging GND pads plus a legend. Eurocircuits
# clip pads inside the board-edge exclusion zone "unless ... the pads are
# marked as 'up to the board edge' in a separate mechanical layer"
# (copper-and-the-board-edge, fetched 2026-08-29). The clip here would be
# 37-43%, over their 25% threshold, so without this layer their published
# action is to stop the order and email. verify_fab_package.py asserts the
# file exists, is in the zip, and contains 15 closed regions - so this layer
# cannot go missing quietly the way the In1/In2 rename once could.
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
    # name. The X2 .FileFunction inside each is authoritative and correct, but
    # a human reading the zip should not have to open them. Rename, and patch
    # the job file to match.
    #
    # This step USED TO be guarded by a bare `if os.path.exists`, so if KiCad
    # ever stopped producing those names - which it would the moment anyone
    # renamed the In1/In2 layer user-names in qreg.kicad_pcb - it would
    # silently do nothing and the zip would ship the old filenames again.
    # verify_fab_package.py did not catch it either, because it only checked
    # that the gbrjob and the files on disk agreed WITH EACH OTHER, and they
    # did. Fault injection on 2026-08-27 confirmed both halves reverting
    # together passed green. A step that can no-op must not be able to no-op
    # quietly, so this now refuses rather than skips.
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
    # The via-filling subset. Eurocircuits' preferred way to fill a SUBSET of
    # vias is "a specific data file that contains only the vias holes that are
    # to be filled". 16 of this board's vias sit inside SMD pads, including
    # the thermal fields under U10/U11/U12, and Eurocircuits open the mask
    # over every hole regardless of the board's tenting - so those 16 are
    # open barrels under solder paste unless they are filled. The generator
    # REFUSES rather than writing a partial file, and asserts every hole it
    # names against qreg-PTH.drl, so this step cannot no-op quietly.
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
