"""Front shot of the animated astronaut drifting toward the black hole: starts wide enough to see his limbs
floating, pushes in to a helmet close-up. 1080x1920, 30 fps, 150 frames (5 s = exactly one loop of his animation).

The black hole is the ORIGINAL footage, mapped on a large glowing plane behind the camera, so the gold visor
really reflects the turning disk and the suit is really lit by it. Stars behind him drift slowly.
Usage: python helmet_shot.py still OUT.png T_SECONDS [samples]     python helmet_shot.py anim OUT_DIR [first] [last] [samples]
Env:   HS_LAYER=1 astronaut on transparency | bg space plate only; HS_PLATE_ASPECT, HS_HOLE_U/V, HS_PLATE_UP place a different plate
       PLATE=dir with p_0001.jpg .. p_0150.jpg (footage frames), HS_PCT=100 render size %, HS_GLOW=disk brightness"""
import bpy, math, os, sys
from mathutils import Vector, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]; MODE = ARGS[0]
E_ = lambda k, d: float(os.environ.get(k, d))
PLATE = os.environ.get("PLATE", "/tmp/claude-0/s/516252840724/scratchpad/hs/plate")
FPS, N = 30, 150
DUR = E_("HS_DUR", 5.0)                                            # length of the push-in, seconds
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, "astronaut_zero_gravity_float.glb"))
sc = bpy.context.scene
if "Icosphere" in bpy.data.objects:
    bpy.data.objects.remove(bpy.data.objects["Icosphere"])
arm = bpy.data.objects["Armature"]
root = bpy.data.objects.new("Root", None); sc.collection.objects.link(root); arm.parent = root   # he faces -Y

# ---- visor: the file's gold visor is quite rough, which smears reflections into a blob. Only where the material is
#      metallic (the visor), roughness is scaled down so the black hole reads in it. Colours and textures are untouched.
for mat in bpy.data.materials:
    if not mat.use_nodes: continue
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf: continue
    print("MAT", mat.name, {i.name: (i.links[0].from_node.type if i.links else round(i.default_value, 3)) for i in bsdf.inputs if i.name in ("Metallic", "Roughness")})
    rin, min_ = bsdf.inputs["Roughness"], bsdf.inputs["Metallic"]
    if rin.links and min_.links:
        nt_ = mat.node_tree; src_r, src_m = rin.links[0].from_socket, min_.links[0].from_socket
        mr = nt_.nodes.new("ShaderNodeMapRange")                     # metallic 0 -> x1.0, metallic 1 -> x VISOR
        mr.inputs["To Min"].default_value = 1.0; mr.inputs["To Max"].default_value = float(os.environ.get("HS_VISOR", "0.22"))
        mul = nt_.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
        nt_.links.new(src_m, mr.inputs["Value"]); nt_.links.new(src_r, mul.inputs[0]); nt_.links.new(mr.outputs["Result"], mul.inputs[1])
        nt_.links.new(mul.outputs[0], rin)
        if os.environ.get("HS_BLACK_VISOR") == "1":                  # visor as smooth black mirror glass: neutral tint, no bumps, near-zero roughness
            mk = nt_.nodes.new("ShaderNodeMath"); mk.operation = "GREATER_THAN"; mk.inputs[1].default_value = 0.12; nt_.links.new(src_m, mk.inputs[0])
            bc = bsdf.inputs["Base Color"]; mixc = nt_.nodes.new("ShaderNodeMixRGB"); mixc.inputs["Color2"].default_value = (0.66, 0.66, 0.66, 1)
            nt_.links.new(mk.outputs[0], mixc.inputs["Fac"]); nt_.links.new(bc.links[0].from_socket, mixc.inputs["Color1"]); nt_.links.new(mixc.outputs[0], bc)
            mixr = nt_.nodes.new("ShaderNodeMixRGB"); mixr.inputs["Color2"].default_value = (0.015, 0.015, 0.015, 1)
            nt_.links.new(mk.outputs[0], mixr.inputs["Fac"]); nt_.links.new(mul.outputs[0], mixr.inputs["Color1"]); nt_.links.new(mixr.outputs[0], rin)
            nin = bsdf.inputs["Normal"]
            if nin.links:
                geo = nt_.nodes.new("ShaderNodeNewGeometry"); mixn = nt_.nodes.new("ShaderNodeMixRGB")
                nt_.links.new(mk.outputs[0], mixn.inputs["Fac"]); nt_.links.new(nin.links[0].from_socket, mixn.inputs["Color1"])
                nt_.links.new(geo.outputs["Normal"], mixn.inputs["Color2"]); nt_.links.new(mixn.outputs[0], nin)

def smooth(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)

