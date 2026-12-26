"""Scene 6, spaghettification (8 s): the animated astronaut (Zero-Gravity Float, unchanged model and textures) is pulled
apart by tidal forces. Real mesh deformation: a lattice over the whole body, applied after the skeleton, stretches
every vertex toward the hole (below him) by an amount that grows with distance from the helmet, and squeezes the body
sideways as it lengthens, which is what tides do. The helmet stays whole. Rendered on transparency.

Usage: python scene6_spaghetti.py still OUT.png T_SECONDS [samples]    python scene6_spaghetti.py anim OUT_DIR [first] [last] [samples]
Env:   S6_PCT=100, S6_AMAX=7.5 (metres the boots are pulled by the end), S6_KEY=1 disk light"""
import bpy, math, os, sys
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]; MODE = ARGS[0]
E_ = lambda k, d: float(os.environ.get(k, d))
FPS, DUR = 30, 8.0; N = int(FPS * DUR)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, "astronaut_zero_gravity_float.glb"))
sc = bpy.context.scene
if "Icosphere" in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects["Icosphere"])
arm = bpy.data.objects["Armature"]
root = bpy.data.objects.new("Root", None); sc.collection.objects.link(root); arm.parent = root

def smooth(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)

# ---- tidal lattice
U, V, WN = 7, 2, 72                                                   # 7 columns across, so the arms can be treated apart from the torso
ld = bpy.data.lattices.new("Tide"); ld.points_u, ld.points_v, ld.points_w = U, V, WN
ld.interpolation_type_w = "KEY_BSPLINE"
lat = bpy.data.objects.new("Tide", ld); sc.collection.objects.link(lat)
LOC, SCL = Vector((0, 0, 0.95)), Vector((3.4 / (U - 1), 2.6, 2.9 / (WN - 1)))  # lattice points sit one unit apart: this box encloses him with arms out, z from -0.5 to 2.4
lat.location = LOC; lat.scale = SCL
REST = [Vector((LOC[k] + SCL[k] * p.co[k] for k in range(3))) for p in ld.points]
for o in bpy.data.objects:
    if o.type == "MESH":
        m = o.modifiers.new("Tide", "LATTICE"); m.object = lat
ZH, AMAX, PW, SQMIN = 1.50, E_("S6_AMAX", 7.0), 1.8, E_("S6_SQMIN", 0.62)                         # everything above the collar (ZH) is spared
def tide(t):
    # one continuous build: barely there for two seconds, then a steady pull that eases into the final pose and holds
    if t < 2.0: k = 0.04 * (t / 2.0) ** 2
    else: k = 0.04 + 0.96 * smooth(0.0, 1.0, min(1.0, (t - 2.0) / 5.3) ** 1.15)
    a = AMAX * k
    for p, q in zip(ld.points, REST):
        h = max(0.0, (ZH - q.z) / ZH)                                # 0 at the collar, 1 at the boots
        armw = smooth(0.26, 0.50, abs(q.x))                           # 0 over the torso and legs, 1 out where the arms hang
        hh = h + armw * 0.22 * smooth(0.0, 0.25, h)                   # the arms are drawn out in step with the legs, not left behind
        dz = a * hh ** PW
        stretch = 1.0 + a * PW * hh ** (PW - 1) / ZH                 # local lengthening at this height
        sq = max(SQMIN, stretch ** -0.28)                            # it narrows as it lengthens, but keeps real thickness
        w = Vector((q.x * sq, q.y * sq, q.z - dz))
        p.co_deform = Vector(((w[k] - LOC[k]) / SCL[k] for k in range(3)))
    return a

cd = bpy.data.cameras.new("Cam"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36; cd.lens = 50
cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam); sc.camera = cam
def light(name, loc, energy, color, size, tgt=(0, 0, 0.6)):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.color = color; l.size = size
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
K = E_("S6_KEY", 1.0)
light("Disk Below", (0.5, -3.0, -7.0), 3800 * K, (1.0, 0.50, 0.22), 9.0, (0, 0, -1))      # the glowing gas he is falling into
light("Disk Side", (-6.0, -2.0, -2.0), 900 * K, (1.0, 0.55, 0.25), 6.0)
light("Rim", (3.0, 4.0, 3.0), 500, (1.0, 0.70, 0.50), 4.0, (0, 0, 1.2))
light("Fill", (2.0, -6.0, 3.0), 260, (1.0, 0.95, 0.9), 5.0, (0, 0, 1.2))                  # keeps the suit readable as white

def setup(t):
    f = (t * 24.0) % 120.0; sc.frame_set(int(f), subframe=f - int(f))
    a = tide(t)
    root.rotation_euler = (math.radians(4 * math.sin(0.5 * t)), math.radians(3 * math.sin(0.4 * t + 1)), math.radians(-18 + 10 * math.sin(0.25 * t + 0.5)))
    x = t / DUR
    d = 6.2 + 3.4 * smooth(0.15, 1.0, x)                             # the camera backs off as he lengthens
    tgt = Vector((0, 0, 1.0 - 0.24 * a))
    cam.location = Vector((2.4 - 0.8 * x, -d, 1.5 - 0.10 * a))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.rotation_euler.rotate_axis("Z", math.radians(2.0 * math.sin(0.6 * t)))

r = sc.render
r.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.use_denoising = True; r.film_transparent = True
r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
r.resolution_x, r.resolution_y = 1080, 1920; r.resolution_percentage = int(E_("S6_PCT", 100)); r.fps = FPS
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.003, 0.002, 0.002, 1)
if MODE == "still":
    sc.cycles.samples = int(ARGS[3]) if len(ARGS) > 3 else 32
    setup(float(ARGS[2])); r.filepath = ARGS[1]; bpy.ops.render.render(write_still=True)
else:
    od = ARGS[1]; os.makedirs(od, exist_ok=True)
    f0 = int(ARGS[2]) if len(ARGS) > 2 else 1; f1 = int(ARGS[3]) if len(ARGS) > 3 else N
    sc.cycles.samples = int(ARGS[4]) if len(ARGS) > 4 else 24
    for i in range(f0, f1 + 1, int(E_("S6_STEP", 1))):
        png = os.path.join(od, f"f_{i:04d}.png")
        if os.path.exists(png): continue
        setup((i - 1) / FPS); r.filepath = png; bpy.ops.render.render(write_still=True); print("FRAME", i, flush=True)
print("DONE"); sys.stdout.flush(); os._exit(0)
