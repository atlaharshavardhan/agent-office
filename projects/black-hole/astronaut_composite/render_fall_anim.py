"""Astronaut from behind, back to the camera, facing the hole, limbs drifting in zero gravity (transparent RGBA).
Usage: python render_fall_anim.py still OUT.png [t]      python render_fall_anim.py anim OUT_DIR [n_frames]   (30 fps)
Env:   FALL_ROLL=8 head at the bottom of frame, FALL_ROLL=188 head at the top; FALL_RES=1080, FALL_SAMPLES=32, FALL_ELEV=35 (camera height above the back, degrees)"""
import bpy, math, os, sys
from mathutils import Vector, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
mode, out = sys.argv[1], sys.argv[2]
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "..", "astronaut_rig", os.environ.get("RIG_FILE", "astronaut_rigged_split.blend")))
sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.name.startswith("Pose") or o.type in ("LIGHT", "CAMERA"):
        bpy.data.objects.remove(o)
rig = bpy.data.objects["AstroRig"]
mesh = [o for o in bpy.data.objects if o.type == "MESH"][0]
mesh.hide_render = False
rig.location = (0, 0, 0); rig.rotation_euler = (0, 0, 0)

def rot(bone, rx=0, ry=0, rz=0):
    pb = rig.pose.bones[bone]; pb.rotation_mode = "QUATERNION"
    q = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_quaternion()
    R = rig.data.bones[bone].matrix_local.to_quaternion()
    pb.rotation_quaternion = R.inverted() @ q @ R

E_ = lambda k, d: float(os.environ.get(k, d))
def smooth(a, b, t):
    x = min(max((t - a) / (b - a), 0.0), 1.0)
    return x * x * (3 - 2 * x)

def pose(t):
    """Base pose (the approved still) plus slow, independent zero-gravity drift on every limb.
    Orientation is locked: the rig only sways a few degrees, so the back always faces the camera."""
    w = lambda f, p, a: a * math.sin(t * f + p)                      # one slow oscillation, degrees
    back = smooth(3.5, 6.5, t)                                       # arms and legs trail behind as he speeds up
    rot("thigh.R", rx=106 + w(0.9, 0.0, 4) + 5 * back, ry=26 + w(0.5, 1.0, 2.5))
    rot("shin.R",  rx=-55 + w(1.1, 2.0, 7) + 8 * back)
    rot("foot.R",  rx=w(1.3, 0.5, 6), rz=w(0.8, 2.5, 5))
    rot("thigh.L", rx=96 + w(0.75, 2.2, 4) + 4 * back, ry=-26 + w(0.6, 3.0, 2.5))
    rot("shin.L",  rx=-80 + w(0.95, 4.0, 7) + 6 * back)
    rot("foot.L",  rx=w(1.2, 3.5, 6), rz=w(0.7, 0.8, 5))
    rot("upperarm.L", rx=w(0.6, 1.5, 3) + 7 * back, ry=-95 + w(0.5, 0.3, 4))
    rot("forearm.L",  ry=-14 + w(0.9, 2.8, 5)); rot("hand.L", rx=w(1.1, 1.0, 6))
    rot("upperarm.R", rx=-10 + w(0.55, 4.2, 3) + 7 * back, ry=50 + w(0.45, 2.0, 4))
    rot("forearm.R",  rx=15 + w(0.85, 0.7, 5)); rot("hand.R", rx=w(1.0, 3.0, 6))
    rot("spine", rz=w(0.4, 0.0, 1.5)); rot("chest", ry=w(0.5, 1.2, 1.5))
    rot("head", rx=E_("HEAD", 0), rz=w(0.35, 2.0, 1.0))
    rig.rotation_euler = (math.radians(w(0.35, 0.5, 1.5)), math.radians(w(0.3, 2.0, 2.0)), math.radians(w(0.25, 4.0, 2.5)))
    rig.location = (0.01 * math.sin(t * 0.4), 0, 0.012 * math.sin(t * 0.5 + 1))

C = Vector((0, 0, 0.44))
el = math.radians(E_("FALL_ELEV", 35)); dist = E_("FALL_DIST", 6.0)
cd = bpy.data.cameras.new("Cam"); cd.lens = E_("FALL_LENS", 165)
cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = C + dist * Vector((E_("FALL_SIDE", 0.12), math.cos(el), math.sin(el)))
cam.rotation_euler = (C - cam.location).to_track_quat("-Z", "Z").to_euler()
cam.rotation_euler.rotate_axis("Z", math.radians(E_("FALL_ROLL", 188)))      # head at the bottom of frame, feet toward the hole

def light(name, loc, energy, color, size, tgt=(0, 0, 0.5)):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = color; ld.size = size
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
UP = E_("FALL_ROLL", 188) > 90                                           # head toward the hole (top of frame)
KEYM, BACKM = E_("FALL_KEY", 1.0), E_("FALL_BACK", 1.0)   # light multipliers: warm disk glow ahead, cool fill on his back
light("Disk Ahead", (0.0, -3.0, 4.5) if UP else (0.0, -4.0, -1.5), 1400 * KEYM, (1.0, 0.72, 0.42), 4.0)    # the hole, beyond his feet: warm rim on legs and arms
light("Disk Side", (3.5, -2.0, 1.5) if UP else (-3.5, -2.0, 0.0), 500 * KEYM, (1.0, 0.76, 0.48), 3.0)
light("Disk Left", (-3.5, -2.0, 2.5), 450 * KEYM, (1.0, 0.74, 0.44), 3.0)                   # the disk spans both sides of him
light("Back Fill", (0.8, 4.0, 2.5), 110 * BACKM, (0.75, 0.82, 1.0), 4.0)        # soft fill on the back we are looking at
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.004, 0.006, 1)
r = sc.render
r.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(E_("FALL_SAMPLES", 32)); sc.cycles.use_denoising = True
r.film_transparent = True
r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
r.resolution_x = r.resolution_y = int(E_("FALL_RES", 1080))
sc.view_settings.view_transform = "Filmic" if "Filmic" in [v.name for v in type(sc.view_settings).bl_rna.properties["view_transform"].enum_items] else "AgX"
if mode == "still":
    pose(float(sys.argv[3]) if len(sys.argv) > 3 else 0.0)
    r.filepath = out; bpy.ops.render.render(write_still=True)
else:
    dec = mesh.modifiers.new("Decimate", "DECIMATE"); dec.ratio = E_("FALL_DEC", 0.4)          # lighter mesh for the sequence
    bpy.context.view_layer.objects.active = mesh
    bpy.ops.object.modifier_move_to_index(modifier="Decimate", index=0)
    bpy.ops.object.modifier_apply(modifier="Decimate")
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 240
    os.makedirs(out, exist_ok=True)
    only = [int(v) for v in os.environ["FALL_FRAMES"].split(",")] if os.environ.get("FALL_FRAMES") else range(1, n + 1)
    for f in only:
        png = os.path.join(out, f"f_{f:04d}.png")
        if os.path.exists(png):
            continue
        pose((f - 1) / 30.0)
        r.filepath = png; bpy.ops.render.render(write_still=True)
        print("FRAME", f, flush=True)
print("DONE")
