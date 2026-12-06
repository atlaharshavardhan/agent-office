"""Procedural chibi astronaut (InvisiTech black hole Short hero).

Run:  <venv>/bin/python build_astronaut.py [preview.png] [samples]
Writes astronaut.blend and astronaut.glb next to this script.
Character is built facing -Y in a local frame, parented to an empty 'Astronaut'.
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PNG = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "preview.png")
SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 96

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

ROOT = bpy.data.objects.new("Astronaut", None)
scene.collection.objects.link(ROOT)

# ---------------------------------------------------------------- materials
def mat(name, color, rough=0.45, emit=None, strength=0.0, metal=0.0, coat=0.25):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m

M = {
    "skin":   mat("Skin", (0.93, 0.88, 0.84), 0.5, coat=0.1),
    "suit":   mat("Suit", (0.62, 0.64, 0.68), 0.5),
    "suitlt": mat("SuitLight", (0.82, 0.84, 0.87), 0.45),
    "dark":   mat("DarkGrey", (0.07, 0.075, 0.09), 0.5),
    "glove":  mat("Glove", (0.16, 0.17, 0.2), 0.55),
    "hair":   mat("Hair", (0.045, 0.028, 0.02), 0.55, coat=0.3),
    "black":  mat("Black", (0.01, 0.01, 0.012), 0.3),
    "orange": mat("Orange", (0.95, 0.38, 0.08), 0.4),
    "cyan":   mat("CyanGlow", (0.1, 0.8, 1.0), 0.3, emit=(0.15, 0.85, 1.0), strength=6),
    "oglow":  mat("OrangeGlow", (1.0, 0.45, 0.1), 0.3, emit=(1.0, 0.42, 0.08), strength=6),
    "lens":   mat("Lens", (0.02, 0.15, 0.35), 0.05, emit=(0.05, 0.35, 0.8), strength=0.6, coat=1.0),
    "planet": mat("Planet", (0.1, 0.45, 0.95), 0.35),
    "white":  mat("White", (0.92, 0.93, 0.95), 0.45),
    "blue":   mat("Blue", (0.08, 0.35, 0.85), 0.4),
    "cloth":  mat("Cloth", (0.85, 0.86, 0.88), 0.8, coat=0.0),
}

# ---------------------------------------------------------------- helpers
def finish(o, m, sub=2, smooth=True, parent=ROOT):
    o.data.materials.clear()
    o.data.materials.append(M[m])
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    if sub:
        s = o.modifiers.new("Sub", "SUBSURF")
        s.levels = sub
        s.render_levels = sub
    o.parent = parent
    return o

def sphere(loc, scale, m, rot=(0, 0, 0), sub=1, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = scale
    return finish(o, m, sub)

def rbox(loc, scale, m, rot=(0, 0, 0), bevel=0.35, sub=2):
    """Rounded box: cube + bevel + subsurf gives a soft toy look."""
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bv = o.modifiers.new("Bev", "BEVEL")
    bv.width = min(scale) * bevel
    bv.segments = 3
    return finish(o, m, sub)

def torus(loc, R, r, m, rot=(0, 0, 0), scale=(1, 1, 1), sub=1):
    bpy.ops.mesh.primitive_torus_add(location=loc, rotation=rot, major_radius=R, minor_radius=r,
                                     major_segments=48, minor_segments=12)
    o = bpy.context.object
    o.scale = scale
    return finish(o, m, sub)

def cyl(loc, r, depth, m, rot=(0, 0, 0), sub=0, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    return finish(o, m, sub, smooth=True)

def align(o, direction):
    """Point the object's local Z along direction."""
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector(direction).normalized().to_track_quat("Z", "Y")

def limb(p1, p2, r1, r2, m, joint=True):
    """Tapered capsule between two points (cone + end spheres)."""
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=r1, radius2=r2, depth=d.length,
                                    location=(p1 + p2) / 2)
    o = bpy.context.object
    align(o, d)
    finish(o, m, 1)
    if joint:
        sphere(p1, (r1,) * 3, m)
        sphere(p2, (r2,) * 3, m)
    return o

