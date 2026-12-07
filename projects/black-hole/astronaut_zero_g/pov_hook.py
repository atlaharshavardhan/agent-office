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

def smooth(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)

DUR = E_("PV_DUR", 5.0)
def travel(t):
    """Forward progress 0..1: weightless drift for the first second, then accelerating all the way in."""
    x = min(max(t / DUR, 0.0), 1.0); return 0.18 * x + 0.82 * x ** 2.2
def accel(t):
    """How hard the fall is pulling (0..1): begins at 1 s, surges again from 3 s."""
    return 0.4 * smooth(1.0, 2.0, t) + 0.6 * smooth(3.0, 4.5, t)

def pose(t):
    w = lambda f, p, a: a * math.sin(t * f + p)                      # slow drift; every joint has its own rhythm
    A = accel(t); live = 0.55 + 0.75 * smooth(1.5, 3.0, t)           # limbs loosen as the fall builds
    TH, KN = E_("PV_THIGH", -72) - 9 * A, E_("PV_KNEE", 26)
    rot("LeftUpLeg", rx=TH + live * w(0.83, 0.0, 6), rz=E_("PV_SPREAD", 7) + 3 * A + w(0.47, 1.0, 3))
    rot("LeftLeg", rx=KN + 6 * A + live * (w(1.31, 2.0, 11) + w(0.53, 0.4, 5)))
    rot("RightUpLeg", rx=TH - 9 + live * w(0.61, 2.5, 6), rz=-E_("PV_SPREAD", 7) - 3 * A + w(0.58, 3.0, 3))
    rot("RightLeg", rx=KN + 14 - 4 * A + live * (w(0.97, 4.3, 11) + w(0.71, 1.9, 5)))
    rot("LeftFoot", rx=live * w(1.17, 0.5, 10), rz=live * w(0.74, 1.5, 8) + 5 * A)
    rot("RightFoot", rx=live * w(0.93, 3.0, 10), rz=live * w(0.86, 0.2, 8) - 4 * A)
    AX, AZ, FX, FZ = E_("PV_AX", -24), E_("PV_AZ", -40), E_("PV_FX", 0), E_("PV_FZ", -34)
    out = 4 * A                                                      # arms are pushed a little wider as you speed up
    L = lambda k, d: E_(k + "L", d); R_ = lambda k, d: E_(k + "R", d)   # optional per-side overrides, e.g. PV_AZL / PV_AZR
    rot("LeftArm", rx=L("PV_AX", AX) + 5 * A + w(0.57, 1.0, 5), rz=L("PV_AZ", AZ) + out + w(0.41, 2.0, 3)); rot("LeftForeArm", rx=L("PV_FX", FX) + w(0.89, 0.3, 7), rz=L("PV_FZ", FZ) + 0.5 * out + w(0.66, 1.4, 4))
    rot("RightArm", rx=R_("PV_AX", AX - 6) + 7 * A + w(0.49, 3.0, 5), rz=-R_("PV_AZ", AZ) - out + w(0.38, 0.7, 3)); rot("RightForeArm", rx=R_("PV_FX", FX + 6) + w(0.77, 2.2, 7), rz=-R_("PV_FZ", FZ) - 0.5 * out + w(0.59, 3.1, 4))
    rot("LeftHand", rx=w(1.03, 1.2, 10), rz=w(0.69, 2.0, 8)); rot("RightHand", rx=w(0.91, 3.3, 10), rz=w(0.81, 0.9, 8))
    rot("Spine", rx=E_("PV_SPINE", -10) - 4 * A, rz=w(0.45, 0.6, 2.5) * (0.4 + A))

cd = bpy.data.cameras.new("Cam"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36; cd.lens = E_("PV_LENS", 12); cd.clip_start = E_("PV_CLIP", 0.03)
cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam); sc.camera = cam
EYE = Vector(eval(os.environ.get("PV_EYE", "(0.0, -0.30, 1.62)")))   # just in front of the visor
LOOK = Vector(eval(os.environ.get("PV_LOOK", "(0.0, -2.0, 0.55)")))
def roll(t):
    A = accel(t)
    return (0.6 + 1.6 * A) * (1.6 * math.sin(t * 0.9) + 0.9 * math.sin(t * 2.1 + 1.0)) + 0.35 * A * math.sin(t * 23)
