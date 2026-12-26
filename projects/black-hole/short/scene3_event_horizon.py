"""Scene 3 (20-28 s): crossing the event horizon. Blender 4.2 / Cycles, 1080x1920, 30 fps, 240 frames.

Usage:
  python scene3_event_horizon.py still OUT.png T_SECONDS [samples]
  python scene3_event_horizon.py anim  OUT_DIR [first] [last] [samples]     (resumable PNG sequence f_0001.png ...)
  python scene3_event_horizon.py blend                                       (only saves scene3.blend at t=0)

Reuses: ../astronaut_rig/astronaut_rigged.blend (the one and only astronaut, rig + mesh),
        annulus() / gas_material() from ../blender_cinematic/build_cinematic.py (same glowing gas look).
Shots (scene time t, seconds):
  A  0.0-5.5  one continuous take from behind the astronaut; the hole grows until black fills the frame
  B  5.5-6.8  helmet close-up while the last light fades
  C  6.8-8.0  wide: astronaut as a silhouette inside, against a faint dark-blue interior glow
"""
import bpy, math, os, sys, re
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]
MODE = ARGS[0] if ARGS else "blend"
FPS, NFRAMES, DUR = 30, 240, 8.0
D2R = math.pi / 180

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ------------------------------------------------------------------ reuse gas look from the cinematic scene
src = open(os.path.join(HERE, "..", "blender_cinematic", "build_cinematic.py")).read()
code = src[src.index("def link("):src.index("def solid(")]
import bmesh
D = D2R
exec(code, globals())                       # defines link(), annulus(), gas_material()

def set_strength(mat, value):
    for n in mat.node_tree.nodes:
        if n.type == "EMISSION":
            n.inputs["Strength"].default_value = value

# ------------------------------------------------------------------ timing helpers
def smooth(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)

def interp(keys, t):
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * max(0.0, (t - t0) / (t1 - t0))
    return keys[-1][1]

def dist_to_hole(t):                        # log-space so the approach accelerates visually
    return math.exp(interp([(0, math.log(62)), (3.5, math.log(22)), (5.5, math.log(4.3)), (8, math.log(3.4))], t))

def light_level(t):                         # outside light reaching him: 1 -> almost none after the crossing
    return 1.0 - 0.96 * smooth(4.6, 6.4, t)

def interior_level(t):                      # faint interior glow fades in after the crossing
    return smooth(5.0, 6.6, t)

# ------------------------------------------------------------------ black hole (hole centre H, radius R)
R = 8.0
H = Vector((0.0, 60.0, 7.0))

# lensed star field: a point-lens mapping  beta = r - R^2/r  stretches background stars into arcs near the shadow
bpy.ops.mesh.primitive_plane_add(size=600, location=(H.x, H.y + 1.0, H.z), rotation=(90 * D2R, 0, 0))
stars = bpy.context.object; stars.name = "Lensed Stars"
m = bpy.data.materials.new("LensedStars"); m.use_nodes = True
nt = m.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
link(nt, tc.outputs["Object"], sep.inputs[0])
def math_node(op, a=None, b=None):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: link(nt, v, n.inputs[i])
    return n.outputs[0]
x, y = sep.outputs[0], sep.outputs[1]
r = math_node("SQRT", math_node("ADD", math_node("MULTIPLY", x, x), math_node("MULTIPLY", y, y)))
k = math_node("SUBTRACT", 1.0, math_node("DIVIDE", R * R, math_node("MULTIPLY", r, r)))     # beta / r
comb = nt.nodes.new("ShaderNodeCombineXYZ")
link(nt, math_node("MULTIPLY", x, k), comb.inputs[0]); link(nt, math_node("MULTIPLY", y, k), comb.inputs[1])
vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 2.2
link(nt, comb.outputs[0], vor.inputs["Vector"])
sc_ = nt.nodes.new("ShaderNodeSeparateColor"); link(nt, vor.outputs["Color"], sc_.inputs[0])
star = math_node("MULTIPLY", math_node("LESS_THAN", vor.outputs["Distance"], 0.085), math_node("POWER", sc_.outputs[0], 4.0))
tint = nt.nodes.new("ShaderNodeMixRGB")
tint.inputs[1].default_value = (0.7, 0.8, 1.0, 1); tint.inputs[2].default_value = (1.0, 0.85, 0.65, 1)
link(nt, sc_.outputs[1], tint.inputs[0])
em = nt.nodes.new("ShaderNodeEmission"); link(nt, tint.outputs[0], em.inputs["Color"])
link(nt, math_node("MULTIPLY", star, 7.0), em.inputs["Strength"])
link(nt, em.outputs[0], out.inputs["Surface"])
stars.data.materials.append(m)
STAR_MUL = [n for n in nt.nodes if n.type == "MATH" and n.operation == "MULTIPLY" and abs(n.inputs[1].default_value - 7.0) < 1e-6][0]