def ring_on(p1, p2, t, r, thick, m):
    """Glowing band around a limb at fraction t along p1->p2."""
    p1, p2 = Vector(p1), Vector(p2)
    o = torus(p1.lerp(p2, t), r, thick, m)
    align(o, p2 - p1)
    return o

# ---------------------------------------------------------------- head
HEAD = Vector((0, 0, 2.34))
sphere(HEAD, (0.56, 0.52, 0.53), "skin", sub=2, seg=32)

# face (on -Y side)
for sx in (-1, 1):
    e = sphere((sx * 0.15, -0.47, 2.32), (0.068, 0.035, 0.105), "black", rot=(math.radians(8), 0, 0))
    sphere((sx * 0.15 + 0.02, -0.5, 2.37), (0.018, 0.008, 0.024), "white")       # eye highlight
    sphere((sx * 0.155, -0.465, 2.5), (0.075, 0.022, 0.024), "black", rot=(0.2, sx * -0.25, 0), sub=2)
sphere((0.0, -0.505, 2.16), (0.055, 0.03, 0.065), "black")                         # "o" mouth
sphere((0.0, -0.52, 2.15), (0.03, 0.01, 0.035), "hair")                            # inner mouth
for sx in (-1, 1):                                                                  # ears
    sphere((sx * 0.55, 0.0, 2.3), (0.06, 0.1, 0.12), "skin")

# hair: chunky toy-like clumps on top and back
clumps = [((0.0, 0.05, 2.78), (0.42, 0.42, 0.2), (0, 0, 0)),
          ((-0.25, -0.12, 2.74), (0.2, 0.22, 0.14), (0.3, 0.2, 0)),
          ((0.22, -0.15, 2.76), (0.2, 0.2, 0.14), (0.3, -0.3, 0)),
          ((0.05, -0.28, 2.72), (0.22, 0.14, 0.12), (0.6, 0, 0.2)),
          ((-0.4, 0.1, 2.6), (0.16, 0.3, 0.22), (0, 0.4, 0)),
          ((0.42, 0.1, 2.62), (0.15, 0.3, 0.2), (0, -0.4, 0)),
          ((0.0, 0.35, 2.55), (0.4, 0.22, 0.3), (0.3, 0, 0)),
          ((-0.2, 0.3, 2.35), (0.25, 0.2, 0.25), (0, 0, 0)),
          ((0.2, 0.3, 2.35), (0.25, 0.2, 0.25), (0, 0, 0)),
          ((-0.15, -0.38, 2.62), (0.16, 0.1, 0.1), (0.9, 0.3, 0)),
          ((0.15, -0.38, 2.63), (0.16, 0.1, 0.1), (0.9, -0.3, 0))]
for loc, sc, rot in clumps:
    sphere(loc, sc, "hair", rot=rot)

# goggles pushed up on the forehead
strap = torus((0, 0.02, 2.62), 0.555, 0.05, "dark", rot=(math.radians(-22), 0, 0), scale=(1, 0.97, 1))
for sx in (-1, 1):
    c = Vector((sx * 0.2, -0.4, 2.76))
    fr = cyl(c, 0.17, 0.11, "dark", sub=1)
    align(fr, (sx * 0.3, -1, 0.8))
    ln = sphere(c + Vector((sx * 0.012, -0.045, 0.025)), (0.145, 0.145, 0.06), "lens")
    ln.rotation_mode = "QUATERNION"
    ln.rotation_quaternion = fr.rotation_quaternion
    rim = torus(c + Vector((sx * 0.012, -0.05, 0.03)), 0.15, 0.014, "cyan")
    rim.rotation_mode = "QUATERNION"
    rim.rotation_quaternion = fr.rotation_quaternion
