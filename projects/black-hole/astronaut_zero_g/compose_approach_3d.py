"""Scene 2 (the approach) over the 3D black hole: the rear-view astronaut layer placed exactly as in
clip2_approach_falling.mp4, on frames rendered by blackhole_3d/build_black_hole_anim.py with a matching camera.

Usage: python compose_approach_3d.py OUT.mp4            (all frames)   |   python compose_approach_3d.py OUT_PREFIX I [I ...]  (stills, frame indices)
Env:   BG=dir with f_%04d.png (1080x1920 black hole), ASTRO_SEQ=dir with f_%04d.png (RGBA astronaut), ZG_DUR=7"""
import os, subprocess, sys, math
import numpy as np, cv2
W, H, FPS = 1080, 1920, 30
DUR, LENS = float(os.environ.get("ZG_DUR", "7")), float(os.environ.get("ZG_LENS", "140"))
BG, SEQ = os.environ["BG"], os.environ["ASTRO_SEQ"]
KEYS = [dict(ah=0.40, ac=(560, 1390), u=0.00), dict(ah=0.42, ac=(545, 1370), u=0.35),
        dict(ah=0.43, ac=(540, 1330), u=0.68), dict(ah=0.40, ac=(535, 1270), u=1.00)]

def path(t):
    x = min(max(t / DUR, 0.0), 1.0); u = 0.35 * x + 0.65 * x * x
    return u, 9.6 - 1.6 * u

def key_at(u):
    us = [k["u"] for k in KEYS]
    i = max(j for j in range(len(KEYS) - 1) if us[j] <= u + 1e-9)
    a, b = KEYS[i], KEYS[i + 1]; w = (u - a["u"]) / (b["u"] - a["u"]); w = w * w * (3 - 2 * w) * 0.5 + w * 0.5
    return a["ah"] + (b["ah"] - a["ah"]) * w, (a["ac"][0] + (b["ac"][0] - a["ac"][0]) * w, a["ac"][1] + (b["ac"][1] - a["ac"][1]) * w)

def frame(i):
    bg = cv2.imread(f"{BG}/f_{i + 1:04d}.png").astype(np.float32) / 255.0
    a = cv2.imread(f"{SEQ}/f_{i + 1:04d}.png", cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
    u, dist = path(i / FPS); ah, ac = key_at(u)
    k = ah * H / (1.9 * a.shape[0] * LENS / (dist * 36.0))            # fixed scale from the camera geometry
    a = cv2.resize(a, (max(2, round(a.shape[1] * k)), max(2, round(a.shape[0] * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LANCZOS4)
    lay = np.zeros((H, W, 4), np.float32)
    x0, y0 = int(ac[0] - a.shape[1] / 2), int(ac[1] - a.shape[0] / 2)
    xa, ya = max(0, x0), max(0, y0); xb, yb = min(W, x0 + a.shape[1]), min(H, y0 + a.shape[0])
    lay[ya:yb, xa:xb] = a[ya - y0:yb - y0, xa - x0:xb - x0]; lay = np.clip(lay, 0, 1)
    al = lay[..., 3:4]
    wrap = cv2.GaussianBlur(np.clip(bg - 0.55, 0, 1), (0, 0), 16) * al * 0.45      # disk light spilling onto his edges only
    out = bg * (1 - al) + lay[..., :3] * al + wrap
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)

out = sys.argv[1]
if out.endswith(".mp4"):
    n = int(DUR * FPS)
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", "12", "-preset", "slow", "-profile:v", "high", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i in range(n): enc.stdin.write(frame(i).tobytes())
    enc.stdin.close(); enc.wait()
else:
    for j, i in enumerate(sys.argv[2:], start=1): cv2.imwrite(f"{out}_{j}.png", frame(int(i)))
