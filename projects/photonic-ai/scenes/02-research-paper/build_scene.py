"""InvisiTech - Photonic AI - Scene 2: research-paper reveal (2 s, 60 frames, 1080x1920, 30 fps).

Builds the whole shot from scratch to match stills/reference_target.png:
- a slightly tilted journal page (plus two loose sheets under it) seen close up from ~35 deg,
  top edge receding and gently curled, headline dominant;
- a soft pool of light on the headline, cool blue light grazing the edges, deep black world;
- 0.0-0.5 s emerge from darkness out of focus, 0.5-1.5 s smooth push-in while focus lands on
  the title and a soft light glides across the page, 1.5-2.0 s hold.
Renders with a transparent background; README.md shows how to put it on #030407.

Run with Blender 4.2+/5.x:   blender -b -P build_scene.py -- [options]
or with the bpy module:      python build_scene.py [options]
  --frames 1,15,30,45,60   render only these frames as stills
  --anim                   render all 60 frames (PNG RGBA sequence)
  --samples 64             Cycles samples (denoised)
  --pct 100                resolution percentage (40 for quick previews)
  --out render/frames      output folder (relative to this file)
  --save scene.blend       also save the .blend
"""
import argparse, json, math, os, sys
import bpy
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("--frames", default="")
ap.add_argument("--anim", action="store_true")
ap.add_argument("--samples", type=int, default=64)
ap.add_argument("--pct", type=int, default=100)
ap.add_argument("--out", default="render/frames")
ap.add_argument("--save", default="")
args = ap.parse_args(argv)

FPS, F_END = 30, 60
PAGE_W, PAGE_H, PAGE_T = 0.210, 0.297, 0.0010
TEX = os.path.join(HERE, "textures", "page_nature_2025.png")
LAY = json.load(open(os.path.join(HERE, "textures", "page_layout.json")))
TEX_W, TEX_H = LAY["W"], LAY["H"]
tb = LAY["title_box"]

# --- look controls ------------------------------------------------------------
TILT = (35.0, 8.0)        # camera angle from the page normal: start -> end (ends almost frontal)
PAGE_ROLL = (12.0, 10.0)  # page tilt start -> end (deg), headline rises to the right
DIST = (0.236, 0.200)     # camera distance to the headline: start -> end
MOVE = (12, 47)           # frames over which the push-in / swing happens (eased)
SHIFT = (-0.01, -0.13)  # lens shift: headline sits a little right of and above centre
LENS = 35
LIGHT_SCALE = 0.16      # overall brightness of every light


def px(pxx, pyy):
    return Vector((-PAGE_W / 2 + pxx / TEX_W * PAGE_W, PAGE_H / 2 - pyy / TEX_H * PAGE_H, 0.0))


def lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


TITLE = px((tb[0] + tb[2]) / 2, (tb[1] + tb[3]) / 2)

# ---------------------------------------------------------------- scene + render
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.frame_start, scn.frame_end = 1, F_END
scn.render.fps = FPS
scn.render.resolution_x, scn.render.resolution_y = 1080, 1920
scn.render.resolution_percentage = args.pct
scn.render.engine = "CYCLES"
scn.cycles.device = "CPU"
scn.cycles.samples = args.samples
scn.cycles.use_adaptive_sampling = True
scn.cycles.use_denoising = True
scn.cycles.max_bounces = 6
scn.render.film_transparent = True
scn.render.use_motion_blur = True
scn.render.motion_blur_shutter = 0.5
scn.view_settings.view_transform = "AgX"
for look in ("AgX - High Contrast", "AgX - Medium High Contrast"):
    try:
        scn.view_settings.look = look
        break
    except TypeError:
        pass
scn.render.image_settings.file_format = "PNG"
scn.render.image_settings.color_mode = "RGBA"
scn.render.image_settings.color_depth = "16"

world = bpy.data.worlds.new("World")
scn.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (lin(3), lin(4), lin(7), 1)       # #030407

# ---------------------------------------------------------------- paper
def make_sheet(name, mat, curl=1.0):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=84, size=1)
    ob = bpy.context.active_object
    ob.name = name
    for v in ob.data.vertices:
        x, y = v.co.x * PAGE_W, v.co.y * PAGE_H
        z = 0.0018 * (x / (PAGE_W / 2)) ** 2                       # soft cross bow
        if y > 0.075:                                              # top edge lifts and curls
            z += curl * 1.15 * (y - 0.075) ** 2
        z += 0.0012 * math.sin(x * 22 + 0.6) * math.sin(y * 9)    # tiny natural waviness
        v.co = Vector((x, y, z))
    sol = ob.modifiers.new("Thickness", "SOLIDIFY")
    sol.thickness = PAGE_T
    sol.offset = -1.0
    bev = ob.modifiers.new("SoftEdges", "BEVEL")
    bev.width = 0.0003
    bev.segments = 2
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(mat)
    return ob


