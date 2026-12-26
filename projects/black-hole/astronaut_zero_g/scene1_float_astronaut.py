"""Scene 1 rear-view floating astronaut (transparent RGBA layer) from astronaut-in-spacesuit-rigged.glb.
Rest pose + small hand-keyed weightless sway (no walk/run clip).
usage: scene1_float_astronaut.py GLB still OUT.png T | GLB anim DIR [first] [last]"""
import bpy, sys, math, os
from mathutils import Vector, Matrix
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
GLB, MODE = args[0], args[1]
DUR, FPS = 5.0, 30
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; arm.animation_data_clear()
for o in bpy.data.objects:
    if o.name.startswith('Icosphere'): o.hide_render = True
root = bpy.data.objects.new('root', None); bpy.context.scene.collection.objects.link(root)
arm.parent = root
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('S1_SPP', 40))
sc.cycles.use_denoising = True; sc.render.threads_mode = 'AUTO'
sc.render.resolution_x = sc.render.resolution_y = int(os.environ.get('S1_RES', 960)); sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (1.0, 0.85, 0.7, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.10
CZ = 0.93
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
FRONT = os.environ.get('S1_FRONT') == '1'                          # front view (camera and lights mirrored) for the reunion shot
cam.data.lens = 85; cam.location = (0, -6.0 if FRONT else 6.0, CZ - 0.25)
cam.rotation_euler = (Vector((0, 0, CZ)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
if os.environ.get('S1_CLOSE') == '1':                              # head-and-shoulders portrait framing (helmet to chest)
    cam.location = (0, -2.75 if FRONT else 2.75, 1.50); cam.rotation_euler = (Vector((0, 0, 1.47)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
def light(name, loc, energy, col, size):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.color = col; d.size = size
    if FRONT: loc = (loc[0], -loc[1], loc[2])
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, CZ)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
if os.environ.get('S1_LOOK') == 'doc':                             # documentary look: suit readable, warm light from the hole behind him, cool bounce on the shadow side
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.70, 1.0, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.07
    light('fill', (1.2, 6.5, 2.4), 120, (0.93, 0.96, 1.0), 6)            # soft, nearly neutral: fabric, backpack, gloves and boots stay visible
    light('cool', (-4.2, 3.4, 0.9), 340, (0.30, 0.52, 1.0), 3.5)         # faint blue reflection on the shadow side
    light('disk', (0, -5.0, 0.6), 2100, (1.0, 0.80, 0.56), 9)            # the black hole's warm light from beyond him
    light('rimL', (3.4, -2.4, 1.7), 900, (1.0, 0.84, 0.62), 3.0)
    light('rimR', (-3.4, -2.4, 1.7), 700, (1.0, 0.84, 0.62), 3.0)
    light('ring', (0, -3.0, 4.6), 420, (1.0, 0.92, 0.82), 4)
else:
    light('fill', (1.5, 6.5, 2.2), 420, (1.0, 0.97, 0.94), 5)          # soft neutral fill on his back
    light('disk', (0, -5.0, 0.4), 2600, (1.0, 0.74, 0.45), 9)           # gold disk glow from beyond him
    light('rimL', (3.6, -2.2, 1.6), 900, (1.0, 0.8, 0.55), 2.5)
    light('rimR', (-3.6, -2.2, 1.6), 900, (1.0, 0.8, 0.55), 2.5)
    light('ring', (0, -3.0, 4.5), 700, (1.0, 0.92, 0.82), 4)            # white photon ring from above
PB = arm.pose.bones
def rot(name, axis, deg):
    pb = PB[name]; W = arm.matrix_world @ pb.matrix; h = W.to_translation()
    R = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-h)
    pb.matrix = arm.matrix_world.inverted() @ R @ W; bpy.context.view_layer.update()
def pose(t):
    for pb in PB:
        pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    root.rotation_euler = (0, 0, 0); root.location = (0, 0, 0); bpy.context.view_layer.update()
    s = lambda per, ph=0.0: math.sin(2 * math.pi * t / per + ph)
    rot('Spine01', 'Z', 2.0 * s(5.0)); rot('Spine', 'X', 1.5 * s(5.0, 1.2)); rot('Head', 'Z', 3.0 * s(5.0, 2.0))
    rot('LeftArm', 'Y', -(9 + 5 * s(5.0)));  rot('LeftArm', 'X', 5 * s(5.0, 0.9))
    rot('RightArm', 'Y', (8 + 5 * s(5.0, 2.3))); rot('RightArm', 'X', 5 * s(5.0, 3.0))
    rot('LeftForeArm', 'Y', 6 + 4 * s(2.5, 0.4)); rot('RightForeArm', 'Y', -(6 + 4 * s(2.5, 2.9)))
    rot('LeftHand', 'X', 6 * s(2.5, 1.0)); rot('RightHand', 'X', 6 * s(2.5, 4.0))
    rot('LeftUpLeg', 'X', -4 + 4 * s(5.0, 0.3));  rot('LeftUpLeg', 'Y', -(2 + 1.5 * s(5.0, 1.5)))
    rot('RightUpLeg', 'X', 3 + 4 * s(5.0, 3.4));  rot('RightUpLeg', 'Y', (2 + 1.5 * s(5.0, 4.5)))
    rot('LeftLeg', 'X', 9 + 4 * s(5.0, 1.1));     rot('RightLeg', 'X', 7 + 4 * s(5.0, 4.2))
    rot('LeftFoot', 'X', 30 + 4 * s(2.5));        rot('RightFoot', 'X', 34 + 4 * s(2.5, 2.0))   # toes hang down
    root.rotation_euler = (math.radians(2.0 * s(5.0, 0.5)), math.radians(1.5 * s(5.0, 2.0)), math.radians(4.0 * s(5.0)))
    bpy.context.view_layer.update()
if MODE == 'still':
    pose(float(args[3])); sc.render.filepath = args[2]; bpy.ops.render.render(write_still=True)
else:
    d = args[2]; f0 = int(args[3]) if len(args) > 3 else 1; f1 = int(args[4]) if len(args) > 4 else int(DUR * FPS)
    for f in range(f0, f1 + 1):
        p = f'{d}/f_{f:04d}.png'
        if os.path.exists(p): continue
        pose((f - 1) / FPS); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
sys.stdout.flush(); os._exit(0)
