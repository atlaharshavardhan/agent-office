"""Procedural hoodie stick-guy v2 (white ball head, curly black hair, navy hoodie).

Run:  <venv>/bin/python build_hoodie_guy.py [preview.png] [samples]
Writes hoodie_guy.blend and hoodie_guy.glb next to this script.
Built facing -Y in a local frame, parented to the empty 'HoodieGuy'.
Limbs, torso and hood are smooth bezier tubes; the hair is a metaball clump.
"""
import bpy, math, sys, os, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PNG = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "hoodie_guy_preview.png")
SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 96
HOOD_PINCHED = True          # hood stretched up to a pinch point, as in the reference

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
    "head":  mat("Head", (0.86, 0.86, 0.86), 0.5, 0.1),
    "navy":  mat("Navy", (0.004, 0.007, 0.022), 0.6, 0.0, 0.25),
    "hair":  mat("Hair", (0.003, 0.003, 0.005), 0.42, 0.25),
    "black": mat("Black", (0.003, 0.003, 0.005), 0.45, 0.2),
    "white": mat("White", (0.88, 0.88, 0.88), 0.5, 0.1),
    "mouth": mat("Mouth", (0.25, 0.03, 0.03), 0.5, 0.0),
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

def tube(pts, radii, m, name="Tube"):
    """Smooth bendy tube through pts with a radius at each point."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 1.0
    cu.bevel_resolution = 8
    cu.resolution_u = 16
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for bp, p, r in zip(sp.bezier_points, pts, radii):
        bp.co = Vector(p)
        bp.radius = r
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = bpy.data.objects.new(name, cu)
    scene.collection.objects.link(o)
    cu.materials.append(M[m])
    o.parent = ROOT
    return o

def torus(loc, R, r, m, direction=(0, 0, 1), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(location=loc, major_radius=R, minor_radius=r, major_segments=48, minor_segments=12)
    o = bpy.context.object
    o.scale = scale
    align(o, direction)
    return finish(o, m, 1)

def obox(center, half, fwd, up, m, bevel=0.6, sub=2):
    """Rounded box with local +Y along fwd and +Z along up."""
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

# ---------------------------------------------------------------- key points (leaning forward, dangling mid-run)
HEM = Vector((0, 0.22, 1.42))
MID = Vector((0, 0.02, 1.8))
NECK = Vector((0, -0.2, 2.12))
HEAD = Vector((0, -0.42, 2.58))
HR = 0.5
YAW = math.radians(-24)                      # head turned a little toward the camera
RH = Matrix.Rotation(YAW, 3, "Z")
def hp(x, y, z):
    return HEAD + RH @ Vector((x, y, z))

# ---------------------------------------------------------------- head + face
sphere(HEAD, HR, "head", sub=2, seg=32)
for sx in (-1, 1):
    sphere(hp(sx * 0.115 + 0.03, -0.475, 0.02), (0.036, 0.02, 0.062), "black", rot=(0.1, 0, YAW))
    tube([hp(sx * 0.05 + 0.03, -0.485, 0.17 + 0.01 * sx), hp(sx * 0.12 + 0.03, -0.475, 0.19), hp(sx * 0.19 + 0.03, -0.45, 0.165)],
         [0.011, 0.012, 0.008], "black")                                          # short raised eyebrows
sphere(hp(0.05, -0.465, -0.19), (0.058, 0.03, 0.075), "black", rot=(0, 0, YAW))    # open "o" mouth
sphere(hp(0.05, -0.483, -0.215), (0.036, 0.014, 0.034), "mouth", rot=(0, 0, YAW))  # tongue

# curly hair: metaballs merge into one soft lumpy mass
mb = bpy.data.metaballs.new("HairMB")
mb.resolution = 0.025
mb.render_resolution = 0.025
mb.threshold = 0.6
hair = bpy.data.objects.new("Hair", mb)
scene.collection.objects.link(hair)
random.seed(11)
top = (RH @ Vector((0, 0.3, 1))).normalized()
placed = []
tries = 0
while len(placed) < 95 and tries < 20000:
    tries += 1
    v = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
    front = (RH.inverted() @ v)
    if v.dot(top) < 0.36 or (front.y < -0.55 and front.z < 0.72):
        continue
    if any((v - q).length < 0.2 for q in placed):
        continue
    placed.append(v)
for v in placed:
    e = mb.elements.new()
    e.co = HEAD + v * (HR + random.uniform(0.03, 0.09))
    e.radius = random.uniform(0.19, 0.235)
for x, z in ((-0.27, 0.42), (-0.1, 0.47), (0.09, 0.47), (0.27, 0.42), (-0.4, 0.3), (0.4, 0.3), (-0.18, 0.5), (0.18, 0.5)):   # fringe curls
    e = mb.elements.new()
    e.co = hp(x, -0.3, z)
    e.radius = 0.22
bpy.context.view_layer.objects.active = hair
hair.select_set(True)
bpy.ops.object.convert(target="MESH")
hair = bpy.context.object
finish(hair, "hair", sub=1)

# ---------------------------------------------------------------- hoodie body (baggy, leaning forward)
up_t = (NECK - HEM).normalized()
tube([HEM - up_t * 0.16, HEM, MID, NECK - up_t * 0.08, NECK + up_t * 0.1],
     [0.1, 0.27, 0.31, 0.25, 0.13], "navy", "Torso")
torus(HEM + up_t * 0.02, 0.262, 0.04, "navy", up_t)                                # hem band
torus(NECK + up_t * 0.02, 0.17, 0.07, "navy", (0, -0.25, 1), scale=(1.1, 1.05, 1)) # hood collar
if HOOD_PINCHED:
    PINCH = Vector((-0.04, 0.72, 2.92))
    tube([NECK + Vector((0, 0.02, -0.12)), NECK + Vector((0, 0.24, 0.12)), Vector((-0.02, 0.5, 2.55)), PINCH],
         [0.25, 0.24, 0.15, 0.05], "navy", "Hood")
else:
    sphere(NECK + Vector((0, 0.27, -0.08)), (0.27, 0.17, 0.26), "navy", rot=(0.35, 0, 0), sub=2)
for sx in (-1, 1):                                                                 # drawstrings hang straight down
    a = NECK + Vector((sx * 0.085, -0.19, -0.03))
    b = a + Vector((sx * 0.02, -0.04, -0.36 - 0.05 * (sx < 0)))
    tube([a, (a + b) / 2 + Vector((0, -0.02, 0)), b], [0.013] * 3, "white", "String")
    sphere(b, (0.019, 0.019, 0.034), "white")

# ---------------------------------------------------------------- arms + mitten fists
SHZ = NECK + Vector((0, 0.03, -0.12))
arms = [
    # far arm reaching forward
    dict(pts=[SHZ + Vector((0.2, 0, 0)), (0.36, -0.42, 1.9), (0.4, -0.84, 1.88), (0.36, -1.22, 1.98)]),
    # near arm bent, fist in front of the waist
    dict(pts=[SHZ + Vector((-0.2, 0, 0)), (-0.4, 0.14, 1.72), (-0.42, 0.02, 1.48), (-0.3, -0.26, 1.42)]),
]
for A in arms:
    pts = [Vector(p) for p in A["pts"]]
    tube(pts, [0.085, 0.07, 0.06, 0.058], "navy", "Arm")
    d = (pts[-1] - pts[-2]).normalized()
    torus(pts[-1], 0.06, 0.02, "navy", d)
    fist = sphere(pts[-1] + d * 0.14, (0.125, 0.14, 0.15), "white", sub=2)
    align(fist, d)
    side = d.cross(Vector((0, 0, 1))).normalized()
    sphere(pts[-1] + d * 0.12 + Vector((0, 0, 0.11)) - side * 0.03, (0.055, 0.06, 0.075), "white")   # thumb

# ---------------------------------------------------------------- long thin legs + sneakers
HIPC = HEM - up_t * 0.1
legs = [
    # far leg kicked forward, toe up
    dict(pts=[HIPC + Vector((0.11, 0, 0)), (0.13, -0.3, 1.12), (0.13, -0.66, 0.86), (0.13, -1.0, 0.5)],
         fwd=(0, -1, 0.45), up=(0, 0.45, 1)),
    # near leg trailing down and back, toe pointing down
    dict(pts=[HIPC + Vector((-0.11, 0, 0)), (-0.13, 0.26, 0.98), (-0.13, 0.42, 0.52), (-0.13, 0.66, 0.06)],
         fwd=(0, 0.3, -1), up=(0, -1, -0.3)),
]
for L in legs:
    pts = [Vector(p) for p in L["pts"]]
    tube(pts, [0.09, 0.072, 0.064, 0.058], "navy", "Leg")
    fwd, up = Vector(L["fwd"]).normalized(), Vector(L["up"]).normalized()
    c = pts[-1] + fwd * 0.16 - up * 0.1
    obox(c, (0.15, 0.31, 0.125), fwd, up, "black", 0.85, 2)                         # upper
    obox(c - up * 0.12 + fwd * 0.01, (0.165, 0.335, 0.06), fwd, up, "white", 0.95, 2)   # chunky white sole
    torus(pts[-1] - up * 0.0, 0.07, 0.03, "black", up)                              # ankle collar

# ---------------------------------------------------------------- place the figure
ROOT.rotation_euler = (math.radians(4), math.radians(-6), math.radians(52))
ROOT.location = (-0.1, 0, -1.6)

# ---------------------------------------------------------------- world, lights, camera
world = bpy.data.worlds.new("World"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)

def light(name, loc, energy, color, size=1.5, target=(0, 0, 0.1)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.color, ld.size = energy, color, size
    o = bpy.data.objects.new(name, ld); scene.collection.objects.link(o)
    o.location = loc
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y")

light("Key", (-1.5, -5.0, 3.5), 520, (1.0, 0.96, 0.92), 3.5)
light("Fill", (3.5, -3.5, -0.5), 60, (0.7, 0.82, 1.0), 3)
light("RimL", (-3.4, 2.6, 1.0), 1700, (0.12, 0.42, 1.0), 1.2)
light("RimR", (3.4, 2.6, 0.2), 1700, (0.12, 0.42, 1.0), 1.2)
light("RimLow", (0.0, 2.5, -3.2), 1100, (0.12, 0.42, 1.0), 1.5)
light("RimTop", (0.0, 2.8, 4.2), 700, (0.15, 0.45, 1.0), 1.5)

cam_d = bpy.data.cameras.new("Cam"); cam_d.lens = 52
cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam)
cam.location = (0.2, -9.0, 0.8)
cam.rotation_mode = "QUATERNION"
cam.rotation_quaternion = (Vector((0.0, 0, 0.0)) - cam.location).to_track_quat("-Z", "Y")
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

# soft bloom so the blue rim light glows like the reference
scene.use_nodes = True
nt = scene.node_tree
rl = nt.nodes["Render Layers"]; comp = nt.nodes["Composite"]
gl = nt.nodes.new("CompositorNodeGlare")
gl.glare_type = "FOG_GLOW"; gl.threshold = 0.9; gl.size = 6; gl.mix = -0.75
nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
nt.links.new(gl.outputs["Image"], comp.inputs["Image"])

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "hoodie_guy.blend"))
bpy.ops.render.render(write_still=True)
try:
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "hoodie_guy.glb"), export_apply=True,
                              export_lights=False, export_cameras=False)
except Exception as e:
    print("GLB export failed:", e)
print("DONE", OUT_PNG)
