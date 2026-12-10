"""InvisiTech - Photonic AI - Scene 3 visual references: REAL CAT -> PIXEL CUBES -> BINARY DATA.

One procedural ginger-and-white cat, one camera direction, one light rig, three stages:
  python build_refs.py --mode cat     -> furry cat
  python build_refs.py --mode pixels  -> same cat built from small 3D cubes, partly breaking apart
  python build_refs.py --mode binary  -> landscape of cube tiles carrying glowing 3D 0s and 1s
Options: --samples 96  --pct 100  --out refs/01_cat.png  --save file.blend
Works with Blender 4.2+/5.x (blender -b -P build_refs.py -- ...) or the bpy module.
"""
import argparse, math, os, random, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("--mode", default="cat", choices=["cat", "pixels", "binary"])
ap.add_argument("--samples", type=int, default=96)
ap.add_argument("--pct", type=int, default=100)
ap.add_argument("--out", default="")
ap.add_argument("--save", default="")
args = ap.parse_args(argv)
random.seed(4)
np.random.seed(4)

FUR_COUNT = 650000
CYAN = (0.05, 0.75, 1.0)
BLUE = (0.05, 0.30, 1.0)


def lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


# ------------------------------------------------------------------ scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.resolution_x, scn.render.resolution_y = 1080, 1920
scn.render.resolution_percentage = args.pct
scn.render.engine = "CYCLES"
scn.cycles.device = "CPU"
scn.cycles.samples = args.samples
scn.cycles.use_denoising = True
scn.cycles.max_bounces = 6
scn.view_settings.view_transform = "AgX"
try:
    scn.view_settings.look = "AgX - High Contrast"
except TypeError:
    pass
scn.render.image_settings.file_format = "PNG"
world = bpy.data.worlds.new("World")
scn.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (lin(3), lin(4), lin(7), 1)   # #030407


def link(ob):
    scn.collection.objects.link(ob)
    return ob


def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def area(name, loc, target, size, color, power):
    ld = bpy.data.lights.new(name, "AREA")
    ld.size, ld.color, ld.energy = size, color, power
    ob = link(bpy.data.objects.new(name, ld))
    ob.location = loc
    look_at(ob, target)
    ob.visible_glossy = False            # no light-panel reflections in the floor
    return ob


def camera(loc, target, lens=50, fstop=None, focus=None):
    cd = bpy.data.cameras.new("Cam")
    cd.lens, cd.sensor_width, cd.sensor_fit = lens, 36, "HORIZONTAL"
    cam = link(bpy.data.objects.new("Camera", cd))
    cam.location = loc
    look_at(cam, target)
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = (Vector(focus if focus else target) - Vector(loc)).length
    scn.camera = cam
    return cam


# shared camera direction (slightly elevated three-quarter view) and light rig
CAT_TARGET = (0.05, 0.0, 1.22)
CAM_DIR = Vector((0.36, -0.86, 0.36)).normalized()


def cat_rig(dist=4.5, key=1.0):
    camera(Vector(CAT_TARGET) + CAM_DIR * dist, CAT_TARGET, lens=50, fstop=8.0)
    area("Key", (-2.6, -3.4, 4.6), CAT_TARGET, 2.2, (1.0, 0.96, 0.92), 520 * key)
    area("RimLeft", (-3.2, 2.6, 2.6), CAT_TARGET, 1.2, CYAN, 900)
    area("RimRight", (3.0, 2.8, 3.0), CAT_TARGET, 1.2, BLUE, 1100)
    area("FillBlue", (3.5, -2.5, 0.8), CAT_TARGET, 3.0, (0.2, 0.5, 1.0), 40 * key)
    area("FrontSoft", (1.5, -4.5, 2.2), CAT_TARGET, 3.0, (1.0, 0.97, 0.95), 110 * key)
    # dark glossy floor: faint reflection only
    bpy.ops.mesh.primitive_plane_add(size=60)
    fl = bpy.context.active_object
    m = bpy.data.materials.new("Floor")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.004, 0.005, 0.008, 1)
    b.inputs["Roughness"].default_value = 0.42
    fl.data.materials.append(m)


# ------------------------------------------------------------------ the cat (shared by cat + pixels)
EYES = [Vector((0.165, -0.585, 1.905)), Vector((-0.165, -0.585, 1.905))]
EYE_R = 0.078
NOSE = Vector((0.0, -0.775, 1.755))


