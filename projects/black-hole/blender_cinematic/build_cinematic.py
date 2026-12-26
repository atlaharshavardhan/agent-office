"""Cinematic (Interstellar-style) black hole with an astronaut silhouette. Cycles, 1080x1920.

Run:  <venv>/bin/python build_cinematic.py [out.png] [samples]
Gravitational lensing is faked the usual way: a thin glowing disk in the equatorial plane, plus
camera-facing glowing half-rings (the bent image of the far side of the disk) arching over and under
the shadow, and a thin photon ring. All glow is additive emission with fine streaky ring textures.
"""
import bpy, bmesh, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "cinematic_preview.png")
SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 64
T = float(os.environ.get("BH_T", "0"))
D = math.pi / 180

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ------------------------------------------------------------------ helpers
def link(nt, a, b):
    nt.links.new(a, b)

def annulus(name, r_in, r_out, a0=0.0, a1=360.0, seg=360, rings=10, wide=0.0):
    """Flat ring (or ring segment) in the local XY plane. UV: u = 0 inner..1 outer, v = angle/360.
    `wide` stretches only the OUTER edge sideways (inner edge stays a perfect circle)."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    grid, uvs = [], {}
    for j in range(rings + 1):
        u = j / rings
        row = []
        for i in range(seg + 1):
            a = (a0 + (a1 - a0) * i / seg) * D
            ro = r_out * (1 + wide * math.cos(a) ** 2)
            r = r_in + (ro - r_in) * u
            v = bm.verts.new((r * math.cos(a), r * math.sin(a), 0))
            uvs[v] = (u, (a0 + (a1 - a0) * i / seg) / 360.0)
            row.append(v)
        grid.append(row)
    for j in range(rings):
        for i in range(seg):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            for lp in f.loops:
                lp[uvl].uv = uvs[lp.vert]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    return o

def gas_material(name, r_in, r_out, strength, streak_scale=34.0, seed=0.0, phase=0.0, vfade=None):
    """Additive glowing gas: fine concentric streaks, white-hot inside fading to deep orange outside."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "UVMap"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    link(nt, uvn.outputs["UV"], sep.inputs[0])
    # u: normalised radius 0..1 ; v: angle 0..1 (plus rotation phase)
    class _P: pass
    mr = _P(); mr.outputs = {"Result": sep.outputs[0]}
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    rs = nt.nodes.new("ShaderNodeMath"); rs.operation = "MULTIPLY"; rs.inputs[1].default_value = streak_scale * (r_out - r_in)
    link(nt, sep.outputs[0], rs.inputs[0])
    an = nt.nodes.new("ShaderNodeMath"); an.operation = "MULTIPLY_ADD"
    an.inputs[1].default_value = 2 * math.pi * 0.6; an.inputs[2].default_value = phase * 0.6
    link(nt, sep.outputs[1], an.inputs[0])
    link(nt, rs.outputs[0], comb.inputs[0]); link(nt, an.outputs[0], comb.inputs[1])
    comb.inputs[2].default_value = seed
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 1.0
    n1.inputs["Detail"].default_value = 12; n1.inputs["Roughness"].default_value = 0.62
    link(nt, comb.outputs[0], n1.inputs["Vector"])
    st = nt.nodes.new("ShaderNodeValToRGB")                       # contrast for crisp streaks
    st.color_ramp.elements[0].position = 0.38; st.color_ramp.elements[1].position = 0.7
    link(nt, n1.outputs["Fac"], st.inputs[0])
    sm = nt.nodes.new("ShaderNodeMath"); sm.operation = "MULTIPLY_ADD"
    sm.inputs[1].default_value = 0.75; sm.inputs[2].default_value = 0.35
    link(nt, st.outputs[0], sm.inputs[0])
    # radial colour + intensity profile
    cr = nt.nodes.new("ShaderNodeValToRGB")
    els = cr.color_ramp.elements
    els[0].position = 0.0; els[0].color = (1.0, 0.95, 0.85, 1)
    els[1].position = 1.0; els[1].color = (0.0, 0.0, 0.0, 1)
    for pos, col in ((0.12, (1.0, 0.86, 0.6, 1)), (0.35, (1.0, 0.62, 0.25, 1)), (0.65, (0.6, 0.28, 0.07, 1)), (0.88, (0.18, 0.07, 0.015, 1))):
        e = els.new(pos); e.color = col
    link(nt, sep.outputs[0], cr.inputs[0])
    # soft inner edge fade so the ring does not start with a hard line
    edge = nt.nodes.new("ShaderNodeMapRange")
    edge.inputs["From Min"].default_value = 0.0; edge.inputs["From Max"].default_value = 0.06
    link(nt, sep.outputs[0], edge.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMixRGB"); mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1
    link(nt, cr.outputs[0], mul.inputs[1]); link(nt, sm.outputs[0], mul.inputs[2])
    mul2 = nt.nodes.new("ShaderNodeMixRGB"); mul2.blend_type = "MULTIPLY"; mul2.inputs[0].default_value = 1
    link(nt, mul.outputs[0], mul2.inputs[1]); link(nt, edge.outputs["Result"], mul2.inputs[2])
    col_out = mul2.outputs[0]
    if vfade:                                           # fade the ends of a ring segment smoothly
        v0, v1, w = vfade
        fa = nt.nodes.new("ShaderNodeMapRange"); fa.interpolation_type = "SMOOTHSTEP"
        fa.inputs["From Min"].default_value = v0; fa.inputs["From Max"].default_value = v0 + w
        fb = nt.nodes.new("ShaderNodeMapRange"); fb.interpolation_type = "SMOOTHSTEP"
        fb.inputs["From Min"].default_value = v1; fb.inputs["From Max"].default_value = v1 - w
        link(nt, sep.outputs[1], fa.inputs["Value"]); link(nt, sep.outputs[1], fb.inputs["Value"])
        fm = nt.nodes.new("ShaderNodeMath"); fm.operation = "MULTIPLY"
        link(nt, fa.outputs["Result"], fm.inputs[0]); link(nt, fb.outputs["Result"], fm.inputs[1])
        m3 = nt.nodes.new("ShaderNodeMixRGB"); m3.blend_type = "MULTIPLY"; m3.inputs[0].default_value = 1
        link(nt, col_out, m3.inputs[1]); link(nt, fm.outputs[0], m3.inputs[2])
        col_out = m3.outputs[0]
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = strength
    link(nt, col_out, em.inputs["Color"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    add = nt.nodes.new("ShaderNodeAddShader")
    link(nt, em.outputs[0], add.inputs[0]); link(nt, tr.outputs[0], add.inputs[1])
    link(nt, add.outputs[0], out.inputs["Surface"])
    m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    return m

def solid(name, color, rough=0.8, sheen=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Sheen Weight"].default_value = sheen
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m

# ------------------------------------------------------------------ black hole
HOLE_Z = 2.2                                         # hole sits in the upper part of the frame
spin = -T * 0.35                                     # disk rotation (radians) over time

bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=1.0, location=(0, 0, HOLE_Z))
hole = bpy.context.object; hole.name = "Event Horizon Shadow"
hole.data.materials.append(solid("Shadow", (0, 0, 0), 1.0, emit=(0, 0, 0), strength=0))
hole.active_material.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0
for p in hole.data.polygons: p.use_smooth = True

# thin equatorial disk, seen almost edge-on
disk = annulus("Accretion Disk", 1.25, 3.4, 172, 368, seg=480, rings=24)   # near half only; far half is the lensed halo
disk.location = (0, 0, HOLE_Z)
disk.data.materials.append(gas_material("Disk Gas", 1.25, 3.4, 2.6, 34, 0.0, spin, vfade=(172 / 360, 368 / 360, 0.03)))

# lensed image of the far side: big halo over the top, smaller one underneath (camera-facing)
top = annulus("Lensed Halo Top", 1.06, 2.05, -8, 188, seg=360, rings=20, wide=0.55)
top.location = (0, 0.6, HOLE_Z); top.rotation_euler = (90 * D, 0, 0)
top.data.materials.append(gas_material("Halo Top Gas", 1.06, 2.05, 2.3, 30, 3.0, spin, vfade=(-8 / 360, 188 / 360, 0.045)))
bot = annulus("Lensed Halo Bottom", 1.06, 1.62, 172, 368, seg=360, rings=16, wide=0.35)
bot.location = (0, 0.68, HOLE_Z); bot.rotation_euler = (90 * D, 0, 0)   # offset from the top halo: coplanar overlap causes artifacts
bot.data.materials.append(gas_material("Halo Bottom Gas", 1.06, 1.62, 1.5, 30, 7.0, spin, vfade=(172 / 360, 368 / 360, 0.045)))

# photon ring: razor-thin bright circle hugging the shadow
bpy.ops.mesh.primitive_torus_add(major_radius=1.035, minor_radius=0.006, major_segments=256, minor_segments=8,
                                 location=(0, -0.2, HOLE_Z), rotation=(90 * D, 0, 0))
pr = bpy.context.object; pr.name = "Photon Ring"
pr.data.materials.append(solid("Photon", (0, 0, 0), 1.0, emit=(1.0, 0.9, 0.75), strength=14))

# ------------------------------------------------------------------ astronaut (realistic proportions, silhouette)
suit = solid("Suit", (0.03, 0.026, 0.022), 0.92, sheen=0.35)
visor = solid("Visor", (0.01, 0.01, 0.012), 0.15)
astro = bpy.data.objects.new("Astronaut", None); scene.collection.objects.link(astro)

def part(obj, mat, smooth=True, sub=2):
    obj.data.materials.append(mat)
    if smooth:
        for p in obj.data.polygons: p.use_smooth = True
    if sub:
        sm = obj.modifiers.new("Sub", "SUBSURF"); sm.levels = sm.render_levels = sub
    obj.parent = astro
    return obj

def capsule(name, p1, p2, r, mat):
    import mathutils
    p1, p2 = mathutils.Vector(p1), mathutils.Vector(p2)
    d = p2 - p1
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=d.length, location=(p1 + p2) / 2)
    c = bpy.context.object; c.name = name
    c.rotation_mode = "QUATERNION"; c.rotation_quaternion = d.to_track_quat("Z", "Y")
    part(c, mat, sub=1)
    for p in (p1, p2):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r, location=p)
        part(bpy.context.object, mat, sub=0)

# local frame: astronaut faces +Y (toward the hole), we see his back. Units ~ metres.
# The suit is one metaball mass, so it reads as a smooth, puffy spacesuit in silhouette.
import mathutils
mb = bpy.data.metaballs.new("SuitMB"); mb.resolution = 0.018; mb.render_resolution = 0.018; mb.threshold = 0.6
def ball(co, r, kind="BALL", size=None, quat=None, stiff=2.0):
    e = mb.elements.new(); e.type = kind; e.co = co; e.radius = r; e.stiffness = stiff
    if size:
        e.size_x, e.size_y, e.size_z = size
    if quat:
        e.rotation = quat
    return e
def limb_mb(p1, p2, r):
    p1, p2 = mathutils.Vector(p1), mathutils.Vector(p2)
    d = p2 - p1
    q = d.to_track_quat("X", "Z")
    ball((p1 + p2) / 2, r, "CAPSULE", (d.length / 2, 0, 0), q)
def ell(co, dims):                     # ellipsoid with full dimensions `dims` (measured: 1.15 * r * size)
    ball(co, 1.0, "ELLIPSOID", tuple(d / 1.15 for d in dims))
def box(co, dims, r=0.05):              # rounded box with full dimensions `dims` (measured: 2 * size + r)
    ball(co, r, "CUBE", tuple((d - r) / 2 for d in dims), stiff=3.0)
ell((0, 0, 1.26), (0.5, 0.36, 0.66))                               # torso
ell((0, 0, 0.93), (0.42, 0.32, 0.3))                               # hips
box((0, -0.21, 1.3), (0.42, 0.17, 0.56))                           # life-support pack
ell((0, 0.0, 1.57), (0.52, 0.36, 0.16))                            # shoulder yoke / neck ring
limb_mb((0.28, 0.0, 1.47), (0.37, 0.07, 1.17), 0.14)               # upper arm R
limb_mb((0.37, 0.07, 1.17), (0.41, 0.2, 0.96), 0.125)              # forearm R
limb_mb((-0.28, 0.0, 1.47), (-0.39, 0.03, 1.18), 0.14)
limb_mb((-0.39, 0.03, 1.18), (-0.43, 0.15, 0.95), 0.125)
ell((0.42, 0.24, 0.9), (0.14, 0.17, 0.2))                          # gloves
ell((-0.44, 0.19, 0.89), (0.14, 0.17, 0.2))
limb_mb((0.11, 0.0, 0.86), (0.16, 0.2, 0.52), 0.17)                # thigh R (knee forward)
limb_mb((0.16, 0.2, 0.52), (0.14, -0.02, 0.2), 0.14)               # shin R
limb_mb((-0.11, 0.0, 0.86), (-0.17, -0.1, 0.5), 0.17)              # thigh L (trailing)
limb_mb((-0.17, -0.1, 0.5), (-0.2, -0.3, 0.17), 0.14)
ell((0.14, 0.0, 0.12), (0.16, 0.3, 0.14))                          # boots
ell((-0.2, -0.34, 0.1), (0.16, 0.3, 0.14))
mbo = bpy.data.objects.new("Suit", mb); scene.collection.objects.link(mbo)
bpy.context.view_layer.objects.active = mbo; mbo.select_set(True)
bpy.ops.object.convert(target="MESH")
suit_obj = bpy.context.object
part(suit_obj, suit, sub=0)
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=0.165, location=(0.02, 0.03, 1.76))
helm = bpy.context.object; helm.name = "Helmet"; part(helm, suit, sub=1)
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.13, location=(0.07, 0.13, 1.75))
part(bpy.context.object, visor, sub=1)
for sx in (-1, 1):                                                   # helmet side lamps
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.048, depth=0.06, location=(sx * 0.16, 0.03, 1.77), rotation=(0, 90 * D, 0))
    part(bpy.context.object, suit, sub=1)

