"""Builds the ONE reusable InvisiTech character asset: character/invisitech_guy.blend

Run:  <venv>/bin/python build_character.py
The character is built once, in a neutral standing pose facing -Y, feet on z=0, with a
full armature (FK spine/head, IK arms and legs, hood grab control, face controls).
Every scene appends the collection 'InvisiTechGuy' from this file; nothing is rebuilt per scene.
"""
import bpy, math, os, random
from mathutils import Vector, Matrix, geometry

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "character", "invisitech_guy.blend")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ------------------------------------------------------------------ materials
def mat(name, color, rough=0.45, coat=0.2, sheen=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Sheen Weight"].default_value = sheen
    return m

M = {
    "head":  mat("Guy_Head", (0.86, 0.86, 0.86), 0.5, 0.1),
    "navy":  mat("Guy_Hoodie", (0.004, 0.007, 0.022), 0.6, 0.0, 0.25),
    "pants": mat("Guy_Trousers", (0.003, 0.005, 0.016), 0.6, 0.0, 0.2),
    "hair":  mat("Guy_Hair", (0.003, 0.003, 0.005), 0.5, 0.15),
    "black": mat("Guy_Black", (0.003, 0.003, 0.005), 0.45, 0.2),
    "white": mat("Guy_White", (0.88, 0.88, 0.88), 0.5, 0.1),
    "mouth": mat("Guy_Mouth", (0.25, 0.03, 0.03), 0.5, 0.0),
}

# ------------------------------------------------------------------ modelling helpers
def setmat(o, m):
    o.data.materials.clear()
    o.data.materials.append(M[m])
    return o

def sphere(loc, scale, m, rot=(0, 0, 0), sub=1, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = scale if hasattr(scale, "__len__") else (scale,) * 3
    if sub:
        s = o.modifiers.new("Sub", "SUBSURF"); s.levels = s.render_levels = sub
    return setmat(o, m)

def align(o, direction):
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector(direction).normalized().to_track_quat("Z", "Y")

def tube(pts, radii, m, name="Tube"):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"; cu.bevel_depth = 1.0; cu.bevel_resolution = 6
    cu.resolution_u = 14; cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for bp, p, r in zip(sp.bezier_points, pts, radii):
        bp.co = Vector(p); bp.radius = r
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = bpy.data.objects.new(name, cu)
    scene.collection.objects.link(o)
    cu.materials.append(M[m])
    return o

def torus(loc, R, r, m, direction=(0, 0, 1), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(location=loc, major_radius=R, minor_radius=r, major_segments=40, minor_segments=10)
    o = bpy.context.object
    o.scale = scale
    align(o, direction)
    return setmat(o, m)

def rbox(center, half, m, bevel=0.6, sub=2):
    bpy.ops.mesh.primitive_cube_add(location=center)
    o = bpy.context.object
    o.scale = half
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bv = o.modifiers.new("Bev", "BEVEL"); bv.width = min(half) * bevel; bv.segments = 3
    s = o.modifiers.new("Sub", "SUBSURF"); s.levels = s.render_levels = sub
    return setmat(o, m)

def bake(o):
    """Apply modifiers/curve + transform -> plain mesh object at identity."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    me.transform(o.matrix_world)
    for p in me.polygons:
        p.use_smooth = True
    n = bpy.data.objects.new(o.name, me)
    scene.collection.objects.link(n)
    bpy.data.objects.remove(o, do_unlink=True)
    return n

# ------------------------------------------------------------------ skinning helpers
def rigid(o, bone):
    o = bake(o)
    o.vertex_groups.new(name=bone).add(range(len(o.data.vertices)), 1.0, "REPLACE")
    return o

def chain(o, joints, bones, blend=0.12):
    """Weight a tube to a bone chain, with a smooth blend at each joint."""
    o = bake(o)
    joints = [Vector(j) for j in joints]
    groups = {b: o.vertex_groups.new(name=b) for b in bones}
    for v in o.data.vertices:
        best = None
        for i in range(len(bones)):
            a, b = joints[i], joints[i + 1]
            L = (b - a).length
            t = max(0.0, min(1.0, (v.co - a).dot(b - a) / (L * L)))
            d = (v.co - (a + (b - a) * t)).length
            if best is None or d < best[0]:
                best = (d, i, t, L)
        _, i, t, L = best
        w = {bones[i]: 1.0}
        if i > 0 and t * L < blend:
            k = 0.5 + 0.5 * (t * L / blend)
            w = {bones[i]: k, bones[i - 1]: 1 - k}
        elif i < len(bones) - 1 and (1 - t) * L < blend:
            k = 0.5 + 0.5 * ((1 - t) * L / blend)
            w = {bones[i]: k, bones[i + 1]: 1 - k}
        for b, k in w.items():
            groups[b].add([v.index], k, "REPLACE")
    return o

PARTS = {"Head": [], "Hair": [], "Hoodie": [], "Trousers": [], "Hands": [], "Shoes": []}

# ------------------------------------------------------------------ proportions (head diameter = 1.0, ~5.3 heads tall)
HEADC = Vector((0, 0, 4.6)); HR = 0.5
J = {  # joints
    "hips": Vector((0, 0, 2.3)), "spine": Vector((0, 0, 2.9)), "chest": Vector((0, 0, 3.5)),
    "neck": Vector((0, 0, 4.05)), "head": Vector((0, 0, 4.18)), "headtop": Vector((0, 0, 5.1)),
    "hood": Vector((0, 0.32, 4.0)), "hoodtip": Vector((0, 0.5, 3.55)),
}
for s, sx in (("L", 1), ("R", -1)):
    J["sh." + s] = Vector((sx * 0.36, 0, 3.85)); J["el." + s] = Vector((sx * 0.62, 0.05, 3.0))
    J["wr." + s] = Vector((sx * 0.76, 0, 2.15))
    J["hip." + s] = Vector((sx * 0.17, 0, 2.3)); J["kn." + s] = Vector((sx * 0.19, -0.05, 1.25))
    J["an." + s] = Vector((sx * 0.21, 0, 0.26))
EYE = {s: HEADC + Vector((sx * 0.115, -0.478, 0.02)) for s, sx in (("L", 1), ("R", -1))}
BROW = {s: HEADC + Vector((sx * 0.12, -0.475, 0.19)) for s, sx in (("L", 1), ("R", -1))}
MOUTH = HEADC + Vector((0, -0.465, -0.19))

# ------------------------------------------------------------------ head, face, hair
PARTS["Head"].append(rigid(sphere(HEADC, HR, "head", sub=2, seg=32), "head"))
for s, sx in (("L", 1), ("R", -1)):
    PARTS["Head"].append(rigid(sphere(EYE[s], (0.036, 0.02, 0.062), "black", rot=(0.1, 0, 0)), "eye." + s))
    b = BROW[s]
    PARTS["Head"].append(rigid(tube([b + Vector((-sx * 0.07, -0.008, -0.01)), b + Vector((0, -0.002, 0.012)), b + Vector((sx * 0.07, 0.022, -0.012))],
                                    [0.011, 0.012, 0.008], "black", "Brow"), "brow." + s))
PARTS["Head"].append(rigid(sphere(MOUTH, (0.058, 0.03, 0.075), "black"), "mouth"))
PARTS["Head"].append(rigid(sphere(MOUTH + Vector((0, -0.018, -0.025)), (0.036, 0.014, 0.034), "mouth"), "mouth"))

random.seed(5)
top = Vector((0, 0.35, 1)).normalized()
curls, tries = [], 0
while len(curls) < 60 and tries < 20000:
    tries += 1
    v = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
    if v.dot(top) < 0.3 or (v.y < -0.5 and v.z < 0.74):
        continue
    if any((v - q).length < 0.26 for q in curls):
        continue
    curls.append(v)
hair_objs = [sphere(HEADC + v * (HR + 0.02), random.uniform(0.125, 0.16), "hair", sub=0, seg=16) for v in curls]
for x, z in ((-0.3, 0.37), (-0.11, 0.43), (0.09, 0.43), (0.29, 0.37), (-0.43, 0.24), (0.43, 0.24)):   # fringe
    hair_objs.append(sphere(HEADC + Vector((x, -0.3, z)), 0.135, "hair", sub=0, seg=16))
hair_objs = [bake(o) for o in hair_objs]
bpy.ops.object.select_all(action="DESELECT")
for o in hair_objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = hair_objs[0]
bpy.ops.object.join()
hair = bpy.context.object
hair.name = "Hair"
rm = hair.modifiers.new("Remesh", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = 0.022      # fuse curls into one mass
sm = hair.modifiers.new("Smooth", "SMOOTH"); sm.factor = 0.6; sm.iterations = 6             # soften the creases
hair = rigid(hair, "head")
setmat(hair, "hair")
PARTS["Hair"].append(hair)

# ------------------------------------------------------------------ hoodie
torso = tube([(0, 0, 1.97), (0, 0, 2.0), (0, 0, 2.06), (0, 0, 2.15), (0, 0, 2.3), (0, 0, 2.9), (0, 0, 3.5), (0, 0, 3.95), (0, 0, 4.14)],
             [0.04, 0.2, 0.31, 0.39, 0.45, 0.47, 0.43, 0.34, 0.15], "navy", "Torso")                                         # long bean body
PARTS["Hoodie"].append(chain(torso, [J["hips"], J["spine"], J["chest"], J["neck"], J["head"]], ["hips", "spine", "chest", "neck"], 0.15))
PARTS["Hoodie"].append(rigid(torus((0, 0, 4.06), 0.21, 0.075, "navy", scale=(1.1, 1.05, 1)), "chest"))    # hood collar
hood = tube([(0, 0.08, 4.02), (0, 0.32, 4.0), (0, 0.46, 3.8), (0, 0.5, 3.55)], [0.25, 0.26, 0.21, 0.08], "navy", "Hood")
PARTS["Hoodie"].append(chain(hood, [(0, 0, 4.02), J["hood"], J["hoodtip"]], ["chest", "hood"], 0.12))
for sx in (-1, 1):                                                                                        # drawstrings
    a = Vector((sx * 0.1, -0.33, 3.98)); b = a + Vector((sx * 0.02, -0.07, -0.5 - 0.06 * (sx < 0)))
    PARTS["Hoodie"].append(rigid(tube([a, (a + b) / 2 + Vector((0, -0.04, 0)), b], [0.015] * 3, "white", "String"), "chest"))
    PARTS["Hoodie"].append(rigid(sphere(b, (0.022, 0.022, 0.04), "white"), "chest"))

# ------------------------------------------------------------------ arms + mitten fists
for s, sx in (("L", 1), ("R", -1)):
    sh, el, wr = J["sh." + s], J["el." + s], J["wr." + s]
    arm_t = tube([sh, el, wr], [0.085, 0.072, 0.06], "navy", "Arm")
    PARTS["Hoodie"].append(chain(arm_t, [sh, el, wr], ["upper_arm." + s, "forearm." + s], 0.1))
    d = (wr - el).normalized()
    PARTS["Hoodie"].append(rigid(torus(wr, 0.06, 0.02, "navy", d), "hand." + s))
    fist = sphere(wr + d * 0.14, (0.125, 0.14, 0.15), "white", sub=2); align(fist, d)
    PARTS["Hands"].append(rigid(fist, "hand." + s))
    PARTS["Hands"].append(rigid(sphere(wr + d * 0.12 + Vector((0, -0.11, 0.02)), (0.055, 0.075, 0.06), "white"), "hand." + s))   # thumb

# ------------------------------------------------------------------ legs + sneakers
for s, sx in (("L", 1), ("R", -1)):
    hp_, kn, an = J["hip." + s], J["kn." + s], J["an." + s]
    leg = tube([hp_, kn, an], [0.09, 0.074, 0.062], "pants", "Leg")
    PARTS["Trousers"].append(chain(leg, [hp_, kn, an], ["thigh." + s, "shin." + s], 0.1))
    # rounded sneaker: soft black upper sitting in a thick white sole that wraps up over the toe
    x = sx * 0.22
    sole = tube([(0, 0.26, 0), (0, 0.2, 0), (0, 0.0, 0), (0, -0.4, 0), (0, -0.68, 0), (0, -0.745, 0)],
                [0.04, 0.15, 0.175, 0.175, 0.15, 0.04], "white", "ShoeSole")
    sole.location = (x, 0, 0.085); sole.scale = (1.0, 1, 0.5)
    PARTS["Shoes"].append(rigid(sole, "foot." + s))
    upper = tube([(0, 0.22, 0), (0, 0.16, 0), (0, -0.1, 0), (0, -0.42, -0.03), (0, -0.58, -0.06), (0, -0.63, -0.07)],
                 [0.04, 0.13, 0.155, 0.145, 0.11, 0.03], "black", "ShoeUpper")
    upper.location = (x, 0, 0.2); upper.scale = (1.0, 1, 0.85)
    PARTS["Shoes"].append(rigid(upper, "foot." + s))
    PARTS["Shoes"].append(rigid(sphere((x, -0.555, 0.135), (0.158, 0.17, 0.105), "white", sub=2), "foot." + s))  # toe cap
    PARTS["Shoes"].append(rigid(sphere((x, 0.1, 0.27), (0.12, 0.12, 0.12), "black"), "foot." + s))              # ankle opening
    PARTS["Shoes"].append(rigid(torus(an + Vector((0, 0.03, 0.08)), 0.08, 0.028, "black"), "foot." + s))         # ankle collar

# ------------------------------------------------------------------ armature
arm_d = bpy.data.armatures.new("GuyRig")
rig = bpy.data.objects.new("GuyRig", arm_d)
scene.collection.objects.link(rig)
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
EB = arm_d.edit_bones

def bone(name, head, tail, parent=None, deform=True, connect=False):
    b = EB.new(name)
    b.head, b.tail = Vector(head), Vector(tail)
    b.roll = 0
    b.use_deform = deform
    if parent:
        b.parent = EB[parent]; b.use_connect = connect
    return b

def ctrl(name, pos, parent, deform=False, length=0.12):
    """Control bone pointing +Y, so its local axes equal the character's axes."""
    return bone(name, pos, Vector(pos) + Vector((0, length, 0)), parent, deform)

ctrl("root", (0, 0, 0), None, length=0.4)
bone("hips", J["hips"], J["spine"], "root")
bone("spine", J["spine"], J["chest"], "hips", connect=True)
bone("chest", J["chest"], J["neck"], "spine", connect=True)
bone("neck", J["neck"], J["head"], "chest", connect=True)
bone("head", J["head"], J["headtop"], "neck", connect=True)
for s in ("L", "R"):
    ctrl("eye." + s, EYE[s], "head", True, 0.05)
    ctrl("brow." + s, BROW[s], "head", True, 0.05)
ctrl("mouth", MOUTH, "head", True, 0.05)
bone("hood", J["hood"], J["hoodtip"], "chest")
ctrl("hood_ik", J["hoodtip"], "root")
for s in ("L", "R"):
    bone("upper_arm." + s, J["sh." + s], J["el." + s], "chest")
    bone("forearm." + s, J["el." + s], J["wr." + s], "upper_arm." + s, connect=True)
    ctrl("hand_ik." + s, J["wr." + s], "root")
    d = (J["wr." + s] - J["el." + s]).normalized()
    bone("hand." + s, J["wr." + s], J["wr." + s] + d * 0.25, "hand_ik." + s)
    bone("thigh." + s, J["hip." + s], J["kn." + s], "hips")
    bone("shin." + s, J["kn." + s], J["an." + s], "thigh." + s, connect=True)
    ctrl("foot_ik." + s, J["an." + s], "root")
    bone("foot." + s, J["an." + s], J["an." + s] + Vector((0, -0.3, -0.1)), "foot_ik." + s)
bpy.ops.object.mode_set(mode="POSE")
PB = rig.pose.bones
for pb in PB:
    pb.rotation_mode = "QUATERNION"
for s in ("L", "R"):
    for lower, upper, tgt in (("forearm." + s, "upper_arm." + s, "hand_ik." + s), ("shin." + s, "thigh." + s, "foot_ik." + s)):
        c = PB[lower].constraints.new("IK")
        c.target = rig; c.subtarget = tgt; c.chain_count = 2; c.use_stretch = True
        PB[lower].ik_stretch = PB[upper].ik_stretch = 0.03
c = PB["hood"].constraints.new("STRETCH_TO")          # hood grab: raise influence to 1 and move hood_ik
c.name = "Grab"; c.target = rig; c.subtarget = "hood_ik"
c.rest_length = arm_d.bones["hood"].length; c.volume = "VOLUME_XZX"; c.bulge = 0.6
c.influence = 0.0
bpy.ops.object.mode_set(mode="OBJECT")

# ------------------------------------------------------------------ join parts, bind to rig, collect
COL = bpy.data.collections.new("InvisiTechGuy")
scene.collection.children.link(COL)
for name, objs in PARTS.items():
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = "Guy_" + name
    o.data.name = "Guy_" + name
    md = o.modifiers.new("Armature", "ARMATURE"); md.object = rig
    o.parent = rig
    scene.collection.objects.unlink(o); COL.objects.link(o)
scene.collection.objects.unlink(rig); COL.objects.link(rig)
try:
    COL.asset_mark()
except Exception:
    pass

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT, "objects:", [o.name for o in COL.objects])
