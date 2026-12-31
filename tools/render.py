#!/usr/bin/env python3
"""Marketing renders of the Kybos QREG-2000, in Blender via Cycles.

    blender -b -P tools/render.py -- --view hero --out docs/img/hero.png

Set KYBOS_RENDER_CPU=1 to bypass GPU initialization, for example:

    KYBOS_RENDER_CPU=1 just marketing "hero"

OpenSCAD's own PNG export is a CAD preview: flat shading, no materials,
no soft shadows, and no way to make a pip actually glow. This takes the
same geometry and renders it properly.

Geometry comes from enclosure/render_parts.scad, split by MATERIAL rather
than by printed part -- black body, cyan deboss floors and horizon band,
emissive pips -- because that split is what the two-colour print actually
produces. See `just render-parts`.

Colours are the product's: matte black PETG, and Quantum Cyan #4FC3E0
from docs/print-profile.md. The pips are NOT cyan and are not all one
colour -- each dish is lit by its own LED, and the schematic assigns them
by meaning. See PIP_LEDS.

The filament is PETG, per docs/print-profile.md section 3, and the
shaders here are PETG's: 0.020 base with the red channel a shade up, and
0.60 roughness, against matte PLA's cooler 0.018 and 0.68.
"""
import argparse, math, os, sys

import bpy
from mathutils import Vector

CYAN = (0x4F / 255, 0xC3 / 255, 0xE0 / 255)          # the cyan filament
MM = 0.001                                            # STL is millimetres

# The five pips are five separate LEDs, not one colour. From
# schematics/gen_qreg_sch.py (ROUND 7/8), west->east on the LED bank:
#
#   NW  LED5  C2290    white    power
#   SW  LED2  C2286    red      0 / NO
#   C   LED4  C965807  blue     STATUS
#   NE  LED3  C965804  emerald  1 / YES
#   SE  LED6  C2290    white    link
#
# pips.stl is one file holding five disjoint caps, so the colour is keyed
# off each cap's position on the die face: enclosure/case.scad works in
# model coordinates where +x is east and +y is north (by() flips the
# board's y), and PIPS5 places the caps at +-pip_s on both axes.
# (sign x, sign y) -> (sRGB, emission scale relative to --glow)
#
# The coloured emitters run well under the white ones: at equal strength AgX
# rolls a saturated emitter off toward white and the red reads pink.
#
# A pip is a blind pocket lit from underneath, so its diffuse response to the
# rig's white key is almost nothing and PIP_BASE dims the base colour hard,
# leaving the LED rather than the key to decide what the pip looks like.
#
# PIP_ROUGH is near-matte because a glossy lens puts a small white specular
# highlight in the middle of each cap, and on hero the cap is ~30 px, so the
# highlight IS the pip and every colour renders pastel.
PIP_BASE = 0.10          # diffuse tint under the emission
PIP_ROUGH = 0.95         # no white specular on the lens
PIP_WHITE = (0.90, 0.95, 1.00)
PIP_LEDS = {
    (-1,  1): (PIP_WHITE,           0.80),   # NW  white   power
    (-1, -1): ((1.00, 0.08, 0.04),  0.55),   # SW  red     0 / NO
    ( 0,  0): ((0.10, 0.34, 1.00),  0.65),   # C   blue    STATUS
    ( 1,  1): ((0.05, 1.00, 0.30),  0.45),   # NE  emerald 1 / YES
    ( 1, -1): (PIP_WHITE,           0.80),   # SE  white   link
}