# event horizon shadow: a black disc whose material later shows the faint interior
bpy.ops.mesh.primitive_circle_add(vertices=256, radius=R, fill_type="NGON", location=H, rotation=(90 * D2R, 0, 0))
shadow = bpy.context.object; shadow.name = "Event Horizon"
mi = bpy.data.materials.new("Interior"); mi.use_nodes = True
nt = mi.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
link(nt, tc.outputs["Object"], sep.inputs[0])
x, y = sep.outputs[0], sep.outputs[1]
r = math_node("SQRT", math_node("ADD", math_node("MULTIPLY", x, x), math_node("MULTIPLY", y, y)))
ang = math_node("ARCTAN2", y, x)
comb = nt.nodes.new("ShaderNodeCombineXYZ")                      # radial streaks converging on the centre
link(nt, math_node("MULTIPLY", math_node("COSINE", ang), 5.0), comb.inputs[0])
link(nt, math_node("MULTIPLY", math_node("SINE", ang), 5.0), comb.inputs[1])
link(nt, math_node("MULTIPLY", r, 0.12), comb.inputs[2])
noi = nt.nodes.new("ShaderNodeTexNoise"); noi.inputs["Scale"].default_value = 1.0; noi.inputs["Detail"].default_value = 8
link(nt, comb.outputs[0], noi.inputs["Vector"])
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.42; ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
ramp.color_ramp.elements[1].position = 0.8; ramp.color_ramp.elements[1].color = (0.10, 0.16, 0.55, 1)
link(nt, noi.outputs["Fac"], ramp.inputs[0])
fall = math_node("POWER", math_node("DIVIDE", r, R), 1.6)        # darker toward the centre
mulc = nt.nodes.new("ShaderNodeMixRGB"); mulc.blend_type = "MULTIPLY"; mulc.inputs[0].default_value = 1
link(nt, ramp.outputs[0], mulc.inputs[1]); link(nt, fall, mulc.inputs[2])
base = nt.nodes.new("ShaderNodeMixRGB"); base.blend_type = "ADD"; base.inputs[0].default_value = 1
base.inputs[2].default_value = (0.012, 0.016, 0.05, 1)            # a whisper of ambient so the silhouette reads
link(nt, mulc.outputs[0], base.inputs[1])
emi = nt.nodes.new("ShaderNodeEmission"); link(nt, base.outputs[0], emi.inputs["Color"]); emi.inputs["Strength"].default_value = 0
link(nt, emi.outputs[0], out.inputs["Surface"])
shadow.data.materials.append(mi)

# photon ring, lensed halo (camera-facing) and the near half of the accretion disk (in the hole's equatorial plane)
bpy.ops.mesh.primitive_torus_add(major_radius=R * 1.012, minor_radius=0.03, major_segments=256, minor_segments=8,
                                 location=H + Vector((0, -0.05, 0)), rotation=(90 * D2R, 0, 0))
pring = bpy.context.object; pring.name = "Photon Ring"
mp = bpy.data.materials.new("Photon"); mp.use_nodes = True
mp.node_tree.nodes.clear()
po = mp.node_tree.nodes.new("ShaderNodeOutputMaterial"); pe = mp.node_tree.nodes.new("ShaderNodeEmission")
pe.inputs["Color"].default_value = (1.0, 0.9, 0.75, 1); link(mp.node_tree, pe.outputs[0], po.inputs["Surface"])
pring.data.materials.append(mp)
halo = annulus("Lensed Halo", R * 1.03, R * 1.75, 0, 360, seg=480, rings=20)
halo.location = H + Vector((0, 0.4, 0)); halo.rotation_euler = (90 * D2R, 0, 0)
m_halo = gas_material("Halo Gas", R * 1.03, R * 1.75, 1.5, 30 / R * 1.2, 3.0, 0.0)
halo.data.materials.append(m_halo)
disk = annulus("Accretion Disk", R * 1.3, R * 2.6, 180, 360, seg=480, rings=24)
disk.location = H
m_disk = gas_material("Disk Gas", R * 1.3, R * 2.6, 2.4, 34 / R * 1.2, 0.0, 0.0, vfade=(180 / 360, 360 / 360, 0.03))
disk.data.materials.append(m_disk)

