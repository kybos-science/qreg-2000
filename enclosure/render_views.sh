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
# 2b. THE FALLBACK FACE. The polarity of this render flipped on 2026-08-28:
#     it used to show A1' TAKEN against a shipping default that did not have
#     it. Now `face` above IS A1' (cap_style="tight" requires it), so the
#     picture that was missing is the other branch -- what ships if the board
#     DECLINES A1'. That is cap_style="baseline" with sw3_prop=false: a
#     22.0 x 21.0 key on the wordmark baseline with the horizon rule run
#     through it, needing nothing from the board. SPEC 7.6.
sel face && r face-fallback "$CX,$CY,$CZ,0,0,0,250" "Tomorrow Night" \
    -D 'part="assembly"' -D 'sw3_prop=false' -D 'cap_style="baseline"'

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

# 2c-bis. THE SE CORNER, FALLBACK. Same polarity flip as 2b: corner-se above
#     now renders the shipping key (tight, at A1', 2.60 mm off the face edge)
#     and this one renders what that corner looks like if A1' is declined.
sel corners && r corner-se-fallback "104.8,2.6,$H_TOP,64,0,45,58" "Tomorrow Night" \
    -D 'part="assembly"' -D 'sw3_prop=false' -D 'cap_style="baseline"'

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
#    ALL THREE ARE RENDERED ON THE PRE-A1' BOARD (sw3_prop=false, and hence
#    the fallback keycap), because that is the only configuration in which
#    all three are legal. A1' retires the "se" seat outright -- the collapse
#    key's reaction post lands 2.70 mm inside the rocker's terminal band --
#    and case.scad asserts on that combination by name. SPEC 6.5.
for cfg in "sw true" "c false" "se false"; do
  set -- $cfg
  sel south && r "south-$1" "$CX,$CY,$CZ,90,0,0,215" "Cornfield" \
      -D 'part="assembly"' -D "rocker_mode=\"$1\"" -D "a3_piezo=$2" \
      -D 'sw3_prop=false' -D 'cap_style="baseline"'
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
      -D 'part="assembly"' -D "rocker_mode=\"$2\"" -D "a3_piezo=$3" \
      $([ "$2" = "e" ] || echo "-D sw3_prop=false -D cap_style=baseline")
done
# and each aperture straight on, in its own wall
sel walls && r "rocker-east-elev" "$CX,$CY,$CZ,90,0,90,150" "Cornfield" \
    -D 'part="assembly"' -D 'rocker_mode="e"' -D 'a3_piezo=false'
sel walls && r "rocker-west-elev" "$CX,$CY,$CZ,90,0,0,150" "Cornfield" \
    -D 'part="assembly"' -D 'rocker_mode="sw"' -D 'a3_piezo=true' \
    -D 'sw3_prop=false' -D 'cap_style="baseline"' 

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
    -D 'part="section"' -D 'rocker_mode="sw"' -D 'a3_piezo=true' \
    -D 'sw3_prop=false' -D 'cap_style="baseline"'
# the same cut through the east seat, where 16.70 mm of body and terminals
# has to pass under the board between H4's boss and H3's
sel section && r section-e "90,34,7,90,0,0,95" "Cornfield" \
    -D 'part="section"' -D 'rocker_mode="e"' -D 'a3_piezo=false'

# 7. THE KEYCAP VARIANTS. The owner decides visual questions by looking, so
#    every candidate registration is rendered IN PLACE at the SE corner, in
#    the same three cameras, against the as-built key. case.scad [4b] carries
#    the datum each style is derived from; these are the pictures of it.
#    Two of them need board ask A1' (sw3_prop=true) and case.scad asserts if
#    they are run without it, so the flag is paired with the style here.
#      0 asbuilt   nothing — the reference
#      1 corner45  the face's SE corner, equal margins (portrait cap)
#      2 baseline  the wordmark baseline, horizon run through the key
#      3 diekey    A1': square, corner diagonal AND strapline baseline
#      4 tight     A1' + the lockup follows the key down
for cfg in "0-asbuilt asbuilt false 85.7 22.5" \
           "1-corner45 corner45 false 85.7 22.5" \
           "2-baseline baseline false 85.7 22.5" \
           "3-diekey  diekey  true  89.79 17.5" \
           "4-tight   tight   true  89.79 17.5"; do
  set -- $cfg
  # NOT `n` — r() assigns n/cam/cs globally and would eat it on the first
  # call, which is how the first cut produced keycap-keycap-keycap-*.png
  vn=$1; st=$2; a1=$3; kx=$4; ky=$5
  sel keycap && r "keycap-$vn-corner" "104.8,2.6,$H_TOP,64,0,45,58" \
      "Tomorrow Night" -D 'part="assembly"' -D "cap_style=\"$st\"" -D "sw3_prop=$a1"
  sel keycap && r "keycap-$vn-face" "$CX,$CY,$CZ,0,0,0,250" \
      "Tomorrow Night" -D 'part="assembly"' -D "cap_style=\"$st\"" -D "sw3_prop=$a1"
  # raking, close: this is the view the bevel argument lives or dies in —
  # a slab with a 23 deg chamfer against a 0.40 riser + 45 deg
  sel keycap && r "keycap-$vn-rake" "$kx,$ky,25.8,72,0,20,46" \
      "Tomorrow Night" -D 'part="assembly"' -D "cap_style=\"$st\"" -D "sw3_prop=$a1"
done

echo "done."