def chain(p0, p1, r0, r1, n):
    return [(Vector(p0).lerp(Vector(p1), i / (n - 1)), r0 + (r1 - r0) * i / (n - 1)) for i in range(n)]


def cat_parts():
    P = [((0, 0.28, 0.58), (0.60, 0.66, 0.58)),      # haunches
         ((0, 0.02, 0.95), (0.50, 0.50, 0.60)),      # body
         ((0, -0.16, 1.22), (0.40, 0.38, 0.46)),     # chest
         ((0, -0.22, 1.52), (0.30, 0.28, 0.30)),     # neck
         ((0, -0.28, 1.84), (0.43, 0.38, 0.36)),     # head
         ((0.17, -0.50, 1.72), (0.16, 0.16, 0.13)),  # cheeks
         ((-0.17, -0.50, 1.72), (0.16, 0.16, 0.13)),
         ((0, -0.62, 1.71), (0.15, 0.15, 0.11)),     # muzzle
         ((0.42, -0.10, 0.16), (0.17, 0.34, 0.15)),  # hind feet
         ((-0.42, -0.10, 0.16), (0.17, 0.34, 0.15)),
         ((0.47, 0.20, 0.45), (0.22, 0.36, 0.38)),   # thighs
         ((-0.47, 0.20, 0.45), (0.22, 0.36, 0.38))]
    parts = [(Vector(c), Vector(r)) for c, r in P]
    for sx in (1, -1):
        for p, r in chain((0.19 * sx, -0.36, 1.05), (0.19 * sx, -0.47, 0.20), 0.15, 0.105, 7):   # front legs
            parts.append((p, Vector((r, r, r))))
        parts.append((Vector((0.19 * sx, -0.56, 0.10)), Vector((0.125, 0.17, 0.10))))               # front paws
        for p, r in chain((0.25 * sx, -0.20, 2.08), (0.33 * sx, -0.17, 2.36), 0.15, 0.035, 7):      # ears
            parts.append((p, Vector((r, r * 0.55, r))))
    # tail: sweeps from the back around the cat's right side to the front
    for i in range(22):
        t = i / 21
        a = math.radians(95 + 150 * t)
        rad = 0.80 + 0.06 * math.sin(t * 3)
        p = Vector((-rad * math.cos(a) * 0.95, rad * math.sin(a) * 0.95 + 0.05, 0.13 + 0.03 * math.sin(t * 6)))
        r = 0.125 - 0.05 * t
        parts.append((p, Vector((r, r, r))))
    return parts