# place him in the lower-left foreground, turned slightly toward the hole, drifting
bob = math.sin(T * 0.8) * 0.03
AP = (-0.58, -9.9 + T * 0.04, 0.3 + bob)
astro.location = AP
astro.rotation_euler = (6 * D, -4 * D + math.sin(T * 0.5) * 2 * D, -16 * D)
astro.scale = (1.15, 1.15, 1.15)

# rim light from the disk direction (warm), plus a whisper of fill so folds read faintly
def area(name, loc, target, energy, color, size):
    import mathutils
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = color; ld.size = size
    o = bpy.data.objects.new(name, ld); scene.collection.objects.link(o)
    o.location = loc
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (mathutils.Vector(target) - mathutils.Vector(loc)).to_track_quat("-Z", "Y")
    return o
tgt = (AP[0], AP[1], AP[2] + 1.2)
area("Rim Disk", (AP[0] + 1.3, AP[1] + 2.2, AP[2] + 1.3), tgt, 120, (1.0, 0.72, 0.4), 1.4)
area("Rim Left", (AP[0] - 1.2, AP[1] + 1.8, AP[2] + 1.6), tgt, 60, (1.0, 0.75, 0.45), 1.0)
area("Rim Top", (AP[0] + 0.2, AP[1] + 1.5, AP[2] + 3.0), tgt, 50, (1.0, 0.78, 0.5), 1.0)
area("Faint Fill", (AP[0], AP[1] - 5, AP[2] + 1.0), tgt, 3.5, (0.75, 0.8, 1.0), 4)

