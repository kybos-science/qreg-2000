#!/usr/bin/env bash
# Full rev B routing pipeline. Reproducible end to end from a placed board.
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
  # A fresh jar has never written its config. Hand-writing a minimal one
  # does NOT work: v2.3.0 NPEs on the missing profile.userId and exits with
  # code 0 having routed nothing. Let the jar write its own complete default
  # (any invocation does it, --help included), then mutate that.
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
# Kill any router or renderer left behind by an earlier run BEFORE starting a new
# one. Freerouting has hung twice in this project and left a JVM spinning a core
# for hours afterwards; two concurrent OpenSCAD renders froze the desktop for 15
# seconds. Overlapping instances are the failure, so sweep first.
sweep_stale() {
  pkill -f 'freerouting-.*\.jar' 2>/dev/null || true
  pkill -x openscad 2>/dev/null || true
}

# GNU timeout, if present. macOS ships none; coreutils installs gtimeout.
TIMEOUT_BIN="$(command -v timeout || command -v gtimeout || true)"
ROUTE_TIMEOUT="${ROUTE_TIMEOUT:-900}"

route() {  # route <dsn> <ses>
  force_cfg; rm -f "$2"
  sweep_stale
  # -Xmx4g, not 12g. On a 16 GB machine a 12 GB heap reserves three quarters of
  # RAM for one process, and this pipeline invokes the router repeatedly. 4 GB is
  # ample for a board this size.
  #
  # The timeout is not belt-and-braces, it is the actual defect: freerouting
  # blocks forever on a confirmation dialog it cannot draw even under
  # -Djava.awt.headless=true, and the `|| true` below then swallows the failure
  # so the script reports success while the JVM lives on burning a core. -dct 1
  # is meant to prevent that and does not always.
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
echo "== rip =="          ; $K rip_sanctuary_trespassers.py 2>/dev/null | grep -E 'trespassing|ripping|no trespassers'; q
echo "== pass 2 =="       ; $K export_qreg_dsn.py /tmp/p2.dsn --fence-analog 2>/dev/null | grep exported
                            route /tmp/p2.dsn /tmp/p2.ses
                            $K route_qreg.py /tmp/p2.ses 2>/dev/null | grep imported; q
                            through_vias; q
echo "== finish =="       ; $K trim_edge_gnd.py 2>/dev/null | grep '^GND stubs'; q
                            $K fix_finepitch_shorts.py 2>/dev/null | grep -c linked; q
                            $K hand_routes.py 2>/dev/null | grep -E 'worst|placed|BLOCKED|saved|no such net' \
                              || { echo 'hand_routes: EMPTY PATHS is valid but it must still SAVE - no output at all means it died'; exit 1; }; q
                            $K stitch_qreg.py 2>/dev/null | grep '^stitching'; q
echo "== done. run: just pcb-verify =="
