"""Render the uploaded space shuttle as a transparent still layer (it is moved in 2D when compositing).
Usage: python render_shuttle_layer.py GLB OUT.png [yaw_deg] [pitch_deg]"""
import bpy, math, sys
from mathutils import Vector
glb, out = sys.argv[1], sys.argv[2]
yaw = float(sys.argv[3]) if len(sys.argv) > 3 else 35
pitch = float(sys.argv[4]) if len(sys.argv) > 4 else 12
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=glb)
objs = [o for o in bpy.data.objects]
root = bpy.data.objects.new("Shuttle", None); sc.collection.objects.link(root)
for o in objs:
    if o.parent is None: o.parent = root
bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" for c in o.bound_box]
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
size = max(mx - mn); c = (mn + mx) / 2
print("DIMS", [round(v, 2) for v in (mx - mn)], "meshes", sum(o.type == "MESH" for o in objs), "anims", len(bpy.data.actions))
s = 2.0 / size
root.scale = (s, s, s); root.location = -c * s
piv = bpy.data.objects.new("Pivot", None); sc.collection.objects.link(piv)
root.parent = piv
piv.rotation_mode = "ZXY"                       # yaw first, then tilt toward the camera
piv.rotation_euler = (math.radians(pitch), 0, math.radians(yaw))
def light(loc, energy, color, size_):
    ld = bpy.data.lights.new("L", "AREA"); ld.energy = energy; ld.color = color; ld.size = size_
    o = bpy.data.objects.new("L", ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
light((-3, 1.0, -4), 900, (1.0, 0.72, 0.42), 4)      # glow from the disk below-left
light((-4, -1, 1), 250, (1.0, 0.8, 0.6), 3)
light((3, -4, 3), 60, (0.6, 0.7, 1.0), 4)             # faint starlight fill
cd = bpy.data.cameras.new("C"); cd.lens = 85
cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam)
cam.location = (0, -6.5, 0); cam.rotation_euler = (math.radians(90), 0, 0); sc.camera = cam
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.01, 0.01, 0.012, 1)
r = sc.render; r.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 48; sc.cycles.use_denoising = True
r.film_transparent = True; r.image_settings.color_mode = "RGBA"; r.resolution_x, r.resolution_y = 900, 900
r.filepath = out; bpy.ops.render.render(write_still=True)
