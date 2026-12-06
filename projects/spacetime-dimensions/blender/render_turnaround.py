"""Neutral front / side / back reference render of the character asset."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from lib import *

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "renders", "turnaround.png")
sc = new_scene(res=(1920, 1080), samples=int(sys.argv[2]) if len(sys.argv) > 2 else 64)
for x, ang in ((-2.3, 0), (0, 90), (2.3, 180)):
    g = load_guy()
    g.rig.location = (x, 0, 0)
    g.rig.rotation_euler = (0, 0, math.radians(ang))
for x in (-2.3, 0, 2.3):
    light("Rim", (x - 1.6, 2.6, 2.2), 900, BLUE, 1.2, (x, 0, 1.6))
    light("Rim", (x + 1.6, 2.6, 1.2), 900, BLUE, 1.2, (x, 0, 1.6))
light("KeyWide", (-2, -8, 4), 1400, (1, 0.97, 0.93), 8, (0, 0, 1.6))
camera((0, -16, 1.65), (0, 0, 1.65), lens=85)
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("DONE", out)