# ------------------------------------------------------------------ the astronaut (same asset as every other scene)
with bpy.data.libraries.load(os.path.join(HERE, "..", "astronaut_rig", "astronaut_rigged.blend"), link=False) as (src_, dst):
    dst.objects = list(src_.objects)
for o in dst.objects:
    if o is None: continue
    if o.name.startswith("Pose") or o.type in ("LIGHT", "CAMERA"):
        bpy.data.objects.remove(o)
    else:
        scene.collection.objects.link(o)
rig = bpy.data.objects["AstroRig"]
amesh = [o for o in scene.collection.objects if o.type == "MESH" and o.parent == rig][0]
amesh.hide_render = False
dec = amesh.modifiers.new("Decimate", "DECIMATE"); dec.ratio = 0.4
bpy.context.view_layer.objects.active = amesh
bpy.ops.object.modifier_move_to_index(modifier="Decimate", index=0)
bpy.ops.object.modifier_apply(modifier="Decimate")

def rot(bone, rx=0, ry=0, rz=0):
    pb = rig.pose.bones[bone]; pb.rotation_mode = "QUATERNION"
    q = Euler((rx * D2R, ry * D2R, rz * D2R), "XYZ").to_quaternion()
    Rm = rig.data.bones[bone].matrix_local.to_quaternion()
    pb.rotation_quaternion = Rm.inverted() @ q @ Rm

def pose_astronaut(t, A):
    """Weightless drift (same motion language as scene 1), facing the hole (+Y)."""
    T = t + 20.0
    s1, s2, s3 = math.sin(T * 0.9), math.sin(T * 0.6 + 1.0), math.sin(T * 1.3 + 2.0)
    rot("thigh.R", rx=84 + 6 * s1); rot("shin.R", rx=-70 - 8 * s2)
    rot("thigh.L", rx=104 + 5 * s2); rot("shin.L", rx=-100 + 8 * s1)
    rot("upperarm.R", rx=-10 + 6 * s3, ry=-14 + 4 * s1); rot("forearm.R", rx=18 + 8 * s2)
    rot("upperarm.L", rx=-16 + 6 * s1, ry=16 + 4 * s3); rot("forearm.L", rx=10 + 8 * s3)
    rot("head", rz=5 * s2, rx=-8 + 2 * s1)                       # looking up at the hole
    rot("spine", rx=3 * s3)
    rig.rotation_euler = ((-10 + 3 * s2) * D2R, (4 * s1) * D2R, (180 + 6 * s3) * D2R)   # leaning into the fall
    rig.location = A + Vector((0.03 * s2, 0, 0.17 + 0.05 * s1))

# ------------------------------------------------------------------ lights + world + camera
def area(name, energy, color, size):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = color; ld.size = size
    o = bpy.data.objects.new(name, ld); scene.collection.objects.link(o)
    return o
key = area("Disk Bounce", 0, (1.0, 0.72, 0.42), 3.0)             # warm light from the disk, ahead and above him
rim = area("Outside Rim", 0, (1.0, 0.8, 0.6), 2.0)               # the outside universe, behind him
fill = area("Star Fill", 0, (0.6, 0.7, 1.0), 4.0)
def aim(o, loc, target):
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

w = bpy.data.worlds.new("Stars"); scene.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
wo = nt.nodes.new("ShaderNodeOutputWorld"); tc = nt.nodes.new("ShaderNodeTexCoord")
vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 420
link(nt, tc.outputs["Generated"], vor.inputs["Vector"])
sepc = nt.nodes.new("ShaderNodeSeparateColor"); link(nt, vor.outputs["Color"], sepc.inputs[0])
star = math_node("MULTIPLY", math_node("LESS_THAN", vor.outputs["Distance"], 0.055), math_node("POWER", sepc.outputs[0], 5.0))
bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Color"].default_value = (1.0, 0.9, 0.8, 1)
WORLD_MUL = nt.nodes.new("ShaderNodeMath"); WORLD_MUL.operation = "MULTIPLY"; WORLD_MUL.inputs[1].default_value = 3.0
link(nt, star, WORLD_MUL.inputs[0]); link(nt, WORLD_MUL.outputs[0], bg.inputs["Strength"]); link(nt, bg.outputs[0], wo.inputs["Surface"])

cam_d = bpy.data.cameras.new("Cam"); cam_d.sensor_fit = "VERTICAL"; cam_d.sensor_height = 36
cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam
cam_d.clip_end = 2000

