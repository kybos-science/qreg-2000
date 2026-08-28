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
CX=53.7; CY=39.7; CZ=10.9; H_TOP=26.0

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
# 2b. the face with board ask A1' TAKEN. A1' is now APPROVED (owner,
#     2026-08-28) in its COMBINED form -- 5 mm south AND 4.091 east, the key
#     sliding along the face's SE-corner diagonal so the 0.8182 edge-gap
#     ratio is preserved. This is therefore the APPROVED face, and `face`
#     above is the one the board can build today. They differ, and they stay
#     both rendered until qreg.kicad_pcb moves SW3 to (86.59, 60).
sel face && r face-a1prop "$CX,$CY,$CZ,0,0,0,250" "Tomorrow Night" \
    -D 'part="assembly"' -D 'sw3_prop=true'

# 2c. THE FOUR CORNERS, close. This is a STANDING view, not a one-off.
#     The bevel stack is five offset profiles against a radiused wall and
#     its corners are where such a stack diverges from itself; a wide hero
#     flatters exactly that. The owner found the se_post defect by zooming
#     into a hero shot, which is a thing the render set should make
#     unnecessary. Four crops distinguish the two failure modes on sight:
#     all four bad = the plan corner radius; one bad = furniture punching
#     through the shell at that corner.
for c in "se 104.8 2.6 45" "sw 2.6 2.6 315" "nw 2.6 76.8 225" "ne 104.8 76.8 135"; do
  set -- $c
  sel corners && r "corner-$1" "$2,$3,$H_TOP,64,0,$4,58" "Tomorrow Night" \
      -D 'part="assembly"'
done

# 2c-bis. THE SE CORNER WITH A1' TAKEN. The four-corner loop above renders
#     case.scad's defaults, i.e. the board as built -- so it shows the key
#     where it is today and NOT where the approved move puts it. A1' moves
#     the key into this exact corner, so the corner set had a hole precisely
#     where the decision lands. Standing view, paired with corner-se.
sel corners && r corner-se-a1prop "104.8,2.6,$H_TOP,64,0,45,58" "Tomorrow Night" \
    -D 'part="assembly"' -D 'sw3_prop=true'

# 2d. the die plateau's own edge, raking, and the pip crowns standing proud
sel die && r die-detail "53.7,39.7,25.0,72,0,20,72" "Tomorrow Night" \
    -D 'part="assembly"'
sel die && r die-print "53.7,-39.7,1.5,58,0,28,78" "Cornfield" \
    -D 'part="die_print"'

# 2e. where the deck's bevel meets the brim, the undercut and the neck —
#     the transition a wide shot renders as one dark line
sel deck && r deck-edge "53.7,79.4,21.0,74,0,180,42" "Tomorrow Night" \
    -D 'part="assembly"'

# 2f. the cyan seam where it turns a corner: the one place a band that is
#     made by a filament swap on two separate prints can fail to line up
sel seam && r seam-corner "2.6,2.6,12.3,86,0,315,42" "Tomorrow Night" \
    -D 'part="assembly"'

# 3. THE SHIPPING ELEVATIONS. East is the rocker wall (owner ruling
#    2026-08-28) and south is now a clean wall carrying only the piezo vent.
sel elev && r east-elev "$CX,$CY,$CZ,90,0,90,215" "Cornfield" -D 'part="assembly"'
sel elev && r south-elev "$CX,$CY,$CZ,90,0,0,215" "Cornfield" -D 'part="assembly"'

# 3a. south elevation in the three FALLBACK seats — retained because the
#     south wall is where the rocker goes if the antenna margin is ever
#     measured and found wanting.
#    Every seat is rendered with the piezo state that makes it LEGAL, which
#    is not a detail: "sw" needs board ask A3 and "se" is unbuildable if A3
#    lands, so a single a3_piezo for the whole loop would assert on one of
#    them. The pairing is the finding, so the render set carries it.
#      sw  needs a3_piezo=true   (A3 granted — the vent goes east)
#      c   works either way      (rendered as built)
#      se  needs a3_piezo=false  (the board as it is)
for cfg in "sw true" "c false" "se false"; do
  set -- $cfg
  sel south && r "south-$1" "$CX,$CY,$CZ,90,0,0,215" "Cornfield" \
      -D 'part="assembly"' -D "rocker_mode=\"$1\"" -D "a3_piezo=$2"
done

# 3b. THE WALL COMPARISON, for the owner's 2026-08-28 question. Two candidate
#     seats, same two cameras each, so they can be compared in place rather
#     than in a table. SPEC.md 6.3 has the analysis and the recommendation;
#     the choice of wall is the owner's and is still open.
#       east  — y 34.0, the board as built, needs nothing from anyone
#       west  — x 27.0, the baseline, needs board ask A3
for cfg in "east e false" "west sw true"; do
  set -- $cfg
  sel walls && r "rocker-$1-hero" "$CX,$CY,$CZ,62,0,25,330" "Tomorrow Night" \
      -D 'part="assembly"' -D "rocker_mode=\"$2\"" -D "a3_piezo=$3"
done
# and each aperture straight on, in its own wall
sel walls && r "rocker-east-elev" "$CX,$CY,$CZ,90,0,90,150" "Cornfield" \
    -D 'part="assembly"' -D 'rocker_mode="e"' -D 'a3_piezo=false'
sel walls && r "rocker-west-elev" "$CX,$CY,$CZ,90,0,0,150" "Cornfield" \
    -D 'part="assembly"' -D 'rocker_mode="sw"' -D 'a3_piezo=true' 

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
    -D 'part="section"' -D 'rocker_mode="sw"' -D 'a3_piezo=true'
# the same cut through the east seat, where 16.70 mm of body and terminals
# has to pass under the board between H4's boss and H3's
sel section && r section-e "90,34,7,90,0,0,95" "Cornfield" \
    -D 'part="section"' -D 'rocker_mode="e"' -D 'a3_piezo=false'

echo "done."
