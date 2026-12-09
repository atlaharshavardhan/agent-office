"""InvisiTech - Photonic AI - Scene 2: research-paper reveal (2 s, 60 frames, 1080x1920, 30 fps).

Builds the whole scene from scratch: a slightly bowed journal page with real thickness,
off-white paper material (fibre bump, slight translucency), a warm key light, blue rim
lights behind the page, a soft light sweep across it, and a camera that pushes in while
focus pulls onto the title. Renders with a transparent background; composite over #030407
(see README.md) to get the black version.

Run with Blender 4.2+/5.x:
  blender -b -P build_scene.py -- [options]
or with the bpy module:
  python build_scene.py [options]

Options (after "--" when using the blender binary):
  --frames 1,15,30,45,60   render only these frames as stills
  --anim                   render all 60 frames (PNG RGBA sequence)
  --samples 64             Cycles samples (denoised)
  --pct 100                resolution percentage (50 for quick previews)
  --out render/frames      output folder (relative to this file)
  --save scene.blend       also save the .blend
"""
import argparse, math, os, sys
import bpy
from mathutils import Vector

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
PAGE_W, PAGE_H, PAGE_T = 0.210, 0.297, 0.0012     # A4 in metres, paper/card thickness
TEX = os.path.join(HERE, "textures", "page_nature_2025.png")
TEX_W, TEX_H = 2480, 3508
# title block centre in texture pixels (see make_page_texture.py)
TITLE_PX = (1060, 820)     # headline + kicker block centre


def px_to_local(px, py):
    return Vector((-PAGE_W / 2 + px / TEX_W * PAGE_W, 0.0, PAGE_H / 2 - py / TEX_H * PAGE_H))


def srgb_to_lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


# ---------------------------------------------------------------- reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.frame_start, scn.frame_end = 1, F_END
scn.render.fps = FPS
scn.render.resolution_x, scn.render.resolution_y = 1080, 1920
scn.render.resolution_percentage = args.pct

# ---------------------------------------------------------------- render settings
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
try:
    scn.view_settings.look = "AgX - Medium High Contrast"
except TypeError:
    pass
scn.view_settings.exposure = -0.8
scn.render.image_settings.file_format = "PNG"
scn.render.image_settings.color_mode = "RGBA"
scn.render.image_settings.color_depth = "16"

# ---------------------------------------------------------------- world (#030407)
world = bpy.data.worlds.new("World")
scn.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (srgb_to_lin(3), srgb_to_lin(4), srgb_to_lin(7), 1)
bg.inputs[1].default_value = 1.0

# ---------------------------------------------------------------- page mesh
bpy.ops.mesh.primitive_grid_add(x_subdivisions=48, y_subdivisions=64, size=1)
page = bpy.context.active_object
page.name = "JournalPage"
for v in page.data.vertices:          # scale to A4, add a gentle natural bow
    x, y = v.co.x * PAGE_W, v.co.y * PAGE_H
    bow = 0.0045 * (2 * x / PAGE_W) ** 2 + 0.0015 * (2 * y / PAGE_H) ** 2
    if y > 0.11:                      # top edge curls gently away, like a real sheet
        bow += 0.9 * (y - 0.11) ** 2
    v.co = Vector((x, y, -bow))
page.rotation_euler = (math.radians(90), 0, 0)   # stand up, face -Y (towards camera)
bpy.ops.object.transform_apply(rotation=True)
sol = page.modifiers.new("Thickness", "SOLIDIFY")
sol.thickness = PAGE_T
sol.offset = 1.0
bev = page.modifiers.new("SoftEdges", "BEVEL")
bev.width = 0.0004
bev.segments = 2
bpy.ops.object.shade_smooth()

