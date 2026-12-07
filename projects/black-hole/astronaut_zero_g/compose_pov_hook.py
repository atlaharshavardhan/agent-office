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

def plate(t):
    """Footage scale and where the shadow centre sits on screen: slow push that speeds up, with a little sway."""
    x = min(max(t / DUR, 0), 1); u = 0.3 * x + 0.7 * x * x
    s = 0.81 * (1.18 / 0.81) ** u
    return s, (540 + 10 * math.sin(t * 0.7), 700 + 30 * u + 8 * math.sin(t * 0.9 + 1)), 1.5 * math.sin(t * 0.5), u

def source_frame(t):
    st = 19.3 + (t / DUR) * 3.5                                       # the clean, station-free part of the source, slowed
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{st:.3f}", "-i", f"{D}/v.mp4", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(2160, 3840, 3).astype(np.float32) / 255.0

def alpha_map():
    y = np.arange(2160, dtype=np.float32)
    a = np.clip(np.minimum(y / 260.0, (2159 - y) / 420.0), 0, 1); a = a * a * (3 - 2 * a)
    return np.repeat(a[:, None], 3840, axis=1)

def frame(t, src, alpha, stars, layer):
    s, (hx, hy), bank, u = plate(t)
    b = math.radians(bank)
    def M(scale, c_src, c_dst):
        R = np.array([[math.cos(b), -math.sin(b)], [math.sin(b), math.cos(b)]]) * scale
        return np.hstack([R, (np.array(c_dst) - R @ np.array(c_src))[:, None]])
    out = cv2.warpAffine(stars, M(1.0 + 0.1 * u, (540, 900), (hx, hy + 260)), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    Mp = M(s, HOLE_SRC, (hx, hy))
    pl = cv2.warpAffine(src, Mp, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    pa = cv2.warpAffine(alpha, Mp, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)[..., None]
    out = out * (1 - pa) + pl * pa
    a = layer[..., 3:4]
    out = out * (1 - a) + layer[..., :3] * a
    out += cv2.GaussianBlur(np.clip(out - 0.75, 0, 1), (0, 0), 18) * 0.35      # disk glow spilling over his limbs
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
        layer = cv2.imread(f"{LAY}/f_{i + 1:04d}.png", cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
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