# ------------------------------------------------------------------ world: dense faint star field
w = bpy.data.worlds.new("Stars"); scene.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
wo = nt.nodes.new("ShaderNodeOutputWorld")
tc = nt.nodes.new("ShaderNodeTexCoord")
vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 420
link(nt, tc.outputs["Generated"], vor.inputs["Vector"])
thr = nt.nodes.new("ShaderNodeMath"); thr.operation = "LESS_THAN"; thr.inputs[1].default_value = 0.055
link(nt, vor.outputs["Distance"], thr.inputs[0])
sep = nt.nodes.new("ShaderNodeSeparateColor")
link(nt, vor.outputs["Color"], sep.inputs[0])
br = nt.nodes.new("ShaderNodeMath"); br.operation = "POWER"; br.inputs[1].default_value = 5
link(nt, sep.outputs[0], br.inputs[0])
mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
link(nt, thr.outputs[0], mul.inputs[0]); link(nt, br.outputs[0], mul.inputs[1])
bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Color"].default_value = (1.0, 0.88, 0.75, 1)
sc = nt.nodes.new("ShaderNodeMath"); sc.operation = "MULTIPLY"; sc.inputs[1].default_value = 3.0
link(nt, mul.outputs[0], sc.inputs[0]); link(nt, sc.outputs[0], bg.inputs["Strength"])
link(nt, bg.outputs[0], wo.inputs["Surface"])

