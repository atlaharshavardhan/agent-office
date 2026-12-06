"""Giant-hand collar-grab test. still:  python hand_grab_test.py still out.png [samples]
                                 anim:   python hand_grab_test.py anim out_dir [samples]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from lib import *
from hand import build_hand

mode = sys.argv[1] if len(sys.argv) > 1 else "still"
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "renders", "hand_grab.png")
samples = int(sys.argv[3]) if len(sys.argv) > 3 else 64
res = (1080, 1920) if mode == "still" else (540, 960)
sc = new_scene(res=res, samples=samples)

g = load_guy()
g.rig.rotation_euler = (0, 0, math.radians(50))
PINCH_LOCAL = Vector((-0.03, 0.42, 4.86))


def dangle(t):
    """Hanging by the hood, struggling. t in seconds."""
    k = math.sin(t * math.tau * 1.6)          # kick
    k2 = math.sin(t * math.tau * 1.6 + 1.3)
    sw = math.sin(t * math.tau * 0.7)         # slow sway
    g.reset()
    g.rot("hips", rx=22 + 3 * sw, rz=4 * sw)
    g.rot("spine", rx=5); g.rot("chest", rx=3)
    g.rot("neck", rx=-10)
    g.rot("head", rx=-18 + 3 * k2, rz=-22 + 5 * sw)
    g.place("hand_ik.L", (0.55, -1.45 + 0.08 * k, 3.75 + 0.1 * k2)); g.rot("hand_ik.L", rx=-95)
    g.place("hand_ik.R", (-0.45, -0.85 + 0.06 * k2, 2.85 - 0.08 * k)); g.rot("hand_ik.R", rx=-60, rz=-20)
    g.place("foot_ik.L", (0.21, -1.45 + 0.16 * k, 0.95 + 0.18 * k)); g.rot("foot_ik.L", rx=-28 - 10 * k)
    g.place("foot_ik.R", (-0.21, 1.0 - 0.18 * k, 0.75 + 0.12 * k2)); g.rot("foot_ik.R", rx=68 + 10 * k)
    g.grab_hood(PINCH_LOCAL)
    g.mouth(1.0); g.brows(0.03, 12)
    blink = 1.0 if 0.9 < (t % 2.2) < 1.0 else 0.0
    g.blink(blink)


dangle(0.0)
bpy.context.view_layer.update()
pinch_w = g.rig.matrix_world @ PINCH_LOCAL
hand = build_hand(pinch_w, scale=58)

c = Vector((-0.4, 0, 3.8))
light("Key", c + Vector((1.5, -6.0, 2.5)), 1100, (1.0, 0.9, 0.8), 4, c)
light("Fill", c + Vector((4.0, -3.0, -2.0)), 60, (0.7, 0.82, 1.0), 3, c)
light("RimL", c + Vector((-5.0, 3.0, 1.0)), 1100, BLUE, 2.0, c)
light("RimR", c + Vector((3.6, 2.8, -1.5)), 1700, BLUE, 1.2, c)
light("RimLow", c + Vector((0.0, 2.5, -4.5)), 1300, BLUE, 1.5, c)
light("RimTop", c + Vector((-2.0, 3.5, 5.0)), 500, BLUE, 2.5, c)
camera((0.3, -21, 3.6), (-0.4, 0, 3.75), lens=60)

if mode == "still":
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
else:
    N = 60
    sc.frame_start, sc.frame_end = 1, N
    base = g.rig.location.copy(); hb = hand.location.copy()
    for f in range(1, N + 1):
        t = (f - 1) / 30.0
        dangle(t)
        lift = 0.5 * (t / 2.0) ** 2 * (3 - 2 * (t / 2.0))      # eased slow lift
        g.rig.location = base + Vector((0, 0, lift))
        hand.location = hb + Vector((0, 0, lift))
        g.key(f)
        hand.keyframe_insert("location", frame=f)
    sc.render.filepath = os.path.join(out, "f_")
    bpy.ops.render.render(animation=True)
print("DONE", out)
