"""Composite the first-person layer (pov_hook.py) over the ORIGINAL black hole footage, which pushes in as you fall.
Usage: python compose_pov_hook.py OUT_PREFIX T [T ...]   -> OUT_PREFIX_<n>.png stills (layer files l_<T>.png in LAYERS dir)
Env:   LAYERS=dir, SCRATCH=dir with v.mp4 and stars.png, HOOK_DUR=5"""
import os, subprocess, sys, math
import numpy as np, cv2
D = os.environ.get("SCRATCH", "/tmp/claude-0/s/516252840724/scratchpad/drive")
LAY = os.environ.get("LAYERS", "/tmp/claude-0/s/516252840724/scratchpad/pv/keys")
W, H = 1080, 1920
DUR = float(os.environ.get("HOOK_DUR", "5"))
HOLE_SRC = np.array([667.0, 1169.0])                                 # shadow centre in the 3840x2160 source

def smooth(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
def travel(t):
    x = min(max(t / DUR, 0), 1); return 0.18 * x + 0.82 * x ** 2.2      # same forward progress as pov_hook.py
def accel(t):
    return 0.4 * smooth(1.0, 2.0, t) + 0.6 * smooth(3.0, 4.5, t)
def roll(t):
    A = accel(t)
    return (0.6 + 1.6 * A) * (1.6 * math.sin(t * 0.9) + 0.9 * math.sin(t * 2.1 + 1.0)) + 0.35 * A * math.sin(t * 23)

def plate(t):
    """Footage scale, where the shadow centre sits on screen, roll and progress. The hole grows as 1/distance, so the
    growth is slow while you drift and steep at the end: an approach, not a constant zoom."""
    u = travel(t); A = accel(t)
    s = 0.86 / (1.0 - 0.52 * u)                                      # 0.86x -> 1.79x of the 4K source: the hole doubles in size
    wob = (0.5 + A)
    hx = 585 - 45 * u + wob * (16 * math.sin(t * 0.6 + 0.5) + 5 * math.sin(t * 2.7)) + 3 * A * math.sin(t * 19)
    hy = 640 + 110 * u + wob * (12 * math.sin(t * 0.8) + 4 * math.sin(t * 3.1 + 1)) + 3 * A * math.sin(t * 17 + 2)
    return s, (hx, hy), roll(t), u

def source_frame(t):
    st = 19.3 + (t / DUR) * 3.5                                       # the clean, station-free part of the source, slowed
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{st:.3f}", "-i", f"{D}/v.mp4", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(2160, 3840, 3).astype(np.float32) / 255.0

def alpha_map():
    y = np.arange(2160, dtype=np.float32)
    a = np.clip(np.minimum(y / 260.0, (2159 - y) / 420.0), 0, 1); a = a * a * (3 - 2 * a)
    x = np.arange(3840, dtype=np.float32)
    ax = np.clip(x / 160.0, 0, 1); ax = ax * ax * (3 - 2 * ax)        # soft left edge too, in case a roll ever exposes it
    return a[:, None] * ax[None, :]

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
def lensed_stars(stars, c, R, zoom, b):
    """Star layer seen through a point lens of Einstein radius R (pixels) around the hole: stars near it are pushed
    outward and stretched into arcs, more and more as R grows. zoom/b = this layer's own push-in and roll."""
    dx, dy = XX - c[0], YY - c[1]
    r = np.sqrt(dx * dx + dy * dy) + 1e-3
    k = (1.0 - (R * R) / (r * r)) / zoom                             # source radius / screen radius
    cb, sb = math.cos(-b), math.sin(-b)
    sx, sy = (dx * cb - dy * sb) * k + 540, (dx * sb + dy * cb) * k + 960
    return cv2.remap(stars, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def frame(t, src, alpha, stars, layer):
    s, (hx, hy), bank, u = plate(t)
    b = math.radians(bank)
    def M(scale, c_src, c_dst):
        R = np.array([[math.cos(b), -math.sin(b)], [math.sin(b), math.cos(b)]]) * scale
        return np.hstack([R, (np.array(c_dst) - R @ np.array(c_src))[:, None]])
    # far stars: their own slow push-in, plus lensing that strengthens as the hole nears
    out = lensed_stars(stars, (hx, hy), 300.0 * s * (0.55 + 0.75 * u), 1.0 + 0.45 * u, b)
    Mp = M(s, HOLE_SRC, (hx, hy))
    pl = cv2.warpAffine(src, Mp, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    pa = cv2.warpAffine(alpha, Mp, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)[..., None]
    out = out * (1 - pa) + pl * pa
    a = layer[..., 3:4]
    out = out * (1 - a) + layer[..., :3] * a
    out += cv2.GaussianBlur(np.clip(out - 0.75, 0, 1), (0, 0), 18) * 0.35      # disk glow spilling over his limbs
    v = smooth(DUR - 0.55, DUR, t)                                   # the last half second: speed smear and a surge of light, to cut on
    if v > 0:
        acc = out.copy(); n = 6
        for j in range(1, n + 1):
            z = 1.0 + 0.05 * v * j
            Mz = np.array([[z, 0, hx * (1 - z)], [0, z, hy * (1 - z)]])
            acc += cv2.warpAffine(out, Mz, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        out = acc / (n + 1) * (1 + 0.7 * v * v)
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)

def video(out):
    stars = cv2.imread(f"{D}/stars.png").astype(np.float32) / 255.0; alpha = alpha_map()
    n = int(DUR * 30)
    rd = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", "19.3", "-t", "3.55", "-i", f"{D}/v.mp4", "-vf",
                           f"setpts={DUR / 3.55}*PTS,framerate=fps=30,format=bgr24", "-frames:v", str(n), "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                            "-c:v", "libx264", "-crf", "14", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i in range(n):
        src = np.frombuffer(rd.stdout.read(3840 * 2160 * 3), np.uint8).reshape(2160, 3840, 3).astype(np.float32) / 255.0
        j = i + 1
        while j > 1 and not os.path.exists(f"{LAY}/f_{j:04d}.png"): j -= 1     # previews render every other frame
        layer = cv2.imread(f"{LAY}/f_{j:04d}.png", cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
        if layer.shape[0] != H:
            layer[..., :3] *= layer[..., 3:4]                         # resize premultiplied to keep edges clean
            layer = cv2.resize(layer, (W, H), interpolation=cv2.INTER_LANCZOS4)
            layer[..., :3] /= np.maximum(layer[..., 3:4], 1e-4); layer = np.clip(layer, 0, 1)
        enc.stdin.write(frame(i / 30, src, alpha, stars, layer).tobytes())
    rd.kill(); enc.stdin.close(); enc.wait()

if __name__ == "__main__":
    prefix = sys.argv[1]
    if prefix.endswith(".mp4"):
        video(prefix); sys.exit(0)
    stars = cv2.imread(f"{D}/stars.png").astype(np.float32) / 255.0; alpha = alpha_map()
    for n, ts in enumerate(sys.argv[2:], start=1):
        t = float(ts)
        layer = cv2.imread(f"{LAY}/l_{ts}.png", cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
        cv2.imwrite(f"{prefix}_{n}.png", frame(t, source_frame(t), alpha, stars, layer)); print("IMG", n, flush=True)
