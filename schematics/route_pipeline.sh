#!/usr/bin/env bash
# Routes rev B from a placed board: place, route, rip, re-route, finish.
#
# ############################################################################
# #  DANGER - THIS DESTROYS THE CURRENT BOARD. It is not a verification step. #
# ############################################################################
#
# THE BOARD IS NOT REBUILDABLE FROM SOURCE, and this script is why.
# qreg.kicad_pcb IS THE SOURCE OF TRUTH; this is how the board was first
# produced, not how it is maintained. Step 1 is `gen_qreg_pcb.py --force`,
# which throws the routed board away, and freerouting is not deterministic,
# so a run returns a DIFFERENT board that must be re-verified from scratch
# and have production/ regenerated against it. These edits are not replayed
# by any step below and are lost with it:
#
#   * the VBUS eFuse           (add_vbus_efuse.py)
#   * the VBUS_SW hole-pair fix (fix_vbus_sw_hole_pair.py)
#   * the pre-fab pads and legends (add_prefab_pads.py)
#   * every hand edit and every via placed by hand
#
# To CHECK the board instead, run `just pcb-verify`, which is read-only.
#
# It also pkills any running openscad and freerouting process on this machine.
#
#   pass 1   router gets the whole board, sanctuary UNFENCED (fencing it here
#            starves the front end of layers and it comes back unfinished)
#   rip      every net with copper in AnalogCore that the .dru whitelist does
#            not admit is ripped out entirely
#   pass 2   re-route ONLY those, with the sanctuary fenced on all three
#            routable layers; the rest of the board is fixed wiring in the DSN
#   finish   through-via conversion, edge-stub trim, hand links,
#            hand-routed paths (hand_routes.py), GND stitch
#
# Every SaveBoard clobbers qreg.kicad_pro, hence restore_qreg_pro.py after
# each step. Freerouting needs gui.enabled=false in its own config file, which
# it rewrites on every run, so that is forced before each invocation.
set -euo pipefail
cd "$(dirname "$0")"
K=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
JAVA=/opt/homebrew/opt/openjdk/bin/java
JAR=/tmp/freerouting-2.3.0.jar
CFG=/var/folders/m4/jb03rn2j78j3q_l7byh2y0d40000gn/T/freerouting/freerouting.json
MP=${MP:-10}

force_cfg() {
  # Lets the jar write its own complete default config (--help does it), then
  # mutates that. A hand-written minimal config NPEs on profile.userId and
  # exits 0 having routed nothing.
  if [ ! -f "$CFG" ]; then
    "${TIMEOUT_BIN:-timeout}" 30 "$JAVA" -Djava.awt.headless=true \
      -jar "$JAR" --help >/dev/null 2>&1 || true
    [ -f "$CFG" ] || { echo "freerouting never wrote $CFG - jar broken?"; exit 1; }
  fi
  python3 - "$CFG" <<'PY'
import json,sys
p=sys.argv[1]; d=json.load(open(p))
d.setdefault('gui',{})['enabled']=False
d.setdefault('api_server',{})['enabled']=False
d.setdefault('feature_flags',{})['logging']=False
d.setdefault('router',{})['max_threads']=1
d.setdefault('profile',{})['allow_telemetry']=False
json.dump(d,open(p,'w'),indent=2)
PY
}
# Kills any router or renderer left behind by an earlier run. Overlapping
# instances are the failure mode.
sweep_stale() {
  # pgrep/pkill -f match their own calling shell and any monitoring shell whose
  # command line quotes the jar name. The real router runs at ~100% CPU, ~1 GB.
  pkill -f 'freerouting-.*\.jar' 2>/dev/null || true
  pkill -x openscad 2>/dev/null || true
}

# GNU timeout, if present. macOS ships none; coreutils installs gtimeout.
TIMEOUT_BIN="$(command -v timeout || command -v gtimeout || true)"
ROUTE_TIMEOUT="${ROUTE_TIMEOUT:-900}"

route() {  # route <dsn> <ses>
  force_cfg; rm -f "$2"
  sweep_stale
  # The timeout is load-bearing, not belt-and-braces: freerouting can block
  # forever on a confirmation dialog it cannot draw even headless, and the
  # `|| true` below would swallow that.
  if [ -n "$TIMEOUT_BIN" ]; then
    "$TIMEOUT_BIN" -k 10 "$ROUTE_TIMEOUT" \
      "$JAVA" -Xmx4g -Djava.awt.headless=true -jar "$JAR" \
        -de "$1" -do "$2" -mp "$MP" -mt 1 -oit 0.01 -dct 1 -da >/dev/null 2>&1 || true
  else
    echo "WARNING: no timeout(1) - install coreutils. Router runs unbounded." >&2
    "$JAVA" -Xmx4g -Djava.awt.headless=true -jar "$JAR" \
      -de "$1" -do "$2" -mp "$MP" -mt 1 -oit 0.01 -dct 1 -da >/dev/null 2>&1 || true
  fi
  sweep_stale
  [ -s "$2" ] || { echo "ROUTER PRODUCED NO SES for $1 (timeout ${ROUTE_TIMEOUT}s?)"; exit 1; }
}
through_vias() { $K - <<'PY' 2>/dev/null | grep '^vias' || true
import pcbnew
P='qreg.kicad_pcb'; b=pcbnew.LoadBoard(P); n=0
for t in list(b.Tracks()):
    if t.Type()==pcbnew.PCB_VIA_T and t.GetViaType()!=pcbnew.VIATYPE_THROUGH:
        t.SetViaType(pcbnew.VIATYPE_THROUGH); t.SetLayerPair(pcbnew.F_Cu,pcbnew.B_Cu); n+=1
print("vias->THROUGH: %d"%n)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(P,b)
PY
}
q() { $K restore_qreg_pro.py >/dev/null; }

echo "== place =="        ; $K gen_qreg_pcb.py --force 2>/dev/null | grep '^wrote'; q
echo "== pass 1 =="       ; $K export_qreg_dsn.py /tmp/p1.dsn 2>/dev/null | grep exported
                            route /tmp/p1.dsn /tmp/p1.ses
                            $K route_qreg.py /tmp/p1.ses 2>/dev/null | grep imported; q
                            through_vias; q
echo "== rip =="          ; RIP=$($K rip_sanctuary_trespassers.py 2>/dev/null | grep -E 'trespassing|ripping|no trespassers'); echo "$RIP"; q
# Pass 2 runs ONLY when the rip removed something. On a clean pass-1 board the
# fenced DSN marks the sanctuary's own routed tracks as keepout violations and
# the SES import hands back the front end unrouted. The fence constrains a
# RE-route of ripped nets, never a finished board.
if echo "$RIP" | grep -q 'no trespassers'; then
echo "== pass 2 skipped: pass 1 came back clean =="
else
echo "== pass 2 =="       ; $K export_qreg_dsn.py /tmp/p2.dsn --fence-analog 2>/dev/null | grep exported
                            route /tmp/p2.dsn /tmp/p2.ses
                            $K route_qreg.py /tmp/p2.ses 2>/dev/null | grep imported; q
                            through_vias; q
fi
echo "== finish =="       ; $K trim_edge_gnd.py 2>/dev/null | grep '^GND stubs'; q
                            $K fix_finepitch_shorts.py 2>/dev/null | grep -c linked; q
                            $K hand_routes.py 2>/dev/null | grep -E 'worst|placed|BLOCKED|saved|no such net' \
                              || { echo 'hand_routes: no output at all means it died'; exit 1; }; q
                            $K stitch_qreg.py 2>/dev/null | grep '^stitching'; q
echo "== done. run: just pcb-verify =="
