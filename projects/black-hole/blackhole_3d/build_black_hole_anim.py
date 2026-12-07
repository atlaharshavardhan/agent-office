"""Animated journey toward the black hole (Blender, Cycles + OSL). 1080x1920, 30 fps.

Everything moves for real: the disk pattern is advanced inside the lensing shader (so the lensed arcs and the photon
ring move with it), the camera flies in along an arc, stars sit on shells at three distances (parallax), and a field
of dust grains drifts toward the hole past the camera.
Usage: python build_black_hole_anim.py still OUT.png T_SECONDS [samples]
       python build_black_hole_anim.py anim OUT_DIR [first] [last] [samples]      (resumable f_0001.png ...)
       python build_black_hole_anim.py blend                                      (saves black_hole_anim.blend with keyframes)
Env:   BHA_DUR=12, BHA_PCT=100"""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]; MODE = ARGS[0] if ARGS else "blend"
E_ = lambda k, d: float(os.environ.get(k, d))
DUR, FPS = E_("BHA_DUR", 12.0), 30
NF = int(DUR * FPS)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.shading_system = True
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, NF

VOL = 70.0
bpy.ops.mesh.primitive_uv_sphere_add(radius=VOL, segments=96, ring_count=48, location=(0, 0, 0))
lens = bpy.context.object; lens.name = "Lens Volume"
m = bpy.data.materials.new("Black Hole Lensing"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); scr = nt.nodes.new("ShaderNodeScript")
scr.mode = "EXTERNAL"; scr.filepath = os.path.join(HERE, "black_hole_lensing_anim.osl")
scr.inputs["Volume"].default_value = VOL; scr.inputs["OrbitSpeed"].default_value = E_("BHA_ORBIT", 0.9)
nt.links.new(scr.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs["Surface"]); lens.data.materials.append(m)
TIME = scr.inputs["Time"]

