"""Procedural hoodie stick-guy (white ball head, curly black hair, navy hoodie).

Run:  <venv>/bin/python build_hoodie_guy.py [preview.png] [samples]
Writes hoodie_guy.blend and hoodie_guy.glb next to this script.
Built facing -Y in a local frame, parented to the empty 'HoodieGuy'.
"""
import bpy, math, sys, os, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PNG = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "hoodie_guy_preview.png")
SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 96
HOOD_PINCHED = False

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
ROOT = bpy.data.objects.new("HoodieGuy", None)
scene.collection.objects.link(ROOT)

# ---------------------------------------------------------------- materials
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
    "head":  mat("Head", (0.9, 0.9, 0.9), 0.4, 0.3),
    "navy":  mat("Navy", (0.006, 0.01, 0.028), 0.55, 0.0, 0.1),
    "black": mat("Black", (0.004, 0.004, 0.006), 0.5, 0.15),
    "white": mat("White", (0.9, 0.9, 0.9), 0.45, 0.2),
    "mouth": mat("Mouth", (0.12, 0.02, 0.02), 0.5, 0.0),
}

# ---------------------------------------------------------------- helpers
def finish(o, m, sub=1):
    o.data.materials.clear()
    o.data.materials.append(M[m])
    for p in o.data.polygons:
        p.use_smooth = True
    if sub:
        s = o.modifiers.new("Sub", "SUBSURF")
        s.levels = s.render_levels = sub
    o.parent = ROOT
    return o

def sphere(loc, scale, m, rot=(0, 0, 0), sub=1, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = scale if hasattr(scale, "__len__") else (scale,) * 3
    return finish(o, m, sub)

def align(o, direction):
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector(direction).normalized().to_track_quat("Z", "Y")

def limb(p1, p2, r1, r2, m, joint=True):
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=r1, radius2=r2, depth=d.length, location=(p1 + p2) / 2)
    o = bpy.context.object
    align(o, d)
    finish(o, m, 0)
    if joint:
        sphere(p1, r1, m)
        sphere(p2, r2, m)
    return o

