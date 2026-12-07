"""Falling sequence over the ORIGINAL black-hole footage (2.5D): four key frames for approval.

The footage is flat, so depth comes from separate layers that move at different speeds as the virtual camera
travels forward:
  1. far stars      (stars.png)            push in slowly, drift least
  2. black hole     (original 4K footage)  only scaled/moved as a whole: its look, lensing and colours are untouched
  3. dust, 3 depths (procedural)           far, mid, near: each pushes in faster than the one behind it
  4. astronaut      (Blender, existing rig) re-rendered per key frame from a lower, closer camera angle, lit warm
                                           from the disk ahead with only a faint cool fill on his back
Usage: python compose_fall_plate.py OUT_PREFIX         -> OUT_PREFIX_1.png .. _4.png (1080x1920)
Env:   ASTRO_KEYS=dir with k_1.png .. k_4.png (render_fall_anim.py stills), SCRATCH=dir with v.mp4, stars.png
"""
import os, subprocess, sys, math
import numpy as np, cv2

D = os.environ.get("SCRATCH", "/tmp/claude-0/s/516252840724/scratchpad/drive")
AK = os.environ.get("ASTRO_KEYS", "/tmp/claude-0/s/516252840724/scratchpad/fp")
W, H = 1080, 1920
SRC_T = 21.0                                   # a clean moment of the source (no station)
HOLE_SRC = np.array([667.0, 1169.0])           # shadow centre in the 3840x2160 source

#            plate scale  hole on screen     astro height  astro centre    bank   travel (0..1)
KEYS = [dict(s=0.82, hole=(540, 640), ah=0.40, ac=(560, 1390), bank=-1.5, u=0.00),   # 1 establishing
        dict(s=0.95, hole=(535, 650), ah=0.42, ac=(545, 1370), bank=1.0,  u=0.35),   # 2 closer, lower
        dict(s=1.08, hole=(545, 670), ah=0.43, ac=(540, 1330), bank=-2.0, u=0.68),   # 3 accelerating
        dict(s=1.22, hole=(540, 700), ah=0.40, ac=(535, 1270), bank=1.5,  u=1.00)]   # 4 final approach

def source_frame():
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(SRC_T), "-i", f"{D}/v.mp4", "-frames:v", "1",
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(2160, 3840, 3).astype(np.float32) / 255.0

def plate_alpha():
    """Soft fade at the top and bottom edges of the 16:9 footage so it melts into the star canvas."""
    y = np.arange(2160, dtype=np.float32)
    a = np.clip(np.minimum(y / 260.0, (2159 - y) / 420.0), 0, 1)
    a = a * a * (3 - 2 * a)
    return np.repeat(a[:, None], 3840, axis=1)

def dust_layer(u, seed, n, depth, size, bright):
    """Particles on a plane `depth` in front of the hole; as the camera travels (u) they expand from the
    vanishing point faster than the plate behind them, which is what gives the parallax."""
    rng = np.random.default_rng(seed)
    p = rng.uniform(-1, 1, (n, 2)) * np.array([W * 0.75, H * 0.75])
    z = rng.uniform(0.85, 1.15, n)
    k = 1.0 / np.maximum(depth - u * 0.9 * depth * 0.55, 0.05)      # closer -> larger magnification
    img = np.zeros((H, W, 3), np.float32)
    vp = np.array([540.0, 660.0])
    for (x, y), zz in zip(p, z):
        q = vp + np.array([x, y]) * k * zz
        if not (-20 < q[0] < W + 20 and -20 < q[1] < H + 20):
            continue
        r = max(0.6, size * k * zz)
        cv2.circle(img, (int(q[0]), int(q[1])), int(round(r)), (bright * 0.75, bright * 0.88, bright), -1, cv2.LINE_AA)
    return cv2.GaussianBlur(img, (0, 0), max(0.6, size * k * 0.6))

