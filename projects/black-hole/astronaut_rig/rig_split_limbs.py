"""Make the rigged astronaut able to spread his limbs: astronaut_rigged.blend -> astronaut_rigged_split.blend.

The source model was sculpted seated, with the legs touching each other and the right hand resting on the thigh,
so the surfaces are fused there. This script (1) gives every leg vertex to the leg on its own side of the gap,
(2) stops arm vertices from following leg bones and the reverse, and (3) deletes the few faces that bridge two
limbs, so that the limbs separate cleanly instead of stretching a web between them.
Run: <blender-python> rig_split_limbs.py"""
import bpy, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "astronaut_rigged.blend"))
rig = bpy.data.objects["AstroRig"]
mesh = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("Pose")][0]
me = mesh.data
n = len(me.vertices)
names = [g.name for g in mesh.vertex_groups]
W = np.zeros((len(names), n), dtype=np.float32)
for v in me.vertices:
    for g in v.groups:
        W[g.group, v.index] = g.weight
co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)   # rest (seated) pose
x, z = co[:, 0], co[:, 2]
ix = {nm: i for i, nm in enumerate(names)}
LEG = ("thigh", "shin", "foot"); ARM = ("upperarm", "forearm", "hand")
rows = lambda parts, side: [ix[f"{p}.{side}"] for p in parts]
MID = float(os.environ.get("LEG_MID", "-0.08"))                    # x of the gap between the legs

# 1. legs: each vertex follows only the leg on its side of the gap
legw = W[rows(LEG, "R") + rows(LEG, "L")].sum(axis=0)
for p in LEG:
    r, l = ix[p + ".R"], ix[p + ".L"]
    on_r = (legw > 0) & (x < MID); on_l = (legw > 0) & (x >= MID)
    W[r, on_r] += W[l, on_r]; W[l, on_r] = 0
    W[l, on_l] += W[r, on_l]; W[r, on_l] = 0
# 1b. the right hand was sculpted resting on the right thigh: surface lying on the thigh (within THIGH_R of its axis)
#     is trouser fabric, so it follows the thigh, not the hand
THIGH_R = float(os.environ.get("THIGH_R", "0.095"))
hip, knee = np.array((-0.13, -0.02, 0.33)), np.array((-0.135, -0.21, 0.31))
ab = knee - hip
tt = np.clip(((co - hip) @ ab) / (ab @ ab), 0, 1)
dth = np.linalg.norm(co - (hip + tt[:, None] * ab), axis=1)
handw = W[[ix["hand.R"], ix["forearm.R"]]].sum(axis=0)
onleg = (handw > 0) & (dth < THIGH_R) & (tt > 0.05)
W[ix["thigh.R"], onleg] += handw[onleg]
W[ix["hand.R"], onleg] = 0; W[ix["forearm.R"], onleg] = 0
print("trouser vertices taken back from the right hand:", int(onleg.sum()))

# 2. arms against legs: a vertex follows one or the other, never both
for side in ("R", "L"):
    a = W[rows(ARM[1:], side)].sum(axis=0)                          # forearm + hand
    g = W[rows(LEG, "R") + rows(LEG, "L")].sum(axis=0)
    both = (a > 0) & (g > 0)
    arm_wins = both & (a >= g); leg_wins = both & (a < g)
    for i in rows(LEG, "R") + rows(LEG, "L"):
        W[i, arm_wins] = 0
    for i in rows(ARM[1:], side):
        W[i, leg_wins] = 0
W /= np.maximum(W.sum(axis=0), 1e-9)

# 3. delete faces that bridge two different limbs
dom = W.argmax(axis=0)
cls = np.zeros(n, dtype=np.int8)                                    # 0 torso, 1 legR, 2 legL, 3 armR, 4 armL
for c, (parts, side) in enumerate(((LEG, "R"), (LEG, "L"), (ARM[1:], "R"), (ARM[1:], "L")), start=1):
    cls[np.isin(dom, rows(parts, side))] = c
import bmesh
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
kill = []
for f in bm.faces:
    cs = {int(cls[v.index]) for v in f.verts} - {0}
    if len(cs) > 1:
        kill.append(f)
print("bridging faces removed:", len(kill), "of", len(bm.faces))
keep_idx = np.ones(n, dtype=bool)
bmesh.ops.delete(bm, geom=kill, context="FACES_ONLY")
bm.to_mesh(me); bm.free()

# write the weights back
for g in list(mesh.vertex_groups):
    mesh.vertex_groups.remove(g)
for i, nm in enumerate(names):
    g = mesh.vertex_groups.new(name=nm)
    idx = np.nonzero(W[i] > 0.01)[0]; vals = W[i][idx]
    full = idx[vals > 0.995]
    if len(full):
        g.add(full.tolist(), 1.0, "REPLACE")
    for vi, wv in zip(idx[vals <= 0.995].tolist(), vals[vals <= 0.995].tolist()):
        g.add([vi], wv, "REPLACE")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "astronaut_rigged_split.blend"))
print("DONE")
