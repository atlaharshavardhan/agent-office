"""Realistic black hole with true gravitational lensing, as a Blender scene (Cycles + an OSL shader).

The scene holds one "lens volume" sphere around the hole. Its material runs black_hole_lensing.osl, which bends every
camera ray around the hole and collects the glow of a procedural accretion disk wherever the ray crosses it.
Usage: python build_black_hole.py still OUT.png [samples]     python build_black_hole.py blend
Env:   BH_INCL=10 (camera height above the disk plane, degrees), BH_DIST=34, BH_LENS=52 (mm, vertical sensor 36),
       BH_SHIFT=0.06 (moves the hole up in frame), BH_PCT=100, BH_GLOW=1"""
import bpy, math, os, sys
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]; MODE = ARGS[0] if ARGS else "blend"
E_ = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.shading_system = True      # OSL

bpy.ops.mesh.primitive_uv_sphere_add(radius=E_("BH_VOLUME", 26.0), segments=96, ring_count=48, location=(0, 0, 0))
lens = bpy.context.object; lens.name = "Lens Volume"; bpy.ops.object.shade_smooth()
m = bpy.data.materials.new("Black Hole Lensing"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); scr = nt.nodes.new("ShaderNodeScript")
scr.mode = "EXTERNAL"; scr.filepath = os.path.join(HERE, "black_hole_lensing.osl")
for k, v in (("Rin", E_("BH_RIN", 2.7)), ("Rout", E_("BH_ROUT", 19.0)), ("Brightness", E_("BH_BRIGHT", 2.7)), ("Turbulence", 1.0), ("Stars", E_("BH_STARS", 1.0)), ("Spin", E_("BH_SPIN", 0.0)), ("RingBoost", E_("BH_RING", 7.0)), ("Doppler", E_("BH_DOPPLER", 0.22))):
    scr.inputs[k].default_value = v
nt.links.new(scr.outputs["Color"], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0
nt.links.new(em.outputs[0], out.inputs["Surface"]); lens.data.materials.append(m)

w = bpy.data.worlds.new("Space"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)

cd = bpy.data.cameras.new("Cam"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36; cd.lens = E_("BH_LENS", 52); cd.clip_end = 1000
cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam); sc.camera = cam
inc = math.radians(E_("BH_INCL", 10.0)); dist = E_("BH_DIST", 34.0)
cam.location = (0, -dist * math.cos(inc), dist * math.sin(inc))                            # front-facing, just above the disk plane
cam.rotation_euler = (Vector((0, 0, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cd.shift_y = -E_("BH_SHIFT", 0.06)                                                         # hole sits in the upper-middle of the frame

r = sc.render
r.resolution_x, r.resolution_y = 1080, 1920; r.resolution_percentage = int(E_("BH_PCT", 100))
sc.cycles.use_denoising = False; sc.cycles.max_bounces = 0
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = E_("BH_EXP", 0.0)
sc.use_nodes = True; cn = sc.node_tree
g = cn.nodes.new("CompositorNodeGlare"); g.glare_type = "FOG_GLOW"; g.threshold = 1.5; g.size = 8; g.mix = -0.9 + 0.25 * E_("BH_GLOW", 1.0)   # soft, controlled glow
cn.links.new(cn.nodes["Render Layers"].outputs["Image"], g.inputs["Image"]); cn.links.new(g.outputs["Image"], cn.nodes["Composite"].inputs["Image"])

if MODE == "still":
    sc.cycles.samples = int(ARGS[2]) if len(ARGS) > 2 else 24
    r.filepath = ARGS[1]; bpy.ops.render.render(write_still=True)
else:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "black_hole.blend"))
print("DONE"); sys.stdout.flush(); os._exit(0)
