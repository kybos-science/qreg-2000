#!/usr/bin/env bash
# Regenerates every engineering picture in img/ from case.scad.
#
#   ./render_views.sh            all views
#   ./render_views.sh hero face  just those
set -u
cd "$(dirname "$0")"
export OPENSCAD_FONT_PATH=../brand/fonts
OSC=${OPENSCAD:-openscad}
OUT=img
SZ="--imgsize=1800,1350"
mkdir -p "$OUT"

# object centre, for the cameras
CX=53.7; CY=39.7; CZ=10.9; H_TOP=26.0

# OpenSCAD writes the PNG even when an assert fails, so a failed view is
# deleted and the script exits non-zero.
FAILED=""
ALL=("$@")
r() {  # r <name> <camera> <colorscheme> <extra -D args...>
  n=$1; cam=$2; cs=$3; shift 3
  if [ ${#ALL[@]} -gt 0 ]; then
    case " ${ALL[*]} " in *" $n "*) ;; *) return ;; esac
  fi
  echo "  -> $OUT/$n.png"
  log=$(mktemp "${TMPDIR:-/tmp}/kybos-render.XXXXXX")
  "$OSC" -o "$OUT/$n.png" $SZ --camera="$cam" --colorscheme="$cs" \
         --projection=p --preview "$@" case.scad >"$log" 2>&1
  rc=$?
  if [ "$rc" -ne 0 ] || grep -qE '^(ERROR|WARNING):' "$log"; then
    grep -E "ERROR|WARNING" "$log"
    rm -f "$OUT/$n.png"
    echo "     ^^ FAILED (exit $rc) - $OUT/$n.png NOT written"
    FAILED="$FAILED $n"
  fi
  rm -f "$log"
}
DARK="Tomorrow Night"; LIGHT="Cornfield"
A='part="assembly"'

# the whole object
r hero          "$CX,$CY,$CZ,62,0,25,330"   "$DARK"  -D "$A"
r face          "$CX,$CY,$CZ,0,0,0,250"     "$DARK"  -D "$A"
r exploded      "$CX,$CY,28,68,0,28,360"    "$DARK"  -D 'part="exploded"'

# the walls: rocker east, sounder vent south, USB north
r east-elev     "$CX,$CY,$CZ,90,0,90,330"   "$LIGHT" -D "$A"
r south-elev    "$CX,$CY,$CZ,90,0,0,330"    "$LIGHT" -D "$A"
r north-elev    "$CX,$CY,$CZ,90,0,180,330"  "$LIGHT" -D "$A"

# the four corners of the bevel stack
r corner-se     "104.8,2.6,$H_TOP,64,0,45,58"    "$DARK" -D "$A"
r corner-sw     "2.6,2.6,$H_TOP,64,0,315,58"     "$DARK" -D "$A"
r corner-nw     "2.6,76.8,$H_TOP,64,0,225,58"    "$DARK" -D "$A"
r corner-ne     "104.8,76.8,$H_TOP,64,0,135,58"  "$DARK" -D "$A"

# details
r die-detail    "53.7,39.7,25.0,72,0,20,72"  "$DARK"  -D "$A"
r deck-edge     "53.7,79.4,21.0,74,0,180,42" "$DARK"  -D "$A"
r seam-corner   "2.6,2.6,12.3,86,0,315,42"   "$DARK"  -D "$A"

# the underside, in both colour schemes (SPEC 11)
r under-cyan    "$CX,$CY,$CZ,0,180,0,250"    "$DARK"  -D 'part="base_lit"' -D 'under_scheme="cyan"'
r under-white   "$CX,$CY,$CZ,0,180,0,250"    "$LIGHT" -D 'part="base_lit"' -D 'under_scheme="white"'

# inside: the bay, the rocker under the board, and three small parts as printed
r base-inside   "$CX,$CY,6,38,0,20,300"      "$LIGHT" -D 'part="base"'
r section-e     "80,34,10,90,0,0,150"          "$LIGHT" -D 'part="section"'
r die-print     "53.7,-39.7,1.5,58,0,28,100" "$LIGHT" -D 'part="die_print"'
r tile-print    "53.7,-39.7,1.5,58,0,28,78"  "$LIGHT" -D 'part="tile_print"'
r keycap-print  "89.8,-17.5,2.5,55,0,28,85"  "$LIGHT" -D 'part="cap_print"'

if [ -n "$FAILED" ]; then
  echo "RENDER FAILED:$FAILED"
  exit 1
fi
echo "done."