rbox((0, -0.45, 2.74), (0.06, 0.05, 0.05), "dark", bevel=0.4)                       # bridge

# ---------------------------------------------------------------- torso
rbox((0, 0, 1.43), (0.37, 0.28, 0.36), "suitlt", bevel=0.95, sub=3)                          # chest
rbox((0, 0.01, 1.12), (0.33, 0.25, 0.14), "suit", bevel=0.6)                          # hips
torus((0, 0, 1.82), 0.2, 0.07, "suit", scale=(1.1, 0.95, 1))                          # neck collar
torus((0, 0, 1.79), 0.24, 0.018, "cyan", scale=(1.1, 0.95, 1))
torus((0, 0, 1.2), 0.355, 0.04, "dark", scale=(1.05, 0.8, 1))                         # belt
rbox((0, -0.3, 1.2), (0.09, 0.03, 0.055), "orange", bevel=0.4)                        # buckle
for sx in (-1, 1):
    rbox((sx * 0.22, -0.28, 1.2), (0.045, 0.025, 0.04), "orange", bevel=0.4)
    sphere((sx * 0.37, 0.0, 1.72), (0.17, 0.17, 0.11), "orange", rot=(0, sx * 0.5, 0))  # shoulder pads
    rbox((sx * 0.25, -0.27, 1.5), (0.04, 0.02, 0.035), "cyan", bevel=0.3)              # chest lights
    limb((sx * 0.36, -0.2, 1.1), (sx * 0.36, -0.2, 1.68), 0.012, 0.012, "cyan", joint=False)  # side seams

# chest badge: planet with ring
rbox((0, -0.285, 1.45), (0.13, 0.03, 0.1), "dark", bevel=0.4)
sphere((0, -0.32, 1.45), (0.065, 0.03, 0.065), "planet")
ring = torus((0, -0.33, 1.45), 0.1, 0.01, "oglow", rot=(math.radians(90), math.radians(-20), 0), scale=(1, 0.35, 1))

# ---------------------------------------------------------------- legs (running)
legs = {
    1:  dict(hip=(0.17, -0.02, 1.02), knee=(0.2, -0.46, 0.76), ankle=(0.2, -0.36, 0.32), toe=(0, -1, -0.15)),
    -1: dict(hip=(-0.17, 0.02, 1.02), knee=(-0.2, 0.16, 0.58), ankle=(-0.22, 0.66, 0.42), toe=(0, -0.4, -0.9)),
}
for sx, L in legs.items():
    limb(L["hip"], L["knee"], 0.13, 0.115, "suitlt")
    limb(L["knee"], L["ankle"], 0.115, 0.1, "suitlt")
    k = Vector(L["knee"])
    sphere(k + Vector((0, -0.07, 0.0)) if sx == 1 else k + Vector((0, -0.08, -0.03)),
           (0.12, 0.11, 0.12), "dark")                                                  # knee pad
    ring_on(L["knee"], L["ankle"], 0.35, 0.112, 0.012, "cyan")
    ring_on(L["hip"], L["knee"], 0.5, 0.128, 0.01, "cyan")
    # boot
    a = Vector(L["ankle"])
    toe = Vector(L["toe"]).normalized()
    up = Vector((0, 0, 1)) if sx == 1 else Vector((0, -0.6, 0.5)).normalized()
    boot_c = a + toe * 0.1 - up * 0.06
    b = rbox(boot_c, (0.13, 0.22, 0.12), "white", bevel=0.6)
    m3 = Matrix((toe.cross(up).normalized(), -toe, up)).transposed()
    b.rotation_mode = "QUATERNION"
    b.rotation_quaternion = m3.to_quaternion()
    sole = rbox(boot_c - up * 0.1, (0.14, 0.23, 0.035), "blue", bevel=0.5)
    sole.rotation_mode = "QUATERNION"
    sole.rotation_quaternion = m3.to_quaternion()
    strip = rbox(boot_c + toe * 0.02 - up * 0.045, (0.141, 0.12, 0.012), "orange", bevel=0.3)
    strip.rotation_mode = "QUATERNION"
    strip.rotation_quaternion = m3.to_quaternion()
    cuff = torus(a, 0.11, 0.025, "white")
    align(cuff, up)
    glow = torus(a + up * 0.03, 0.112, 0.01, "cyan")
    align(glow, up)

