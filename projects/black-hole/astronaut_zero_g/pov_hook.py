"""Hook shot, first person: you are the astronaut, looking past your own legs and hands at the black hole.
Same astronaut GLB (model, materials, textures unchanged). His float animation is an upright pose, which shows
nothing from his own eyes, so for this shot only the limbs are posed here: legs trailing ahead, hands reaching out.

Usage: python pov_hook.py still OUT.png T_SECONDS [samples]      python pov_hook.py anim OUT_DIR [n_frames] [samples]
Output is a transparent 1080x1920 layer (film transparent) to composite over the black hole footage."""
import bpy, math, os, sys
from mathutils import Vector, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]; MODE = ARGS[0]
E_ = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, "astronaut_zero_gravity_float.glb"))
sc = bpy.context.scene
if "Icosphere" in bpy.data.objects:
    bpy.data.objects.remove(bpy.data.objects["Icosphere"])
arm = bpy.data.objects["Armature"]
arm.animation_data.action = None                                    # this shot is posed by hand (see docstring)
for t_ in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t_)
for pb in arm.pose.bones:
    pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
arm.location = (0, 0, 0); arm.rotation_euler = (0, 0, 0)
D = math.radians
# from his own eyes the helmet would block the lens: hide only the vertices that follow the head bones (render-time mask, the file is untouched)
mesh = bpy.data.objects["char1"]
for g in ("Head", "head_end", "headfront", "neck"):
    if g in mesh.vertex_groups:
        md = mesh.modifiers.new("Hide " + g, "MASK"); md.vertex_group = g; md.invert_vertex_group = True; md.threshold = E_("PV_MASK", 0.5)

def rot(bone, rx=0, ry=0, rz=0):
    """Rotate a pose bone by degrees about the character's own axes (X = his left-right, Y = back-front, Z = up)."""
    pb = arm.pose.bones[bone]
    q = Euler((D(rx), D(ry), D(rz)), "XYZ").to_quaternion()
    R = arm.data.bones[bone].matrix_local.to_quaternion()
    pb.rotation_quaternion = R.inverted() @ q @ R

def pose(t):
    w = lambda f, p, a: a * math.sin(t * f + p)                      # slow, independent drift per joint
    TH, KN = E_("PV_THIGH", -72), E_("PV_KNEE", 26)
    rot("LeftUpLeg", rx=TH + w(0.8, 0.0, 5), rz=E_("PV_SPREAD", 7) + w(0.5, 1.0, 2)); rot("LeftLeg", rx=KN + w(1.0, 2.0, 8))
    rot("RightUpLeg", rx=TH - 9 + w(0.7, 2.5, 5), rz=-E_("PV_SPREAD", 7) + w(0.6, 3.0, 2)); rot("RightLeg", rx=KN + 14 + w(0.9, 4.0, 8))
    rot("LeftFoot", rx=w(1.2, 0.5, 7), rz=w(0.7, 1.5, 5)); rot("RightFoot", rx=w(1.1, 3.0, 7), rz=w(0.8, 0.2, 5))
    AX, AZ, FX, FZ = E_("PV_AX", -40), E_("PV_AZ", -34), E_("PV_FX", 20), E_("PV_FZ", -30)   # arms: swing forward, bring inward, bend the elbow
    rot("LeftArm", rx=AX + w(0.6, 1.0, 4), rz=AZ + w(0.5, 2.0, 4)); rot("LeftForeArm", rx=FX + w(0.9, 0.3, 6), rz=FZ + w(0.7, 1.4, 5))
    rot("RightArm", rx=AX - 6 + w(0.55, 3.0, 4), rz=-AZ + w(0.45, 0.7, 4)); rot("RightForeArm", rx=FX + 6 + w(0.8, 2.2, 6), rz=-FZ + w(0.65, 3.1, 5))
    rot("LeftHand", rx=w(1.0, 1.2, 8), rz=w(0.7, 2.0, 6)); rot("RightHand", rx=w(0.9, 3.3, 8), rz=w(0.8, 0.9, 6))
    rot("Spine", rx=E_("PV_SPINE", -10))                             # curled slightly forward, as in a fall

cd = bpy.data.cameras.new("Cam"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36; cd.lens = E_("PV_LENS", 12); cd.clip_start = E_("PV_CLIP", 0.03)
cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam); sc.camera = cam
EYE = Vector(eval(os.environ.get("PV_EYE", "(0.0, -0.30, 1.62)")))   # just in front of the visor
LOOK = Vector(eval(os.environ.get("PV_LOOK", "(0.0, -2.0, 0.55)")))
def place(t):
    sway = Vector((0.012 * math.sin(t * 0.7), 0, 0.008 * math.sin(t * 0.9 + 1)))
    cam.location = EYE + sway
    cam.rotation_euler = (LOOK - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.rotation_euler.rotate_axis("Z", D(1.5 * math.sin(t * 0.5)))

def light(name, loc, energy, color, size, tgt=(0, -0.8, 0.9)):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = color; ld.size = size
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
K = E_("PV_KEY", 1.0)
light("Disk Ahead", (0.0, -6.0, 4.5), 1500 * K, (1.0, 0.72, 0.42), 6.0)     # the accretion disk ahead and above
light("Disk Low", (-3.0, -5.0, -0.5), 500 * K, (1.0, 0.66, 0.36), 4.0)
light("Self Fill", (0.4, 1.5, 3.0), 60 * E_("PV_FILL", 1.0), (0.65, 0.75, 1.0), 3.0)   # faint cool fill so the suit reads
w_ = bpy.data.worlds.new("W"); sc.world = w_; w_.use_nodes = True
w_.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.004, 0.006, 1)
r = sc.render
r.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.use_denoising = True
r.film_transparent = True; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
r.resolution_x, r.resolution_y = 1080, 1920; r.resolution_percentage = int(E_("PV_PCT", 100))
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"

if MODE == "still":
    sc.cycles.samples = int(ARGS[3]) if len(ARGS) > 3 else 32
    t = float(ARGS[2]); pose(t); place(t); r.filepath = ARGS[1]; bpy.ops.render.render(write_still=True)
else:
    out = ARGS[1]; os.makedirs(out, exist_ok=True); n = int(ARGS[2]) if len(ARGS) > 2 else 150
    sc.cycles.samples = int(ARGS[3]) if len(ARGS) > 3 else 24
    for i in range(1, n + 1):
        png = os.path.join(out, f"f_{i:04d}.png")
        if os.path.exists(png): continue
        t = (i - 1) / 30.0; pose(t); place(t); r.filepath = png; bpy.ops.render.render(write_still=True); print("FRAME", i, flush=True)
print("DONE"); sys.stdout.flush(); os._exit(0)
