"""Character test animation: walk cycle, stop, look around, react.  python test_anim.py out_dir [samples]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from lib import *

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "renders", "test_anim")
sc = new_scene(res=(540, 960), samples=int(sys.argv[2]) if len(sys.argv) > 2 else 24)
g = load_guy()
g.rig.rotation_euler = (0, 0, math.radians(35))
studio_lights(center=(0, 0, 1.7))
# glowing blue floor line, like the 1D world
bpy.ops.mesh.primitive_cylinder_add(radius=0.025, depth=30, location=(0, 0, -0.03), rotation=(math.radians(90), 0, math.radians(35)))
line = bpy.context.object
m = bpy.data.materials.new("Line"); m.use_nodes = True
b = m.node_tree.nodes["Principled BSDF"]
b.inputs["Emission Color"].default_value = (0.1, 0.5, 1.0, 1); b.inputs["Emission Strength"].default_value = 12
line.data.materials.append(m)
camera((0.4, -11.5, 1.9), (0, 0, 1.75), lens=50)


def smooth(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def pose(t):
    T = 0.9
    A = 1.0 - smooth(2.2, 2.7, t)               # walk amount: 1 walking, 0 standing
    ph = math.tau * t / T
    g.reset()
    for s, sx, off in (("L", 1, 0.0), ("R", -1, math.pi)):
        u = (ph + off) % math.tau
        if u < math.pi:                           # stance: foot on the ground sliding back
            y, z, pitch = -0.3 + 0.6 * u / math.pi, 0.0, 0.0
        else:                                     # swing: foot lifts and comes forward
            v = (u - math.pi) / math.pi
            y, z = 0.3 - 0.6 * v, 0.2 * math.sin(v * math.pi)
            pitch = 38 * math.sin(v * math.pi) * (1 - v) * 2 - 14 * v
        g.place("foot_ik." + s, (sx * 0.155, A * y, 0.2 + A * z)); g.rot("foot_ik." + s, rx=A * pitch)
        sw = math.cos(ph + off)                   # arm swings opposite to the same-side leg
        g.place("hand_ik." + s, (sx * (0.36 + 0.3 * (1 - A) * 0.2), A * 0.26 * sw - 0.03, 1.28 + A * 0.06 * abs(sw)))
        g.rot("hand_ik." + s, rx=-A * 22 * sw, rz=sx * 14)
    g.shift("hips", (0, 0, -0.04 + A * 0.03 * math.cos(2 * ph)))
    g.rot("hips", rx=A * 4, rz=A * 6 * math.sin(ph), ry=A * 2.5 * math.sin(ph))
    g.rot("chest", rz=-A * 10 * math.sin(ph))
    look = smooth(2.6, 3.0, t) - 2 * smooth(3.2, 3.8, t) + smooth(4.0, 4.3, t)    # right, left, centre
    g.rot("neck", rz=-18 * look)
    g.rot("head", rx=-A * 2 * math.cos(2 * ph), rz=-A * 4 * math.sin(ph) - 30 * look)
    surprised = smooth(2.5, 2.8, t)
    g.mouth(0.25 + 0.75 * surprised); g.brows(0.035 * surprised, 8 * surprised)
    g.blink(1.0 if (1.2 < t < 1.3 or 3.45 < t < 3.55) else 0.0)


N = 135
sc.frame_start, sc.frame_end = 1, N
for f in range(1, N + 1):
    pose((f - 1) / 30.0)
    g.key(f)
sc.render.filepath = os.path.join(out, "f_")
bpy.ops.render.render(animation=True)
print("DONE", out)
