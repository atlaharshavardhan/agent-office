"""Animated journey toward the black hole (Blender, Cycles + OSL). 1080x1920, 30 fps.

Everything moves for real: the disk pattern is advanced inside the lensing shader (so the lensed arcs and the photon
ring move with it), the camera flies in along an arc, stars sit on shells at three distances (parallax), and a field
of dust grains drifts toward the hole past the camera.
Usage: python build_black_hole_anim.py still OUT.png T_SECONDS [samples]
       python build_black_hole_anim.py anim OUT_DIR [first] [last] [samples]      (resumable f_0001.png ...)
       python build_black_hole_anim.py blend                                      (saves black_hole_anim.blend with keyframes)
Env:   BHA_DUR=12, BHA_PCT=100; camera path BHA_D0/D1 (distance), BHA_AZ0/AZ1, BHA_INC0/INC1, BHA_SH0/SH1, BHA_EASE=cine|accel, BHA_EXPO"""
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
scr.inputs["Volume"].default_value = VOL; scr.inputs["StarRmin"].default_value = E_("BHA_STARRMIN", 11.0); scr.inputs["StarCut"].default_value = E_("BHA_STARCUT", 0.86); scr.inputs["Stars"].default_value = E_("BHA_STARS", 1.0); scr.inputs["OrbitSpeed"].default_value = E_("BHA_ORBIT", 1.15)
nt.links.new(scr.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs["Surface"]); lens.data.materials.append(m)
TIME = scr.inputs["Time"]

