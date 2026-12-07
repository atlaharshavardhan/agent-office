"""Render the animated astronaut (astronaut_zero_gravity_float.glb, action "Zero-Gravity Float", 0-120 @ 24 fps,
a perfect loop) from behind as a transparent layer for the black hole scene. Model, materials and textures are
used exactly as imported; only the camera, lights and the root orientation are set here.

Usage: python render_zero_g.py still OUT.png [anim_frame]        python render_zero_g.py anim OUT_DIR [n_frames]  (30 fps out)
Env:   ZG_ELEV=30 camera height behind him (deg), ZG_DIST=9, ZG_LENS=110, ZG_SIDE=0.1, ZG_BANK=0, ZG_LEAN=22 (deg toward the hole),
       ZG_KEY=1 warm disk light, ZG_BACK=1 cool fill on his back, ZG_RES=1080, ZG_SAMPLES=32"""
import bpy, math, os, sys
from mathutils import Vector, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
mode, out = sys.argv[1], sys.argv[2]
E_ = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, "astronaut_zero_gravity_float.glb"))
sc = bpy.context.scene
if "Icosphere" in bpy.data.objects:
    bpy.data.objects.remove(bpy.data.objects["Icosphere"])          # stray helper object in the file
arm = bpy.data.objects["Armature"]
root = bpy.data.objects.new("Root", None); sc.collection.objects.link(root)
arm.parent = root                                               # the action also keys the armature object, so only the root is moved
lean = Euler((math.radians(E_("ZG_LEAN", 22)), 0, 0))                # he faces -Y (the hole); tip the head toward it
PIV = Vector((0, 0, 1.0))                                            # pivot at his waist
root.rotation_euler = lean
root.location = PIV - lean.to_matrix() @ PIV

C = Vector((0, 0, 1.0))
el = math.radians(E_("ZG_ELEV", 30)); dist = E_("ZG_DIST", 9.0)
cd = bpy.data.cameras.new("Cam"); cd.lens = E_("ZG_LENS", 110)
cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = C + dist * Vector((E_("ZG_SIDE", 0.1), math.cos(el), math.sin(el)))
cam.rotation_euler = (C - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.rotation_euler.rotate_axis("Z", math.radians(E_("ZG_BANK", 0)))

def light(name, loc, energy, color, size):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = color; ld.size = size
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (C - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
K, B = E_("ZG_KEY", 1.0), E_("ZG_BACK", 1.0)
light("Disk Ahead", (0.0, -5.0, 6.0), 4200 * K, (1.0, 0.72, 0.42), 7.0)      # the accretion disk, ahead and above him
light("Disk Left", (-6.0, -3.0, 2.5), 1500 * K, (1.0, 0.74, 0.44), 5.0)
light("Disk Right", (6.0, -3.0, 1.0), 1500 * K, (1.0, 0.76, 0.48), 5.0)
light("Back Fill", (1.5, 7.0, 4.0), 160 * B, (0.7, 0.8, 1.0), 6.0)           # faint starlight on the back we look at
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.004, 0.006, 1)
r = sc.render
r.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(E_("ZG_SAMPLES", 32)); sc.cycles.use_denoising = True
r.film_transparent = True
r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
r.resolution_x = r.resolution_y = int(E_("ZG_RES", 1080))
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"

def set_time(seconds):
    f = (seconds * 24.0) % 120.0                                     # loop the 120-frame action
    sc.frame_set(int(f), subframe=f - int(f))

def path(t, dur=5.0):
    """Camera path for the fall shot (shared with compose_fall_plate.py): u = travel 0..1, slow start then faster."""
    x = min(max(t / dur, 0.0), 1.0); u = 0.35 * x + 0.65 * x * x
    return u, 34.0 - 18.0 * u, 9.6 - 1.6 * u, 1.8 * math.sin(1.1 * t + 0.5)      # u, elevation deg, distance, bank deg

def place_camera(elev, dist_, bank):
    e = math.radians(elev)
    cam.location = C + dist_ * Vector((E_("ZG_SIDE", 0.1), math.cos(e), math.sin(e)))
    cam.rotation_euler = (C - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.rotation_euler.rotate_axis("Z", math.radians(bank))

if mode == "still":
    set_time((float(sys.argv[3]) if len(sys.argv) > 3 else 0.0) / 24.0)
    r.filepath = out; bpy.ops.render.render(write_still=True)
else:
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 150
    os.makedirs(out, exist_ok=True)
    for i in range(1, n + 1):
        png = os.path.join(out, f"f_{i:04d}.png")
        if os.path.exists(png): continue
        t = (i - 1) / 30.0
        set_time(t); _, elev, dist_, bank = path(t); place_camera(elev, dist_, bank)
        r.filepath = png
        bpy.ops.render.render(write_still=True); print("FRAME", i, flush=True)
print("DONE"); sys.stdout.flush(); os._exit(0)