def frame(c, src, alpha, stars, astro):
    s, (hx, hy) = c["s"], c["hole"]
    b = math.radians(c["bank"])
    def M(scale, centre_src, centre_dst):
        R = np.array([[math.cos(b), -math.sin(b)], [math.sin(b), math.cos(b)]]) * scale
        t = np.array(centre_dst) - R @ np.array(centre_src)
        return np.hstack([R, t[:, None]])
    # 1. far stars: smaller push, same bank
    st = cv2.warpAffine(stars, M(1.0 + 0.12 * c["u"], (540, 900), (hx + 14 * c["u"], hy + 260 + 22 * c["u"])), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    # 2. the original footage, scaled and moved as one piece
    Mp = M(s, HOLE_SRC, (hx, hy))
    pl = cv2.warpAffine(src, Mp, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    pa = cv2.warpAffine(alpha, Mp, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)[..., None]
    out = st * (1 - pa) + pl * pa
    # 3. dust in three depths, added as light
    for seed, n, depth, size, br in ((1, 260, 3.0, 0.9, 0.55), (2, 120, 1.8, 1.4, 0.7), (3, 40, 1.15, 2.4, 0.8)):
        out += dust_layer(c["u"], seed, n, depth, size, br) * (0.6 + 0.4 * c["u"])
    # 4. astronaut
    if "astro_fixed" in c:
        a, k = c["astro_fixed"]                                        # whole render frame, centred on his waist
    else:
        a = astro
        ys, xs = np.nonzero(a[..., 3] > 0.02)
        a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        k = c["ah"] * H / a.shape[0]
    a = cv2.resize(a, (max(2, round(a.shape[1] * k)), max(2, round(a.shape[0] * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    lay = np.zeros((H, W, 4), np.float32)
    x0, y0 = int(c["ac"][0] - a.shape[1] / 2), int(c["ac"][1] - a.shape[0] / 2)
    xa, ya = max(0, x0), max(0, y0); xb, yb = min(W, x0 + a.shape[1]), min(H, y0 + a.shape[0])
    lay[ya:yb, xa:xb] = a[ya - y0:yb - y0, xa - x0:xb - x0]
    lay = np.clip(lay, 0, 1)
    out = out * (1 - lay[..., 3:4]) + lay[..., :3] * lay[..., 3:4]
    # gentle glow of the disk spilling over his silhouette edges (light wrap), so he sits inside the light
    glow = cv2.GaussianBlur(np.clip(out - 0.75, 0, 1), (0, 0), 18)
    out += glow * 0.35
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)

# ------------------------------------------------------------------ video: the camera travels continuously through the keys
DUR, FPS = float(os.environ.get("ZG_DUR", "5")), 30
LENS, RES = float(os.environ.get("ZG_LENS", "140")), None

def path(t):
    x = min(max(t / DUR, 0.0), 1.0); u = 0.35 * x + 0.65 * x * x
    return u, 34.0 - 18.0 * u, 9.6 - 1.6 * u, 1.8 * math.sin(1.1 * t + 0.5)

def key_at(u):
    us = [k["u"] for k in KEYS]
    i = max(j for j in range(len(KEYS) - 1) if us[j] <= u + 1e-9)
    a, b = KEYS[i], KEYS[i + 1]; w = (u - a["u"]) / (b["u"] - a["u"]); w = w * w * (3 - 2 * w) * 0.5 + w * 0.5
    mix = lambda n: a[n] + (b[n] - a[n]) * w
    return dict(s=mix("s"), hole=(a["hole"][0] + (b["hole"][0] - a["hole"][0]) * w, a["hole"][1] + (b["hole"][1] - a["hole"][1]) * w),
                ah=mix("ah"), ac=(a["ac"][0] + (b["ac"][0] - a["ac"][0]) * w, a["ac"][1] + (b["ac"][1] - a["ac"][1]) * w), u=u)

def video(out):
    stars = cv2.imread(f"{D}/stars.png").astype(np.float32) / 255.0
    alpha = plate_alpha()
    seq = os.environ["ASTRO_SEQ"]
    n = int(DUR * FPS)
    stretch = DUR / 3.55
    rd = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", "19.3", "-t", "3.55", "-i", f"{D}/v.mp4", "-vf",
                           f"setpts={stretch}*PTS,framerate=fps={FPS},format=bgr24", "-frames:v", str(n), "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", "14", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    only = [int(v) for v in os.environ["ONLY"].split(",")] if os.environ.get("ONLY") else None
    for i in range(n):
        t = i / FPS
        src = np.frombuffer(rd.stdout.read(3840 * 2160 * 3), np.uint8).reshape(2160, 3840, 3)
        if only and i not in only:
            continue
        u, elev, dist, bank = path(t)
        c = key_at(u); c["bank"] = bank
        j = i + 1
        while only and j > 1 and not os.path.exists(f"{seq}/f_{j:04d}.png"): j -= 1
        a = cv2.imread(f"{seq}/f_{j:04d}.png", cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
        # fixed scale from the camera geometry (not from the silhouette), so moving limbs never make him pulse in size
        px_per_m = a.shape[0] * LENS / (dist * 36.0)
        k = c["ah"] * H / (1.9 * px_per_m)
        c["astro_fixed"] = (a, k)
        fr = frame(c, src.astype(np.float32) / 255.0, alpha, stars, a)
        if only:
            cv2.imwrite(out.replace(".mp4", f"_{i:03d}.png"), fr)
        else:
            enc.stdin.write(fr.tobytes())
    rd.kill(); enc.stdin.close(); enc.wait()

def main():
    prefix = sys.argv[1]
    if prefix.endswith(".mp4"):
        return video(prefix)
    src, alpha = source_frame(), plate_alpha()
    stars = cv2.imread(f"{D}/stars.png").astype(np.float32) / 255.0
    for i, c in enumerate(KEYS, start=1):
        astro = cv2.imread(f"{AK}/k_{i}.png", cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
        cv2.imwrite(f"{prefix}_{i}.png", frame(c, src, alpha, stars, astro))
        print("KEY", i, flush=True)

main()
