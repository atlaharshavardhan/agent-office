"""Rig the uploaded (static, seated) astronaut and re-pose him standing.

Run:  <venv>/bin/python rig_and_stand.py [preview.png]
Input:  astronaut_squared.blend (mesh turned to face -Y, centred on the torso, feet at z=0)
Output: astronaut_rigged.blend (armature + skinned mesh, posed standing; rest pose = original seated pose)
Weights are geometric: each vertex is bound to its nearest bone segments with a soft falloff.
"""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[-1] if sys.argv[-1].endswith(".png") else os.path.join(HERE, "standing_preview.png")
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "astronaut_squared.blend"))
sc = bpy.context.scene
mesh = [o for o in bpy.data.objects if o.type == "MESH"][0]
for o in list(bpy.data.objects):
    if o.type != "MESH":
        bpy.data.objects.remove(o)

# ------------------------------------------------------------------ joints (seated pose, measured on ortho grid)
J = {
    "pelvis": (0.0, 0.02, 0.34), "spine": (0.0, 0.02, 0.45), "chest": (0.0, 0.02, 0.56),
    "neck": (0.01, 0.0, 0.63), "head": (0.02, 0.0, 0.70), "headtop": (0.02, 0.0, 1.0),
}
for s, hx, ax in (("R", -0.13, -0.18), ("L", -0.03, 0.19)):
    J["hip." + s] = (hx, -0.02, 0.33)
    J["knee." + s] = (hx - 0.005, -0.21, 0.31)
    J["ankle." + s] = (hx, -0.17, 0.14)
    J["toe." + s] = (hx, -0.33, 0.04)
    J["sh." + s] = (ax, -0.03, 0.57)
    J["el." + s] = (ax + 0.02 * (1 if s == "R" else -1) * -1, -0.09, 0.40)
    J["wr." + s] = (ax * 1.25, -0.15, 0.31)
    J["fing." + s] = (ax * 1.3, -0.22, 0.22)
# (bone name, head joint, tail joint, parent, thickness used for weighting)
BONES = [
    ("pelvis", "pelvis", "spine", None, 0.16), ("spine", "spine", "chest", "pelvis", 0.17),
    ("chest", "chest", "neck", "spine", 0.17), ("neck", "neck", "head", "chest", 0.08),
    ("head", "head", "headtop", "neck", 0.22),
]
for s in ("R", "L"):
    BONES += [
        ("thigh." + s, "hip." + s, "knee." + s, "pelvis", 0.075), ("shin." + s, "knee." + s, "ankle." + s, "thigh." + s, 0.065),
        ("foot." + s, "ankle." + s, "toe." + s, "shin." + s, 0.07),
        ("upperarm." + s, "sh." + s, "el." + s, "chest", 0.06), ("forearm." + s, "el." + s, "wr." + s, "upperarm." + s, 0.05),
        ("hand." + s, "wr." + s, "fing." + s, "forearm." + s, 0.045),
    ]

# ------------------------------------------------------------------ armature
arm = bpy.data.armatures.new("AstroRig")
rig = bpy.data.objects.new("AstroRig", arm)
sc.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for name, h, t, parent, _ in BONES:
    b = arm.edit_bones.new(name)
    b.head, b.tail = Vector(J[h]), Vector(J[t])
    if parent:
        b.parent = arm.edit_bones[parent]
bpy.ops.object.mode_set(mode="OBJECT")

# ------------------------------------------------------------------ geometric skin weights (numpy)
n = len(mesh.data.vertices)
co = np.empty(n * 3, dtype=np.float64)
mesh.data.vertices.foreach_get("co", co)
co = co.reshape(n, 3)
dist = np.empty((len(BONES), n))
for i, (name, h, t, _, thick) in enumerate(BONES):
    a, b = np.array(J[h]), np.array(J[t])
    ab = b - a
    tt = np.clip(((co - a) @ ab) / (ab @ ab), 0, 1)
    p = a + tt[:, None] * ab
    dist[i] = np.linalg.norm(co - p, axis=1) - thick          # distance to the bone's surface
