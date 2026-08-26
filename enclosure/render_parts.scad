// Marketing-render source: the assembled case split by MATERIAL, not by
// printed part, so Blender can give each group its own shader.
//
//   group="black"  base + lid + die + cap        matte black PLA
//   group="cyan"   the 0.60 mm deboss floors     Quantum Cyan #4FC3E0
//                  + the horizon groove band
//   group="pips"   the five dice pips            emissive, one colour
//                  per LED (PIP_LEDS in tools/render.py)
//
// The cyan group is the geometry that ACTUALLY prints cyan: the second
// filament starts at 0.60 mm of lid print height, so the wordmark, the
// product name and the descriptor floors are cyan and the Greek line
// (cut only 0.25) stays black. Rendering them as separate solids is the
// same fact the print brief states, expressed as meshes.
//
//   openscad -o /tmp/black.stl -D 'group="black"' render_parts.scad
//
// Exported by `just render-parts`; consumed by tools/render.py.

include <case.scad>
part  = "none";          // suppress case.scad's own dispatch (last-wins)
group = "black";

// The three cyan-tier debosses, as SOLIDS. Mirrors brand_deboss() minus
// the Greek line, which is cut to deb_dark and prints black.
module cyan_deboss() {
  cut(deb_cyan) translate([KY_X, BASE_LK]) tb("KYBOS", KY_S, "Audiowide", KY_SP);
  cut(deb_cyan) translate([QR_X, BASE_LK]) tb("QREG-2000", QR_S, "Audiowide", QR_SP);
  cut(deb_cyan) offset(r=desc_widen) translate([DE_X, BASE_DESC])
                  tb(DESC, DE_S, "Michroma", DE_SP);
}

// The horizon groove's cyan band, as the tub's colour swap lays it down.
module cyan_band()
  translate([0,0,hg_z-hg_h/2]) ex(hg_h)
    difference() { ext_2d(hg_d-0.30); ext_2d(hg_d); }

// Glowing lenses seated in the five pip dishes. The dishes are blind
// pockets in the die's top face, lit from underneath, so the emitter is a
// shallow cap sitting at the dish floor — not a ball on the surface.
module pip_lenses() {
  R = (pow(pip_d/2,2) + pow(pip_dep,2)) / (2*pip_dep);
  for (p = PIPS5)
    intersection() {
      translate([die_c[0]+p[0]*pip_s, die_c[1]+p[1]*pip_s,
                 H+die_h-pip_dep+R]) sphere(r=R);
      translate([die_c[0]+p[0]*pip_s, die_c[1]+p[1]*pip_s, H+die_h-pip_dep])
        cylinder(d=pip_d, h=pip_dep+0.01);
    }
}

if      (group == "black") { base(); lid(); die(); cap(); }
else if (group == "cyan")  { cyan_deboss(); cyan_band(); }
else if (group == "pips")    pip_lenses();