# ---------------------------------------------------------------- arms
arms = {
    1:  dict(sh=(0.4, -0.02, 1.68), el=(0.64, -0.28, 1.6), wr=(0.8, -0.58, 1.72), reach=True),
    -1: dict(sh=(-0.4, 0.02, 1.68), el=(-0.54, -0.1, 1.42), wr=(-0.48, -0.32, 1.22), reach=False),
}
for sx, A in arms.items():
    limb(A["sh"], A["el"], 0.1, 0.09, "suitlt")
    limb(A["el"], A["wr"], 0.09, 0.085, "suitlt")
    sphere(A["el"], (0.1, 0.1, 0.1), "suit")
    ring_on(A["el"], A["wr"], 0.4, 0.088, 0.01, "cyan")
    w = Vector(A["wr"])
    d = (w - Vector(A["el"])).normalized()
    cuff = torus(w, 0.09, 0.03, "glove")
    align(cuff, d)
    glow = torus(w - d * 0.03, 0.093, 0.01, "cyan")
    align(glow, d)
    palm = w + d * 0.1
    sphere(palm, (0.1, 0.08, 0.11), "glove")
    # fingers: spread wide on the reaching hand, curled on the other
    side = d.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(d).normalized()
    if A["reach"]:
        for i, ang in enumerate((-0.5, -0.17, 0.17, 0.5)):
            fd = (d * math.cos(ang) + up * math.sin(ang)).normalized()
            base = palm + up * (ang * 0.12)
            limb(base, base + fd * 0.11, 0.036, 0.032, "glove")
        limb(palm - up * 0.05 + side * 0.04, palm - up * 0.12 + side * 0.1 + d * 0.05, 0.038, 0.034, "glove")
    else:
        for i, off in enumerate((-0.045, -0.015, 0.015, 0.045)):
            base = palm + up * off + d * 0.04
            limb(base, base + d * 0.06 + side * -0.05, 0.034, 0.032, "glove")

# ---------------------------------------------------------------- clock backpack
rbox((0, 0.34, 1.48), (0.29, 0.13, 0.31), "suit", bevel=0.5)
rbox((0, 0.43, 1.48), (0.2, 0.04, 0.22), "dark", bevel=0.5)
dial_dir = Vector((-1.0, -0.4, 0.05)).normalized()
DC = Vector((-0.34, 0.33, 1.5))
body = cyl(DC, 0.26, 0.12, "dark", sub=0)
align(body, dial_dir)
face = cyl(DC + dial_dir * 0.062, 0.215, 0.01, "black")
align(face, dial_dir)
for R, r, m in ((0.24, 0.024, "oglow"), (0.265, 0.032, "dark"), (0.215, 0.008, "cyan")):
    t = torus(DC + dial_dir * 0.066, R, r, m)
    align(t, dial_dir)
# ticks + hands
u = dial_dir.cross(Vector((0, 0, 1))).normalized()
v = u.cross(dial_dir).normalized()
fc = DC + dial_dir * 0.072
for i in range(12):
    a = i * math.tau / 12
    p = fc + (u * math.cos(a) + v * math.sin(a)) * 0.18
    s = 0.012 if i % 3 else 0.018
    sphere(p, (s, s, s), "cyan", sub=0, seg=8)
limb(fc, fc + v * 0.12, 0.012, 0.01, "cyan", joint=False)                             # minute hand (12)
limb(fc, fc + (u * math.cos(math.radians(-30)) + v * math.sin(math.radians(-30))) * 0.08,
     0.014, 0.012, "cyan", joint=False)                                                # hour hand (~4)