# THE SHOT LIST, REV B. Azimuth 0 looks at the SOUTH wall; +az swings EAST.
# The rocker is on the EAST wall and the collapse key is in the SOUTH-EAST
# corner, so the angle that shows this product's two controls at once is SSE.
#
#   az, el, lens, framing, mood, focus_mm (None = frame the whole object)
VIEWS = {
    # the hero. Face, south wall with the piezo vent, east wall with the
    # rocker, and the key in the near corner. Long-ish lens so the deck's
    # bevel stack reads as parallel lines instead of a perspective fan.
    "hero":          (28, 24, 85, 1.22, "studio", None),
    # the same object with the rig pulled down to almost nothing, so what
    # you see is what the product EMITS: five pips and 373 mm of cyan seam.
    "three-quarter": (36, 31, 70, 1.28, "dark", None),
    # straight down, long lens, minimal perspective — the product-page image
    "face":          (0, 89.5, 120, 1.06, "studio", None),
    # the die and the keycap in one frame: the product's only two UI
    # elements, at the scale a hand sees them.
    "die-key":       (20, 44, 100, 1.30, "studio", (71.7, 28.6, 25.0, 30.0)),
    # low and long, down the seam: the 49->51 % horizon turning a corner,
    # which is the one place a band made by a filament swap on two separate
    # prints can fail to line up.
    "seam":          (46, 5, 105, 1.08, "studio", None),
    # THE ROCKER'S SHOT. At az 88 the standard rig keys from directly BEHIND
    # the subject, so this view turns the whole rig to the camera's own
    # azimuth -- see RIG_AZ below. Framed on a 45 mm sphere at the switch
    # rather than on the whole object, so the switch is the subject and the
    # seam runs out of frame both ways.
    "east":          (88, 15, 100, 1.14, "studio", (104.0, 34.0, 13.5, 45.0)),
    # THE KEY IN ITS CORNER. The keycap is a PLUG -- the same size as its
    # aperture, sliding inside it -- so this frame has to show the 0.35 mm
    # line all the way round it. Framed on a 26 mm sphere between the key and
    # the case's SE corner, which is what the key registers against: square,
    # on the diagonal, standing off the face edge by exactly what the face
    # stands off the body edge.
    "key":           (52, 38, 95, 1.18, "studio", (96.0, 10.0, 22.0, 26.0)),
    # straight down on the die alone. Used for the tile bleed pair below,
    # and it is the camera the print test's photograph should copy.
    "die":           (0, 89.5, 100, 1.20, "dark", (53.7, 39.7, 26.0, 20.0)),
}

# THE LIGHT RIG'S OWN AZIMUTH, per view, in degrees, default 0.
#
# The three-point rig below is written in MODEL space: key from the
# south-west and high, fill from the east and low, rim from the north. That
# holds for every camera that looks at the object from somewhere south.
# "east" does not: at az 88 the camera is square onto the east wall and the
# key is directly BEHIND the subject, leaving that wall lit by the 0.6 fill
# alone.
#
# So the rig turns with the shot: one angle, applied to all three lamp
# offsets about z, which keeps the key/fill/rim RELATIONSHIP unchanged. east
# takes 88, the camera's own azimuth, so the east wall becomes the key-lit
# face, the face plate takes the fill, and the rim still separates the object
# from the navy. Every other view keeps 0.
RIG_AZ = {"east": 88}

# Which pip is lit, for the crosstalk pair. Mirrors PIP_LEDS' keying.
SOLO = {"nw": (-1, 1), "ne": (1, 1), "c": (0, 0),
        "sw": (-1, -1), "se": (1, -1)}

# Lighting moods. The rig is three area lights scaled to the subject; a mood
# is just a set of multipliers on it. "dark" is not "underexposed studio" —
# the key drops to a tenth so the EMITTERS carry the image, and the rim goes
# up so the object still has an edge to stand against the background.
MOODS = {
    "studio": dict(key=2.4, fill=0.6, rim=1.8, world=1.0, glow=1.0),
    "dark":   dict(key=0.22, fill=0.10, rim=0.85, world=0.35, glow=1.5),
}


