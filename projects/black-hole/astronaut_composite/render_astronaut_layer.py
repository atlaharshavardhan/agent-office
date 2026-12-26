"""Render the rigged astronaut as a transparent layer to composite over the black hole video.
Usage: python render_astronaut_layer.py still OUT.png [t_seconds]
       python render_astronaut_layer.py anim OUT_DIR [n_frames]   (RGBA PNG sequence; env AST_RES=640 AST_FPS=24 AST_DEC=0.2)"""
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
dec = mesh.modifiers.new("Decimate", "DECIMATE"); dec.ratio = float(os.environ.get("AST_DEC", "0.2"))          # lighter mesh, same look at this size
bpy.context.view_layer.objects.active = mesh
bpy.ops.object.modifier_move_to_index(modifier="Decimate", index=0)
bpy.ops.object.modifier_apply(modifier="Decimate")                    # decimate once, not every frame

def rot(bone, rx=0, ry=0, rz=0):
    pb = rig.pose.bones[bone]; pb.rotation_mode = "QUATERNION"
    q = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_quaternion()
    R = rig.data.bones[bone].matrix_local.to_quaternion()
    pb.rotation_quaternion = R.inverted() @ q @ R

BASE = Vector((0, 0, 0.17))
def pose(t):
    """Weightless float: slow bob, gentle tumble, limbs drifting."""
    s1, s2, s3 = math.sin(t * 0.9), math.sin(t * 0.6 + 1.0), math.sin(t * 1.3 + 2.0)
    rot("thigh.R", rx=84 + 6 * s1); rot("shin.R", rx=-70 - 8 * s2)
    rot("thigh.L", rx=104 + 5 * s2); rot("shin.L", rx=-100 + 8 * s1)
    rot("upperarm.R", rx=-10 + 6 * s3, ry=-14 + 4 * s1); rot("forearm.R", rx=18 + 8 * s2)
    rot("upperarm.L", rx=-16 + 6 * s1, ry=16 + 4 * s3); rot("forearm.L", rx=10 + 8 * s3)
    rot("head", rz=6 * s2, rx=-4 + 2 * s1)
    rot("spine", rx=3 * s3)
    rig.rotation_euler = (math.radians(6 + 3 * s2), math.radians(-16 + 4 * s1), math.radians(-112 + 6 * s3))
    rig.location = BASE + Vector((0.03 * s2, 0, 0.05 * s1))

def light(name, loc, energy, color, size, tgt=(0, 0, 0.75)):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = color; ld.size = size
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
light("Disk Key", (-4.0, 1.6, 1.0), 1500, (1.0, 0.74, 0.45), 3.0)      # the accretion disk, screen-left and behind
light("Disk Low", (-3.0, 1.0, -1.2), 400, (1.0, 0.62, 0.3), 3.0)
FILL = float(os.environ.get("AST_FILL", "1"))                       # lifts the shadow side for larger framing
light("Rim Back", (0.5, 3.0, 1.8), 120 * FILL, (1.0, 0.8, 0.6), 2.0)
light("Space Fill", (2.5, -4.0, 1.5), 30 * FILL, (0.55, 0.65, 1.0), 4.0)

cd = bpy.data.cameras.new("Cam"); cd.lens = 110
cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam)
cam.location = (0.0, -5.7, 0.6); cam.rotation_euler = (math.radians(90), 0, 0)
sc.camera = cam
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.004, 0.006, 1)
r = sc.render
r.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 20; sc.cycles.use_denoising = True
r.film_transparent = True
r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
RES = int(os.environ.get("AST_RES", "640")); FPS = float(os.environ.get("AST_FPS", "24"))
r.resolution_x, r.resolution_y = RES, RES
r.fps = int(FPS)
if os.environ.get("AST_BORDER"):                                  # "x0,x1,y0,y1" fractions: render only the astronaut's region
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = map(float, os.environ["AST_BORDER"].split(","))
sc.view_settings.view_transform = "Filmic" if "Filmic" in [v.name for v in type(sc.view_settings).bl_rna.properties["view_transform"].enum_items] else "AgX"

if mode == "still":
    pose(float(sys.argv[3]) if len(sys.argv) > 3 else 8.0)
    r.filepath = out
    bpy.ops.render.render(write_still=True)
else:
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 550
    os.makedirs(out, exist_ok=True)
    for f in range(1, n + 1):
        png = os.path.join(out, f"a_{f:04d}.png")
        if os.path.exists(png):
            continue
        pose((f - 1) / FPS)
        r.filepath = png
        bpy.ops.render.render(write_still=True)
        print("FRAME", f, flush=True)
print("DONE")