w = bpy.data.worlds.new("Space"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
cd = bpy.data.cameras.new("Cam"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36; cd.lens = 52; cd.clip_start = 0.01; cd.clip_end = 2000
cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam); sc.camera = cam

D0, D1, AZ0, AZ1 = E_("BHA_D0", 46.0), E_("BHA_D1", 12.5), E_("BHA_AZ0", -7.0), E_("BHA_AZ1", 10.0)
INC0, INC1, SH0, SH1 = E_("BHA_INC0", 10.5), E_("BHA_INC1", 6.5), E_("BHA_SH0", 0.07), E_("BHA_SH1", -0.03)
EASE, EXPO = os.environ.get("BHA_EASE", "cine"), E_("BHA_EXPO", -0.75)
def smooth(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
def cam_state(t):
    """Wide view -> forward flight with a slight orbit -> close-up on the horizon and the bright inner plasma."""
    x = min(max(t / DUR, 0.0), 1.0)
    u = 0.72 * (x * x * x * (x * (6 * x - 15) + 10)) + 0.28 * x       # long cinematic ease in and out, never standing still
    if EASE == "accel": u = 0.35 * x + 0.65 * x * x                   # the falling shots: speed keeps building
    dist = math.exp(math.log(D0) + (math.log(D1) - math.log(D0)) * u)   # constant-feeling approach
    az = math.radians(AZ0 + (AZ1 - AZ0) * u)                         # subtle orbit around the hole
    inc = math.radians(INC0 + (INC1 - INC0) * u)                     # sinks toward the disk plane
    loc = Vector((dist * math.cos(inc) * math.sin(az), -dist * math.cos(inc) * math.cos(az), dist * math.sin(inc)))
    return loc, SH0 + (SH1 - SH0) * u                                 # where the hole sits in the frame (fraction of height above centre)
def place(t):
    loc, sh = cam_state(t)
    e = (-loc).to_track_quat("-Z", "Y").to_euler(); cam.location = loc; cd.shift_y = -sh
    cam.rotation_euler = e; cam.rotation_euler.rotate_axis("Z", math.radians(1.3 * math.sin(0.55 * t + 0.4)))   # a slow breath of roll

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
mr.inputs["From Min"].default_value = 1.0; mr.inputs["From Max"].default_value = 9.0; mr.inputs["To Min"].default_value = E_("BHA_DUSTGLOW", 1.6); mr.inputs["To Max"].default_value = 0.0
tr = dn.nodes.new("ShaderNodeBsdfTransparent"); ad = dn.nodes.new("ShaderNodeAddShader")       # light is added, nothing is blocked
dn.links.new(lp.outputs["Ray Length"], mr.inputs["Value"])
# grains never show in front of the black shadow: their light fades out inside a cone around the direction of the hole
geo = dn.nodes.new("ShaderNodeNewGeometry"); CAMV = dn.nodes.new("ShaderNodeCombineXYZ"); HOLEV = dn.nodes.new("ShaderNodeCombineXYZ")
sub = dn.nodes.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; nrm = dn.nodes.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"
dot = dn.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; CONE = dn.nodes.new("ShaderNodeMapRange"); mul = dn.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
dn.links.new(geo.outputs["Position"], sub.inputs[0]); dn.links.new(CAMV.outputs[0], sub.inputs[1]); dn.links.new(sub.outputs["Vector"], nrm.inputs[0])
dn.links.new(nrm.outputs["Vector"], dot.inputs[0]); dn.links.new(HOLEV.outputs[0], dot.inputs[1]); dn.links.new(dot.outputs["Value"], CONE.inputs["Value"])
CONE.inputs["To Min"].default_value = 1.0; CONE.inputs["To Max"].default_value = 0.0
dn.links.new(mr.outputs["Result"], mul.inputs[0]); dn.links.new(CONE.outputs["Result"], mul.inputs[1]); dn.links.new(mul.outputs[0], de.inputs["Strength"])
dn.links.new(de.outputs[0], ad.inputs[0]); dn.links.new(tr.outputs[0], ad.inputs[1]); dn.links.new(ad.outputs[0], do_.inputs["Surface"])
dm.materials.append(dmat)
def infall(t):
    x = t / DUR; return 1.0 - 0.52 * (0.55 * x + 0.45 * x * x), 0.75 * x          # shrink toward the hole, swirl (rad)
from mathutils import Matrix
bm = bmesh.new()
for i in range(int(E_("BHA_INFALL", 700))):
    t_ = random.uniform(-0.3, DUR + 1.0); tc = min(max(t_, 0), DUR); c, _ = cam_state(tc)
    fwd = (-c).normalized(); side = fwd.cross(Vector((0, 0, 1))).normalized(); up = side.cross(fwd)
    ang = random.uniform(0, 2 * math.pi); rr = 1.3 + 3.4 * math.sqrt(random.random())
    p = c + fwd * random.uniform(1.5, 11.0) + side * (rr * math.cos(ang)) + up * (rr * math.sin(ang))
    s_, a_ = infall(tc); p = Matrix.Rotation(-a_, 3, "Z") @ p / s_                 # where it must start to be there at that moment
    g_ = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=random.uniform(0.004, 0.009) / s_)
    bmesh.ops.translate(bm, verts=g_["verts"], vec=p)
im = bpy.data.meshes.new("Infalling Dust"); bm.to_mesh(im); bm.free()
fall = bpy.data.objects.new("Infalling Dust", im); sc.collection.objects.link(fall); im.materials.append(dmat)
def drift(t):
    c, _ = cam_state(t); return (-c).normalized() * (2.5 * t / DUR)   # the grains themselves fall slowly inward

def setup(t):
    TIME.default_value = t; place(t); dust.location = drift(t)
    s_, a_ = infall(t); fall.scale = (s_, s_, s_); fall.rotation_euler = (0, 0, a_)
    c = cam.location; h = (-c).normalized(); d_ = c.length
    for k in range(3): CAMV.inputs[k].default_value = c[k]; HOLEV.inputs[k].default_value = h[k]
    CONE.inputs["From Min"].default_value = math.cos(math.atan(5.2 / d_)); CONE.inputs["From Max"].default_value = math.cos(math.atan(3.4 / d_))
    sc.view_settings.exposure = E_("BHA_EXPO0", 0.0) + EXPO * smooth(0.35 * DUR, DUR, t)   # the eye adapts as the bright plasma fills the frame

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
        dust.keyframe_insert("location", frame=i); fall.keyframe_insert("scale", frame=i); fall.keyframe_insert("rotation_euler", frame=i)
        for k in range(3): CAMV.inputs[k].keyframe_insert("default_value", frame=i); HOLEV.inputs[k].keyframe_insert("default_value", frame=i)
        CONE.inputs["From Min"].keyframe_insert("default_value", frame=i); CONE.inputs["From Max"].keyframe_insert("default_value", frame=i)
        TIME.keyframe_insert("default_value", frame=i); sc.view_settings.keyframe_insert("exposure", frame=i)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "black_hole_anim.blend"))
print("DONE"); sys.stdout.flush(); os._exit(0)
