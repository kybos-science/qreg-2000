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

# WHY THIS FUNCTION LOOKS LIKE THIS. It used to be one pipeline:
#
#   "$OSC" ... case.scad 2>&1 | grep -Ei "error|warning" | grep -v ... || true
#
# which could not fail. Three separate reasons, and all three were live:
#   * `$?` after a pipe is the LAST command's status, so openscad's exit code
#     was thrown away before anything could look at it;
#   * `|| true` then discarded even that;
#   * and there is no `set -e`, so nothing downstream cared either way.
# The assertion text WAS printed - among the Fontconfig noise - and the
# script went on to print "done." and exit 0.
#
# That is not cosmetic, because OPENSCAD STILL WRITES THE PNG WHEN AN ASSERT
# FAILS. On 2026-08-29 `./render_views.sh south` aborted on the `se` pass
# with "SOUTH SEAT CONFLICT" and overwrote img/south-se.png with a single-
# colour cream field, exit 0, "done." Anyone following the documented
# regeneration silently destroyed a picture SPEC.md cites.
#
# So: capture the status, keep the log, print the interesting lines, and
# DELETE THE OUTPUT AND FAIL on an error - a blank file is worse than no
# file, because a blank file still looks like a render.
FAILED=""
r() {  # r <name> <camera> <colorscheme> <extra -D args...>
  n=$1; cam=$2; cs=$3; shift 3
  echo "  -> $OUT/$n.png"
  log=$(mktemp "${TMPDIR:-/tmp}/kybos-render.XXXXXX")
  # No `set +e`/`set -e` dance here: this script runs under `set -u` ONLY, so
  # a non-zero status is already not fatal, and turning errexit ON at the end
  # of this function would silently leave it on for everything after the first
  # render. `rc` is captured directly.
  "$OSC" -o "$OUT/$n.png" $SZ --camera="$cam" --colorscheme="$cs" \
         --projection=p --preview "$@" case.scad >"$log" 2>&1
  rc=$?
  grep -Ei "error|warning" "$log" | grep -vi "fontconfig|mtime" || true
  if [ "$rc" -ne 0 ] || grep -qE '^(ERROR|WARNING):' "$log"; then
    rm -f "$OUT/$n.png"
    echo "     ^^ FAILED (exit $rc) - $OUT/$n.png NOT written"
    FAILED="$FAILED $n"
  fi
  rm -f "$log"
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
# 2b. THE FALLBACK FACE — now a KEYCAP-STYLE fallback and nothing more.
#     The polarity flipped once on 2026-08-28 (this used to be the A1' branch)
#     and the ground moved under it again on 2026-08-29 when A1' LANDED on the
#     board. `sw3_prop=false` no longer selects a different SW3 position -
#     qreg.kicad_pcb has SW3 at (86.59,60), so both branches of `sw3` are the
#     same point - and it is kept here only because it is harmless and states
#     the intent. What this picture still shows, and the reason to keep it, is
#     cap_style="baseline": a 22.0 x 21.0 key on the wordmark baseline with the
#     horizon rule run through it, the alternative to the shipping "tight"
#     lockup. It is a TYPE decision now, not a board ask. SPEC 7.6.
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

# 2c-bis. THE SE CORNER, FALLBACK. Same story as 2b: corner-se above renders
#     the shipping key (tight, 2.60 mm off the face edge) and this one renders
#     the baseline alternative at the same corner. Since A1' landed the
#     sw3_prop flag no longer moves anything here either; the cap style does.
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

# 2e-bis. THE GREEK LINE'S DEBOSS DEPTH, at both candidate values.
#     This REPLACES img/greek-depth-study.png, which was a two-panel
#     composite with NO GENERATOR ANYWHERE IN THIS REPO OR ITS HISTORY: it
#     was the one file in img/ that render_views.sh did not produce, nothing
#     but SPEC.md ever mentioned it, and no Justfile recipe, .scad, .py or
#     .sh could rebuild it. It also carried no labels, so the only thing
#     telling a reader which panel was the product was a caption in SPEC.md
#     -- and that caption INVERTED on 2026-08-29 when cut_dark went 0.25 ->
#     0.45. An unlabelled picture, an inverted caption, and no command that
#     could correct either.
#
#     So the study is now two separate renders at the same camera, named
#     after the depth they show, and both rebuildable. The Greek line is the
#     only element on the face that reads by SHADOW ALONE (its floor is above
#     the Z 0.60 filament swap, so it prints in body colour), which is why it
#     gets a raking camera and its own view group at all.
#       045 = cut_dark as built, owner approved 2026-08-29 (case.scad 883)
#       025 = the superseded value, kept so the decision stays legible
for cfg in "045 0.45" "025 0.25"; do
  set -- $cfg
  sel greek && r "greek-depth-$1" "84,70.0,24.6,68,0,20,76" "Tomorrow Night" \
      -D 'part="assembly"' -D "cut_dark=$2"
done

# 2f. the cyan seam where it turns a corner: the one place a band that is
#     made by a filament swap on two separate prints can fail to line up
sel seam && r seam-corner "2.6,2.6,12.3,86,0,315,42" "Tomorrow Night" \
    -D 'part="assembly"'

# 3. THE SHIPPING ELEVATIONS. East is the rocker wall (owner ruling
#    2026-08-28) and south is now a clean wall carrying only the piezo vent.
sel elev && r east-elev "$CX,$CY,$CZ,90,0,90,215" "Cornfield" -D 'part="assembly"'
sel elev && r south-elev "$CX,$CY,$CZ,90,0,0,215" "Cornfield" -D 'part="assembly"'

# 3a. south elevation in the TWO surviving FALLBACK seats — retained because
#     the south wall is where the rocker goes if the antenna margin is ever
#     measured and found wanting.
#    Each seat is rendered with the piezo state that makes it LEGAL, which is
#    not a detail: "sw" needs board ask A3, so a single a3_piezo for the whole
#    loop would assert on one of them. The pairing is the finding, so the
#    render set carries it.
#      sw  needs a3_piezo=true   (A3 granted — the vent goes east)
#      c   works either way      (rendered as built)
#    THE "se" SEAT IS GONE, and this is the note that says why rather than a
#    picture that lies about it. A1' has LANDED: qreg.kicad_pcb now places
#    SW3 at board (86.59, 60), so occupants.scad reports that too and
#    case.scad's `sw3_board` equals `sw3_a1`. `sw3_prop=false` therefore no
#    longer selects a pre-A1' board -- it selects the same board -- exactly
#    as case.scad line 328 predicted it would ("the day qreg.kicad_pcb moves
#    SW3 to (86.59,60) ... sw3_prop quietly stops mattering").
#
#    With A1' on the board the "se" south seat is UNBUILDABLE: the collapse
#    key's O7.0 reaction post lands 2.70 mm inside the rocker's terminal
#    band, and case.scad:546 asserts on it by name. There is no -D that
#    renders it any more, so it is not rendered. img/south-se.png was
#    deleted rather than left as the last picture of a case that cannot be
#    built. SPEC.md 6.5, and 9 row 2.
#
#    "sw" and "c" are unaffected -- the post is 60+ mm from both -- and are
#    still rendered, because the south wall is where the rocker goes if the
#    antenna margin is ever measured and found wanting.
for cfg in "sw true" "c false"; do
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
#     THE CAP STYLE IS NOW PASSED EXPLICITLY, and that is a bug fix. It used
#     to be appended by an unquoted command substitution:
#         $([ "$2" = "e" ] || echo "-D sw3_prop=false -D cap_style=baseline")
#     The shell word-splits that, so OpenSCAD received `cap_style=baseline`
#     with NO QUOTES and evaluated `baseline` as a VARIABLE, not a string:
#         WARNING: Ignoring unknown variable 'baseline'
#     cap_style came out `undef`, so img/rocker-west-hero.png was never the
#     baseline lockup it claimed to be. Nothing saw it, because r() discarded
#     openscad's status and the warning scrolled past in the Fontconfig noise
#     -- the same hole that let south-se.png ship blank. Found by the new
#     gate on its first full run, 2026-08-29.
for cfg in "east e false tight true" "west sw true baseline false"; do
  set -- $cfg
  sel walls && r "rocker-$1-hero" "$CX,$CY,$CZ,62,0,25,330" "Tomorrow Night" \
      -D 'part="assembly"' -D "rocker_mode=\"$2\"" -D "a3_piezo=$3" \
      -D "cap_style=\"$4\"" -D "sw3_prop=$5"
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

if [ -n "$FAILED" ]; then
  echo "RENDER FAILED:$FAILED"
  echo "No PNG was written for those views. Fix case.scad and re-run;"
  echo "do not commit img/ from a run that printed this."
  exit 1
fi
echo "done."