# ---- the black hole: original footage on an emissive plane in front of him (behind the camera)
PW = E_("HS_PLATE_W", 150.0); PD = E_("HS_PLATE_D", 42.0)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -PD, 0), rotation=(math.radians(90), 0, 0))
ASPECT = E_("HS_PLATE_ASPECT", 16 / 9); HU, HV = E_("HS_HOLE_U", 0.174), E_("HS_HOLE_V", 0.459)   # plate shape, and where the shadow centre sits in it
plate = bpy.context.object; plate.name = "Black Hole Footage"; plate.scale = (PW, PW / ASPECT, 1)
# shadow centre sits at u=0.174, v=0.459 of the footage: slide the plane so it is straight ahead of his helmet, a little above
plate.location = (-(HU - 0.5) * PW, -PD, 1.7 + E_("HS_PLATE_UP", 14.0) - (HV - 0.5) * PW / ASPECT)
m = bpy.data.materials.new("Footage"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
o_ = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); tex = nt.nodes.new("ShaderNodeTexImage")
tex.extension = "CLIP"
nt.links.new(tex.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], o_.inputs["Surface"])
em.inputs["Strength"].default_value = E_("HS_GLOW", 2.0)
# reflection gain: mirror-like rays (the visor) can see the disk brighter than the light it casts on the suit, so the
# reflection can be lifted without relighting him. REFL is driven per frame.
lpn = nt.nodes.new("ShaderNodeLightPath"); REFL = nt.nodes.new("ShaderNodeMath"); REFL.operation = "MULTIPLY"; REFL.inputs[1].default_value = 0.0
addn = nt.nodes.new("ShaderNodeMath"); addn.operation = "ADD"; addn.inputs[1].default_value = 1.0
mulc = nt.nodes.new("ShaderNodeMixRGB"); mulc.blend_type = "MULTIPLY"; mulc.inputs["Fac"].default_value = 1.0
nt.links.new(lpn.outputs["Is Glossy Ray"], REFL.inputs[0]); nt.links.new(REFL.outputs[0], addn.inputs[0])
nt.links.new(tex.outputs["Color"], mulc.inputs["Color1"]); nt.links.new(addn.outputs[0], mulc.inputs["Color2"]); nt.links.new(mulc.outputs["Color"], em.inputs["Color"])
plate.data.materials.append(m)
plate.visible_camera = False                                         # never seen directly, only as light and reflection