# paper material
mat = bpy.data.materials.new("Paper")
mat.use_nodes = True
nt = mat.node_tree
bsdf = nt.nodes["Principled BSDF"]
img = nt.nodes.new("ShaderNodeTexImage")
img.image = bpy.data.images.load(TEX)
img.interpolation = "Cubic"
nt.links.new(img.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.5
bsdf.inputs["Specular IOR Level"].default_value = 0.45
bsdf.inputs["Sheen Weight"].default_value = 0.08
bsdf.inputs["Subsurface Weight"].default_value = 0.0
bsdf.inputs["Subsurface Radius"].default_value = (0.002, 0.002, 0.002)
noise = nt.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 900.0
noise.inputs["Detail"].default_value = 6.0
bump = nt.nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.06
bump.inputs["Distance"].default_value = 0.0002
nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
page.data.materials.append(mat)

# a few loose sheets under the main page (visible as stacked edges)
plain = bpy.data.materials.new("PaperPlain")
plain.use_nodes = True
pb = plain.node_tree.nodes["Principled BSDF"]
pb.inputs["Base Color"].default_value = (0.86, 0.85, 0.82, 1)
pb.inputs["Roughness"].default_value = 0.55
pb.inputs["Sheen Weight"].default_value = 0.25
sheets = [page]
for i, (dx, dz, rot) in enumerate([(-0.0045, -0.0030, 0.9), (-0.0085, -0.0050, 1.7)]):
    sh = page.copy(); sh.data = page.data.copy()
    sh.data.materials.clear(); sh.data.materials.append(plain)
    scn.collection.objects.link(sh)
    sh.location = (dx, 0.0016 * (i + 1), dz)
    sh.rotation_euler = (0, math.radians(rot), 0)
    sheets.append(sh)

# page rig: tilted sheet (headline rises to the right), slow float/drift
rig = bpy.data.objects.new("PageRig", None)
scn.collection.objects.link(rig)
for sh in sheets:
    sh.parent = rig
rig.location = (0, 0, -0.003); rig.rotation_euler = (0, math.radians(-9.5), math.radians(-7))
rig.keyframe_insert("location", frame=1); rig.keyframe_insert("rotation_euler", frame=1)
rig.location = (0, 0, 0.001); rig.rotation_euler = (0, math.radians(-8.0), math.radians(-4))
rig.keyframe_insert("location", frame=F_END); rig.keyframe_insert("rotation_euler", frame=F_END)

# ---------------------------------------------------------------- camera
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50
cam_data.sensor_fit = "HORIZONTAL"
cam_data.sensor_width = 36
cam_data.clip_start = 0.01
cam = bpy.data.objects.new("Camera", cam_data)
scn.collection.objects.link(cam)
scn.camera = cam

title_local = px_to_local(*TITLE_PX)

# aim target on the headline (parented to the rig so it follows the drift)
aim = bpy.data.objects.new("Aim", None)
scn.collection.objects.link(aim)
aim.parent = rig
aim.location = title_local + Vector((-0.010, 0, -0.012))
aim.keyframe_insert("location", frame=1)
aim.location = title_local + Vector((-0.008, 0, -0.004))
aim.keyframe_insert("location", frame=F_END)
trk = cam.constraints.new("TRACK_TO")
trk.target = aim
trk.track_axis = "TRACK_NEGATIVE_Z"
trk.up_axis = "UP_Y"

# camera ~35 deg above the page normal, slightly from the left; gentle 2 s push-in
EL, AZ = math.radians(35), math.radians(-8)
dir_ = Vector((math.sin(AZ) * math.cos(EL), -math.cos(AZ) * math.cos(EL), math.sin(EL)))
for f, dist in [(1, 0.270), (15, 0.258), (45, 0.222), (F_END, 0.215)]:
    cam.location = title_local + dir_ * dist
    cam.keyframe_insert("location", frame=f)

# depth of field: soft and out of focus at first, focus lands on the headline by ~1.2 s
cam_data.dof.use_dof = True
cam_data.dof.aperture_blades = 7
for f, fs in [(1, 1.8), (15, 2.4), (36, 11.0), (F_END, 11.0)]:
    cam_data.dof.aperture_fstop = fs
    cam_data.dof.keyframe_insert("aperture_fstop", frame=f)
focus = bpy.data.objects.new("Focus", None)
scn.collection.objects.link(focus)
focus.parent = rig
for f, off in [(1, -0.10), (15, -0.07), (36, 0.0), (F_END, 0.0)]:
    focus.location = title_local + Vector((0, off, 0))
    focus.keyframe_insert("location", frame=f)
cam_data.dof.focus_object = focus

# ---------------------------------------------------------------- lights
def aim_light(ob, target):
    c = ob.constraints.new("TRACK_TO")
    c.target = target
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"


def area(name, loc, size, color, power, target, size_y=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size = size
    ld.size_y = size_y or size
    ld.color = color
    ld.energy = power
    ob = bpy.data.objects.new(name, ld)
    scn.collection.objects.link(ob)
    ob.location = loc
    aim_light(ob, target)
    return ob


# soft pool of near-white light on the headline (falls off towards the page bottom)
key_d = bpy.data.lights.new("KeyPool", "SPOT")
key_d.energy = 14.0
key_d.color = (0.96, 0.97, 1.0)
key_d.spot_size = math.radians(30)
key_d.spot_blend = 0.9
key_d.shadow_soft_size = 0.06
key = bpy.data.objects.new("KeyPool", key_d)
scn.collection.objects.link(key)
key.location = title_local + Vector((-0.10, -0.30, 0.34))
aim_light(key, aim)

lights = [(key, 14.0)]
lights.append((area("Fill", (0.40, -0.45, -0.20), 0.5, (0.55, 0.70, 1.0), 0.15, rig), 0.15))
# cool blue edge lights: behind/side of the stack, catching the sheet edges
lights.append((area("EdgeLeft", (-0.22, 0.08, 0.02), 0.06, (0.10, 0.40, 1.0), 160.0, rig, 0.45), 160.0))
lights.append((area("EdgeRight", (0.22, 0.08, 0.14), 0.06, (0.15, 0.50, 1.0), 120.0, rig, 0.45), 120.0))
lights.append((area("EdgeTop", (0.02, 0.10, 0.26), 0.40, (0.20, 0.50, 1.0), 80.0, rig, 0.05), 80.0))
# blue grazing light skimming the lower-left of the page
lights.append((area("GrazeBlue", (-0.30, -0.10, -0.12), 0.08, (0.12, 0.38, 1.0), 3.5, rig, 0.30), 3.5))
lights.append((area("GrazeRight", (0.34, -0.06, 0.10), 0.05, (0.15, 0.45, 1.0), 1.5, rig, 0.30), 1.5))

# emerge from darkness: all lights ramp 0 -> full over the first 0.5 s
for ob, full in lights:
    ob.data.energy = 0.0
    ob.data.keyframe_insert("energy", frame=1)
    ob.data.energy = full * 0.35
    ob.data.keyframe_insert("energy", frame=8)
    ob.data.energy = full
    ob.data.keyframe_insert("energy", frame=16)

# a soft cool strip light glides across the page during the push (0.5-1.5 s)
sweep = area("Sweep", (-0.40, -0.30, 0.30), 0.04, (0.8, 0.9, 1.0), 0.0, rig, 0.6)
sweep.keyframe_insert("location", frame=14); sweep.data.keyframe_insert("energy", frame=14)
sweep.data.energy = 4.0; sweep.data.keyframe_insert("energy", frame=24)
sweep.location = (0.40, -0.30, 0.24); sweep.keyframe_insert("location", frame=48)
sweep.data.keyframe_insert("energy", frame=40)
sweep.data.energy = 0.0; sweep.data.keyframe_insert("energy", frame=54)

# ease everything
for ob in bpy.data.objects:
    for src in (ob.animation_data, getattr(ob.data, "animation_data", None) if ob.data else None):
        if src and src.action:
            try:
                fcs = src.action.fcurves
            except AttributeError:            # Blender 5 layered actions
                fcs = [fc for layer in src.action.layers for strip in layer.strips
                       for bag in strip.channelbags for fc in bag.fcurves]
            for fc in fcs:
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