w = bpy.data.worlds.new("Space"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
cd = bpy.data.cameras.new("Cam"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36; cd.lens = 52; cd.clip_start = 0.01; cd.clip_end = 2000
cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam); sc.camera = cam

def smooth(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
def cam_state(t):
    """Wide view -> forward flight with a slight orbit -> close-up on the horizon and the bright inner plasma."""
    x = min(max(t / DUR, 0.0), 1.0)
    u = 0.5 * smooth(0.0, 1.0, x) + 0.5 * x                           # eased, but never standing still
    dist = math.exp(math.log(46.0) + (math.log(12.5) - math.log(46.0)) * u)   # constant-feeling approach
    az = math.radians(-7.0 + 17.0 * u)                               # subtle orbit around the hole
    inc = math.radians(10.5 - 4.0 * u)                               # sinks toward the disk plane
    loc = Vector((dist * math.cos(inc) * math.sin(az), -dist * math.cos(inc) * math.cos(az), dist * math.sin(inc)))
    return loc, 0.07 - 0.10 * u                                       # hole slides from upper-middle to dead centre and a touch below
def place(t):
    loc, sh = cam_state(t)
    cam.location = loc; cam.rotation_euler = (-loc).to_track_quat("-Z", "Y").to_euler(); cd.shift_y = -sh

# ---- dust: real grains that drift toward the hole while the camera flies through them
random.seed(5); bm = bmesh.new()
for i in range(int(E_("BHA_DUST", 500))):
    t_ = random.uniform(-0.5, DUR + 2.0); c, _ = cam_state(min(max(t_, 0), DUR))
    fwd = (-c).normalized(); side = fwd.cross(Vector((0, 0, 1))).normalized(); up = side.cross(fwd)
    ang = random.uniform(0, 2 * math.pi); rr = 1.6 + 3.0 * math.sqrt(random.random())      # ring around the view axis: the dark centre stays clear
    p = c + fwd * random.uniform(0.5, 9.0) + side * (rr * math.cos(ang)) + up * (rr * math.sin(ang))
    g_ = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.uniform(0.003, 0.007))
    bmesh.ops.translate(bm, verts=g_["verts"], vec=p)
dm = bpy.data.meshes.new("Dust"); bm.to_mesh(dm); bm.free()
dust = bpy.data.objects.new("Dust", dm); sc.collection.objects.link(dust)
dmat = bpy.data.materials.new("Dust"); dmat.use_nodes = True; dn = dmat.node_tree; dn.nodes.clear()
do_ = dn.nodes.new("ShaderNodeOutputMaterial"); de = dn.nodes.new("ShaderNodeEmission"); de.inputs["Color"].default_value = (1.0, 0.8, 0.55, 1)
lp = dn.nodes.new("ShaderNodeLightPath"); mr = dn.nodes.new("ShaderNodeMapRange")
mr.inputs["From Min"].default_value = 1.0; mr.inputs["From Max"].default_value = 7.0; mr.inputs["To Min"].default_value = E_("BHA_DUSTGLOW", 1.6); mr.inputs["To Max"].default_value = 0.0
tr = dn.nodes.new("ShaderNodeBsdfTransparent"); ad = dn.nodes.new("ShaderNodeAddShader")       # light is added, nothing is blocked
dn.links.new(lp.outputs["Ray Length"], mr.inputs["Value"]); dn.links.new(mr.outputs["Result"], de.inputs["Strength"])
dn.links.new(de.outputs[0], ad.inputs[0]); dn.links.new(tr.outputs[0], ad.inputs[1]); dn.links.new(ad.outputs[0], do_.inputs["Surface"])
dm.materials.append(dmat)
def drift(t):
    c, _ = cam_state(t); return (-c).normalized() * (2.5 * t / DUR)   # the grains themselves fall slowly inward

def setup(t):
    TIME.default_value = t; place(t); dust.location = drift(t)
    sc.view_settings.exposure = -0.75 * smooth(0.35 * DUR, DUR, t)   # the eye adapts as the bright plasma fills the frame

r = sc.render
r.resolution_x, r.resolution_y = 1080, 1920; r.resolution_percentage = int(E_("BHA_PCT", 100))
sc.cycles.use_denoising = False; sc.cycles.max_bounces = 0; sc.cycles.transparent_max_bounces = 8
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.use_nodes = True; cn = sc.node_tree
g = cn.nodes.new("CompositorNodeGlare"); g.glare_type = "FOG_GLOW"; g.threshold = 1.5; g.size = 8; g.mix = -0.65
cn.links.new(cn.nodes["Render Layers"].outputs["Image"], g.inputs["Image"]); cn.links.new(g.outputs["Image"], cn.nodes["Composite"].inputs["Image"])

if MODE == "still":
    sc.cycles.samples = int(ARGS[3]) if len(ARGS) > 3 else 6
    setup(float(ARGS[2])); r.filepath = ARGS[1]; bpy.ops.render.render(write_still=True)
elif MODE == "anim":
    od = ARGS[1]; os.makedirs(od, exist_ok=True)
    f0 = int(ARGS[2]) if len(ARGS) > 2 else 1; f1 = int(ARGS[3]) if len(ARGS) > 3 else NF
    sc.cycles.samples = int(ARGS[4]) if len(ARGS) > 4 else 6
    for i in range(f0, f1 + 1):
        png = os.path.join(od, f"f_{i:04d}.png")
        if os.path.exists(png): continue
        setup((i - 1) / FPS); r.filepath = png; bpy.ops.render.render(write_still=True); print("FRAME", i, flush=True)
else:
    for i in range(1, NF + 1):                                       # bake keyframes so the .blend plays back on its own
        setup((i - 1) / FPS)
        cam.keyframe_insert("location", frame=i); cam.keyframe_insert("rotation_euler", frame=i); cd.keyframe_insert("shift_y", frame=i)
        dust.keyframe_insert("location", frame=i); TIME.keyframe_insert("default_value", frame=i); sc.view_settings.keyframe_insert("exposure", frame=i)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "black_hole_anim.blend"))
print("DONE"); sys.stdout.flush(); os._exit(0)
