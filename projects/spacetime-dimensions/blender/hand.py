"""Giant human hand: a real rigged hand mesh (assets/hand_right.glb, MIT licence, WebXR generic hand),
posed into a thumb + index pinch, with a procedural skin material and a thumbnail added."""
import bpy, math, os
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
GLB = os.path.join(HERE, "assets", "hand_right.glb")
FINGERS = ["index-finger", "middle-finger", "ring-finger", "pinky-finger"]


def skin_material(k=1.0):
    m = bpy.data.materials.new("Hand_Skin")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.5
    b.inputs["Subsurface Weight"].default_value = 0.4
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
    b.inputs["Subsurface Scale"].default_value = 0.006
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.feature = "DISTANCE_TO_EDGE"; vor.inputs["Scale"].default_value = 900 * k
    noi = nt.nodes.new("ShaderNodeTexNoise"); noi.inputs["Scale"].default_value = 250 * k; noi.inputs["Detail"].default_value = 10
    big = nt.nodes.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 30 * k; big.inputs["Detail"].default_value = 4
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25; bump.inputs["Distance"].default_value = 0.0006
    for n in (vor, noi, big):
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], add.inputs[0]); nt.links.new(noi.outputs["Fac"], add.inputs[1])
    nt.links.new(add.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    col = nt.nodes.new("ShaderNodeMixRGB")
    col.inputs[1].default_value = (0.52, 0.27, 0.17, 1); col.inputs[2].default_value = (0.36, 0.16, 0.1, 1)
    nt.links.new(big.outputs["Fac"], col.inputs[0]); nt.links.new(col.outputs[0], b.inputs["Base Color"])
    return m


def nail_material():
    m = bpy.data.materials.new("Hand_Nail")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.62, 0.36, 0.3, 1)
    b.inputs["Roughness"].default_value = 0.22
    b.inputs["Coat Weight"].default_value = 0.7
    b.inputs["Subsurface Weight"].default_value = 0.3
    b.inputs["Subsurface Scale"].default_value = 0.003
    return m


def build_hand(pinch, scale=40.0, fingers_dir=(0.9, 0.0, -0.45)):
    """Imports and poses the hand, then moves it so thumb and index tips meet at `pinch`.
    The camera is assumed to look along +Y; the thumb ends up on the camera side. Returns the hand rig."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLB)
    new = [o for o in bpy.data.objects if o not in before]
    rig = [o for o in new if o.type == "ARMATURE"][0]
    mesh = [o for o in new if o.type == "MESH" and o.parent == rig][0]
    for o in new:
        if o not in (rig, mesh):
            bpy.data.objects.remove(o, do_unlink=True)
    rig.name = "GiantHand"; mesh.name = "GiantHand_Mesh"

    # the file ships a flat bone list: rebuild the finger hierarchy so joints can be curled
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = rig; rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    def link(chain):
        for a, b in zip(chain, chain[1:]):
            eb[b].parent = eb[a]
    link(["wrist", "thumb-metacarpal", "thumb-phalanx-proximal", "thumb-phalanx-distal", "thumb-tip"])
    for f in FINGERS:
        link(["wrist"] + [f"{f}-{p}" for p in ("metacarpal", "phalanx-proximal", "phalanx-intermediate", "phalanx-distal", "tip")])
    bpy.ops.object.mode_set(mode="POSE")
    pb = rig.pose.bones
    def rot(name, rx=0, ry=0, rz=0):
        q = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_quaternion()
        R = rig.data.bones[name].matrix_local.to_quaternion()
        pb[name].rotation_mode = "QUATERNION"
        pb[name].rotation_quaternion = R.inverted() @ q @ R
    # rest pose: fingers point -Z, thumb side +Y, palm faces -X.  Finger flexion = +rotation about Y.
    rot("index-finger-phalanx-proximal", ry=59.7, rz=-8.7); rot("index-finger-phalanx-intermediate", ry=40.1); rot("index-finger-phalanx-distal", ry=22.1)
    for f, c in (("middle-finger", 1.0), ("ring-finger", 1.08), ("pinky-finger", 1.15)):
        rot(f"{f}-phalanx-proximal", ry=70 * c); rot(f"{f}-phalanx-intermediate", ry=85 * c); rot(f"{f}-phalanx-distal", ry=45 * c)
    # thumb + index angles solved numerically so the two tips meet with a small gap for the fabric
    rot("thumb-metacarpal", -12.7, -7.3, 11.7); rot("thumb-phalanx-proximal", -1.6, 34.6, 31.1); rot("thumb-phalanx-distal", ry=15.9)
    bpy.ops.object.mode_set(mode="OBJECT")

    mesh.data.materials.clear(); mesh.data.materials.append(skin_material())
    for p in mesh.data.polygons:
        p.use_smooth = True
    s = mesh.modifiers.new("Sub", "SUBSURF"); s.levels = s.render_levels = 3

    # orient: fingers along fingers_dir, thumb side toward the camera (-Y), mirrored so the palm faces down
    z_l = -Vector(fingers_dir).normalized()
    y_l = Vector((0, -1, 0))
    x_l = -(y_l.cross(z_l)).normalized()
    R = Matrix((x_l, y_l, z_l)).transposed().to_4x4()
    rig.matrix_world = R @ Matrix.Scale(scale, 4)
    bpy.context.view_layer.update()
    tip_t = rig.matrix_world @ pb["thumb-tip"].head
    tip_i = rig.matrix_world @ pb["index-finger-tip"].head
    rig.matrix_world = Matrix.Translation(Vector(pinch) - (tip_t + tip_i) / 2) @ rig.matrix_world
    bpy.context.view_layer.update()

    # thumbnail, on the camera-facing back of the thumb tip
    a = rig.matrix_world @ pb["thumb-phalanx-distal"].head
    b = rig.matrix_world @ pb["thumb-tip"].head
    d = (b - a).normalized()
    w = (b - a).length
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=a.lerp(b, 0.62) + Vector((0, -0.34 * w, 0)))
    nail = bpy.context.object; nail.name = "GiantHand_Nail"
    side = d.cross(Vector((0, -1, 0))).normalized()
    nail.matrix_world = Matrix.Translation(nail.location) @ Matrix((side, d, side.cross(d))).transposed().to_4x4() @ Matrix.Diagonal((0.3 * w, 0.4 * w, 0.06 * w, 1))
    for p in nail.data.polygons:
        p.use_smooth = True
    nail.data.materials.append(nail_material())
    bpy.context.view_layer.update()
    mw = nail.matrix_world.copy()
    nail.parent = rig; nail.matrix_world = mw
    return rig