def paper_material(name, tex=None, base=(0.86, 0.86, 0.84)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    if tex:
        it = nt.nodes.new("ShaderNodeTexImage")
        it.image = bpy.data.images.load(tex)
        it.interpolation = "Cubic"
        nt.links.new(it.outputs["Color"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Roughness"].default_value = 0.72
    b.inputs["Specular IOR Level"].default_value = 0.35
    b.inputs["Sheen Weight"].default_value = 0.15
    # paper fibre: fine noise bump + broader cockle
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 1400; n1.inputs["Detail"].default_value = 8
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 60; n2.inputs["Detail"].default_value = 2
    mix = nt.nodes.new("ShaderNodeMath"); mix.operation = "MULTIPLY_ADD"
    mix.inputs[1].default_value = 0.25
    nt.links.new(n2.outputs["Fac"], mix.inputs[0]); nt.links.new(n1.outputs["Fac"], mix.inputs[2])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.0003
    nt.links.new(mix.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


page = make_sheet("JournalPage", paper_material("Paper", TEX))
plain = paper_material("PaperPlain", base=(0.80, 0.81, 0.82))
rig = bpy.data.objects.new("PageRig", None)
scn.collection.objects.link(rig)
page.parent = rig
for i, (dx, dy, rz) in enumerate([(-0.0055, -0.0035, 1.4), (-0.0105, -0.0060, 2.6)]):
    sh = make_sheet(f"SheetUnder{i + 1}", plain, curl=0.8 - 0.2 * i)
    sh.parent = rig
    sh.location = (dx, dy, -0.0011 * (i + 1))
    sh.rotation_euler = (0, 0, math.radians(rz))

# float: slow roll settle + tiny breathing
for f, rz, rx, z in [(1, PAGE_ROLL[0], -1.0, -0.002), (F_END, PAGE_ROLL[1], 0.0, 0.0)]:
    rig.rotation_euler = (math.radians(rx), 0, math.radians(rz))
    rig.location = (0, 0, z)
    rig.keyframe_insert("rotation_euler", frame=f)
    rig.keyframe_insert("location", frame=f)

# ---------------------------------------------------------------- camera
cd = bpy.data.cameras.new("Cam")
cd.lens = LENS
cd.sensor_fit = "HORIZONTAL"
cd.sensor_width = 36
cd.clip_start = 0.01
cd.shift_x, cd.shift_y = SHIFT
cam = bpy.data.objects.new("Camera", cd)
scn.collection.objects.link(cam)
scn.camera = cam

aim = bpy.data.objects.new("Aim", None)
scn.collection.objects.link(aim)
aim.parent = rig
aim.location = TITLE

def ease(f):
    """0 -> 1 with a slow creep before/after the main move (smootherstep)."""
    t = min(1.0, max(0.0, (f - MOVE[0]) / (MOVE[1] - MOVE[0])))
    core = t * t * t * (t * (6 * t - 15) + 10)
    return 0.04 * min(1.0, (f - 1) / (MOVE[0] - 1)) + 0.93 * core + 0.03 * max(0.0, (f - MOVE[1]) / (F_END - MOVE[1]))


def view_dir_at(f):
    th = math.radians(TILT[0] + (TILT[1] - TILT[0]) * ease(f))
    return Vector((0.0, -math.sin(th), math.cos(th)))     # from headline towards camera


# camera keys: placed relative to the (drifting) headline, "up" kept on the page's up axis so the
# page tilt stays steady on screen (no camera roll swing)
for f in sorted(set(list(range(1, F_END + 1, 3)) + [F_END])):
    scn.frame_set(f)
    aim_w = rig.matrix_world @ TITLE
    k = ease(f)
    loc = aim_w + view_dir_at(f) * (DIST[0] + (DIST[1] - DIST[0]) * k)
    z_ax = (loc - aim_w).normalized()
    x_ax = Vector((0.0, 1.0, 0.0)).cross(z_ax).normalized()
    y_ax = z_ax.cross(x_ax)
    rot = Matrix((x_ax, y_ax, z_ax)).transposed().to_euler("XYZ")
    cam.location, cam.rotation_euler = loc, rot
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)
view_dir = view_dir_at(1)

# depth of field: starts soft, focus lands on the headline by ~1.2 s; lower page stays soft
cd.dof.use_dof = True
cd.dof.aperture_blades = 7
focus = bpy.data.objects.new("Focus", None)
scn.collection.objects.link(focus)
focus.parent = rig
cd.dof.focus_object = focus
for f, off, fs in [(1, 0.09, 1.6), (15, 0.06, 2.2), (36, 0.0, 14.0), (F_END, 0.0, 14.0)]:
    focus.location = TITLE + view_dir * off
    focus.keyframe_insert("location", frame=f)
    cd.dof.aperture_fstop = fs
    cd.dof.keyframe_insert("aperture_fstop", frame=f)

# ---------------------------------------------------------------- lights
def track(ob, target):
    c = ob.constraints.new("TRACK_TO")
    c.target = target
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"


def area(name, loc, size, size_y, color, power, target):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size, ld.size_y = size, size_y
    ld.color, ld.energy = color, power
    ob = bpy.data.objects.new(name, ld)
    scn.collection.objects.link(ob)
    ob.location = loc
    track(ob, target)
    return ob


centre = bpy.data.objects.new("PageCentre", None)
scn.collection.objects.link(centre)
centre.parent = rig

KEY_W = 30.0
kd = bpy.data.lights.new("KeyPool", "SPOT")
kd.energy, kd.color = KEY_W, (0.97, 0.98, 1.0)
kd.spot_size, kd.spot_blend = math.radians(26), 1.0
kd.shadow_soft_size = 0.05
key = bpy.data.objects.new("KeyPool", kd)
scn.collection.objects.link(key)
key.location = TITLE + Vector((-0.05, -0.16, 0.42))
track(key, aim)

BLUE = (0.10, 0.36, 1.0)
lights = [(key, KEY_W)]
lights.append((area("EdgeLeft", (-0.16, TITLE.y - 0.03, 0.004), 0.02, 0.40, BLUE, 2.2, centre), 2.2))
lights.append((area("EdgeLeftRim", (-0.13, TITLE.y - 0.05, -0.004), 0.01, 0.45, (0.08, 0.35, 1.0), 2.5, centre), 2.5))
lights.append((area("EdgeTopRim", (0.08, 0.20, -0.003), 0.30, 0.01, (0.12, 0.42, 1.0), 2.0, centre), 2.0))
lights.append((area("EdgeTopRight", (0.16, 0.23, 0.02), 0.20, 0.02, (0.14, 0.45, 1.0), 3.0, centre), 3.0))
lights.append((area("EdgeBottom", (0.04, -0.22, 0.008), 0.30, 0.02, BLUE, 0.6, centre), 0.6))
lights.append((area("BlueFill", (0.10, -0.25, 0.45), 0.6, 0.6, (0.35, 0.55, 1.0), 0.45, centre), 0.45))

ONLY = os.environ.get("ONLY_LIGHTS")
if ONLY:
    for ob, _ in lights:
        if ob.name not in ONLY.split(","):
            ob.hide_render = True

# emerge from darkness over the first 0.5 s
for ob, full in lights:
    full *= LIGHT_SCALE
    for f, k in [(1, 0.0), (8, 0.3), (16, 1.0)]:
        ob.data.energy = full * k
        ob.data.keyframe_insert("energy", frame=f)

# a soft cool light glides across the page during the push (0.5-1.5 s)
sweep = area("Sweep", (-0.35, -0.10, 0.30), 0.03, 0.50, (0.75, 0.88, 1.0), 0.0, aim)
for f, x, e in [(14, -0.35, 0.0), (24, -0.20, 0.5), (40, 0.15, 0.5), (52, 0.32, 0.0)]:
    sweep.location.x = x
    sweep.keyframe_insert("location", frame=f)
    sweep.data.energy = e
    sweep.data.keyframe_insert("energy", frame=f)

# smooth (auto-clamped bezier) easing on every keyframe
def fcurves(adt):
    if not adt or not adt.action:
        return []
    act = adt.action
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    return [fc for layer in act.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]


for idb in list(bpy.data.objects) + list(bpy.data.lights) + list(bpy.data.cameras):
    for fc in fcurves(idb.animation_data):
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"

# ---------------------------------------------------------------- output
out = os.path.join(HERE, args.out)
os.makedirs(out, exist_ok=True)
if args.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, args.save))
if args.frames:
    for f in [int(x) for x in args.frames.split(",")]:
        scn.frame_set(f)
        scn.render.filepath = os.path.join(out, f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", scn.render.filepath, flush=True)
elif args.anim:
    scn.render.filepath = os.path.join(out, "frame_")
    bpy.ops.render.render(animation=True)