def place(t):
    A = accel(t)
    sway = Vector((0.012 * math.sin(t * 0.7) + 0.004 * A * math.sin(t * 19), 0, 0.008 * math.sin(t * 0.9 + 1) + 0.004 * A * math.sin(t * 17 + 2)))
    cam.location = EYE + sway
    look = LOOK + Vector((0.10 * math.sin(t * 0.6 + 0.5) * (0.4 + A), 0, 0.08 * math.sin(t * 0.8) * (0.4 + A)))   # the head is not held still
    cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.rotation_euler.rotate_axis("Z", D(0.5 * roll(t)))             # the body rolls with you; the background rolls the rest

# ---- real depth: a field of dust you actually travel through. The whole field slides back past the camera along the
#      fall direction (toward the hole), so near grains streak by fast and far ones crawl: true parallax, with motion blur.
import bmesh, random
FALL = Vector((0.0, -math.cos(D(7.5)), -math.sin(D(7.5))))            # direction of the hole as seen from his eyes
TRAVEL = E_("PV_TRAVEL", 60.0)                                       # metres flown in the shot
random.seed(11); bm = bmesh.new()
side, up = Vector((1, 0, 0)), FALL.cross(Vector((1, 0, 0))).normalized()
for i in range(int(E_("PV_DUST", 4200))):
    d = random.uniform(-4.0, TRAVEL + 22.0); ang = random.uniform(0, 2 * math.pi); rr = 1.5 + 3.6 * math.sqrt(random.random())            # nothing straight ahead: the dark centre stays clear
    p = EYE + FALL * d + side * (rr * math.cos(ang)) + up * (rr * math.sin(ang))
    m_ = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.uniform(0.005, 0.012) * (1 + 1.2 * random.random() ** 5))
    bmesh.ops.translate(bm, verts=m_["verts"], vec=p)
dm = bpy.data.meshes.new("Dust"); bm.to_mesh(dm); bm.free()
dust = bpy.data.objects.new("Dust", dm); sc.collection.objects.link(dust)
dmat = bpy.data.materials.new("Dust"); dmat.use_nodes = True; dn = dmat.node_tree; dn.nodes.clear()
do_ = dn.nodes.new("ShaderNodeOutputMaterial"); de = dn.nodes.new("ShaderNodeEmission")
de.inputs["Color"].default_value = (1.0, 0.84, 0.62, 1); de.inputs["Strength"].default_value = E_("PV_DUSTGLOW", 14.0)
lp_ = dn.nodes.new("ShaderNodeLightPath"); fo_ = dn.nodes.new("ShaderNodeMapRange")           # grains only glow near you:
fo_.inputs["From Min"].default_value = 2.0; fo_.inputs["From Max"].default_value = 9.0           # far ones never read as
fo_.inputs["To Min"].default_value = E_("PV_DUSTGLOW", 14.0); fo_.inputs["To Max"].default_value = 0.0   # stars inside the hole
dn.links.new(lp_.outputs["Ray Length"], fo_.inputs["Value"]); dn.links.new(fo_.outputs["Result"], de.inputs["Strength"])
dn.links.new(de.outputs[0], do_.inputs["Surface"]); dm.materials.append(dmat)
NF = int(DUR * 30)
for f in range(0, NF + 3):                                          # keyed every frame so Cycles can blur the motion
    dust.location = -FALL * (TRAVEL * travel((f - 1) / 30.0)); dust.keyframe_insert("location", frame=f)
for fc in dust.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = E_("PV_SHUTTER", 0.3)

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
    t = float(ARGS[2]); sc.frame_set(int(round(t * 30)) + 1); pose(t); place(t); r.filepath = ARGS[1]; bpy.ops.render.render(write_still=True)
else:
    out = ARGS[1]; os.makedirs(out, exist_ok=True); n = int(ARGS[2]) if len(ARGS) > 2 else 150
    sc.cycles.samples = int(ARGS[3]) if len(ARGS) > 3 else 24
    for i in range(1, n + 1, int(E_("PV_STEP", 1))):
        png = os.path.join(out, f"f_{i:04d}.png")
        if os.path.exists(png): continue
        t = (i - 1) / 30.0; sc.frame_set(i); pose(t); place(t); r.filepath = png; bpy.ops.render.render(write_still=True); print("FRAME", i, flush=True)
print("DONE"); sys.stdout.flush(); os._exit(0)
