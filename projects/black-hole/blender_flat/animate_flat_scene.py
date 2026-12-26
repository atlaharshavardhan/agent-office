"""Render the flat black hole scene as an animation by rebuilding it at each frame time.
Usage: <venv>/bin/python animate_flat_scene.py OUT_DIR [samples] [first_frame] [last_frame]
Frames are written as OUT_DIR/f_0001.png ... at 30 fps (240 frames = 8 s)."""
import os, sys, runpy, time
HERE = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[1]; samples = sys.argv[2] if len(sys.argv) > 2 else "12"
f0 = int(sys.argv[3]) if len(sys.argv) > 3 else 1
f1 = int(sys.argv[4]) if len(sys.argv) > 4 else 240
os.makedirs(out, exist_ok=True)
os.environ["BH_SAVE"] = "0"
for f in range(f0, f1 + 1):
    png = os.path.join(out, f"f_{f:04d}.png")
    if os.path.exists(png):
        continue
    t0 = time.time()
    os.environ["BH_T"] = str((f - 1) / 30.0)
    sys.argv = [os.path.join(HERE, "build_flat_scene.py"), png, samples]
    runpy.run_path(sys.argv[0], run_name="__main__")
    print(f"FRAME {f} {time.time() - t0:.1f}s", flush=True)