def build_cat_mesh():
    obs = []
    for c, r in cat_parts():
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1, location=c)
        o = bpy.context.active_object
        o.scale = r
        obs.append(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    cat = bpy.context.active_object
    cat.name = "Cat"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    rm = cat.modifiers.new("Remesh", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = 0.022
    bpy.ops.object.modifier_apply(modifier="Remesh")
    sm = cat.modifiers.new("Smooth", "SMOOTH")
    sm.factor, sm.iterations = 0.8, 14
    bpy.ops.object.modifier_apply(modifier="Smooth")
    bpy.ops.object.shade_smooth()
    return cat


GINGER = Vector((0.80, 0.23, 0.02))
GINGER_D = Vector((0.42, 0.09, 0.008))
WHITE = Vector((0.86, 0.83, 0.78))


def cat_color(p):
    """Ginger tabby with white chest, muzzle, blaze and paws. Returns linear RGB."""
    x, y, z = p
    n = noise.noise(Vector((x * 5, y * 5, z * 5))) * 0.06
    white = z < 0.30 + n and y < 0.0 and min(abs(x - 0.19), abs(x + 0.19), abs(x - 0.42), abs(x + 0.42)) < 0.2 and (x * x + y * y) < 0.62   # socks
    white |= (x / 0.36) ** 2 + ((y + 0.50) / 0.42) ** 2 + ((z - 1.02) / 0.62) ** 2 < 1 + n * 4    # chest/bib
    white |= (Vector((x, y, z)) - Vector((0, -0.62, 1.66))).length < 0.27 + n     # muzzle
    white |= abs(x) < 0.055 + 0.05 * max(0, 2.05 - z) + n and y < -0.36 and 1.7 < z < 2.12        # blaze
    if white:
        return WHITE.copy()
    s = math.sin(z * 24 + 2.5 * math.sin(x * 6) + y * 5 + 8 * noise.noise(Vector((x * 2, y * 2, z * 2))))
    k = min(1.0, max(0.0, (s - 0.25) * 2.2))
    return GINGER.lerp(GINGER_D, k)


def paint(cat):
    col = cat.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER")   # corner/byte: the kind hair inherits
    vcol = {}
    vg_len = cat.vertex_groups.new(name="fur_len")
    vg_den = cat.vertex_groups.new(name="fur_den")
    for v in cat.data.vertices:
        c = cat_color(v.co)
        vcol[v.index] = (c.x, c.y, c.z, 1)
        d_eye = min((v.co - e).length for e in EYES)
        d_nose = (v.co - NOSE).length
        face = max(0.0, 1 - (v.co - Vector((0, -0.45, 1.82))).length / 0.5)
        den = 0.0 if d_eye < EYE_R * 1.02 or d_nose < 0.04 else 1.0
        ln = 1.0 - 0.6 * face
        if v.co.z > 2.05:
            ln = 0.45                                   # ears
        vg_len.add([v.index], ln, "REPLACE")
        vg_den.add([v.index], den, "REPLACE")
    for lp in cat.data.loops:
        col.data[lp.index].color = vcol[lp.vertex_index]
    cat.data.color_attributes.render_color_index = 0
    cat.data.color_attributes.active_color_index = 0


def fur_and_details(cat):
    # skin
    skin = bpy.data.materials.new("CatSkin")
    skin.use_nodes = True
    nt = skin.node_tree
    att = nt.nodes.new("ShaderNodeAttribute")
    att.attribute_name = "Col"
    b = nt.nodes["Principled BSDF"]
    nt.links.new(att.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.7
    cat.data.materials.append(skin)
    # fur
    fur = bpy.data.materials.new("CatFur")
    fur.use_nodes = True
    nt = fur.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
    hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    hb.parametrization = "COLOR"
    att = nt.nodes.new("ShaderNodeAttribute")
    att.attribute_name = "Col"
    nt.links.new(att.outputs["Color"], hb.inputs["Color"])
    hb.inputs["Roughness"].default_value = 0.35
    hb.inputs["Radial Roughness"].default_value = 0.5
    nt.links.new(hb.outputs[0], out.inputs["Surface"])

    # fur as hair curves generated here (root on the surface, combed down the body, slight droop)
    me = cat.data
    me.calc_loop_triangles()
    nv = len(me.vertices)
    V = np.empty(nv * 3, dtype=np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
    Nn = np.empty(nv * 3, dtype=np.float32); me.vertices.foreach_get("normal", Nn); Nn = Nn.reshape(-1, 3)
    T = np.empty(len(me.loop_triangles) * 3, dtype=np.int32); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)
    areas = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    N_HAIR = FUR_COUNT
    tri = np.random.choice(len(T), N_HAIR, p=areas / areas.sum())
    u = np.random.rand(N_HAIR, 1); v = np.random.rand(N_HAIR, 1)
    flip = (u + v) > 1; u = np.where(flip, 1 - u, u); v = np.where(flip, 1 - v, v); w = 1 - u - v
    root = V[T[tri, 0]] * w + V[T[tri, 1]] * u + V[T[tri, 2]] * v
    nor = Nn[T[tri, 0]] * w + Nn[T[tri, 1]] * u + Nn[T[tri, 2]] * v
    nor /= np.linalg.norm(nor, axis=1, keepdims=True) + 1e-9
    # region masks
    d_eye = np.minimum(*[np.linalg.norm(root - np.array(e), axis=1) for e in EYES])
    d_nose = np.linalg.norm(root - np.array(NOSE), axis=1)
    keep = (d_eye > EYE_R * 1.0) & (d_nose > 0.042)
    root, nor = root[keep], nor[keep]
    n = len(root)
    face = np.clip(1 - np.linalg.norm(root - np.array([0, -0.45, 1.82]), axis=1) / 0.55, 0, 1)
    length = 0.085 * (1 - 0.62 * face) * (0.7 + 0.6 * np.random.rand(n))
    length = np.where(root[:, 2] > 2.05, length * 0.45, length)          # ears
    length = np.where(root[:, 2] < 0.3, length * 0.85, length)            # paws / tail lower
    g = np.array([0.0, 0.30, -1.0], dtype=np.float32)
    gt = g[None] - (nor @ g)[:, None] * nor
    gt /= np.linalg.norm(gt, axis=1, keepdims=True) + 1e-9
    d = nor * 0.42 + gt * 0.85 + np.random.normal(size=(n, 3)) * 0.16
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    K = 4
    ts = np.linspace(0, 1, K, dtype=np.float32)
    pts = root[:, None, :] + length[:, None, None] * (ts[None, :, None] * d[:, None, :] + 0.30 * (ts ** 2)[None, :, None] * gt[:, None, :])
    rad = np.tile(np.linspace(0.0030, 0.0006, K, dtype=np.float32), n)
    cols = np.array([[*cat_color(Vector(r)), 1.0] for r in root.tolist()], dtype=np.float32)
    cols[:, :3] = np.clip(cols[:, :3] ** 0.5 * (0.85 + 0.3 * np.random.rand(n, 1)), 0, 1)   # hair absorbs: brighten                  # strand-to-strand variation
    hc = bpy.data.hair_curves.new("Fur")
    hc.add_curves([K] * n)
    hc.points.foreach_set("position", pts.astype(np.float32).ravel())
    ra = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
    ra.data.foreach_set("value", rad)
    ca = hc.attributes.new("Col", "FLOAT_COLOR", "CURVE")
    ca.data.foreach_set("color", cols.ravel())
    hc.materials.append(fur)
    link(bpy.data.objects.new("Fur", hc))
    print("fur strands:", n, flush=True)

    def mat(name, color, rough=0.1, emit=None):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bb = m.node_tree.nodes["Principled BSDF"]
        bb.inputs["Base Color"].default_value = (*color, 1)
        bb.inputs["Roughness"].default_value = rough
        return m

    amber = mat("Eye", (0.30, 0.15, 0.01), 0.08)
    black = mat("Pupil", (0.002, 0.002, 0.002), 0.05)
    pink = mat("Nose", (0.75, 0.32, 0.30), 0.35)
    for e in EYES:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=EYE_R, location=e, segments=48, ring_count=24)
        o = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        o.data.materials.append(amber)
        fwd = Vector((e.x * 0.9, -1, 0.12)).normalized()
        bpy.ops.mesh.primitive_uv_sphere_add(radius=EYE_R * 0.55, location=e + fwd * EYE_R * 0.60, segments=32, ring_count=16)
        pp = bpy.context.active_object
        pp.scale = (0.42, 1, 1)
        bpy.ops.object.shade_smooth()
        pp.data.materials.append(black)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.04, location=NOSE)
    o = bpy.context.active_object
    o.scale = (1.15, 0.7, 0.8)
    bpy.ops.object.shade_smooth()
    o.data.materials.append(pink)
    # whiskers
    wm = mat("Whisker", (0.55, 0.55, 0.55), 0.4)
    for sx in (1, -1):
        for k in range(4):
            cu = bpy.data.curves.new("Whisker", "CURVE")
            cu.dimensions = "3D"
            cu.bevel_depth = 0.0007
            sp = cu.splines.new("BEZIER")
            sp.bezier_points.add(1)
            root = Vector((0.10 * sx, -0.70, 1.70 - 0.018 * k))
            tip = root + Vector((0.42 * sx, -0.10 + 0.03 * k, 0.07 - 0.06 * k))
            for bp, pt in zip(sp.bezier_points, (root, tip)):
                bp.co = pt
                bp.handle_left_type = bp.handle_right_type = "AUTO"
            ob = link(bpy.data.objects.new("Whisker", cu))
            ob.data.materials.append(wm)


# ------------------------------------------------------------------ pixel cubes
def cube_mesh(centers, sizes, colors, glows, rots=None, name="Cubes"):
    n = len(centers)
    base = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)], dtype=np.float32)
    faces = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])
    v = base[None] * sizes[:, None, None]
    if rots is not None:
        v = np.einsum("nij,nkj->nki", rots, v)
    v = v + centers[:, None, :]
    f = faces[None] + (np.arange(n) * 8)[:, None, None]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.reshape(-1, 3).tolist(), [], f.reshape(-1, 4).tolist())
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    ca.data.foreach_set("color", np.repeat(np.c_[colors, np.ones(n)], 8, axis=0).astype(np.float32).ravel())
    ga = me.attributes.new("glow", "FLOAT", "POINT")
    ga.data.foreach_set("value", np.repeat(glows, 8).astype(np.float32))
    return link(bpy.data.objects.new(name, me))