def torus(loc, R, r, m, direction=(0, 0, 1), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(location=loc, major_radius=R, minor_radius=r, major_segments=48, minor_segments=12)
    o = bpy.context.object
    o.scale = scale
    align(o, direction)
    return finish(o, m, 1)

def obox(center, half, fwd, up, m, bevel=0.6, sub=2):
    """Rounded box with local -Y along fwd and +Z along up."""
    fwd, up = Vector(fwd).normalized(), Vector(up).normalized()
    side = fwd.cross(up).normalized()
    up = side.cross(fwd).normalized()
    bpy.ops.mesh.primitive_cube_add(location=center)
    o = bpy.context.object
    o.scale = half
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Matrix((side, fwd, up)).transposed().to_quaternion()
    bv = o.modifiers.new("Bev", "BEVEL")
    bv.width = min(half) * bevel
    bv.segments = 3
    return finish(o, m, sub)

# ---------------------------------------------------------------- key points (leaning forward, mid-run)
HIP = Vector((0, 0.06, 1.0))
CHEST = Vector((0, -0.14, 1.62))
HEAD = Vector((0, -0.26, 2.22))
HR = 0.5

# ---------------------------------------------------------------- head + face
sphere(HEAD, HR, "head", sub=2, seg=32)
for sx in (-1, 1):
    sphere(HEAD + Vector((sx * 0.15, -0.46, 0.04)), (0.05, 0.022, 0.082), "black", rot=(0.1, 0, 0))
    # worried eyebrows: inner end raised
    limb(HEAD + Vector((sx * 0.07, -0.46, 0.23)), HEAD + Vector((sx * 0.22, -0.43, 0.16)), 0.016, 0.013, "black")
sphere(HEAD + Vector((0.01, -0.475, -0.14)), (0.065, 0.03, 0.08), "black")       # open "o" mouth
sphere(HEAD + Vector((0.01, -0.495, -0.155)), (0.034, 0.012, 0.036), "mouth")

# curly hair: ball curls over the top and back of the head
random.seed(7)
top = Vector((0, 0.22, 1)).normalized()
n = 0
while n < 130:
    v = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
    if v.dot(top) < 0.42 or (v.y < -0.72 and v.z < 0.62):
        continue
    r = random.uniform(0.065, 0.095)
    sphere(HEAD + v * (HR + r * 0.35), r, "black", sub=0, seg=16)
    n += 1
for x, z in ((-0.2, 0.37), (0.0, 0.41), (0.2, 0.37), (-0.33, 0.27), (0.33, 0.27)):   # fringe curls
    sphere(HEAD + Vector((x, -0.33, z + 0.02)), 0.085, "black", sub=0, seg=16)

# ---------------------------------------------------------------- hoodie body
limb(HIP, CHEST, 0.27, 0.25, "navy")
up_t = (CHEST - HIP).normalized()
torus(HIP - up_t * 0.02, 0.255, 0.03, "navy", up_t, scale=(1, 0.95, 1))               # hem band
sphere(HIP - up_t * 0.1, (0.19, 0.17, 0.12), "navy")                                    # hips under the hem
obox(HIP + up_t * 0.2 + Vector((0, -0.25, 0)), (0.17, 0.03, 0.1), (0, -1, 0.3), up_t, "navy", 0.5)   # pocket
NECK = CHEST + up_t * 0.22
torus(NECK, 0.2, 0.075, "navy", up_t, scale=(1.1, 1, 1))                               # hood collar
# hood: resting on the back by default; set HOOD_PINCHED = True to stretch it up to a pinch point
if HOOD_PINCHED:
    PINCH = HEAD + Vector((-0.1, 1.0, 0.55))
    limb(NECK + Vector((0, 0.1, 0.0)), PINCH, 0.3, 0.035, "navy", joint=False)
    sphere(PINCH, 0.04, "navy")
else:
    sphere(NECK + Vector((0, 0.27, -0.08)), (0.27, 0.17, 0.26), "navy", rot=(0.35, 0, 0), sub=2)
# drawstrings
for sx in (-1, 1):
    a = NECK + Vector((sx * 0.1, -0.2, -0.02))
    b = a + Vector((sx * 0.03, -0.06, -0.3 - 0.06 * (sx > 0)))
    limb(a, b, 0.014, 0.014, "white", joint=False)
    sphere(b, (0.02, 0.02, 0.035), "white")

# ---------------------------------------------------------------- arms + mitten hands
SH = 0.22
arms = [
    dict(sh=CHEST + Vector((SH, 0, 0.06)), el=(0.5, -0.56, 1.6), wr=(0.6, -0.98, 1.72)),      # reaching forward
    dict(sh=CHEST + Vector((-SH, 0, 0.06)), el=(-0.5, 0.08, 1.3), wr=(-0.3, -0.3, 1.14)),      # bent, hand at belly
]
for A in arms:
    el, wr = Vector(A["el"]), Vector(A["wr"])
    limb(A["sh"], el, 0.085, 0.07, "navy")
    limb(el, wr, 0.07, 0.065, "navy")
    d = (wr - el).normalized()
    torus(wr, 0.07, 0.022, "navy", d)                                                  # cuff
    hand = sphere(wr + d * 0.13, (0.105, 0.125, 0.14), "white", sub=2)
    align(hand, d)
    side = d.cross(Vector((0, 0, 1))).normalized()
    sphere(wr + d * 0.1 + Vector((0, 0, 0.1)) + side * 0.02, (0.05, 0.05, 0.07), "white")   # thumb

# ---------------------------------------------------------------- legs + shoes
legs = [
    dict(hip=HIP + Vector((0.12, 0, -0.18)), knee=(0.14, -0.5, 0.52), ankle=(0.14, -0.86, 0.02),
         fwd=(0, -1, 0.35), up=(0, 0.35, 1)),                                           # front leg, toe up
    dict(hip=HIP + Vector((-0.12, 0, -0.18)), knee=(-0.14, 0.2, 0.36), ankle=(-0.16, 0.5, -0.2),
         fwd=(0, 0.25, -1), up=(0, -1, -0.25)),                                         # back leg, toe down
]
for L in legs:
    k, a = Vector(L["knee"]), Vector(L["ankle"])
    limb(L["hip"], k, 0.085, 0.075, "navy")
    limb(k, a, 0.075, 0.065, "navy")
    fwd, up = Vector(L["fwd"]).normalized(), Vector(L["up"]).normalized()
    c = a + fwd * 0.13 - up * 0.07
    obox(c, (0.14, 0.27, 0.11), fwd, up, "black", 0.75, 2)                             # shoe upper
    obox(c - up * 0.1, (0.15, 0.285, 0.05), fwd, up, "white", 0.9, 2)                # white sole

# ---------------------------------------------------------------- place the figure
ROOT.rotation_euler = (math.radians(6), math.radians(-10), math.radians(27))
ROOT.location = (-0.1, 0, -1.25)

# ---------------------------------------------------------------- world, lights, camera
world = bpy.data.worlds.new("World"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)

def light(name, loc, energy, color, size=1.5, target=(0, 0, 0.2)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.color, ld.size = energy, color, size
    o = bpy.data.objects.new(name, ld); scene.collection.objects.link(o)
    o.location = loc
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y")

light("Key", (-2.0, -4.5, 3.0), 700, (1.0, 0.95, 0.9), 3)
light("Fill", (3.5, -3.0, 0.0), 120, (0.8, 0.88, 1.0), 3)
light("RimL", (-3.2, 3.0, 1.5), 2600, (0.2, 0.5, 1.0))
light("RimR", (3.2, 3.0, 0.5), 2600, (0.2, 0.5, 1.0))
light("RimTop", (0.0, 3.0, 4.0), 1200, (0.25, 0.55, 1.0))

cam_d = bpy.data.cameras.new("Cam"); cam_d.lens = 60
cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam)
cam.location = (0.2, -8.6, 1.0)
cam.rotation_mode = "QUATERNION"
cam.rotation_quaternion = (Vector((0.1, 0, 0.1)) - cam.location).to_track_quat("-Z", "Y")
scene.camera = cam

r = scene.render
r.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
r.resolution_x, r.resolution_y = 1080, 1350
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Punchy"
r.filepath = OUT_PNG

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "hoodie_guy.blend"))
bpy.ops.render.render(write_still=True)
try:
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "hoodie_guy.glb"), export_apply=True,
                              export_lights=False, export_cameras=False)
except Exception as e:
    print("GLB export failed:", e)
print("DONE", OUT_PNG)
