"""InvisiTech - Photonic AI - Scene 3: cat photo -> scan -> square frame -> pixel tiles -> numbers -> binary.

8.0 s, 240 frames, 1080x1920, 30 fps. One wall of 64x64 real 3D tiles; every tile is one pixel of the photo.
Camera angles follow the user's reference:
  0.0-1.2 s  close on the cat photo (fills the frame)
  1.2-2.4 s  cyan scan line sweeps down the photo
  2.4-3.2 s  pull back: the photo sits in a square frame on black, straight on
  3.2-4.4 s  photo breaks into tiles; camera drops low and looks up the wall
  4.4-5.6 s  grazing close-up across the tiles: real 0-255 pixel values
  5.6-6.8 s  same angle: each value flips to its 8-bit binary (wave)
  6.8-8.0 s  pull back to a diagonal slope of binary tiles against dark blue

Run:  python build_scene3.py --frames 10,54,96,132,160,200,240 --out stills     (bpy module)
      blender -b -P build_scene3.py -- --anim --out render/frames --save scene3.blend
Needs textures from make_textures.py.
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
ap.add_argument("--samples", type=int, default=40)
ap.add_argument("--pct", type=int, default=100)
ap.add_argument("--out", default="render/frames")
ap.add_argument("--save", default="")
ap.add_argument("--color", type=float, default=0.85, help="0 = cyan-only tiles, 1 = tiles keep the photo colours")
args = ap.parse_args(argv)

FPS, F_END = 30, 240
N = 64                    # tiles per side
WALL = 4.0                # wall size (Blender units)
TS = WALL / N             # tile size
DEPTH = 0.035             # tile thickness
TEX = lambda n: os.path.join(HERE, "textures", n)

# key moments (frames)
F_SCAN0, F_SCAN1 = 36, 72
F_FRAME = 96              # square frame, straight on
F_TILES = 132             # tiles formed, low angle
F_CLOSE = 152             # close-up on numbers
F_BIN0, F_BIN1 = 168, 204 # numbers -> binary
F_PULL = 240


def lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * t * (t * (6 * t - 15) + 10)


# ------------------------------------------------------------------ scene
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
scn.cycles.max_bounces = 3
scn.render.use_motion_blur = True
scn.render.motion_blur_shutter = 0.4
scn.view_settings.view_transform = "Standard"      # keeps the photo's own colours
scn.render.image_settings.file_format = "PNG"
world = bpy.data.worlds.new("World")
scn.world = world
world.use_nodes = True
wbg = world.node_tree.nodes["Background"]
wbg.inputs[0].default_value = (lin(3), lin(4), lin(7), 1)                 # #030407
wbg.inputs[0].keyframe_insert("default_value", frame=F_BIN1)
wbg.inputs[0].default_value = (0.0035, 0.008, 0.030, 1)                   # dark blue sky for the pull-back
wbg.inputs[0].keyframe_insert("default_value", frame=F_PULL - 6)


def link(ob):
    scn.collection.objects.link(ob)
    return ob


# ------------------------------------------------------------------ tile wall (one mesh, one box per pixel)
ii, jj = np.meshgrid(np.arange(N), np.arange(N))
cx = (ii.ravel() + 0.5) * TS - WALL / 2
cz = WALL / 2 - (jj.ravel() + 0.5) * TS            # row 0 = top of the photo
n = N * N
rng = np.random.default_rng(3)


def boxes(scale, push):
    h = TS * scale / 2
    corners = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], dtype=np.float32)      # x, z
    v = np.zeros((n, 8, 3), dtype=np.float32)
    for k in range(4):
        v[:, k, 0] = cx + corners[k, 0] * h; v[:, k, 2] = cz + corners[k, 1] * h; v[:, k, 1] = -DEPTH - push   # front
        v[:, k + 4, 0] = cx + corners[k, 0] * h; v[:, k + 4, 2] = cz + corners[k, 1] * h; v[:, k + 4, 1] = 0.0   # back
    return v.reshape(-1, 3)


base = boxes(1.0, np.zeros(n, dtype=np.float32))
gap = boxes(0.90, rng.random(n).astype(np.float32) * 0.012)
faces = []
for t in range(n):
    o = t * 8
    faces.append((o, o + 1, o + 2, o + 3))                          # front (faces -Y)
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
        faces.append((o + b, o + a, o + a + 4, o + b + 4))          # sides
me = bpy.data.meshes.new("TileWall")
me.from_pydata(base.tolist(), [], faces)
uvl = me.uv_layers.new(name="UV")
uv = np.zeros((len(me.loops), 2), dtype=np.float32)
mat_idx = np.zeros(len(me.polygons), dtype=np.int32)
u0 = ii.ravel() / N; v1 = 1 - jj.ravel() / N
quad = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=np.float32)
for t in range(n):
    fl = t * 5 * 4                                    # first loop of this tile's front face
    uv[fl:fl + 4, 0] = u0[t] + quad[:, 0] / N
    uv[fl:fl + 4, 1] = (v1[t] - 1 / N) + quad[:, 1] / N
    uv[fl + 4:fl + 20] = (u0[t] + 0.5 / N, v1[t] - 0.5 / N)
    mat_idx[t * 5 + 1:t * 5 + 5] = 1
uvl.data.foreach_set("uv", uv.ravel())
me.polygons.foreach_set("material_index", mat_idx)
wall = link(bpy.data.objects.new("TileWall", me))
wall.shape_key_add(name="Basis")
sk = wall.shape_key_add(name="Gap")
sk.data.foreach_set("co", gap.ravel())
for f, v in [(F_FRAME, 0.0), (F_FRAME + 26, 1.0)]:
    sk.value = v
    sk.keyframe_insert("value", frame=f)

# ---- front material: photo -> glowing tiles; numbers -> binary
m = bpy.data.materials.new("TileFront")
m.use_nodes = True
nt = m.node_tree
for nd in list(nt.nodes):
    nt.nodes.remove(nd)
out = nt.nodes.new("ShaderNodeOutputMaterial")


def tex(name, interp="Linear", cs="sRGB"):
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(TEX(name))
    t.image.colorspace_settings.name = cs
    t.interpolation = interp
    return t


def value(name, keys):
    v = nt.nodes.new("ShaderNodeValue")
    v.label = v.name = name
    for f, val in keys:
        v.outputs[0].default_value = val
        v.outputs[0].keyframe_insert("default_value", frame=f)
    return v


def math_node(op, a=None, b=None, c=None):
    nd = nt.nodes.new("ShaderNodeMath")
    nd.operation = op
    for i, x in enumerate((a, b, c)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            nd.inputs[i].default_value = x
        else:
            nt.links.new(x, nd.inputs[i])
    return nd.outputs[0]


photo = tex("photo_2k.png", "Cubic")
nums = tex("tiles_numbers.png", "Cubic", "Non-Color")
bins = tex("tiles_binary.png", "Cubic", "Non-Color")
tilecol = tex("tile_colors_64.png", "Closest")
tilehue = tex("tile_hue_64.png", "Closest")

tile_mix = value("tile_mix", [(F_FRAME + 2, 0.0), (F_FRAME + 24, 1.0)])
bin_prog = value("bin_progress", [(F_BIN0, 0.0), (F_BIN1, 1.0)])

# per-tile delay for the numbers -> binary wave (snapped to the tile grid so a tile flips as a whole)
tc = nt.nodes.new("ShaderNodeTexCoord")
snap = nt.nodes.new("ShaderNodeVectorMath"); snap.operation = "SNAP"
snap.inputs[1].default_value = (TS, TS, TS)
nt.links.new(tc.outputs["Object"], snap.inputs[0])
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(snap.outputs[0], sep.inputs[0])
noise = nt.nodes.new("ShaderNodeTexWhiteNoise")
nt.links.new(snap.outputs[0], noise.inputs["Vector"])
# delay in 0..0.7: sweeps up-left across the wall, plus a little per-tile randomness
d1 = math_node("MULTIPLY_ADD", sep.outputs["X"], -0.16, 0.36)
d2 = math_node("MULTIPLY_ADD", sep.outputs["Z"], 0.16, d1)
d3 = math_node("MULTIPLY_ADD", noise.outputs["Value"], 0.10, d2)
ph = math_node("MULTIPLY_ADD", bin_prog.outputs[0], 1.75, None)
ph_nd = ph.node; ph_nd.inputs[2].default_value = 0.0
loc = math_node("SUBTRACT", ph, d3)
fac = math_node("MULTIPLY", loc, 4.0)
fac.node.use_clamp = True
# glyph mask: numbers fade out, binary fades in, with a bright flash at the switch
mask = nt.nodes.new("ShaderNodeMix"); mask.data_type = "FLOAT"
nt.links.new(fac, mask.inputs["Factor"])
nt.links.new(nums.outputs["Color"], mask.inputs["A"])
nt.links.new(bins.outputs["Color"], mask.inputs["B"])
flash = math_node("MULTIPLY", math_node("SUBTRACT", 1.0, math_node("ABSOLUTE", math_node("MULTIPLY_ADD", fac, 2.0, -1.0))), 0.55)
lit = math_node("ADD", mask.outputs["Result"], math_node("MULTIPLY", flash, mask.outputs["Result"]))
ramp = nt.nodes.new("ShaderNodeValToRGB")
cr = ramp.color_ramp
cr.elements[0].position, cr.elements[0].color = 0.0, (0.0, 0.002, 0.006, 1)
cr.elements[1].position, cr.elements[1].color = 1.0, (0.80, 0.97, 1.0, 1)
e = cr.elements.new(0.45); e.color = (0.02, 0.42, 0.95, 1)
e = cr.elements.new(0.12); e.color = (0.004, 0.045, 0.14, 1)
nt.links.new(lit, ramp.inputs["Fac"])
# a hint of the photo's own colour stays in the tile glow
tint = nt.nodes.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "ADD"
tint.inputs["Factor"].default_value = 0.07
nt.links.new(ramp.outputs["Color"], tint.inputs["A"])
nt.links.new(tilecol.outputs["Color"], tint.inputs["B"])
# optional: tiles keep the photo's own colour (saturated tile colour x glyph brightness)
hsv = nt.nodes.new("ShaderNodeHueSaturation")
hsv.inputs["Hue"].default_value = 0.535
hsv.inputs["Saturation"].default_value = 1.4
hsv.inputs["Value"].default_value = 1.9
nt.links.new(tilehue.outputs["Color"], hsv.inputs["Color"])
colglow = nt.nodes.new("ShaderNodeMix"); colglow.data_type = "RGBA"; colglow.blend_type = "MULTIPLY"
colglow.inputs["Factor"].default_value = 1.0
nt.links.new(hsv.outputs["Color"], colglow.inputs["A"])
lit_rgb = nt.nodes.new("ShaderNodeCombineColor")
for k in range(3):
    nt.links.new(lit, lit_rgb.inputs[k])
nt.links.new(lit_rgb.outputs[0], colglow.inputs["B"])
# colour mode: keep some of the blue glow underneath and add the photo colour on top (numbers stay bright)
dim = nt.nodes.new("ShaderNodeVectorMath"); dim.operation = "SCALE"
dim.inputs["Scale"].default_value = 1.0 - 0.85 * args.color
nt.links.new(tint.outputs["Result"], dim.inputs[0])
cmix = nt.nodes.new("ShaderNodeMix"); cmix.data_type = "RGBA"; cmix.blend_type = "ADD"
cmix.inputs["Factor"].default_value = args.color
nt.links.new(dim.outputs["Vector"], cmix.inputs["A"])
nt.links.new(colglow.outputs["Result"], cmix.inputs["B"])
glow_em = nt.nodes.new("ShaderNodeEmission")
glow_em.inputs["Strength"].default_value = 2.0
nt.links.new(cmix.outputs["Result"], glow_em.inputs["Color"])
# photo stage: flat pixel colour blends from the sharp photo to one colour per tile, then to the glow look
pix = nt.nodes.new("ShaderNodeMix"); pix.data_type = "RGBA"
pm = math_node("MULTIPLY", tile_mix.outputs[0], 2.0); pm.node.use_clamp = True
nt.links.new(pm, pix.inputs["Factor"])
nt.links.new(photo.outputs["Color"], pix.inputs["A"])
nt.links.new(tilecol.outputs["Color"], pix.inputs["B"])
# --- scanner: glow band at the line; just-scanned area shows the cat's outlines and a faint pixel grid
edges = tex("photo_edges.png", "Cubic", "Non-Color")
scan_z = value("scan_z", [(F_SCAN0, WALL / 2 + 0.08), (F_SCAN1, -WALL / 2 - 0.08), (F_SCAN1 + 14, -WALL / 2 - 2.5)])
raw = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(tc.outputs["Object"], raw.inputs[0])
dz = math_node("SUBTRACT", raw.outputs["Z"], scan_z.outputs[0])            # > 0: already scanned
band = math_node("POWER", 2.718, math_node("MULTIPLY", math_node("ABSOLUTE", dz), -38.0))
above = math_node("GREATER_THAN", dz, 0.0)
trail = math_node("MULTIPLY", above, math_node("POWER", 2.718, math_node("MULTIPLY", dz, -2.6)))
gx = math_node("FRACT", math_node("DIVIDE", raw.outputs["X"], TS))
gz = math_node("FRACT", math_node("DIVIDE", raw.outputs["Z"], TS))
grid = math_node("MAXIMUM", math_node("LESS_THAN", math_node("MINIMUM", gx, math_node("SUBTRACT", 1.0, gx)), 0.05),
                 math_node("LESS_THAN", math_node("MINIMUM", gz, math_node("SUBTRACT", 1.0, gz)), 0.05))
detail = math_node("ADD", math_node("MULTIPLY", edges.outputs["Color"], 1.5), math_node("MULTIPLY", grid, 0.16))
scan_amt = math_node("ADD", math_node("MULTIPLY", band, 0.9), math_node("MULTIPLY", trail, detail))
scan_rgb = nt.nodes.new("ShaderNodeMix"); scan_rgb.data_type = "RGBA"
scan_rgb.inputs["A"].default_value = (0, 0, 0, 1)
scan_rgb.inputs["B"].default_value = (0.20, 0.85, 1.0, 1)
nt.links.new(scan_amt, scan_rgb.inputs["Factor"])
scanned = nt.nodes.new("ShaderNodeMix"); scanned.data_type = "RGBA"; scanned.blend_type = "ADD"
scanned.inputs["Factor"].default_value = 1.0
nt.links.new(pix.outputs["Result"], scanned.inputs["A"])
nt.links.new(scan_rgb.outputs["Result"], scanned.inputs["B"])
photo_em = nt.nodes.new("ShaderNodeEmission")
nt.links.new(scanned.outputs["Result"], photo_em.inputs["Color"])
gm = math_node("MULTIPLY_ADD", tile_mix.outputs[0], 2.0, -1.0); gm.node.use_clamp = True
mixs = nt.nodes.new("ShaderNodeMixShader")
nt.links.new(gm, mixs.inputs[0])
nt.links.new(photo_em.outputs[0], mixs.inputs[1])
nt.links.new(glow_em.outputs[0], mixs.inputs[2])
nt.links.new(mixs.outputs[0], out.inputs["Surface"])
me.materials.append(m)

side = bpy.data.materials.new("TileSide")
side.use_nodes = True
sb = side.node_tree.nodes["Principled BSDF"]
sb.inputs["Base Color"].default_value = (0.006, 0.012, 0.022, 1)
sb.inputs["Roughness"].default_value = 0.35
sb.inputs["Metallic"].default_value = 0.7
me.materials.append(side)


def emissive(name, color, strength, keys=None):
    mm = bpy.data.materials.new(name)
    mm.use_nodes = True
    ntm = mm.node_tree
    for nd in list(ntm.nodes):
        ntm.nodes.remove(nd)
    o = ntm.nodes.new("ShaderNodeOutputMaterial")
    em = ntm.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    ntm.links.new(em.outputs[0], o.inputs["Surface"])
    if keys:
        for f, s in keys:
            em.inputs["Strength"].default_value = s
            em.inputs["Strength"].keyframe_insert("default_value", frame=f)
    return mm


def strip(name, loc, sx, sz, mat):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = (math.radians(90), 0, 0)
    o.scale = (sx, sz, 1)
    o.data.materials.append(mat)
    o.visible_shadow = False
    return o


# thin frame around the photo (fades as the tiles take over)
fm = emissive("FrameLine", (0.55, 0.62, 0.70), 0.0, [(F_SCAN1, 0.0), (F_FRAME - 6, 0.55), (F_FRAME + 4, 0.55), (F_FRAME + 20, 0.0)])
E = WALL / 2 + 0.012
for nm, loc, sx, sz in [("T", (0, -DEPTH - 0.004, E), WALL + 0.036, 0.012), ("B", (0, -DEPTH - 0.004, -E), WALL + 0.036, 0.012),
                        ("L", (-E, -DEPTH - 0.004, 0), 0.012, WALL + 0.036), ("R", (E, -DEPTH - 0.004, 0), 0.012, WALL + 0.036)]:
    strip("Frame" + nm, loc, sx, sz, fm)

# scan line: bright cyan bar sweeping top -> bottom with a soft trailing glow
sm = emissive("ScanLine", (0.25, 0.85, 1.0), 0.0, [(F_SCAN0 - 3, 0.0), (F_SCAN0, 14.0), (F_SCAN1, 14.0), (F_SCAN1 + 4, 0.0)])
bar = strip("ScanBar", (0, -DEPTH - 0.02, 0), WALL * 1.02, 0.007, sm)
for f, z in [(F_SCAN0, WALL / 2 + 0.08), (F_SCAN1, -WALL / 2 - 0.08)]:
    bar.location.z = z
    bar.keyframe_insert("location", frame=f)

# soft blue light so the tile edges catch highlights in the close-ups
for nm, loc, col, pw_ in [("Rim1", (-3, -2.5, 3.5), (0.1, 0.5, 1.0), 260), ("Rim2", (3.5, -1.5, -2.5), (0.05, 0.3, 1.0), 200)]:
    ld = bpy.data.lights.new(nm, "AREA")
    ld.size, ld.color = 3, col
    for f, p in [(F_FRAME, 0.0), (F_TILES, pw_)]:
        ld.energy = p
        ld.keyframe_insert("energy", frame=f)
    lo = link(bpy.data.objects.new(nm, ld))
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

# ------------------------------------------------------------------ camera path (matched to the reference angles)
cd = bpy.data.cameras.new("Cam")
cd.sensor_width, cd.sensor_fit = 36, "HORIZONTAL"
cd.clip_start = 0.01
cam = link(bpy.data.objects.new("Camera", cd))
scn.camera = cam
CLOSE_T = Vector((0.36, 0.0, 0.80))        # on the cat: cheek / chest edge (bright numbers next to dark ones)
KEYS = [  # frame, camera location, look-at target, roll (deg), lens, f-stop
    (1,       (0.20, -2.55, 0.28), (0.20, 0, 0.28), 0, 50, 22),          # close on the cat, photo fills the frame
    (F_SCAN1, (0.16, -2.75, 0.22), (0.16, 0, 0.22), 0, 50, 22),
    (F_FRAME, (0.0, -6.45, -0.38), (0.0, 0, -0.38), 0, 50, 22),          # square frame, straight on
    (F_FRAME + 4, (0.0, -6.45, -0.38), (0.0, 0, -0.38), 0, 50, 22),
    (F_TILES, (0.10, -1.95, -1.45), (0.10, 0, -0.15), 0, 50, 22),         # low, looking up the wall
    (F_CLOSE, tuple(CLOSE_T + Vector((0.07, -0.40, -0.56))), tuple(CLOSE_T), -3, 40, 5.6),      # close-up: numbers
    (F_BIN1,  tuple(CLOSE_T + Vector((0.09, -0.38, -0.50))), tuple(CLOSE_T + Vector((0.02, 0, 0.05))), -3, 40, 5.6),   # same angle: binary
    (F_PULL,  (2.0, -1.75, -1.6), (0.35, 0, 0.6), 30, 35, 22),             # diagonal slope against the sky
]


def cam_at(f):
    for (f0, l0, t0, r0, z0, a0), (f1, l1, t1, r1, z1, a1) in zip(KEYS, KEYS[1:]):
        if f0 <= f <= f1:
            k = smooth((f - f0) / (f1 - f0)) if f1 > f0 else 0
            return (Vector(l0).lerp(Vector(l1), k), Vector(t0).lerp(Vector(t1), k), r0 + (r1 - r0) * k,
                    z0 + (z1 - z0) * k, math.exp(math.log(a0) + (math.log(a1) - math.log(a0)) * k))
    l, t, r, z, a = KEYS[-1][1:]
    return Vector(l), Vector(t), r, z, a


cd.dof.use_dof = True
for f in range(1, F_END + 1):
    loc_, tgt, roll, lens, fstop = cam_at(f)
    q = (tgt - loc_).to_track_quat("-Z", "Z")
    rot = (q.to_matrix() @ Matrix.Rotation(math.radians(roll), 3, "Z")).to_euler()
    cam.location, cam.rotation_euler = loc_, rot
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)
    cd.lens = lens
    cd.keyframe_insert("lens", frame=f)
    cd.dof.focus_distance = (tgt - loc_).length
    cd.dof.keyframe_insert("focus_distance", frame=f)
    cd.dof.aperture_fstop = fstop
    cd.dof.keyframe_insert("aperture_fstop", frame=f)

# scan bar and shader scan position move linearly, in lock step
def _fcurves(idb):
    ad = getattr(idb, "animation_data", None)
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    return [fc for layer in act.layers for st in layer.strips for bag in st.channelbags for fc in bag.fcurves]


for idb in (bar, m.node_tree):
    for fc in _fcurves(idb):
        if "location" in fc.data_path or "scan_z" in fc.data_path:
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