# ------------------------------------------------------------------ camera, render, bloom
cam_d = bpy.data.cameras.new("Cam"); cam_d.lens = 40; cam_d.sensor_fit = "VERTICAL"; cam_d.sensor_height = 24
cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam)
cam.location = (0.0, -17.0, HOLE_Z + 1.1)
import mathutils
cam.rotation_mode = "QUATERNION"
cam.rotation_quaternion = (mathutils.Vector((0, 0, HOLE_Z - 2.2)) - cam.location).to_track_quat("-Z", "Y")
scene.camera = cam

r = scene.render
r.engine = "CYCLES"; scene.cycles.device = "CPU"; scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.transparent_max_bounces = 16
r.resolution_x, r.resolution_y = 1080, 1920
scene.view_settings.view_transform = "AgX"; scene.view_settings.look = "AgX - Medium High Contrast"
scene.use_nodes = True
cn = scene.node_tree
rl = cn.nodes["Render Layers"]; comp = cn.nodes["Composite"]
g1 = cn.nodes.new("CompositorNodeGlare"); g1.glare_type = "FOG_GLOW"; g1.threshold = 1.0; g1.size = 9; g1.mix = -0.35
link(cn, rl.outputs["Image"], g1.inputs["Image"])
link(cn, g1.outputs["Image"], comp.inputs["Image"])
r.filepath = OUT
if os.environ.get("BH_SAVE", "1") == "1":
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "cinematic.blend"))
bpy.ops.render.render(write_still=True)
print("DONE", OUT)
