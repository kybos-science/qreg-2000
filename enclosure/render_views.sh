#!/usr/bin/env bash
# Regenerate every enclosure render from case.scad. Same discipline as
# schematics/render_floorplan.py: the pictures are generated, never drawn,
# so they cannot drift from the geometry they claim to show.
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
CX=53.7; CY=39.7; CZ=10.9

r() {  # r <name> <camera> <colorscheme> <extra -D args...>
  n=$1; cam=$2; cs=$3; shift 3
  echo "  -> $OUT/$n.png"
  "$OSC" -o "$OUT/$n.png" $SZ --camera="$cam" --colorscheme="$cs" \
         --projection=p --preview "$@" case.scad 2>&1 \
    | grep -Ei "error|warning" | grep -vi "fontconfig|mtime" || true
}

want() { [ $# -eq 0 ] && return 0; for a in "$@"; do [ "$a" = "$WANT" ] && return 0; done; return 1; }
ALL=("$@")
sel() { [ ${#ALL[@]} -eq 0 ] && return 0; for a in "${ALL[@]}"; do [ "$a" = "$1" ] && return 0; done; return 1; }

# 1. three-quarter hero — the view an opinion gets formed from
sel hero && r hero "$CX,$CY,$CZ,62,0,25,330" "Tomorrow Night" \
    -D 'part="assembly"'

# 2. the face, straight on, true proportion
sel face && r face "$CX,$CY,$CZ,0,0,0,250" "Tomorrow Night" \
    -D 'part="assembly"'
# 2b. the same face with the collapse key where the board has it TODAY
sel face && r face-asbuilt "$CX,$CY,$CZ,0,0,0,250" "Tomorrow Night" \
    -D 'part="assembly"' -D 'sw3_prop=false'

# 3. south elevation — rocker wall, piezo vent, seam reveal.
#    Rendered in all three rocker seats: the question was "does it have to
#    be at one end", and the answer is no.
for m in sw c se; do
  sel south && r "south-$m" "$CX,$CY,$CZ,90,0,0,215" "Cornfield" \
      -D 'part="assembly"' -D "rocker_mode=\"$m\""
done

# 4. underside — regulatory block, Birth Byte seat, feet. Both swaps.
sel under && r under-cyan  "$CX,$CY,$CZ,0,180,0,250" "Tomorrow Night" \
    -D 'part="base_lit"' -D 'under_scheme="cyan"'
sel under && r under-white "$CX,$CY,$CZ,0,180,0,250" "Cornfield" \
    -D 'part="base_lit"' -D 'under_scheme="white"'

# 5. exploded — how the thing is built
sel exploded && r exploded "$CX,$CY,28,68,0,28,430" "Tomorrow Night" \
    -D 'part="exploded"'

# 6. section through the rocker: cut-out in the wall, retention buttress,
#    terminals clear of the board, seam roofing the notch
sel section && r section-sw "27,12,7,90,0,90,95" "Cornfield" \
    -D 'part="section"' -D 'rocker_mode="sw"'

echo "done."
