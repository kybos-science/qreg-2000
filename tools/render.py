#!/usr/bin/env python3
"""Marketing renders of the Kybos QREG-2000, in Blender via Cycles.

    blender -b -P tools/render.py -- --view hero --out docs/img/hero.png

OpenSCAD's own PNG export is a CAD preview: flat shading, no materials,
no soft shadows, and no way to make a pip actually glow. This takes the
same geometry and renders it properly.

Geometry comes from enclosure/render_parts.scad, split by MATERIAL rather
than by printed part -- black body, cyan deboss floors and horizon band,
emissive pips -- because that split is what the two-colour print actually
produces. See `just render-parts`.

Colours are the product's, not invented: matte black PLA, and Quantum
Cyan #4FC3E0 from docs/print-brief.md. The pips are NOT cyan and are not
all one colour -- each dish is lit by its own LED, and the schematic
assigns them by meaning. See PIP_LEDS.
"""
import argparse, math, os, sys

import bpy
from mathutils import Vector

CYAN = (0x4F / 255, 0xC3 / 255, 0xE0 / 255)          # print-brief.md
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
# The coloured emitters run well under the white ones. At equal strength
# AgX rolls a saturated emitter off toward white and the red reads pink;
# the scales below are what keeps each pip its own hue on screen.
#
# The base colour is dimmed hard (PIP_BASE) for the same reason. A pip is
# a blind pocket lit from underneath -- its diffuse response to the rig's
# white key is almost nothing, and leaving it at full colour let the key,
# not the LED, decide what the pip looked like.
#
# PIP_ROUGH matters more than it looks. A glossy lens puts a small white
# specular highlight in the middle of each cap; on the face view the cap
# is large enough for the colour to survive around it, but on hero the
# cap is ~30 px and the highlight IS the pip -- every colour rendered as
# pastel. A near-matte lens has no such highlight, so what reaches the
# camera is the emission and nothing else.
PIP_BASE = 0.10          # diffuse tint under the emission
PIP_ROUGH = 0.95         # see the note below: no white specular on the lens
PIP_WHITE = (0.90, 0.95, 1.00)
PIP_LEDS = {
    (-1,  1): (PIP_WHITE,           0.80),   # NW  white   power
    (-1, -1): ((1.00, 0.08, 0.04),  0.55),   # SW  red     0 / NO
    ( 0,  0): ((0.10, 0.34, 1.00),  0.65),   # C   blue    STATUS
    ( 1,  1): ((0.05, 1.00, 0.30),  0.45),   # NE  emerald 1 / YES
    ( 1, -1): (PIP_WHITE,           0.80),   # SE  white   link
}

VIEWS = {                     # (azimuth deg, elevation deg, lens mm, framing)
    "hero": (-38, 26, 85, 1.25),
    "face": (0, 89, 85, 1.15),
    "edge": (-72, 8, 105, 1.30),
    "three-quarter": (-52, 34, 70, 1.30),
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
               strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb_to_linear(base), 1)
    b.inputs["Roughness"].default_value = roughness
    b.inputs["Metallic"].default_value = metallic
    if emission is not None:
        for key in ("Emission Color", "Emission"):
            if key in b.inputs:
                b.inputs[key].default_value = (*srgb_to_linear(emission), 1)
                break
        if "Emission Strength" in b.inputs:
            b.inputs["Emission Strength"].default_value = strength
    return m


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
    ap.add_argument("--brightness", type=float, default=780.0,
                    help="rig power at unit radius; scales with k^2")
    ap.add_argument("--noglare", action="store_true")
    ap.add_argument("--nolights", action="store_true")
    ap.add_argument("--transparent", action="store_true",
                    help="alpha background instead of the backdrop")
    a = ap.parse_args(argv)

    clear_scene()
    scene = bpy.context.scene

    black_objs = import_stl(os.path.join(a.parts, "black.stl"))
    cyan_objs = import_stl(os.path.join(a.parts, "cyan.stl"))
    pip_objs = import_stl(os.path.join(a.parts, "pips.stl"))

    # Matte black PLA. Not pure black -- a real matte print reads ~0.02-0.04
    # and picks up a lot of its character from the roughness, not the hue.
    assign(black_objs, principled("PLA black", (0.018, 0.018, 0.021), 0.68))
    assign(cyan_objs, principled("Quantum Cyan", CYAN, 0.48))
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
        base = tuple(c * PIP_BASE for c in colour)
        assign([pip], principled(f"pip{key}", base, PIP_ROUGH,
                                 emission=colour, strength=a.glow * scale))

    everything = black_objs + cyan_objs + pip_objs
    lo, hi = bounds(everything)
    centre = (lo + hi) / 2
    radius = (hi - lo).length / 2

    if not a.transparent:
        bpy.ops.mesh.primitive_plane_add(size=radius * 60,
                                         location=(centre.x, centre.y, lo.z))
        floor = bpy.context.object
        assign([floor], principled("backdrop", (0.055, 0.057, 0.062), 0.45))

    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (
        0.012, 0.013, 0.016, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    scene.world = world

    az, el, lens, framing = VIEWS[a.view]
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
    k = radius
    if not a.nolights:
        p2 = a.brightness * k * k
        area_light("key", centre + Vector((-2.4 * k, -2.2 * k, 3.2 * k)),
                   centre, size=4 * k, power=2.4 * p2)
        area_light("fill", centre + Vector((3.0 * k, -1.6 * k, 1.1 * k)),
                   centre, size=6 * k, power=0.6 * p2,
                   color=(0.85, 0.92, 1.0))
        area_light("rim", centre + Vector((1.2 * k, 3.0 * k, 2.0 * k)),
                   centre, size=3 * k, power=1.8 * p2,
                   color=(0.80, 0.93, 1.0))

    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons.get("cycles")
    if prefs:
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
    scene.render.resolution_y = int(a.width * 0.68)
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
        # socket default, which is white -- so the composite replaced the
        # render with a flat white frame and Cycles skipped the work entirely
        # (a 0.7 s "render" was the tell).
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
