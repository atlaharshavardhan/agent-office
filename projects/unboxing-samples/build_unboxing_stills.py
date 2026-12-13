"""Sample unboxing stills (generic concept phone). Run with the bpy venv python."""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
OUT = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = 96
S.cycles.use_denoising = True
S.render.resolution_x, S.render.resolution_y = 1080, 1920
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)

def mat(name, color, metallic=0, rough=0.5, emit=None, coat=0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metallic; b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = (*emit[0], 1); b.inputs['Emission Strength'].default_value = emit[1]
    return m
M_body = mat('body', (0.015, 0.04, 0.13), 0.85, 0.28, coat=0.6)
M_isle = mat('isle', (0.01, 0.02, 0.06), 0.9, 0.18, coat=1)
M_ring = mat('ring', (0.9, 0.65, 0.25), 1, 0.2)
M_lens = mat('lens', (0.002, 0.002, 0.004), 0.2, 0.03, coat=1)
M_box = mat('box', (0.012, 0.012, 0.014), 0, 0.55)
M_in = mat('boxin', (0.05, 0.04, 0.03), 0, 0.6)
M_gold = mat('gold', (1.0, 0.72, 0.28), 1, 0.25, emit=((1, 0.6, 0.15), 0.6))
M_floor = mat('floor', (0.008, 0.009, 0.012), 0, 0.18)

def box(name, size, loc, bevel=0.0, m=None, segs=6):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new('bev', 'BEVEL'); mod.width = bevel; mod.segments = segs
        bpy.ops.object.shade_smooth()
    if m: o.data.materials.append(m)
    return o

def shell(name, size, drop_top, m, thick=0.03):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bm = bmesh.new(); bm.from_mesh(o.data)
    f = [f for f in bm.faces if (f.normal.z > 0.9 if drop_top else f.normal.z < -0.9)]
    bmesh.ops.delete(bm, geom=f, context='FACES'); bm.to_mesh(o.data); bm.free()
    sm = o.modifiers.new('sol', 'SOLIDIFY'); sm.thickness = thick; sm.offset = 1
    o.data.materials.append(m)
    return o

# floor
bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(M_floor)
# box base + lid
base = shell('base', (1.05, 1.95, 0.36), True, M_box); base.location = (0, 0, 0.18)
tray = box('tray', (0.98, 1.88, 0.02), (0, 0, 0.06), m=M_in)
lid = shell('lid', (1.13, 2.03, 0.16), False, M_box)
bpy.ops.object.text_add(); t = bpy.context.object; t.data.body = 'CONCEPT'
t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.size = 0.16; t.data.extrude = 0.004
t.data.materials.append(M_gold); t.parent = lid; t.location = (0, 0, 0.082)
# phone (back faces +Z when flat)
ph = box('phone', (0.76, 1.62, 0.085), (0, 0, 0), bevel=0.04, m=M_body, segs=8)
isle = box('isle', (0.34, 0.34, 0.03), (-0.17, 0.57, 0.05), bevel=0.012, m=M_isle); isle.parent = ph
for i, (x, y) in enumerate([(-0.25, 0.65), (-0.09, 0.65), (-0.25, 0.49)]):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.062, depth=0.03, location=(x, y, 0.062), vertices=64)
    r = bpy.context.object; r.data.materials.append(M_ring); bpy.ops.object.shade_smooth(); r.parent = ph
    bpy.ops.mesh.primitive_cylinder_add(radius=0.048, depth=0.034, location=(x, y, 0.063), vertices=64)
    l = bpy.context.object; l.data.materials.append(M_lens); bpy.ops.object.shade_smooth(); l.parent = ph
bpy.ops.mesh.primitive_cylinder_add(radius=0.022, depth=0.03, location=(-0.09, 0.49, 0.052), vertices=32)
fl = bpy.context.object; fl.data.materials.append(mat('flash', (1, 0.95, 0.8), 0, 0.3, emit=((1, 0.9, 0.7), 2))); fl.parent = ph

def area(name, loc, target, power, color, size):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = power; d.color = color; d.size = size
    o = bpy.data.objects.new(name, d); S.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o
glow = area('glow', (0, 0, 0.1), (0, 0, 2), 220, (1.0, 0.62, 0.22), 0.9)
key = area('key', (1.5, -3.5, 4.0), (0, 0, 1.0), 420, (1.0, 0.93, 0.85), 2.5)
rimL = area('rimL', (-3.0, 2.5, 2.5), (0, 0, 1.1), 1400, (0.25, 0.5, 1.0), 1.5)
rimR = area('rimR', (3.0, 2.8, 1.8), (0, 0, 1.1), 900, (0.35, 0.6, 1.0), 1.2)

cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); S.collection.objects.link(cam); S.camera = cam
def aim(loc, target, lens, fstop=None):
    cam.location = loc; cd.lens = lens
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cd.dof.use_dof = fstop is not None
    if fstop: cd.dof.focus_object = ph; cd.dof.aperture_fstop = fstop

def shot(name, anchors=None):
    if os.environ.get('ONLY') and os.environ['ONLY'] not in name: return
    bpy.context.view_layer.update()
    S.render.filepath = os.path.join(OUT, name + '_raw.png'); bpy.ops.render.render(write_still=True)
    if anchors:
        pts = {}
        for k, local in anchors.items():
            c = world_to_camera_view(S, cam, ph.matrix_world @ Vector(local))
            pts[k] = [c.x * 1080, (1 - c.y) * 1920]
        json.dump(pts, open(os.path.join(OUT, name + '_anchors.json'), 'w'))

R = math.radians
# 1 hook: lid lifting, phone rising out of glowing box
lid.location = (0.25, 2.45, 0.08); lid.rotation_euler = (0, 0, R(14))
ph.location = (0, -0.05, 0.95); ph.rotation_euler = (R(38), 0, R(-6))
aim((0.6, -5.2, 3.6), (0, 0.1, 1.05), 50)
shot('01_hook_box_opens')
# 2 hero: phone floating, box blurred below
lid.location = (0, 0, -5); glow.data.energy = 120
ph.location = (0, 0, 1.55); ph.rotation_euler = (R(72), R(0), R(24))
aim((0.3, -4.6, 2.2), (0, 0, 1.45), 62, 0.6)
shot('02_hero_reveal')
# 3 specs: phone facing camera for callouts
ph.rotation_euler = (R(78), 0, R(-14)); ph.location = (0, 0, 1.6)
aim((0, -4.8, 2.0), (0, 0, 1.55), 62, 0.6)
shot('03_specs', {'camera': (-0.17, 0.57, 0.06), 'chip': (0.12, 0.15, 0.045), 'battery': (0, -0.35, 0.045), 'display': (0.38, -0.6, 0.0), 'charge': (0, -0.81, 0.0)})