# ------------------------------------------------------------------ per-frame state
def setup(t):
    Dh = dist_to_hole(t)
    A = Vector((0.0, H.y - Dh, 0.0))                             # astronaut position (feet)
    L, I = light_level(t), interior_level(t)
    pose_astronaut(t, A)
    head = A + Vector((0, 0, 1.0))
    if t < 5.5:                                                  # shot A: behind him, slowly closing in
        d = 6.0 - 3.2 * smooth(0, 5.5, t)
        cam_d.lens = 35
        cpos = A + Vector((0.45 + 0.15 * math.sin(t * 0.5), -d, 1.5))
        ctgt = cpos + Vector((-0.45, 12.0, 1.7))                 # steady 8 degree up-tilt: astronaut low in frame, hole above
    elif t < 6.8:                                                # shot B: helmet close-up, light dying
        u = (t - 5.5) / 1.3
        cam_d.lens = 65
        cpos = head + Vector((0.75 - 0.15 * u, 1.9 - 0.25 * u, 0.25))
        ctgt = head + Vector((0, 0, 0.0))
    else:                                                        # shot C: wide, silhouette inside
        u = (t - 6.8) / 1.2
        cam_d.lens = 35
        cpos = A + Vector((0.25, -6.2 - 1.6 * u, 1.3))
        ctgt = A + Vector((0, 4.0, 1.9))
    aim(cam, cpos, ctgt)
    inside = t >= 6.8                                            # shot C is entirely inside: only the interior remains
    for o in (halo, disk, pring, stars):
        o.hide_render = inside
    shadow.scale = (6, 6, 6) if inside else (1, 1, 1)
    set_strength(m_disk, 2.4 * L); set_strength(m_halo, 1.5 * L)
    pe.inputs["Strength"].default_value = 14 * L
    STAR_MUL.inputs[1].default_value = 7.0 * (0.25 + 0.75 * L)
    WORLD_MUL.inputs[1].default_value = 3.0 * (0.15 + 0.85 * L)
    emi.inputs["Strength"].default_value = (1.25 if inside else 1.0) * I
    aim(key, A + Vector((-2.2, 3.6, 4.2)), head); key.data.energy = 420 * L
    aim(rim, A + Vector((1.6, -3.0, 2.6)), head); rim.data.energy = 60 * (0.25 + 0.75 * L)
    aim(fill, cpos + Vector((1.5, -1.0, 1.0)), head); fill.data.energy = 26 * (0.3 + 0.7 * L)

r_ = scene.render
r_.engine = "CYCLES"; scene.cycles.device = "CPU"; scene.cycles.use_denoising = True
scene.cycles.transparent_max_bounces = 16
r_.resolution_x, r_.resolution_y = 1080, 1920
r_.resolution_percentage = int(os.environ.get("S3_PCT", "100"))    # e.g. S3_PCT=67 renders 720x1280 for a fast pass
r_.fps = FPS; scene.frame_start, scene.frame_end = 1, NFRAMES
scene.view_settings.view_transform = "AgX"; scene.view_settings.look = "AgX - Medium High Contrast"
scene.use_nodes = True
cn = scene.node_tree
g1 = cn.nodes.new("CompositorNodeGlare"); g1.glare_type = "FOG_GLOW"; g1.threshold = 1.0; g1.size = 9; g1.mix = -0.35
link(cn, cn.nodes["Render Layers"].outputs["Image"], g1.inputs["Image"])
link(cn, g1.outputs["Image"], cn.nodes["Composite"].inputs["Image"])

if MODE == "still":
    scene.cycles.samples = int(ARGS[3]) if len(ARGS) > 3 else 32
    setup(float(ARGS[2])); r_.filepath = ARGS[1]
    bpy.ops.render.render(write_still=True)
elif MODE == "anim":
    out_dir = ARGS[1]; os.makedirs(out_dir, exist_ok=True)
    f0 = int(ARGS[2]) if len(ARGS) > 2 else 1; f1 = int(ARGS[3]) if len(ARGS) > 3 else NFRAMES
    scene.cycles.samples = int(ARGS[4]) if len(ARGS) > 4 else 32
    for f in range(f0, f1 + 1):
        png = os.path.join(out_dir, f"f_{f:04d}.png")
        if os.path.exists(png): continue
        setup((f - 1) / FPS); r_.filepath = png
        bpy.ops.render.render(write_still=True)
        print("FRAME", f, flush=True)
else:
    setup(0.0)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "scene3.blend"))
print("DONE")
