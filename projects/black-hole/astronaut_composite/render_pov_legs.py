"""First-person layer: the astronaut's own legs seen from his chest, drifting feet-first (transparent RGBA).
Usage: python render_pov_legs.py still OUT.png [t]      python render_pov_legs.py anim OUT_DIR [n_frames]   (30 fps)
Env:   POV_RES=1080 (square), POV_SAMPLES=20"""
import bpy, math, os, sys
from mathutils import Vector, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
mode, out = sys.argv[1], sys.argv[2]
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "..", "astronaut_rig", "astronaut_rigged.blend"))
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

def pose(t):
    """Legs stretched ahead, drifting slowly with a small tremble."""
    a, b = math.sin(t * 1.5), math.sin(t * 1.5 + math.pi)               # slow drift of the legs
    k1, k2 = math.sin(t * 1.5 - 0.9), math.sin(t * 1.5 + math.pi - 0.9)
    j = lambda f, p: 0.9 * math.sin(t * f + p) + 0.5 * math.sin(t * f * 1.73 + p * 2.1)   # small tremble, degrees
    rot("thigh.R", rx=TH + 4.5 * a + j(23, 0.0), ry=-4 + 0.6 * j(19, 1.0)); rot("shin.R", rx=SH - 6 * k1 + j(29, 2.0))
    rot("thigh.L", rx=TH + 4.5 * b + j(25, 3.0), ry=4 + 0.6 * j(21, 4.0));  rot("shin.L", rx=SH - 6 * k2 + j(27, 5.0))
    rot("foot.R", rx=5 * k1 + 1.5 * j(31, 6.0)); rot("foot.L", rx=5 * k2 + 1.5 * j(33, 7.0))
    cam.location = CAM + Vector((0.008 * math.sin(t * 0.8), 0, 0.006 * math.sin(t * 1.1 + 1)))
    cam.rotation_euler = (TGT - CAM).to_track_quat("-Z", "Z").to_euler()
    cam.rotation_euler.rotate_axis("Z", math.radians(180 + 1.5 * math.sin(t * 0.6)))   # body at the bottom of frame, feet pointing up-screen

TH, SH = float(os.environ.get("POV_TH", "5")), float(os.environ.get("POV_SH", "-55"))
CAM = Vector(eval(os.environ.get("POV_CAM", "(-0.08, -0.17, 0.56)")))
TGT = Vector(eval(os.environ.get("POV_TGT", "(-0.08, -0.9, -0.2)")))
cd = bpy.data.cameras.new("Cam"); cd.lens = float(os.environ.get("POV_LENS", "14")); cd.clip_start = 0.02
cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam); sc.camera = cam

def light(name, loc, energy, color, size, tgt=(0, -0.3, 0.2)):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = color; ld.size = size
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
light("Disk Ahead", (-1.2, -3.0, -0.6), 260, (1.0, 0.72, 0.42), 2.5)   # the accretion disk, ahead and to the left
light("Disk Rim", (-2.0, -1.5, 0.6), 120, (1.0, 0.78, 0.5), 2.0)
light("Self Fill", (0.3, 0.6, 1.4), 14, (0.6, 0.7, 1.0), 2.0)           # faint cool fill so the suit colours read
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.004, 0.006, 1)
r = sc.render
r.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(os.environ.get("POV_SAMPLES", "20")); sc.cycles.use_denoising = True
r.film_transparent = True
r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
r.resolution_x = r.resolution_y = int(os.environ.get("POV_RES", "1080"))
sc.view_settings.view_transform = "Filmic" if "Filmic" in [v.name for v in type(sc.view_settings).bl_rna.properties["view_transform"].enum_items] else "AgX"
if mode == "still":
    pose(float(sys.argv[3]) if len(sys.argv) > 3 else 1.0)
    r.filepath = out; bpy.ops.render.render(write_still=True)
else:
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 240
    os.makedirs(out, exist_ok=True)
    for f in range(1, n + 1):
        png = os.path.join(out, f"p_{f:04d}.png")
        if os.path.exists(png):
            continue
        pose((f - 1) / 30.0)
        r.filepath = png; bpy.ops.render.render(write_still=True)
        print("FRAME", f, flush=True)
print("DONE")
