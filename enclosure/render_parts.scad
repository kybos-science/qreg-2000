// Marketing-render source: the assembled case split by MATERIAL, not by
// printed part, so Cycles can give each group its own shader.
//
//   group="base" | "top" | "die" | "cap"    matte black PETG, one file each
//   group="cyan"    every surface that ACTUALLY prints Quantum Cyan
//   group="pips"    the five lit pip lenses, as five DISJOINT solids
//
// REWRITTEN 2026-08-28 FOR REV B. The previous version was rev A's and had
// stopped compiling years of decisions ago -- it called lid(), die_c,
// PIPS5, deb_cyan, hg_z, KY_X, none of which exist. A marketing file that
// does not build is worse than no marketing file, because it looks like
// infrastructure.
//
// TWO RULES THIS FILE IS BUILT ON:
//
// 1. THE CYAN GROUP IS NOT DRAWN HERE. It calls case.scad's OWN render-only
//    ink modules -- face_ink(), seam_ink(), cap_ink() -- which are already
//    derived from cut_cyan, z_swap and the type geometry. color() is ignored
//    by STL export, so they hand over exactly the solids the filament swap
//    lays down and NOTHING has to be typed twice. If the face type moves,
//    the render moves with it, for free.
//
// 2. THE BLACK GROUP IS FOUR FILES, NOT ONE. A single group="black" would
//    ask CGAL to union base + top + die + cap -- minutes of work to produce
//    a mesh Cycles is going to shade identically anyway. Four single-part
//    exports run in parallel and each costs what `just stl` already costs.
//
// Exported by `just render-parts`; consumed by tools/render.py, which
// globs black*.stl into one material.
//
//   openscad -o /tmp/kybos-render/pips.stl -D 'group="pips"' render_parts.scad

include <case.scad>
part  = "none";          // case.scad has an explicit no-op branch for this
group = "base";

// THE FIVE LIT PIPS, AND WHY THE WEB IS NOT HERE.
//
// tile() is ONE translucent part: five shaft-and-crown light pipes joined
// by a 0.8 mm diagonal web. The web is on the INNER face, behind the skin,
// and is invisible from outside -- so it is omitted from the render because
// it cannot be seen, NOT because it does not exist. What it does do is
// couple light between pips, and that coupling is UNVERIFIED (SPEC 11):
// nobody has printed a tile. See tools/render.py's honesty note for what
// that permits a render to show and what it does not.
//
// Five disjoint solids, because tools/render.py separates loose parts and
// keys each one's LED colour off its position on the die. One connected
// mesh would collapse all five onto a single material.
module pip_solids() {
  ph = plat_h;
  for (p = pips) {
    bcyl(p, pip_d-0.15, face_t + ph, z_face_in-eps);
    translate([bx(p[0]), by(p[1]), 0]) {
      translate([0,0,H+ph-pip_cs])
        cylinder(d1=pip_d-0.15, d2=pip_crown_d-0.15, h=pip_cs);
      translate([0,0,H+ph])
        cylinder(d1=pip_crown_d-0.15, d2=pip_top_d-0.15, h=pip_crown_h);
    }
  }
}

// Every cyan surface on the object, from the modules that already know
// where they are. under_ink() is deliberately absent: it is on the
// underside, no marketing view shows it, and it is 172 loose glyph solids.
//
// face_ink_CYAN(), NOT face_ink(). This line was face_ink(), which is
// type_cyan()'s ink AND type_dark()'s, and the render shades this whole
// file Quantum Cyan — so the GREEK INSCRIPTION, which is a cut_dark 0.25 mm
// deboss ABOVE the Z 0.60 filament swap and prints in BODY COLOUR, has been
// rendering as cyan branding the product does not have. Every marketing
// frame in enclosure/img/marketing carried it and the owner has been
// forming opinions about it. Repo error #31.
//
// There is no "dark ink" group and there must not be one. The physical
// truth of that line is a 0.25 mm shadow pocket in black PETG, and
// black-top.stl already carries the pocket. Adding a near-black slab back
// into the render would fill 0.17 of the 0.25 and flatter it a second time,
// more quietly. The honest render of body-colour type is the hole.
// bevel_ink() is the hairline the swap BACK leaves round the face and the
// keycap (SPEC 11.12). It is in here because it is REAL -- the product has
// this line -- and a render that leaves it out is the same class of
// flattery as #31. Its height stopped being open on 2026-08-29: the owner
// took the middle of the three, bevel_back = 0.80, so every frame this
// module lands in now shows the shipping line and not a study.
module cyan_all() { face_ink_cyan(); seam_ink(); cap_ink(); bevel_ink(); }

// THE ROCKER, because an empty switch hole is the most obviously wrong
// thing a product render can contain. It is not a printed part -- it is the
// RS601HL, bought -- so it gets its own group and its own shader rather
// than being lumped in with the black PETG it is not made of.
//
// IT IS rocker_art(), NOT occ_rocker(). occ_rocker() is the collision box
// the three gates measure, and it renders as exactly what it is: a grey
// slab plugged into the east wall. rocker_art() is case.scad's
// datasheet-faithful cosmetic model, which NOTHING gates on and nothing may
// -- it is smaller than the occupant on every axis. Swapping these two
// modules in EITHER direction is a defect: this way round a picture lies,
// the other way round three gates quietly stop checking.
//
// "rockerink" is the two IEC symbols on the paddle -- 60417-5008 circle,
// 60417-5007 bar -- as a 0.06 mm pad-printed film. Separate because they
// are printed, not moulded, and want a light shader against the black body.
// They are also what tells a viewer the switch is ON.
//
// TWO GROUPS FOR ONE SWITCH, "rocker" and "rockerpad", because the bezel
// and the paddle are two mouldings off two tool finishes and one shader
// cannot say both. Their union is rocker_art() exactly — see the banner
// over rocker_body() in case.scad. render.py falls back to shading the
// bezel material over a lone rocker.stl, so an older parts dir still works.
if      (group == "rocker")    rocker_body();
else if (group == "rockerpad") rocker_pad();
else if (group == "rockerink") rocker_ink();
else if (group == "base") base();
else if (group == "top")  top();
else if (group == "die")  die();
else if (group == "cap")  cap();
else if (group == "cyan") cyan_all();
else if (group == "pips") pip_solids();
else assert(false, str("render_parts.scad: unknown group \"", group,
                       "\". Use base|top|die|cap|cyan|pips|rocker|rockerpad|rockerink."));
