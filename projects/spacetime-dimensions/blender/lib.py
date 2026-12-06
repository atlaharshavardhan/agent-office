"""Shared scene helpers. Every scene loads the SAME character asset through load_guy()."""
import bpy, math, os
from mathutils import Vector, Matrix, Euler, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
ASSET = os.path.join(HERE, "character", "invisitech_guy.blend")
BLUE = (0.12, 0.42, 1.0)


def new_scene(res=(1080, 1920), samples=48, fps=30, glow=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    w = bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
    r = sc.render
    r.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    r.resolution_x, r.resolution_y = res
    r.fps = fps
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
    if glow:
        sc.use_nodes = True
        nt = sc.node_tree
        gl = nt.nodes.new("CompositorNodeGlare")
        gl.glare_type = "FOG_GLOW"; gl.threshold = 0.9; gl.size = 6; gl.mix = -0.75
        nt.links.new(nt.nodes["Render Layers"].outputs["Image"], gl.inputs["Image"])
        nt.links.new(gl.outputs["Image"], nt.nodes["Composite"].inputs["Image"])
    return sc


def light(name, loc, energy, color=(1, 1, 1), size=1.5, target=(0, 0, 1.6)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.color, ld.size = energy, color, size
    o = bpy.data.objects.new(name, ld); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y")
    return o


def studio_lights(center=(0, 0, 1.6), k=1.0):
    """Standard look: soft neutral key from the camera side, electric-blue rims from behind."""
    c = Vector(center)
    light("Key", c + Vector((-1.5, -5.0, 2.0)), 520 * k, (1.0, 0.96, 0.92), 3.5, c)
    light("Fill", c + Vector((3.5, -3.5, -1.5)), 60 * k, (0.7, 0.82, 1.0), 3, c)
    light("RimL", c + Vector((-3.4, 2.6, 0.0)), 1700 * k, BLUE, 1.2, c)
    light("RimR", c + Vector((3.4, 2.6, -0.6)), 1700 * k, BLUE, 1.2, c)
    light("RimLow", c + Vector((0.0, 2.5, -3.6)), 1100 * k, BLUE, 1.5, c)
    light("RimTop", c + Vector((0.0, 2.8, 3.0)), 700 * k, BLUE, 1.5, c)


def camera(loc, target, lens=50, ortho=None):
    cd = bpy.data.cameras.new("Cam"); cd.lens = lens
    if ortho:
        cd.type = "ORTHO"; cd.ortho_scale = ortho
    cam = bpy.data.objects.new("Cam", cd); bpy.context.scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y")
    bpy.context.scene.camera = cam
    return cam


class Guy:
    """Pose/animation wrapper around the character rig. All coordinates are character-local
    (facing -Y, feet at z=0); move/rotate self.rig to place him in a scene."""

    def __init__(self, rig):
        self.rig = rig
        self.pb = rig.pose.bones
        self.rest = {b.name: b.head_local.copy() for b in rig.data.bones}
        self.reset()

    def reset(self):
        for pb in self.pb:
            pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
        self.pb["hood"].constraints["Grab"].influence = 0.0
        self.mouth(0.25)

    def place(self, name, pos):
        """Put a control bone (hand_ik.L/R, foot_ik.L/R, hood_ik, root) at a character-local position."""
        self.pb[name].location = Vector(pos) - self.rest[name]

    def rot(self, name, rx=0, ry=0, rz=0):
        """Rotate a bone by degrees about the character's own X/Y/Z axes."""
        q = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_quaternion()
        R = self.rig.data.bones[name].matrix_local.to_quaternion()
        self.pb[name].rotation_quaternion = R.inverted() @ q @ R

    def shift(self, name, vec):
        """Offset an FK bone (e.g. hips) by a character-space vector."""
        R = self.rig.data.bones[name].matrix_local.to_quaternion()
        self.pb[name].location = R.inverted() @ Vector(vec)

    # --- face controls
    def mouth(self, open_=1.0, wide=1.0):
        self.pb["mouth"].scale = (wide, 1, max(0.08, open_))

    def blink(self, closed=1.0):
        for s in "LR":
            self.pb["eye." + s].scale = (1, 1, max(0.1, 1 - closed))

    def brows(self, raise_=0.0, worry=0.0):
        for s, sx in (("L", 1), ("R", -1)):
            self.pb["brow." + s].location = (0, 0, raise_)
            self.rot("brow." + s, ry=sx * worry)

    def grab_hood(self, pos, influence=1.0):
        self.place("hood_ik", pos)
        self.pb["hood"].constraints["Grab"].influence = influence

    def key(self, frame):
        for pb in self.pb:
            pb.keyframe_insert("location", frame=frame)
            pb.keyframe_insert("rotation_quaternion", frame=frame)
            pb.keyframe_insert("scale", frame=frame)
        self.pb["hood"].constraints["Grab"].keyframe_insert("influence", frame=frame)
        self.rig.keyframe_insert("location", frame=frame)
        self.rig.keyframe_insert("rotation_euler", frame=frame)


def load_guy():
    """Append the one-and-only character asset into the current scene."""
    with bpy.data.libraries.load(ASSET, link=False) as (src, dst):
        dst.collections = ["InvisiTechGuy"]
    col = dst.collections[0]
    bpy.context.scene.collection.children.link(col)
    rig = [o for o in col.objects if o.type == "ARMATURE"][0]
    return Guy(rig)
