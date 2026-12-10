"""InvisiTech - Photonic AI - Scene 4: numerical data -> light-based processing -> photonic chip.

8.0 s, 240 frames, 1080x1920, 30 fps. Real 3D geometry throughout.
  0.0-1.5 s  number tiles stream in from the LEFT in four organised lanes; camera tracks them
  1.5-3.5 s  data enters the first of two translucent optical structures; blue/cyan waves travel
             between the structures and interfere (bright/dark fringes); fast macro push-in
  3.5-5.5 s  pull back: the two structures become the processing columns of a photonic chip
             (substrate, metal frame, glass lid, ports); the same four light paths stay visible
  5.5-8.0 s  finished chip, three-quarter view, upright with a slight tilt; numbers still enter on the
             left, cyan light runs inside, and ONLY at the right exit four beams leave:
             amber, cyan, magenta, blue, each with a different intensity

Run:  python build_scene4.py --frames 20,62,96,135,205 --out stills          (bpy module)
      blender -b -P build_scene4.py -- --anim --out render/frames --save scene4.blend
Uses the number-tile sheet from Scene 3 (../03-cat-to-data/textures/tiles_numbers.png).
"""
import argparse, math, os, sys
import bpy
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("--frames", default="")
ap.add_argument("--anim", action="store_true")
ap.add_argument("--samples", type=int, default=64)
ap.add_argument("--pct", type=int, default=100)
ap.add_argument("--out", default="render/frames")
ap.add_argument("--save", default="")
args = ap.parse_args(argv)

FPS, F_END = 30, 240
F_ENTER, F_WAVES, F_MORPH0, F_MORPH1 = 45, 105, 105, 165
LANES = [0.66, 0.22, -0.22, -0.66]        # the four light paths (Z heights)
X1, X2 = -0.40, 0.40                      # the two optical structures
CHIP_W, CHIP_H, CHIP_T = 1.90, 2.20, 0.16
XL, XR = -CHIP_W / 2, CHIP_W / 2
CYAN = (0.05, 0.75, 1.0)
rng = np.random.default_rng(7)


def lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * t * (t * (6 * t - 15) + 10)


bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.frame_start, scn.frame_end = 1, F_END
scn.render.fps = FPS
scn.render.resolution_x, scn.render.resolution_y = 1080, 1920
scn.render.resolution_percentage = args.pct
scn.render.engine = "CYCLES"
scn.cycles.device = "CPU"
scn.cycles.samples = args.samples
scn.cycles.use_denoising = True
scn.cycles.max_bounces = 8
scn.cycles.transparent_max_bounces = 16
scn.render.use_motion_blur = True
scn.render.motion_blur_shutter = 0.35
scn.view_settings.view_transform = "AgX"
try:
    scn.view_settings.look = "AgX - High Contrast"
except TypeError:
    pass
scn.render.image_settings.file_format = "PNG"
world = bpy.data.worlds.new("World")
scn.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (lin(3), lin(4), lin(7), 1)


def link(ob):
    scn.collection.objects.link(ob)
    return ob


def key(target, path, pairs, index=-1):
    for f, v in pairs:
        if index >= 0:
            getattr(target, path)[index] = v
        else:
            setattr(target, path, v)
        target.keyframe_insert(path, frame=f, index=index)


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")