def srgb_to_linear(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
                 for x in c)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_stl(path):
    before = set(bpy.data.objects)
    try:
        bpy.ops.wm.stl_import(filepath=path)
    except AttributeError:
        bpy.ops.import_mesh.stl(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    if not new:
        sys.exit(f"nothing imported from {path}")
    for o in new:
        o.scale = (MM, MM, MM)
    bpy.context.view_layer.update()
    return new


def principled(name, base, roughness, metallic=0.0, emission=None,
               strength=0.0, coat=0.0, coat_rough=0.03):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb_to_linear(base), 1)
    b.inputs["Roughness"].default_value = roughness
    b.inputs["Metallic"].default_value = metallic
    # The clearcoat lobe. Named "Coat Weight" since Blender 4.0 and
    # "Clearcoat" before it; guarded, because a missing coat is a duller
    # render and not a failed one.
    if coat:
        for key, val in (("Coat Weight", coat), ("Clearcoat", coat),
                         ("Coat Roughness", coat_rough),
                         ("Clearcoat Roughness", coat_rough)):
            if key in b.inputs:
                b.inputs[key].default_value = val
    if emission is not None:
        for key in ("Emission Color", "Emission"):
            if key in b.inputs:
                b.inputs[key].default_value = (*srgb_to_linear(emission), 1)
                break
        if "Emission Strength" in b.inputs:
            b.inputs["Emission Strength"].default_value = strength
    return m