# legs and arms only claim vertices on their own side/region to avoid hands sticking to knees
names = [b[0] for b in BONES]
x, y, z = co[:, 0], co[:, 1], co[:, 2]
for i, nm in enumerate(names):
    if nm.startswith(("thigh", "shin", "foot")):
        dist[i][z > 0.42] += 1.0                             # nothing above the hips
    if nm.startswith("hand"):
        dist[i][z < 0.15] += 1.0
SIG = 0.012
dmin = dist.min(axis=0)
w = np.exp(-(dist - dmin) / SIG)
w[dist - dmin > 0.05] = 0
w /= w.sum(axis=0)
groups = {nm: mesh.vertex_groups.new(name=nm) for nm in names}
for i, nm in enumerate(names):
    idx = np.nonzero(w[i] > 0.01)[0]
    vals = w[i][idx]
    g = groups[nm]
    # batch identical-ish weights: full weights in one call, the rest individually
    full = idx[vals > 0.995]
    if len(full):
        g.add(full.tolist(), 1.0, "REPLACE")
    for vi, wv in zip(idx[vals <= 0.995].tolist(), vals[vals <= 0.995].tolist()):
        g.add([vi], wv, "REPLACE")
md = mesh.modifiers.new("Armature", "ARMATURE"); md.object = rig
mesh.parent = rig

# ------------------------------------------------------------------ standing pose
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="POSE")
def rot(bone, rx=0, ry=0, rz=0):
    """Rotate a pose bone by degrees about the WORLD (character) axes."""
    pb = rig.pose.bones[bone]
    pb.rotation_mode = "QUATERNION"
    q = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_quaternion()
    R = rig.data.bones[bone].matrix_local.to_quaternion()
    pb.rotation_quaternion = R.inverted() @ q @ R
for s in ("R", "L"):
    rot("thigh." + s, rx=100)          # thigh swings from horizontal-forward to straight down
    rot("shin." + s, rx=-97)           # knee straightens so the shin stays vertical
    rot("forearm." + s, rx=30)         # relaxed arms, hands a little lower
bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.view_layer.update()
# lift so the shoes rest on the ground
dg = bpy.context.evaluated_depsgraph_get()
ev = mesh.evaluated_get(dg)
zmin = min((mesh.matrix_world @ v.co).z for v in ev.data.vertices)
rig.location.z -= zmin
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "astronaut_rigged.blend"))

# ------------------------------------------------------------------ preview turnaround (front, 3/4, side, back)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 24; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1600, 800
sc.view_settings.view_transform = "Standard"
w_ = bpy.data.worlds.new("W"); sc.world = w_; w_.use_nodes = True
w_.node_tree.nodes["Background"].inputs[0].default_value = (0.2, 0.2, 0.22, 1)
for nm, loc, e in (("Key", (-2, -3, 2.5), 400), ("Fill", (2.5, -2, 1.2), 150), ("Back", (0, 3, 2), 200)):
    ld = bpy.data.lights.new(nm, "AREA"); ld.energy = e; ld.size = 3
    o = bpy.data.objects.new(nm, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0.6)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
# duplicate posed character (linked copies of the evaluated mesh) at 4 angles
base = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
me_posed = bpy.data.meshes.new_from_object(base, preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get())
me_posed.transform(mesh.matrix_world)
mesh.hide_render = True
for i, ang in enumerate((0, 35, 90, 180)):
    o = bpy.data.objects.new(f"Pose{i}", me_posed); sc.collection.objects.link(o)
    o.rotation_euler = (0, 0, math.radians(ang)); o.location = (i * 0.85 - 1.275, 0, 0)
cd = bpy.data.cameras.new("C"); cd.lens = 50
cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam)
cam.location = (0, -5.2, 0.62)
cam.rotation_euler = (math.radians(90), 0, 0)
sc.camera = cam
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("DONE", OUT, "zlift", round(-zmin, 3))
