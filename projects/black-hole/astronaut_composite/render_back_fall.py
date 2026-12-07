"""Astronaut seen from behind and above his head, spread out like a skydiver, falling feet-first (transparent RGBA).
Usage: python render_back_fall.py still OUT.png [t]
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
def pose(t):
    """Spread as far as this model allows: its right hand and its legs are fused in the mesh, so only the left arm opens fully."""
    s1, s2 = math.sin(t * 0.9), math.sin(t * 0.6 + 1.0)
    rot("thigh.R", rx=E_("THR", 106) + 3 * s1, ry=E_("LEG", 0)); rot("shin.R", rx=E_("SHR", -72) + 4 * s2)
    rot("thigh.L", rx=E_("THL", 96) + 3 * s2, ry=-E_("LEG", 0));  rot("shin.L", rx=E_("SHL", -92) + 4 * s1)
    rot("upperarm.R", rx=E_("ARX", -10), ry=E_("ARMR", 16) + 3 * s1); rot("forearm.R", rx=E_("FRX", 15))
    rot("upperarm.L", ry=-E_("ARML", 95) + 4 * s2); rot("forearm.L", ry=-E_("FORE", 12))
    rot("head", rx=E_("HEAD", 0))

C = Vector((0, 0, 0.5))
el = math.radians(E_("FALL_ELEV", 35)); dist = E_("FALL_DIST", 6.0)
cd = bpy.data.cameras.new("Cam"); cd.lens = E_("FALL_LENS", 150)
cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = C + dist * Vector((E_("FALL_SIDE", 0.12), math.cos(el), math.sin(el)))
cam.rotation_euler = (C - cam.location).to_track_quat("-Z", "Z").to_euler()
cam.rotation_euler.rotate_axis("Z", math.radians(E_("FALL_ROLL", 8)))      # head at the bottom of frame, feet toward the hole

def light(name, loc, energy, color, size, tgt=(0, 0, 0.5)):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = color; ld.size = size
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
UP = E_("FALL_ROLL", 8) > 90                                           # head toward the hole (top of frame)
light("Disk Ahead", (0.0, -3.0, 4.5) if UP else (0.0, -4.0, -1.5), 1400, (1.0, 0.72, 0.42), 4.0)    # the hole, beyond his feet: warm rim on legs and arms
light("Disk Side", (3.5, -2.0, 1.5) if UP else (-3.5, -2.0, 0.0), 500, (1.0, 0.76, 0.48), 3.0)
light("Back Fill", (0.8, 4.0, 2.5), 110, (0.75, 0.82, 1.0), 4.0)        # soft fill on the back we are looking at
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.004, 0.006, 1)
r = sc.render
r.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(E_("FALL_SAMPLES", 32)); sc.cycles.use_denoising = True
r.film_transparent = True
r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
r.resolution_x = r.resolution_y = int(E_("FALL_RES", 1080))
sc.view_settings.view_transform = "Filmic" if "Filmic" in [v.name for v in type(sc.view_settings).bl_rna.properties["view_transform"].enum_items] else "AgX"
pose(float(sys.argv[3]) if len(sys.argv) > 3 else 1.0)
r.filepath = out; bpy.ops.render.render(write_still=True)
print("DONE")
