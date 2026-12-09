"""Optical-glass sphere on pure black (Cycles). Orthographic side view; the sphere has radius 1 and sits at the origin.
usage: render_glass_sphere.py OUT.png [size_px=1400]   -> square image, sphere radius = 0.40 * size"""
import bpy, sys, math, os
from mathutils import Vector
OUT = sys.argv[1]; SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 1400
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 256; sc.cycles.use_denoising = True
sc.render.resolution_x = sc.render.resolution_y = SIZE; sc.render.film_transparent = False
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0.0     # pure black
bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=1); sph = bpy.context.object; bpy.ops.object.shade_smooth()
m = bpy.data.materials.new('glass'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
o = nt.nodes.new('ShaderNodeOutputMaterial'); g = nt.nodes.new('ShaderNodeBsdfGlass'); g.inputs['IOR'].default_value = 1.5; g.inputs['Roughness'].default_value = 0.0
nt.links.new(g.outputs[0], o.inputs['Surface']); sph.data.materials.append(m)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.5; cam.location = (0, -10, 0); cam.rotation_euler = (math.radians(90), 0, 0)
def strip(name, loc, sx, sy, energy, col):                       # soft strip lights seen only as reflections and edge glow in the glass
    d = bpy.data.lights.new(name, 'AREA'); d.shape = 'RECTANGLE'; d.size = sx; d.size_y = sy; d.energy = energy; d.color = col
    ob = bpy.data.objects.new(name, d); sc.collection.objects.link(ob); ob.location = loc
    ob.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); ob.visible_camera = False
strip('top', (0.0, -1.5, 6.0), 7.0, 0.5, 900, (0.80, 0.90, 1.0))
strip('left', (-6.0, -2.5, 1.0), 0.45, 7.0, 700, (1.0, 1.0, 1.0))
strip('right', (6.0, -1.0, -1.5), 0.35, 6.0, 420, (0.62, 0.78, 1.0))
strip('back', (0.0, 7.0, -3.5), 9.0, 0.6, 500, (0.70, 0.84, 1.0))
strip('front', (-2.2, -7.0, 3.6), 0.9, 0.9, 260, (1.0, 1.0, 1.0))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); sys.stdout.flush(); os._exit(0)
