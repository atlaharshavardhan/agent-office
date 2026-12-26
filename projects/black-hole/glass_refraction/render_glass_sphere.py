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
def soft(name, loc, sx, sy, strength, col):                     # softboxes with feathered edges: seen only as gentle reflections in the glass
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc); ob = bpy.context.object; ob.name = name; ob.scale = (sx, sy, 1)
    ob.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); ob.visible_camera = False
    mt = bpy.data.materials.new(name); mt.use_nodes = True; n = mt.node_tree; n.nodes.clear()
    out = n.nodes.new('ShaderNodeOutputMaterial'); em = n.nodes.new('ShaderNodeEmission'); tc = n.nodes.new('ShaderNodeTexCoord')
    mp = n.nodes.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (-0.5, -0.5, 0); gr = n.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'QUADRATIC_SPHERE'
    mp.inputs['Scale'].default_value = (2, 2, 2); mu = n.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = strength
    em.inputs['Color'].default_value = (*col, 1)
    n.links.new(tc.outputs['UV'], mp.inputs['Vector']); n.links.new(mp.outputs[0], gr.inputs['Vector']); n.links.new(gr.outputs['Fac'], mu.inputs[0])
    n.links.new(mu.outputs[0], em.inputs['Strength']); n.links.new(em.outputs[0], out.inputs['Surface']); ob.data.materials.append(mt)
soft('top', (0.0, -2.0, 6.0), 9.0, 2.2, 5.0, (0.82, 0.91, 1.0))
soft('left', (-6.5, -2.0, 0.8), 2.0, 8.0, 3.2, (1.0, 1.0, 1.0))
soft('right', (6.5, -0.5, -1.2), 1.6, 7.0, 2.6, (0.60, 0.78, 1.0))
soft('under', (0.0, 3.0, -6.0), 8.0, 2.0, 1.6, (0.66, 0.82, 1.0))
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); sys.stdout.flush(); os._exit(0)