def cube_material():
    m = bpy.data.materials.new("PixelCube")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    col = nt.nodes.new("ShaderNodeAttribute"); col.attribute_name = "Col"
    glow = nt.nodes.new("ShaderNodeAttribute"); glow.attribute_name = "glow"
    nt.links.new(col.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.28
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.inputs[2].default_value = (*CYAN, 1)
    nt.links.new(col.outputs["Color"], mix.inputs[1])
    nt.links.new(glow.outputs["Fac"], mix.inputs[0])
    nt.links.new(mix.outputs[0], b.inputs["Emission Color"])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY_ADD"
    mul.inputs[1].default_value = 2.2
    mul.inputs[2].default_value = 0.04
    nt.links.new(glow.outputs["Fac"], mul.inputs[0])
    nt.links.new(mul.outputs[0], b.inputs["Emission Strength"])
    return m


def rand_rot(n, amount):
    out = np.zeros((n, 3, 3), dtype=np.float32)
    for i in range(n):
        ax = Vector(np.random.normal(size=3)).normalized()
        out[i] = np.array(Matrix.Rotation(float(amount[i]) * 2.2, 3, ax))
    return out


def build_pixels(cat, vox=0.05):
    dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(cat, dg)
    cs, cols = [], []
    xs = np.arange(-1.1, 1.1, vox); ys = np.arange(-1.0, 1.2, vox); zs = np.arange(0.0, 2.5, vox)
    for x in xs:
        for y in ys:
            for z in zs:
                p = Vector((x + vox / 2, y + vox / 2, z + vox / 2))
                loc, nor, _, dist = bvh.find_nearest(p)
                if loc is None or dist > vox * 1.6:
                    continue
                if (p - loc).dot(nor) > 0:                    # outside
                    continue
                c = cat_color(p)
                for e in EYES:
                    de = (p - e).length
                    if de < EYE_R * 1.25:
                        c = Vector((0.003, 0.003, 0.003)) if abs(p.x - e.x) < vox * 0.6 else Vector((0.85, 0.5, 0.03))
                if (p - NOSE).length < 0.06:
                    c = Vector((0.75, 0.3, 0.28))
                cs.append(p); cols.append(c)
    cs = np.array(cs, dtype=np.float32); cols = np.array(cols, dtype=np.float32)
    n = len(cs)
    # dissolve field: the cat's back / right side breaks away, drifting up and to the right
    nz = np.array([noise.noise(Vector(p) * 1.6) for p in cs.tolist()], dtype=np.float32)
    f = cs[:, 0] * 0.55 + cs[:, 1] * 0.75 + (cs[:, 2] - 1.2) * 0.28 + nz * 0.45
    t = np.clip((f - 0.10) / 0.75, 0, 1)
    t = t * t * (3 - 2 * t)
    rnd = np.random.rand(n)
    keep = rnd > t * 0.72
    drift = np.array([0.95, 0.55, 0.85], dtype=np.float32)
    off = drift[None] * (t ** 1.6)[:, None] * (1.2 + 2.2 * rnd[:, None]) + np.random.normal(size=(n, 3)) * (t[:, None] ** 1.2) * 0.22
    centers = cs + off
    sizes = vox * 0.90 * (1 - 0.55 * t)
    glows = np.clip(t * 1.3 + (np.random.rand(n) < 0.015) * 0.8, 0, 1) ** 1.5
    cols = cols * (1 - 0.7 * t[:, None]) + np.array(CYAN)[None] * 0.7 * t[:, None]
    rots = rand_rot(n, t)
    k = keep
    ob = cube_mesh(centers[k], sizes[k], cols[k], glows[k], rots[k])
    ob.data.materials.append(cube_material())
    print("cubes:", int(k.sum()), flush=True)


# ------------------------------------------------------------------ binary landscape
def build_binary():
    tile = 0.30
    nx, ny = 44, 170
    mats = []
    for i, (c, s) in enumerate([(CYAN, 4.0), (BLUE, 4.0), ((0.5, 0.9, 1.0), 12.0), (CYAN, 1.0)]):
        m = bpy.data.materials.new(f"Digit{i}")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*c, 1)
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = s
        mats.append(m)
    tm = bpy.data.materials.new("Tile")
    tm.use_nodes = True
    b = tm.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.012, 0.02, 0.035, 1)
    b.inputs["Roughness"].default_value = 0.22
    b.inputs["Metallic"].default_value = 0.6

    bpy.ops.mesh.primitive_cube_add(size=1)
    cube = bpy.context.active_object
    cube.scale = (tile * 0.88, tile * 0.88, tile * 0.88)
    bpy.ops.object.transform_apply(scale=True)
    bev = cube.modifiers.new("Bevel", "BEVEL"); bev.width = 0.012; bev.segments = 2
    bpy.ops.object.modifier_apply(modifier="Bevel")
    cube.data.materials.append(tm)
    cube_me = cube.data
    bpy.data.objects.remove(cube)

    font_path = os.path.join(HERE, "..", "02-research-paper", "textures", "fonts", "SourceSansPro-Bold.ttf")
    font = bpy.data.fonts.load(font_path) if os.path.exists(font_path) else None
    digit_me = {}
    for ch in "01":
        for mi, m in enumerate(mats):
            cu = bpy.data.curves.new(f"d{ch}{mi}", "FONT")
            cu.body = ch
            cu.align_x, cu.align_y = "CENTER", "CENTER"
            cu.size = tile * 0.80
            cu.extrude = 0.022
            if font:
                cu.font = font
            cu.materials.append(m)
            digit_me[(ch, mi)] = cu

    def height(x, y):
        return 0.55 * math.sin(x * 0.38 + 0.6) * math.cos(y * 0.16) + 0.35 * noise.noise(Vector((x * 0.18, y * 0.18, 0))) \
            + 0.0009 * y * y * 0.35

    x0 = -nx * tile / 2
    for iy in range(ny):
        for ix in range(nx):
            x = x0 + (ix + 0.5) * tile
            y = (iy + 0.5) * tile
            if abs(x) > 2.2 + y * 0.32:                     # outside the camera wedge
                continue
            h = height(x, y)
            lift = 0.0
            r = random.random()
            if r < 0.035:
                lift = random.uniform(0.25, 1.3)            # a few cubes hover: pixels still arriving
            t = link(bpy.data.objects.new("Tile", cube_me))
            t.location = (x, y, h + lift)
            # travelling pulses along a few data lanes heading to the horizon
            lane = (ix % 7 == 3) and ((iy * 0.5 + ix * 1.7) % 9 < 3.2)
            mi = 2 if (lane or lift > 0) else (3 if random.random() < 0.25 else random.choice((0, 1)))
            d = link(bpy.data.objects.new("Digit", digit_me[(random.choice("01"), mi)]))
            d.location = (x, y, h + lift + tile * 0.44 + 0.002)
    # destination glow far up the frame (where the data is heading)
    gm = bpy.data.materials.new("Glow")
    gm.use_nodes = True
    nt = gm.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-1, -1, 0); mp.inputs["Scale"].default_value = (2, 2, 2)
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 4.5
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (0.25, 0.75, 1.0, 1); em.inputs[1].default_value = 14
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tc.outputs["UV"], mp.inputs[0]); nt.links.new(mp.outputs[0], gr.inputs[0])
    nt.links.new(gr.outputs["Fac"], pw.inputs[0]); nt.links.new(pw.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    y_far = ny * tile
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0.0, y_far + 2, height(0, y_far) + 2.0))
    g = bpy.context.active_object
    g.scale = (26, 14, 1)
    g.rotation_euler = (math.radians(90), 0, 0)
    g.data.materials.append(gm)
    g.visible_shadow = False

    # same view direction as the cat shots (looking in +Y, slightly from the right, elevated)
    tgt = Vector((0.2, 9.0, 0.6))
    camera(tgt + Vector((0.36 * 4.2, -0.86 * 10.5, 3.4)), tgt, lens=32, fstop=2.8, focus=(0.3, 5.5, 0.4))
    area("Key", (-4, 1, 7), (0, 6, 0), 5, (0.8, 0.9, 1.0), 700)
    area("RimFar", (0, y_far * 0.6, 6), (0, 10, 0), 10, CYAN, 1200)
    area("BlueSide", (9, 6, 3), (0, 8, 0), 4, BLUE, 1500)


# ------------------------------------------------------------------ build
if args.mode in ("cat", "pixels"):
    cat = build_cat_mesh()
    if args.mode == "cat":
        paint(cat)
        fur_and_details(cat)
    else:
        build_pixels(cat)
        cat.hide_render = True
        cat.hide_viewport = True
    cat_rig(key=2.6 if args.mode == 'cat' else 1.0)
else:
    build_binary()

name = {"cat": "01_cat.png", "pixels": "02_pixel_cubes.png", "binary": "03_binary_landscape.png"}[args.mode]
scn.render.filepath = os.path.join(HERE, args.out) if args.out else os.path.join(HERE, "refs", name)
os.makedirs(os.path.dirname(scn.render.filepath), exist_ok=True)
if args.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, args.save))
bpy.ops.render.render(write_still=True)
print("rendered", scn.render.filepath, flush=True)