# ---- stars behind him
w = bpy.data.worlds.new("Stars"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
wo = nt.nodes.new("ShaderNodeOutputWorld"); tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 380
sep = nt.nodes.new("ShaderNodeSeparateColor"); lt = nt.nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = 0.07
pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 5.0
mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu2 = nt.nodes.new("ShaderNodeMath"); mu2.operation = "MULTIPLY"; mu2.inputs[1].default_value = E_("HS_STARS", 9.0)
bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Color"].default_value = (0.9, 0.93, 1.0, 1)
L = nt.links.new
L(tc.outputs["Generated"], mp.inputs["Vector"]); L(mp.outputs[0], vor.inputs["Vector"]); L(vor.outputs["Color"], sep.inputs[0])
L(vor.outputs["Distance"], lt.inputs[0]); L(sep.outputs[0], pw.inputs[0]); L(lt.outputs[0], mu.inputs[0]); L(pw.outputs[0], mu.inputs[1])
L(mu.outputs[0], mu2.inputs[0]); L(mu2.outputs[0], bg.inputs["Strength"]); L(bg.outputs[0], wo.inputs["Surface"])
STAR_MAP = mp

# ---- a faint cool rim from the stars behind him, so the silhouette separates from black space
def light(name, loc, energy, color, size, tgt):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = color; ld.size = size
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    o.visible_glossy = os.environ.get("HS_RIM_GLOSSY") == "1"        # by default they light the suit edge but never show as a patch in the visor
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
CLOSE = os.environ.get("HS_CLOSE") == "1"                          # extreme helmet close-up for the whole shot, electric-blue rim
RIMC = (0.12, 0.42, 1.0) if CLOSE else (0.55, 0.7, 1.0)
light("Rim L", (-2.5, 3.0, 2.6), E_("HS_RIM", 60), RIMC, 2.0, (0, 0, 1.5))
if CLOSE:
    light("Rim Top", (0.0, 2.2, 3.6), E_("HS_RIM", 60) * 0.8, RIMC, 1.5, (0, 0, 1.7))
    light("Rim Low", (-1.8, 1.6, 0.6), E_("HS_RIM", 60) * 0.5, RIMC, 1.5, (0, 0, 1.6))
if E_("HS_FILL", 0) > 0:                                           # soft neutral fill so the suit keeps its white under strongly coloured disk light
    light("Fill", (0.6, -3.2, 2.6), E_("HS_FILL", 0), (1.0, 0.96, 0.9), 3.0, (0, 0, 1.5))
light("Rim R", (2.8, 2.5, 1.2), E_("HS_RIM", 60) * (1.0 if CLOSE else 0.6), RIMC, 2.0, (0, 0, 1.3 + 0.3 * CLOSE))

cd = bpy.data.cameras.new("Cam"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36; cd.clip_start = 0.05
cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam); sc.camera = cam
cd.dof.use_dof = True; cd.dof.aperture_fstop = 4.0

def setup(t):
    f = (t * 24.0) % 120.0
    sc.frame_set(int(f), subframe=f - int(f))                        # his own Zero-Gravity Float animation, one full loop
    u = smooth(0.0, DUR, t)
    # he drifts toward the hole (toward the camera) with a slow roll; the camera pushes in faster than he comes
    root.location = (0.03 * math.sin(t * 0.7), -0.35 * t / DUR, 0.04 * math.sin(t * 0.5 + 1))
    root.rotation_euler = (math.radians(-6 + 2 * math.sin(t * 0.6)), math.radians(3 * math.sin(t * 0.45 + 2)), math.radians(4 * math.sin(t * 0.35)))
    bpy.context.view_layer.update()
    head = arm.matrix_world @ arm.pose.bones["Head"].head + Vector((0, 0, 0.12))
    chest = arm.matrix_world @ arm.pose.bones["Spine01"].head
    tgt = chest.lerp(head, 0.25 + 0.75 * u)
    dist = E_("HS_D0", 4.3) + (E_("HS_D1", 1.15) - E_("HS_D0", 4.3)) * u
    cd.lens = 50 + 15 * u
    cam.location = tgt + Vector((0.28 - 0.18 * u, -dist, 0.10 - 0.16 * u))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.rotation_euler.rotate_axis("Z", math.radians(-2.5 + 2.5 * u))
    if CLOSE:                                                        # low three-quarter angle, slow push and a small arc around the visor
        cd.lens = 70 + 10 * u
        cam.location = head + Vector((0.42 - 0.20 * u, -dist, -0.20 + 0.06 * u))
        cam.rotation_euler = (head + Vector((0, 0, -0.02)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.rotation_euler.rotate_axis("Z", math.radians(-5 + 3 * u))
    cd.dof.focus_distance = (head - cam.location).length
    if os.environ.get("HS_VANISH"):                                  # ending: the disk light builds until it swallows him
        v = smooth(0.25 * DUR, DUR, t)
        em.inputs["Strength"].default_value = E_("HS_GLOW", 2.0) * (1 + E_("HS_VANISH_GAIN", 26) * v ** 2.2)
        sc.view_settings.exposure = E_("HS_EXP", 0.0) + 1.6 * v ** 2
    REFL.inputs[1].default_value = E_("HS_REFL0", 0.0) + (E_("HS_REFL1", 0.0) - E_("HS_REFL0", 0.0)) * u      # extra reflection brightness grows with the push-in
    STAR_MAP.inputs["Rotation"].default_value = (0.004 * t, 0.006 * t, 0.012 * t)       # stars drift slowly
    i = min(N, int(round(t * FPS)) + 1)
    img = bpy.data.images.load(os.path.join(PLATE, f"p_{i:04d}.jpg"), check_existing=True)
    old = tex.image; tex.image = img
    if old and old != img and old.users == 0: bpy.data.images.remove(old)

r = sc.render
r.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.use_denoising = True
r.resolution_x, r.resolution_y = 1080, 1920; r.resolution_percentage = int(E_("HS_PCT", 100)); r.fps = FPS
r.film_transparent = os.environ.get("HS_LAYER") == "1"            # foreground layer: astronaut only, on transparency
if os.environ.get("HS_LAYER") == "bg":
    sc.cycles.use_denoising = False                                  # stars stay crisp points                             # background plate: the same camera, space only
    for o in list(arm.children_recursive) + [arm]: o.hide_render = True
    plate.hide_render = True
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = E_("HS_EXP", 0.0)
sc.use_nodes = True; cn = sc.node_tree
g = cn.nodes.new("CompositorNodeGlare"); g.glare_type = "FOG_GLOW"; g.threshold = 1.2; g.size = 8; g.mix = -0.6
cn.links.new(cn.nodes["Render Layers"].outputs["Image"], g.inputs["Image"]); cn.links.new(g.outputs["Image"], cn.nodes["Composite"].inputs["Image"])

if MODE == "still":
    sc.cycles.samples = int(ARGS[3]) if len(ARGS) > 3 else 48
    setup(float(ARGS[2])); r.filepath = ARGS[1]; bpy.ops.render.render(write_still=True)
else:
    out = ARGS[1]; os.makedirs(out, exist_ok=True)
    f0 = int(ARGS[2]) if len(ARGS) > 2 else 1; f1 = int(ARGS[3]) if len(ARGS) > 3 else N
    sc.cycles.samples = int(ARGS[4]) if len(ARGS) > 4 else 32
    for i in range(f0, f1 + 1, int(E_("HS_STEP", 1))):                 # HS_STEP=2 renders every second frame (interpolated afterwards)
        png = os.path.join(out, f"f_{i:04d}.png")
        if os.path.exists(png): continue
        setup((i - 1) / FPS); r.filepath = png; bpy.ops.render.render(write_still=True); print("FRAME", i, flush=True)
print("DONE"); sys.stdout.flush(); os._exit(0)