def mnode(nt, op, a=None, b=None, c=None, clamp=False):
    nd = nt.nodes.new("ShaderNodeMath")
    nd.operation = op
    nd.use_clamp = clamp
    for i, x in enumerate((a, b, c)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            nd.inputs[i].default_value = x
        else:
            nt.links.new(x, nd.inputs[i])
    return nd.outputs[0]


def value(nt, name, pairs):
    v = nt.nodes.new("ShaderNodeValue")
    v.name = v.label = name
    for f, val in pairs:
        v.outputs[0].default_value = val
        v.outputs[0].keyframe_insert("default_value", frame=f)
    return v.outputs[0]


def emit_mat(name, color, strength_pairs):
    m, nt, out = new_mat(name)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    nt.links.new(value(nt, "strength", strength_pairs), em.inputs["Strength"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def pbr(name, color, rough, metal=0.0, transmission=0.0, ior=1.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Transmission Weight"].default_value = transmission
    b.inputs["IOR"].default_value = ior
    return m


def box(name, loc, size, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        bv = o.modifiers.new("Bevel", "BEVEL")
        bv.width, bv.segments = bevel, 3
        bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    return o


def grow(ob, f0, f1, axis=None):
    """Scale an object in from nothing between two frames (all axes, or one axis)."""
    full = tuple(ob.scale)
    start = [0.0, 0.0, 0.0] if axis is None else [full[i] if i != axis else 0.0 for i in range(3)]
    ob.scale = start
    ob.keyframe_insert("scale", frame=f0)
    ob.scale = full
    ob.keyframe_insert("scale", frame=f1)
    ob.hide_render = True
    ob.keyframe_insert("hide_render", frame=f0 - 1)
    ob.hide_render = False
    ob.keyframe_insert("hide_render", frame=f0)


# ------------------------------------------------------------------ 1. number tiles streaming from the left
SHEET = os.path.join(HERE, "..", "03-cat-to-data", "textures", "tiles_numbers.png")
VALS = np.asarray(bpy.data.images.load(os.path.join(HERE, "..", "03-cat-to-data", "textures", "values_64.png")).pixels[:]).reshape(64, 64, 4)[::-1, :, 0]
bright = np.argwhere(VALS > 0.22)                       # (row, col) of tiles with a clearly visible number
TS = 0.105
verts, faces, uvs = [], [], []
x = -27.0
while x < -3.0:
    for li, z in enumerate(LANES):
        for sub in (-0.058, 0.058):
            if rng.random() < 0.12:
                continue
            small = rng.random() < 0.22                 # some plain small data tiles between the numbers
            s = TS * (0.42 if small else 1.0)
            cx = x + rng.uniform(-0.02, 0.02) + li * 0.03
            cy = rng.uniform(-0.10, 0.10)
            cz = z + sub + rng.uniform(-0.006, 0.006)
            r, c = bright[rng.integers(len(bright))]
            b = len(verts)
            for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                verts.append((cx + dx * s / 2, cy, cz + dz * s / 2))
            faces.append((b, b + 1, b + 2, b + 3))
            u0, v0 = c / 64, 1 - (r + 1) / 64
            if small:
                uvs += [(u0 + 0.004, v0 + 0.004)] * 4      # tile plate area only (no digit)
            else:
                uvs += [(u0, v0), (u0 + 1 / 64, v0), (u0 + 1 / 64, v0 + 1 / 64), (u0, v0 + 1 / 64)]
    x += TS * 1.22
me = bpy.data.meshes.new("DataStream")
me.from_pydata(verts, [], faces)
uvl = me.uv_layers.new(name="UV")
uvl.data.foreach_set("uv", np.array(uvs, dtype=np.float32).ravel())
stream = link(bpy.data.objects.new("DataStream", me))
# fast in, then a steady flow that keeps feeding the input
key(stream, "location", [(1, -0.6), (F_ENTER, 5.2), (F_END, 13.6)], index=0)

m, nt, out = new_mat("NumberTiles")
img = nt.nodes.new("ShaderNodeTexImage")
img.image = bpy.data.images.load(SHEET)
img.image.colorspace_settings.name = "Non-Color"
ramp = nt.nodes.new("ShaderNodeValToRGB")
cr = ramp.color_ramp
cr.elements[0].position, cr.elements[0].color = 0.0, (0.0, 0.004, 0.012, 1)
cr.elements[1].position, cr.elements[1].color = 1.0, (0.75, 0.96, 1.0, 1)
e = cr.elements.new(0.45); e.color = (0.02, 0.42, 0.95, 1)
e = cr.elements.new(0.10); e.color = (0.004, 0.05, 0.16, 1)
nt.links.new(img.outputs["Color"], ramp.inputs["Fac"])
em = nt.nodes.new("ShaderNodeEmission")
em.inputs["Strength"].default_value = 3.2
nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
geo = nt.nodes.new("ShaderNodeNewGeometry")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(geo.outputs["Position"], sep.inputs[0])
x_in = value(nt, "entry_x", [(F_MORPH0, X1 - 0.03), (F_MORPH1, XL - 0.02)])      # tiles vanish where they enter
gone = mnode(nt, "GREATER_THAN", sep.outputs["X"], x_in)
near = mnode(nt, "MULTIPLY", mnode(nt, "SUBTRACT", x_in, sep.outputs["X"]), 6.0, clamp=True)   # brighten on entry
tr = nt.nodes.new("ShaderNodeBsdfTransparent")
mx = nt.nodes.new("ShaderNodeMixShader")
nt.links.new(gone, mx.inputs[0]); nt.links.new(em.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
nt.links.new(mx.outputs[0], out.inputs["Surface"])
me.materials.append(m)

# ------------------------------------------------------------------ 2. the two translucent optical structures
glass, _nt, _out = new_mat("OpticalGlass")
_pb = _nt.nodes.new("ShaderNodeBsdfPrincipled")
_pb.inputs["Base Color"].default_value = (0.02, 0.10, 0.22, 1)
_pb.inputs["Roughness"].default_value = 0.08
_pb.inputs["Emission Color"].default_value = (0.04, 0.42, 1.0, 1)
_pb.inputs["Emission Strength"].default_value = 0.35
_tr = _nt.nodes.new("ShaderNodeBsdfTransparent")
_mx = _nt.nodes.new("ShaderNodeMixShader")
_fr = _nt.nodes.new("ShaderNodeLayerWeight"); _fr.inputs["Blend"].default_value = 0.35
_f = mnode(_nt, "MULTIPLY_ADD", _fr.outputs["Facing"], 0.55, 0.22)
_nt.links.new(_f, _mx.inputs[0]); _nt.links.new(_tr.outputs[0], _mx.inputs[1]); _nt.links.new(_pb.outputs[0], _mx.inputs[2])
_nt.links.new(_mx.outputs[0], _out.inputs["Surface"])
edge_m = emit_mat("SlabEdge", CYAN, [(1, 1.3), (F_MORPH0, 1.3), (F_MORPH1, 0.45)])
slabs = []
for i, sx in enumerate((X1, X2)):
    s = box(f"OpticalStructure{i + 1}", (sx, 0, 0), (0.07, 0.62, 1.86), glass, bevel=0.008)
    key(s, "scale", [(F_MORPH0, (1, 1, 1)), (F_MORPH1, (1, 0.20, 0.98))])          # slims down into a chip column
    key(s, "location", [(F_MORPH0, (sx, 0, 0)), (F_MORPH1, (sx, -0.015, 0))])
    slabs.append(s)
    for z in (0.93, -0.93):                                                         # thin lit edges, top and bottom
        ed = box(f"SlabEdge{i}{z}", (sx, 0, z), (0.074, 0.62, 0.004), edge_m)
        key(ed, "scale", [(F_MORPH0, (1, 1, 1)), (F_MORPH1, (1, 0.20, 1))])
        key(ed, "location", [(F_MORPH0, (sx, 0, z)), (F_MORPH1, (sx, -0.015, z * 0.98))])
    for yy in (0.31, -0.31):                                                        # vertical lit edges
        ed = box(f"SlabEdgeV{i}{yy}", (sx, yy, 0), (0.074, 0.004, 1.86), edge_m)
        key(ed, "scale", [(F_MORPH0, (1, 1, 1)), (F_MORPH1, (1, 1, 0.98))])
        key(ed, "location", [(F_MORPH0, (sx, yy, 0)), (F_MORPH1, (sx, yy * 0.20 - 0.015, 0))])
    # glowing ports where each lane passes through the structure
    pm = emit_mat(f"Port{i}", (0.4, 0.9, 1.0), [(F_ENTER - 12, 0.0), (F_ENTER, 3.5), (F_END, 3.5)])
    for z in LANES:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.013, location=(sx, -0.0, z), segments=16, ring_count=8)
        bpy.context.active_object.data.materials.append(pm)

# ------------------------------------------------------------------ 3. light between the structures
# (a) four travelling waves, one per lane; they flatten into the chip's waveguides during the morph
wave_m, nt, out = new_mat("LightPath")
t_anim = value(nt, "time", [(1, 0.0), (F_END, 8.0)])
tc = nt.nodes.new("ShaderNodeTexCoord")
sp = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(tc.outputs["Object"], sp.inputs[0])
ph = mnode(nt, "FRACT", mnode(nt, "SUBTRACT", mnode(nt, "MULTIPLY", sp.outputs["X"], 1.6), mnode(nt, "MULTIPLY", t_anim, 1.9)))
pulse = mnode(nt, "POWER", mnode(nt, "SUBTRACT", 1.0, mnode(nt, "ABSOLUTE", mnode(nt, "MULTIPLY_ADD", ph, 2.0, -1.0))), 5.0)
strength = mnode(nt, "MULTIPLY_ADD", pulse, 5.0, 1.6)
em = nt.nodes.new("ShaderNodeEmission")
em.inputs["Color"].default_value = (0.08, 0.72, 1.0, 1)
nt.links.new(strength, em.inputs["Strength"])
nt.links.new(em.outputs[0], out.inputs["Surface"])


def path_strip(name, x0, x1, z, width=0.010, segs=160):
    xs = np.linspace(x0, x1, segs + 1)
    v = [(float(xx), -0.012, z - width / 2) for xx in xs] + [(float(xx), -0.012, z + width / 2) for xx in xs]
    f = [(i, i + 1, segs + 2 + i, segs + 1 + i) for i in range(segs)]
    mm = bpy.data.meshes.new(name)
    mm.from_pydata(v, [], f)
    mm.materials.append(wave_m)
    return link(bpy.data.objects.new(name, mm))


for i, z in enumerate(LANES):
    w = path_strip(f"Wave{i + 1}", X1, X2, z)
    wm = w.modifiers.new("Wave", "WAVE")
    wm.use_x, wm.use_y, wm.use_cyclic = True, False, True
    wm.use_normal = False
    wm.start_position_x = X1
    wm.width = 0.20 + 0.035 * i                 # different wavelengths ...
    wm.narrowness = 2 / wm.width
    wm.speed = 0.035
    wm.time_offset = -40 - 11 * i               # ... and phases, so the waves visibly overlap
    key(wm, "height", [(F_ENTER - 8, 0.0), (F_ENTER + 8, 0.085), (F_MORPH0 + 6, 0.085), (F_MORPH1 - 10, 0.0)])
    w.hide_render = True
    w.keyframe_insert("hide_render", frame=F_ENTER - 9)
    w.hide_render = False
    w.keyframe_insert("hide_render", frame=F_ENTER - 8)

# (b) interference field between the structures: four coherent sources, real bright/dark fringes
fm, nt, out = new_mat("Interference")
tc = nt.nodes.new("ShaderNodeNewGeometry")
sp = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(tc.outputs["Position"], sp.inputs[0])
t_anim = value(nt, "time", [(1, 0.0), (F_END, 8.0)])
total = None
for i, z in enumerate(LANES):
    dx = mnode(nt, "SUBTRACT", sp.outputs["X"], X1)
    dz = mnode(nt, "SUBTRACT", sp.outputs["Z"], z)
    r = mnode(nt, "SQRT", mnode(nt, "ADD", mnode(nt, "MULTIPLY", dx, dx), mnode(nt, "MULTIPLY", dz, dz)))
    arg = mnode(nt, "SUBTRACT", mnode(nt, "MULTIPLY_ADD", r, 62.0, 1.3 * i), mnode(nt, "MULTIPLY", t_anim, 7.0))
    wv = mnode(nt, "SINE", arg)
    total = wv if total is None else mnode(nt, "ADD", total, wv)
amp = mnode(nt, "MULTIPLY", total, 0.25)
inten = mnode(nt, "MULTIPLY", amp, amp)                                            # intensity = amplitude squared
fade_x = mnode(nt, "MULTIPLY", mnode(nt, "SUBTRACT", sp.outputs["X"], X1), 9.0, clamp=True)
fade_z = mnode(nt, "MULTIPLY", mnode(nt, "SUBTRACT", 0.92, mnode(nt, "ABSOLUTE", sp.outputs["Z"])), 7.0, clamp=True)
vis = value(nt, "visible", [(F_ENTER - 4, 0.0), (F_ENTER + 14, 1.0), (F_MORPH0 + 8, 1.0), (F_MORPH1 - 18, 0.0)])
alpha = mnode(nt, "MULTIPLY", mnode(nt, "MULTIPLY", mnode(nt, "MULTIPLY", inten, fade_x), fade_z), vis)
em = nt.nodes.new("ShaderNodeEmission")
em.inputs["Color"].default_value = (0.03, 0.45, 1.0, 1)
em.inputs["Strength"].default_value = 2.2
tr = nt.nodes.new("ShaderNodeBsdfTransparent")
mx = nt.nodes.new("ShaderNodeMixShader")
nt.links.new(alpha, mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
nt.links.new(mx.outputs[0], out.inputs["Surface"])
bpy.ops.mesh.primitive_plane_add(size=1, location=((X1 + X2) / 2, 0.02, 0))
field = bpy.context.active_object
field.name = "InterferenceField"
field.rotation_euler = (math.radians(90), 0, 0)
field.scale = (X2 - X1, 1.86, 1)
field.data.materials.append(fm)
field.visible_shadow = False

# ------------------------------------------------------------------ 4. the photonic chip that forms around them
silicon = pbr("Silicon", (0.02, 0.03, 0.055), 0.20, metal=0.6)
metal = pbr("FrameMetal", (0.62, 0.64, 0.68), 0.28, metal=1.0)
gold = pbr("GoldPads", (0.83, 0.62, 0.22), 0.30, metal=1.0)
lid = pbr("GlassLid", (0.85, 0.95, 1.0), 0.03, transmission=1.0, ior=1.45)
dark = pbr("PortBlock", (0.03, 0.035, 0.045), 0.35, metal=0.8)

sub = box("Substrate", (0, 0.07, 0), (CHIP_W, 0.06, CHIP_H), silicon, bevel=0.01)
grow(sub, F_MORPH0 + 4, F_MORPH0 + 40, axis=0)
pcb = box("Carrier", (0, 0.13, -0.02), (CHIP_W + 0.28, 0.05, CHIP_H + 0.30), pbr("Carrier", (0.01, 0.022, 0.03), 0.5, metal=0.2), bevel=0.012)
grow(pcb, F_MORPH0 + 16, F_MORPH0 + 52, axis=2)
fr = 0.055
for nm, loc, size in [("FrameTop", (0, -0.01, CHIP_H / 2 - fr / 2), (CHIP_W, CHIP_T, fr)), ("FrameBottom", (0, -0.01, -CHIP_H / 2 + fr / 2), (CHIP_W, CHIP_T, fr)),
                      ("FrameLeft", (XL + fr / 2, -0.01, 0), (fr, CHIP_T, CHIP_H)), ("FrameRight", (XR - fr / 2, -0.01, 0), (fr, CHIP_T, CHIP_H))]:
    o = box(nm, loc, size, metal, bevel=0.006)
    grow(o, F_MORPH0 + 24, F_MORPH0 + 54, axis=2 if "Left" in nm or "Right" in nm else 0)
lid_o = box("GlassLid", (0, -0.075, 0), (CHIP_W - 2 * fr, 0.016, CHIP_H - 2 * fr), lid)
grow(lid_o, F_MORPH1 - 16, F_MORPH1 + 4, axis=0)
for k in range(14):                                         # gold bond pads on the carrier, below the chip
    px = -0.78 + k * 0.12
    o = box(f"Pad{k}", (px, 0.10, -CHIP_H / 2 - 0.085), (0.06, 0.012, 0.09), gold)
    grow(o, F_MORPH0 + 40 + k, F_MORPH0 + 52 + k)
for i, z in enumerate(LANES):                               # input and output port blocks on the frame
    for side, px in (("In", XL - 0.012), ("Out", XR + 0.012)):
        o = box(f"Port{side}{i}", (px, -0.01, z), (0.05, 0.11, 0.10), dark, bevel=0.006)
        grow(o, F_MORPH1 - 26 + 2 * i, F_MORPH1 - 8 + 2 * i)
    # waveguide segments from the edge ports to the columns (the middle part is the flattened waves)
    for nm, a, b in (("GuideIn", XL + 0.02, X1), ("GuideOut", X2, XR - 0.02)):
        g = path_strip(f"{nm}{i}", a, b, z)
        g.hide_render = True
        g.keyframe_insert("hide_render", frame=F_MORPH0 + 29)
        g.hide_render = False
        g.keyframe_insert("hide_render", frame=F_MORPH0 + 30)
    # small heater electrodes beside each lane on the two columns (phase control)
    for sx in (X1, X2):
        o = box(f"Heater{i}{sx}", (sx, -0.03, z + 0.075), (0.11, 0.012, 0.03), gold)
        grow(o, F_MORPH1 - 22, F_MORPH1 - 6)

# coupler bridges between neighbouring lanes just after each column (where light is mixed)
def curve_strip(name, pts, width=0.008):
    v, f = [], []
    for k, (px, pz) in enumerate(pts):
        v += [(px, -0.012, pz - width / 2), (px, -0.012, pz + width / 2)]
        if k:
            b0 = 2 * (k - 1)
            f.append((b0, b0 + 2, b0 + 3, b0 + 1))
    mm = bpy.data.meshes.new(name)
    mm.from_pydata(v, [], f)
    mm.materials.append(wave_m)
    return link(bpy.data.objects.new(name, mm))


for sx, pairs in ((XL + 0.18, ((0, 1), (2, 3))), (X2 + 0.20, ((1, 2),)), (XR - 0.20, ((0, 1), (2, 3)))):
    for a_, b_ in pairs:
        za, zb = LANES[a_], LANES[b_]
        pts = [(sx - 0.10 + 0.20 * t, za + (zb - za) * (0.5 - 0.5 * math.cos(math.pi * t))) for t in np.linspace(0, 1, 40)]
        for flip in (False, True):
            pp = pts if not flip else [(px, za + zb - pz) for px, pz in pts]
            g = curve_strip(f"Coupler{sx:.2f}{a_}{flip}", pp)
            g.hide_render = True
            g.keyframe_insert("hide_render", frame=F_MORPH1 - 21)
            g.hide_render = False
            g.keyframe_insert("hide_render", frame=F_MORPH1 - 20)
# etched pattern on the silicon: fine, dim lines so the die reads as real circuitry
etch = pbr("Etch", (0.10, 0.20, 0.32), 0.22, metal=0.9)
for k in range(26):
    zz = -0.98 + k * 0.0785
    if min(abs(zz - l) for l in LANES) < 0.05:
        continue
    o = box(f"Etch{k}", (0, 0.036, zz), (CHIP_W - 0.22, 0.004, 0.006), etch)
    grow(o, F_MORPH0 + 30, F_MORPH0 + 50, axis=0)
for k in range(9):
    xx = -0.80 + k * 0.20
    o = box(f"EtchV{k}", (xx, 0.036, 0), (0.006, 0.004, CHIP_H - 0.24), etch)
    grow(o, F_MORPH0 + 34, F_MORPH0 + 54, axis=2)

# ------------------------------------------------------------------ 5. coloured light ONLY at the right-hand exit
BEAMS = [("Amber", (1.0, 0.55, 0.06), 9.0, 1.9), ("Cyan", (0.05, 0.85, 1.0), 4.0, 1.4),
         ("Magenta", (1.0, 0.10, 0.75), 13.0, 2.2), ("Blue", (0.08, 0.25, 1.0), 6.0, 1.6)]
for (nm, col, power, length), z in zip(BEAMS, LANES):
    bm, nt, out = new_mat(f"Beam{nm}")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sp.inputs[0])
    fall = mnode(nt, "POWER", mnode(nt, "SUBTRACT", 1.0, sp.outputs["X"]), 1.6)          # fades along its length
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*col, 1)
    em.inputs["Strength"].default_value = power
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fall, mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    bpy.ops.mesh.primitive_cylinder_add(radius=0.021, depth=1, vertices=20, location=(0, 0, 0))
    b = bpy.context.active_object
    b.name = f"ExitBeam{nm}"
    b.data.transform(Matrix.Rotation(math.radians(90), 4, "Y") @ Matrix.Translation((0, 0, 0.5)))   # along +X, origin at start
    b.location = (XR + 0.04, -0.01, z)
    b.scale = (length, 1, 1)
    b.data.materials.append(bm)
    b.visible_shadow = False
    b.visible_glossy = False
    grow(b, F_MORPH1 - 2 + 3 * LANES.index(z), F_MORPH1 + 16 + 3 * LANES.index(z), axis=0)

# ------------------------------------------------------------------ lights (neutral / cool only: no coloured spill)
def area(name, loc, target, size, color, pairs):
    ld = bpy.data.lights.new(name, "AREA")
    ld.size, ld.color = size, color
    for f, p in pairs:
        ld.energy = p
        ld.keyframe_insert("energy", frame=f)
    o = link(bpy.data.objects.new(name, ld))
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    return o


area("Key", (-2.6, -3.6, 3.0), (0, 0, 0), 2.4, (0.92, 0.96, 1.0), [(1, 120), (F_MORPH0, 160), (F_MORPH1, 900)])
area("RimBack", (2.2, 2.4, 2.2), (0, 0, 0), 2.0, (0.35, 0.65, 1.0), [(1, 500), (F_END, 500)])
area("RimLow", (-1.5, 1.8, -2.4), (0, 0, 0), 2.0, (0.25, 0.55, 1.0), [(1, 260), (F_END, 260)])
area("Front", (-3.5, -3.5, -1.5), (0, 0, 0), 2.0, (0.9, 0.95, 1.0), [(F_MORPH0, 0), (F_MORPH1, 120)])

# ------------------------------------------------------------------ camera
cd = bpy.data.cameras.new("Cam")
cd.sensor_width, cd.sensor_fit = 36, "HORIZONTAL"
cd.clip_start = 0.01
cd.dof.use_dof = True
cam = link(bpy.data.objects.new("Camera", cd))
scn.camera = cam
KEYS = [  # frame, location, look-at, roll deg, lens, f-stop
    (1,   (-4.7, -1.9, 0.32), (-2.9, 0.0, 0.05), 0, 35, 4.0),      # tracking the numbers coming in
    (40,  (-2.4, -2.5, 0.42), (-0.9, 0.0, 0.0), 0, 38, 5.6),
    (64,  (-1.30, -2.75, 0.48), (0.0, 0.0, 0.0), 0, 45, 8.0),      # three-quarter on the two structures
    (98,  (-0.42, -1.02, 0.16), (0.06, 0.0, 0.02), 0, 45, 4.0),   # fast macro push-in on the waves
    (112, (-0.44, -1.08, 0.17), (0.06, 0.0, 0.02), 0, 45, 4.0),
    (165, (-1.50, -3.35, 0.62), (0.16, 0.0, -0.02), -5, 50, 11.0),  # pull back while the chip forms
    (240, (-1.22, -3.50, 0.55), (0.20, 0.0, -0.02), -5, 50, 11.0), # final three-quarter, slow drift
]


def cam_at(f):
    for (f0, l0, t0, r0, z0, a0), (f1, l1, t1, r1, z1, a1) in zip(KEYS, KEYS[1:]):
        if f0 <= f <= f1:
            k = smooth((f - f0) / (f1 - f0))
            return (Vector(l0).lerp(Vector(l1), k), Vector(t0).lerp(Vector(t1), k), r0 + (r1 - r0) * k,
                    z0 + (z1 - z0) * k, math.exp(math.log(a0) + (math.log(a1) - math.log(a0)) * k))
    return Vector(KEYS[-1][1]), Vector(KEYS[-1][2]), KEYS[-1][3], KEYS[-1][4], KEYS[-1][5]


for f in range(1, F_END + 1):
    loc, tgt, roll, lens, fstop = cam_at(f)
    q = (tgt - loc).to_track_quat("-Z", "Y")
    cam.location = loc
    cam.rotation_euler = (q.to_matrix() @ Matrix.Rotation(math.radians(roll), 3, "Z")).to_euler()
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)
    cd.lens = lens; cd.keyframe_insert("lens", frame=f)
    cd.dof.focus_distance = (tgt - loc).length; cd.dof.keyframe_insert("focus_distance", frame=f)
    cd.dof.aperture_fstop = fstop; cd.dof.keyframe_insert("aperture_fstop", frame=f)


# the data stream moves at constant speed within each phase
def fcurves(idb):
    ad = getattr(idb, "animation_data", None)
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    return [fc for layer in act.layers for st in layer.strips for bag in st.channelbags for fc in bag.fcurves]


for fc in fcurves(stream):
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"
for mat in bpy.data.materials:
    if mat.node_tree:
        for fc in fcurves(mat.node_tree):
            if "time" in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"

# ------------------------------------------------------------------ output
outdir = os.path.join(HERE, args.out)
os.makedirs(outdir, exist_ok=True)
if args.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, args.save))
if args.frames:
    for f in [int(x) for x in args.frames.split(",")]:
        scn.frame_set(f)
        scn.render.filepath = os.path.join(outdir, f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", scn.render.filepath, flush=True)
elif args.anim:
    scn.render.filepath = os.path.join(outdir, "frame_")
    bpy.ops.render.render(animation=True)