sphere(fc, (0.022, 0.022, 0.022), "cyan", sub=0)
# hose from pack to dial
bpy.ops.curve.primitive_bezier_curve_add()
hose = bpy.context.object
hose.data.bevel_depth = 0.025
hose.data.bevel_resolution = 4
pts = hose.data.splines[0].bezier_points
pts[0].co = (-0.2, 0.42, 1.78); pts[0].handle_left_type = pts[0].handle_right_type = "AUTO"
pts[1].co = (-0.36, 0.5, 1.64); pts[1].handle_left_type = pts[1].handle_right_type = "AUTO"
hose.data.materials.append(M["suit"])
hose.parent = ROOT
# small orange vents on pack
for sz in (-1, 1):
    rbox((0.22, 0.4, 1.48 + sz * 0.17), (0.05, 0.04, 0.03), "orange", bevel=0.4)

# ---------------------------------------------------------------- cloth flap (the bit you pinch)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=10, y_subdivisions=14, size=1)
cl = bpy.context.object
for vtx in cl.data.vertices:
    x, y = vtx.co.x, vtx.co.y + 0.5            # y: 0 (collar) -> 1 (tip)
    w = 0.22 * (1 - 0.45 * y)
    vtx.co = Vector((x * w * 2, 0.0, y * 0.55))
    vtx.co.y += 0.12 * math.sin(y * 2.4) + 0.05 * math.sin(x * 7 + y * 4)
    vtx.co.x += 0.04 * math.sin(y * 5)
cl.location = (-0.05, 0.25, 1.78)
cl.rotation_euler = (math.radians(-35), math.radians(10), math.radians(-15))
sol = cl.modifiers.new("Thick", "SOLIDIFY"); sol.thickness = 0.015
finish(cl, "cloth", sub=1)

# ---------------------------------------------------------------- pose the whole figure
ROOT.rotation_euler = (math.radians(4), math.radians(-8), math.radians(38))
ROOT.location = (0, 0, -1.4)

# ---------------------------------------------------------------- world, lights, camera
world = bpy.data.worlds.new("World"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)

def light(name, kind, loc, energy, color, size=1.0, target=(0, 0, 0.3)):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy; ld.color = color
    if kind == "AREA":
        ld.size = size
    o = bpy.data.objects.new(name, ld); scene.collection.objects.link(o)
    o.location = loc
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y")
    return o

light("Key", "AREA", (-2.5, -4.0, 3.0), 900, (1.0, 0.93, 0.85), size=3)
light("Fill", "AREA", (3.5, -3.0, 0.5), 180, (0.85, 0.9, 1.0), size=3)
light("RimBlueL", "AREA", (-3.0, 3.0, 2.5), 1400, (0.25, 0.55, 1.0), size=1.5)
light("RimBlueR", "AREA", (3.0, 3.0, 1.5), 900, (0.3, 0.6, 1.0), size=1.5)

cam_d = bpy.data.cameras.new("Cam"); cam_d.lens = 60
cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam)
cam.location = (0.2, -8.2, 1.2)
cam.rotation_mode = "QUATERNION"
cam.rotation_quaternion = (Vector((0.0, 0, 0.05)) - cam.location).to_track_quat("-Z", "Y")
scene.camera = cam

# ---------------------------------------------------------------- render + save
r = scene.render
r.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
r.resolution_x, r.resolution_y = 1080, 1350
r.film_transparent = False
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Punchy"
r.filepath = OUT_PNG

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "astronaut.blend"))
bpy.ops.render.render(write_still=True)
try:
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "astronaut.glb"), export_apply=True,
                              use_selection=False, export_lights=False, export_cameras=False)
except Exception as e:
    print("GLB export failed:", e)
print("DONE", OUT_PNG)
