"""Neutral front / side / back reference render of the character asset."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from lib import *

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "renders", "turnaround.png")
sc = new_scene(res=(1920, 1080), samples=int(sys.argv[2]) if len(sys.argv) > 2 else 64)
for x, ang in ((-2.6, 0), (0, 90), (2.6, 180)):
    g = load_guy()
    g.rig.location = (x, 0, 0)
    g.rig.rotation_euler = (0, 0, math.radians(ang))
for x in (-2.6, 0, 2.6):
    light("Rim", (x - 1.6, 2.6, 3.8), 1100, BLUE, 1.2, (x, 0, 2.8))
    light("Rim", (x + 1.6, 2.6, 2.0), 1100, BLUE, 1.2, (x, 0, 2.8))
light("KeyWide", (-2, -9, 6), 1800, (1, 0.97, 0.93), 9, (0, 0, 2.8))
camera((0, -26, 2.75), (0, 0, 2.75), lens=85)
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("DONE", out)