# THE PRINT TEXTURE, off by default: every printed surface in this set
# renders perfectly smooth, and the object is not meant to read as printed.
# The flag is kept because it is what makes the finish ceiling in
# docs/print-profile.md section 0 arguable without re-deriving it.
#
# Defaults track the profile: layer=0.10 (docs/print-profile.md section 1)
# and the PETG roughness.
#
# TWO THINGS, ONE FUNCTION:
#
# 1. LAYER LINES. A triangle wave in the object's LOCAL z -- model
#    millimetres, because the STLs are millimetres and the import only
#    scales the object -- with a period of one layer, driving a Bump.
#    All four printed parts stand or lie with their walls VERTICAL, so one
#    z-banded field is correct for all of them, and it self-selects: on a
#    horizontal surface the height gradient is along the normal, its
#    tangential component is ~0, and the Bump does nothing. The 45 deg
#    bevels get the partial banding they really have.
#
# 2. MICRO-ROUGHNESS. A fine noise into Roughness, +-0.06 about the base.
#    Matte PETG's matte comes from a filler that scatters at a scale far
#    below a layer, and a single roughness number renders it as a uniform
#    surface.
def print_texture(mat, layer=0.10, amp=1.2e-5, rough=0.60, rough_var=0.06):
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # z (mm) -> layers -> a 0..1 triangle, one cycle per layer
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 1.0 / layer
    nt.links.new(sep.outputs["Z"], mul.inputs[0])
    tri = nt.nodes.new("ShaderNodeMath")
    tri.operation = "PINGPONG"
    tri.inputs[1].default_value = 1.0
    nt.links.new(mul.outputs[0], tri.inputs[0])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    # Distance is in WORLD metres, and the height field it scales runs 0..1
    # over half a layer. 1.2e-5 m of relief on a 0.10 mm pitch is the ~12 %
    # bulge an UNCALIBRATED 0.4 mm nozzle leaves; calibrating flow
    # (docs/print-profile.md section 4.3) removes most of it. Visible in
    # raking light, as on the real part.
    bump.inputs["Distance"].default_value = amp
    nt.links.new(tri.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 14.0      # ~0.07 mm features
    if "Detail" in noise.inputs:
        noise.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value = 0.0
    rng.inputs["From Max"].default_value = 1.0
    rng.inputs["To Min"].default_value = max(0.0, rough - rough_var)
    rng.inputs["To Max"].default_value = min(1.0, rough + rough_var)
    nt.links.new(noise.outputs["Fac"], rng.inputs["Value"])
    nt.links.new(rng.outputs["Result"], bsdf.inputs["Roughness"])
    return mat


def assign(objs, mat, shade_smooth_angle=None):
    for o in objs:
        o.data.materials.clear()
        o.data.materials.append(mat)
        if shade_smooth_angle is not None:
            for p in o.data.polygons:
                p.use_smooth = True
            mod = o.modifiers.new("smooth", "SMOOTH_BY_ANGLE") \
                if "SMOOTH_BY_ANGLE" in {e.identifier for e
                                         in bpy.types.Modifier.bl_rna
                                         .properties["type"].enum_items} else None
            if mod and hasattr(mod, "angle"):
                mod.angle = math.radians(shade_smooth_angle)


def separate_loose(objs):
    """Split each imported object into its connected components.

    pips.stl arrives as a single mesh of five disjoint spherical caps;
    Blender only gives them their own materials once they are their own
    objects.
    """
    out = []
    for o in objs:
        before = set(bpy.data.objects)
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.separate(type="LOOSE")
        bpy.ops.object.mode_set(mode="OBJECT")
        out.append(o)
        out.extend(x for x in bpy.data.objects if x not in before)
    bpy.context.view_layer.update()
    return out


def centre_of(obj):
    cs = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return sum(cs, Vector((0, 0, 0))) / len(cs)


def bounds(objs):
    lo = Vector((1e9,) * 3)
    hi = Vector((-1e9,) * 3)
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def area_light(name, loc, target, size, power, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, "AREA")
    d.size, d.energy, d.color = size, power, color
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    direction = (Vector(target) - Vector(loc)).normalized()
    o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    # Invisible to camera rays. The rig is sized and placed relative to the
    # subject, so at some views a lamp lands between camera and subject --
    # which renders as a wall of white, not as lighting.
    for attr in ("visible_camera", "cycles_visibility"):
        if hasattr(o, attr):
            if attr == "visible_camera":
                o.visible_camera = False
            else:
                o.cycles_visibility.camera = False
            break
    return o


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--parts", default="/tmp/kybos-render")
    ap.add_argument("--out", required=True)
    ap.add_argument("--view", default="hero", choices=sorted(VIEWS))
    ap.add_argument("--samples", type=int, default=256)
    ap.add_argument("--width", type=int, default=2400)
    ap.add_argument("--glow", type=float, default=6.0,
                    help="pip emission strength")
    ap.add_argument("--exposure", type=float, default=0.0)
    ap.add_argument("--brightness", type=float, default=210.0,
                    help="rig power at unit radius; scales with k^2. Tuned "
                         "for a matte black object: a brighter rig renders "
                         "it grey and the cyan deboss floors white.")
    ap.add_argument("--mood", default=None, choices=sorted(MOODS),
                    help="override the view's lighting mood")
    ap.add_argument("--focus", default=None,
                    help="x,y,z,r in MODEL MILLIMETRES — frame on this "
                         "instead of on the whole object. The light rig "
                         "still scales to the object, so a detail shot is "
                         "lit like the product and not like a macro.")
    ap.add_argument("--aspect", type=float, default=0.68)
    # THE CROSSTALK PAIR: a pass card, not a prediction. --bleed is not a
    # simulated number. The pair gives SPEC 7.7.1's print test a picture of
    # passing and failing at the same exposure.
    ap.add_argument("--solo", default=None, choices=sorted(SOLO),
                    help="light ONE pip at full and the rest at --bleed")
    ap.add_argument("--bleed", type=float, default=0.10,
                    help="unlit pips' fraction of the lit one. 0.10 is the "
                         "legibility threshold, not a measurement.")
    ap.add_argument("--noglare", action="store_true")
    ap.add_argument("--rig-az", dest="rig_az", type=float, default=None,
                    help="turn the whole three-point rig about z by this "
                         "many degrees. Overrides the view's RIG_AZ.")
    ap.add_argument("--nolights", action="store_true")
    ap.add_argument("--print-texture", dest="print_texture",
                    action="store_true",
                    help="layer lines and micro-roughness on the PRINTED "
                         "parts. Off in `just marketing`: the object must "
                         "not read as printed. See print_texture().")
    ap.add_argument("--transparent", action="store_true",
                    help="alpha background instead of the backdrop")
    a = ap.parse_args(argv)

    # Hoisted above the imports because the PIP MATERIALS need the mood's
    # glow multiplier, and materials are assigned before the camera exists.
    az, el, lens, framing, mood_name, focus = VIEWS[a.view]
    if a.mood:
        mood_name = a.mood
    mood = MOODS[mood_name]
    if a.focus:
        focus = tuple(float(v) for v in a.focus.split(","))
    glow = a.glow * mood["glow"]

    clear_scene()
    scene = bpy.context.scene

    # The black group is FOUR files, not one: base, top, die and cap are
    # exported separately because a single CGAL union of them costs minutes
    # to produce a mesh Cycles shades identically anyway. Glob, so adding a
    # printed part later needs no change here.
    import glob
    black_files = sorted(glob.glob(os.path.join(a.parts, "black*.stl")))
    if not black_files:
        sys.exit(f"no black*.stl in {a.parts} — run `just render-parts`")
    black_objs = [o for f in black_files for o in import_stl(f)]
    cyan_objs = import_stl(os.path.join(a.parts, "cyan.stl"))
    pip_objs = import_stl(os.path.join(a.parts, "pips.stl"))
    # The rocker is a BOUGHT part, not a printed one, and it does not look
    # like a printed part: moulded black thermoplastic, glossier and lighter.
    # Optional so an older parts dir still renders.
    rocker_path = os.path.join(a.parts, "rocker.stl")
    rocker_objs = import_stl(rocker_path) if os.path.exists(rocker_path) else []
    # The paddle is a SEPARATE MOULDING off a separate tool finish, so it is
    # a separate file and a separate shader. See the two blocks below.
    rpad_path = os.path.join(a.parts, "rockerpad.stl")
    rpad_objs = import_stl(rpad_path) if os.path.exists(rpad_path) else []
    # The two IEC symbols pad-printed on the paddle, as their own solid.
    # They are the only thing in frame that says which way the switch is
    # thrown, so they get a light shader rather than being lost in the body.
    rink_path = os.path.join(a.parts, "rockerink.stl")
    rink_objs = import_stl(rink_path) if os.path.exists(rink_path) else []

    # Matte black PETG. Not pure black -- a real matte print reads
    # ~0.02-0.04 and picks up a lot of its character from the roughness,
    # not the hue. PETG's matte is a filler in a glossier base polymer and
    # returns more light than PLA's: 0.020 and a shade warmer against PLA's
    # cool 0.018, and 0.60 rough against 0.68.
    petg = principled("PETG black", (0.021, 0.020, 0.020), 0.60)
    cyan_mat = principled("Quantum Cyan", CYAN, 0.44)
    if a.print_texture:
        # The BOUGHT parts are deliberately excluded: the RS601HL is
        # injection moulded and has no layer to line.
        print_texture(petg, layer=0.10, rough=0.60)
        print_texture(cyan_mat, layer=0.10, rough=0.44)
    assign(black_objs, petg)
    assign(cyan_objs, cyan_mat)
    if rocker_objs:
        # THE BEZEL MOULDING, and everything behind it. Its outer face is a
        # TEXTURED tool surface -- a gloss bezel is a fingerprint collector
        # on the one part of a product a finger is guaranteed to find. Matte,
        # but less matte than the printed shell: 0.62 against the PETG's 0.60,
        # because a moulded skin beats an FDM surface for smoothness.
        #
        # 0.030 base, against the shell's 0.020. A moulded black ABS part and
        # a matte black PETG print are NOT the same black: the print's surface
        # is a diffusing micro-texture that swallows light, the moulding's is
        # a skin that returns a little of it. That difference in value is most
        # of what makes the switch read as a BOUGHT PART sitting in a hole
        # rather than an extrusion of the case.
        assign(rocker_objs,
               principled("RS601HL bezel", (0.030, 0.030, 0.033), 0.62), 25)
    if rpad_objs:
        # THE PADDLE. Moulded in a POLISHED cavity -- it is the touched face
        # -- so it is the one surface on this switch meant to catch a light.
        # That is a CLEARCOAT, not a low roughness:
        #
        #   A single GGX lobe at low roughness answers the rig's big area
        #   lights with a broad specular SHEET whose shape is the LAMP's, and
        #   raising roughness to kill the sheet leaves the paddle with no
        #   highlight at all -- black diffuse plastic on a black diffuse
        #   bezel.
        #
        #   A coat is Fresnel-weighted: ~0.04 x weight at normal incidence,
        #   rising to the weight at grazing. So it lights the paddle's FLANKS
        #   and rim and leaves the face-on centre alone -- a highlight shaped
        #   by the PADDLE rather than by the lamp.
        #
        # 0.46 diffuse roughness under it (glossier than the 0.62 bezel,
        # matching the polished-vs-textured tool), coat 0.50. Coat roughness
        # 0.22 and NOT a mirror 0.12: the paddle profile is 29 points
        # HAND-TRACED off the drawing at +-0.06 mm, and a tight lobe renders
        # that tracing noise as a visible wobble crawling along the
        # highlight's edge. SPI B-2 tool polish, not A-1.
        #
        # 25 deg of smoothing: the paddle's dish is that same 29-segment
        # profile and reads as a fan of facets flat-shaded.
        assign(rpad_objs,
               principled("RS601HL paddle", (0.036, 0.036, 0.040), 0.46,
                          coat=0.50, coat_rough=0.22), 25)
    if rink_objs:
        assign(rink_objs, principled("RS601HL ink", (0.62, 0.64, 0.65), 0.55))
    pip_objs = separate_loose(pip_objs)
    if len(pip_objs) != 5:
        print(f"warning: pips.stl split into {len(pip_objs)} parts, not 5 -- "
              "per-LED colours may be wrong", file=sys.stderr)
    plo, phi = bounds(pip_objs)
    pcentre = (plo + phi) / 2
    # A dead band, so the centre cap does not fall into a corner on
    # floating-point noise: the corner caps sit at +-pip_s, well outside it.
    band = max((phi.x - plo.x), (phi.y - plo.y)) * 0.35 / 2
    for pip in pip_objs:
        d = centre_of(pip) - pcentre
        key = tuple(0 if abs(v) < band else (1 if v > 0 else -1)
                    for v in (d.x, d.y))
        colour, scale = PIP_LEDS.get(key, (PIP_WHITE, 0.80))
        if a.solo:
            scale = scale * (1.0 if key == SOLO[a.solo] else a.bleed)
        base = tuple(c * PIP_BASE for c in colour)
        assign([pip], principled(f"pip{key}", base, PIP_ROUGH,
                                 emission=colour, strength=glow * scale))

    everything = (black_objs + cyan_objs + pip_objs + rocker_objs
                  + rpad_objs + rink_objs)
    lo, hi = bounds(everything)
    centre = (lo + hi) / 2
    radius = (hi - lo).length / 2

    if not a.transparent:
        bpy.ops.mesh.primitive_plane_add(size=radius * 60,
                                         location=(centre.x, centre.y, lo.z))
        floor = bpy.context.object
        # SPACE NAVY, not neutral grey. The brand has a ground colour
        # (#0B1526) and a neutral studio grey behind a black object reads as
        # "CAD turntable"; the navy reads as the product's own world and
        # gives the cyan seam something to be cyan AGAINST.
        assign([floor], principled("backdrop", (0.020, 0.028, 0.042), 0.42))

    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (
        0.008, 0.012, 0.020, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    world_node = world.node_tree.nodes["Background"]
    scene.world = world

    # The FRAMING target may differ from the object: a detail shot points at
    # a region. The LIGHT RIG deliberately keeps using the object's own
    # radius, so a close-up is lit like the product rather than like a macro.
    obj_centre, obj_radius = centre, radius
    if focus:
        centre = Vector((focus[0] * MM, focus[1] * MM, focus[2] * MM))
        radius = focus[3] * MM
    az_r, el_r = math.radians(az), math.radians(el)
    dist = radius * framing / math.tan(math.radians(0.5 * 36 / lens * 57.3))
    dist = max(dist, radius * 2.2)
    eye = centre + Vector((math.cos(el_r) * math.sin(az_r),
                           -math.cos(el_r) * math.cos(az_r),
                           math.sin(el_r))) * dist

    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.001
    cam_data.clip_end = 100
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = eye
    cam.rotation_euler = (centre - eye).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    # Three-point studio rig, sized to the object so it works at any view.
    # Power scales with k^2, NOT fixed watts: the lamps are placed at
    # distances proportional to the subject, and irradiance goes as P/d^2,
    # so fixed wattage blows a small object to white and leaves a large one
    # black. brightness is the one knob, in "watts at unit radius".
    k = obj_radius
    world_node.inputs[1].default_value = mood["world"]
    if not a.nolights:
        p2 = a.brightness * k * k
        rig = math.radians(a.rig_az if a.rig_az is not None
                           else RIG_AZ.get(a.view, 0.0))
        cr, sr = math.cos(rig), math.sin(rig)

        def at(x, y, z):
            """A lamp offset, turned about z by the rig azimuth."""
            return obj_centre + Vector((x * cr - y * sr,
                                        x * sr + y * cr, z)) * k

        area_light("key", at(-2.4, -2.2, 3.2),
                   obj_centre, size=4 * k, power=mood["key"] * p2)
        area_light("fill", at(3.0, -1.6, 1.1),
                   obj_centre, size=6 * k, power=mood["fill"] * p2,
                   color=(0.85, 0.92, 1.0))
        area_light("rim", at(1.2, 3.0, 2.0),
                   obj_centre, size=3 * k, power=mood["rim"] * p2,
                   color=(0.80, 0.93, 1.0))

    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons.get("cycles")
    if os.environ.get("KYBOS_RENDER_CPU") == "1":
        scene.cycles.device = "CPU"
    elif prefs:
        for backend in ("METAL", "OPTIX", "CUDA", "HIP"):
            try:
                prefs.preferences.compute_device_type = backend
                prefs.preferences.get_devices()
                if any(d.use for d in prefs.preferences.devices):
                    scene.cycles.device = "GPU"
                    break
            except (TypeError, AttributeError):
                continue
    scene.cycles.samples = a.samples
    scene.cycles.use_denoising = True
    scene.render.film_transparent = a.transparent
    scene.render.resolution_x = a.width
    scene.render.resolution_y = int(a.width * a.aspect)
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.abspath(a.out)
    try:
        scene.view_settings.view_transform = "AgX"
    except TypeError:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = a.exposure
    scene.view_settings.look = "AgX - Punchy" if \
        scene.view_settings.view_transform == "AgX" else "Filmic - Medium High Contrast"

    # Bloom around the lit pips. Cycles has no bloom switch; the glare is
    # a compositor pass, which is also how it would be done for print.
    # Blender 5 moved compositing to a node GROUP on the scene
    # (scene.compositing_node_group) and made the Glare node fully
    # socket-driven -- Type is a menu socket, not an enum property. Guarded,
    # because a missing bloom is a worse-looking render, not a failed one.
    try:
        if a.noglare:
            raise RuntimeError("disabled by --noglare")
        ng = bpy.data.node_groups.new("kybos glare", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="INPUT",
                                socket_type="NodeSocketColor")
        ng.interface.new_socket("Image", in_out="OUTPUT",
                                socket_type="NodeSocketColor")
        # Feed the glare from a Render Layers node INSIDE the group. A bare
        # Group Input is NOT wired to the render result: it falls back to the
        # socket default, which is white, and the composite then replaces the
        # render with a flat white frame while Cycles skips the work.
        gi = ng.nodes.new("CompositorNodeRLayers")
        go = ng.nodes.new("NodeGroupOutput")
        gl = ng.nodes.new("CompositorNodeGlare")
        for socket, value in (("Type", "Fog Glow"), ("Quality", "High"),
                              ("Threshold", 0.75), ("Strength", 0.5),
                              ("Size", 8.0)):
            if socket in gl.inputs:
                try:
                    gl.inputs[socket].default_value = value
                except (TypeError, ValueError):
                    pass
        ng.links.new(gi.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs["Image"], go.inputs[0])
        scene.use_nodes = True
        scene.compositing_node_group = ng
    except Exception as exc:                     # noqa: BLE001
        print(f"[render] glare pass skipped ({exc}) -- rendering without bloom")

    print(f"[render] {a.view}: {len(everything)} objects, "
          f"{a.samples} samples, {scene.cycles.device}, -> {a.out}")
    print(f"[render] bounds  min {[round(v,4) for v in lo]} "
          f"max {[round(v,4) for v in hi]}")
    print(f"[render] centre {[round(v,4) for v in centre]}  radius {radius:.4f}")
    print(f"[render] camera {[round(v,4) for v in cam.location]}  "
          f"lens {lens}  dist {dist:.4f}")
    print(f"[render] view {scene.view_settings.view_transform} / "
          f"{scene.view_settings.look}  exposure {scene.view_settings.exposure}")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(argv)
