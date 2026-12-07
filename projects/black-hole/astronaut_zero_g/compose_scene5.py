"""Scene 5, crossing the event horizon (8 s): continues from the end of the approach shot. The camera follows the
astronaut from behind as he falls away from it into the shadow; the hole grows until the shadow fills the frame, the
outside light dims and reddens, and he fades into the dark. He is never stretched (that is Scene 6).

Usage: python compose_scene5.py OUT.mp4 | OUT_DIR (with LAYER=fg: RGBA PNGs) | OUT_PREFIX I [I ...] (stills by frame index)
Env:   SIM=4K simulation footage, STARS=star canvas, ASTRO_SEQ=dir with f_%04d.png, LAYER=both|bg|fg, S5_DUR=8"""
import os, subprocess, sys, math
import numpy as np, cv2
W, H, FPS = 1080, 1920, 30
SIM, STARS, SEQ = os.environ["SIM"], os.environ["STARS"], os.environ["ASTRO_SEQ"]
LAYER = os.environ.get("LAYER", "both"); DUR = float(os.environ.get("S5_DUR", "8")); N = int(DUR * FPS)
T0 = 5.0                                                              # footage time where this scene picks up
SRC = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width", "-of", "csv=p=0", SIM], capture_output=True, text=True).stdout.strip())
F = SRC / 1080.0; RING = 2.0; LENS = 140.0
NSEQ = len([f for f in os.listdir(SEQ) if f.startswith("f_")])
stars = cv2.imread(STARS).astype(np.float32) / 255.0
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

def smooth(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)

def hole(src):
    g = src.max(axis=2); ys, xs = np.nonzero(g > 0.25); cx = (xs.min() + xs.max()) / 2.0
    col = g[:, int(cx - 3 * F):int(cx + 4 * F)].mean(axis=1); yb = np.nonzero(col > 0.25)[0]
    _, y0, y1 = max((yb[i + 1] - yb[i], yb[i], yb[i + 1]) for i in range(len(yb) - 1))
    low = np.nonzero(g[int(y1 + 40 * F):int(y1 + 90 * F)] > 0.25)[1]
    return np.array([(low.min() + low.max()) / 2.0, (y0 + y1) / 2.0]), (y1 - y0) / 2.0

def state(t):
    x = t / DUR; u = 0.25 * x + 0.75 * x * x                          # the fall keeps accelerating
    s = 4.3 * (17.0 / 4.3) ** u                                       # hole growth: the shadow ends up filling the frame
    hx = 540 + 6 * math.sin(0.8 * t + 0.3); hy = 700 + 130 * smooth(0, 1, u) + 5 * math.sin(0.6 * t + 1.0)
    dim = 1.0 - 0.80 * smooth(0.30, 1.0, x)                           # the outside universe fades behind him
    ah = 0.40 * (0.15 / 0.40) ** smooth(0.0, 0.92, x)                 # he recedes from the camera, into the hole
    k = smooth(0.05, 0.85, x)
    ax = 535 + (hx - 535) * k + 4 * math.sin(0.8 * t + 2.0); ay = 1270 + (hy + 40 - 1270) * k + 5 * math.sin(0.6 * t)
    vis = 1.0 - smooth(0.76, 0.95, x)                                 # crossing: his light no longer reaches the camera
    adim = 1.0 - 0.75 * smooth(0.55, 0.95, x)                         # his suit keeps its detail until close to the crossing
    return u, s, hx, hy, dim, ah, ax, ay, vis, adim

def background(t, src, c, r):
    u, s, hx, hy, dim, *_ = state(t)
    se = s / F
    pl = np.clip(cv2.warpAffine(src, np.array([[se, 0, hx - c[0] * se], [0, se, hy - c[1] * se]]), (W, H), flags=cv2.INTER_AREA if se < 1 else cv2.INTER_LANCZOS4, borderValue=0), 0, 1)
    k = 1.0 + 0.25 * u; ang = math.radians(1.2 * t)
    R = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]]) * k
    tr = np.array([hx + 5 * t, hy + 260]) - R @ np.array([540.0, 900.0])
    st = cv2.warpAffine(stars, np.hstack([R, tr[:, None]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    d = np.hypot(XX - hx, YY - hy) / (r / F * s)
    keep = np.clip((d - RING) / 0.2, 0, 1)[..., None] * (1 - np.clip(pl.max(axis=2, keepdims=True) * 4, 0, 1))
    red = np.array([0.55, 0.80, 1.0], np.float32) ** (1.6 * (1 - dim))            # BGR: the remaining light sinks toward red
    return (pl * red + st * keep * 0.9) * dim, pl

def astronaut(t, i, bg, pl):
    u, s, hx, hy, dim, ah, ax, ay, vis, adim = state(t)
    j = 1 + int(round(i * (NSEQ - 1) / (N - 1.0)))
    a = cv2.imread(f"{SEQ}/f_{j:04d}.png", cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
    ka = ah * H / (1.9 * a.shape[0] * LENS / (8.0 * 36.0))
    while ka < 0.6: a = cv2.resize(a, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA); ka *= 2
    Ma = np.array([[ka, 0, ax - a.shape[1] * ka / 2], [0, ka, ay - a.shape[0] * ka / 2]])
    lay = np.clip(cv2.warpAffine(a, Ma, (W, H), flags=cv2.INTER_CUBIC, borderValue=0), 0, 1); al = lay[..., 3:4]; a1 = al[..., 0]
    lum = float(np.clip(pl.mean() * 6, 0.5, 1.6)) * dim
    tint = np.array([0.30, 0.55, 1.0], np.float32)
    face = np.clip(1.15 - (YY - (ay - 650 * ah)) / (1550.0 * ah), 0.25, 1.0)[..., None]
    rgb = lay[..., :3] * (1 - 0.30 * face * (1 - tint)) * (0.92 + 0.10 * face * lum)
    rgb = rgb * (0.12 + 0.88 * adim ** 0.7) * (np.array([0.5, 0.75, 1.0], np.float32) ** (1.2 * (1 - adim)))    # he dims and reddens with the light
    dx, dy = hx - ax, hy - ay; nrm = max(1.0, math.hypot(dx, dy)); sh = max(2.0, 17.0 * ah)
    if nrm < 60: dx, dy, nrm = 0.0, -1.0, 1.0
    moved = cv2.warpAffine(a1, np.array([[1, 0, -dx / nrm * sh], [0, 1, -dy / nrm * sh]]), (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
    rim = cv2.GaussianBlur(np.clip(a1 - moved, 0, 1), (0, 0), 2.2)[..., None] * al
    rgb = rgb + rim * np.array([0.10, 0.42, 1.0], np.float32) * 0.85 * lum
    edge = np.clip(1 - cv2.GaussianBlur(a1, (0, 0), 7) ** 3, 0, 1)[..., None]
    wrap = cv2.GaussianBlur(np.clip(bg - 0.45, 0, 1), (0, 0), 18) * al * edge * 0.45
    return np.clip(rgb * vis, 0, 1), al * vis, wrap * vis             # fading with `vis`: gone into the dark, shape intact

def frame(i, src, c, r):
    t = i / FPS; bg, pl = background(t, src, c, r)
    if LAYER == "bg": return (np.clip(bg, 0, 1) * 255 + 0.5).astype(np.uint8)
    rgb, al, wrap = astronaut(t, i, bg, pl)
    if LAYER == "fg":
        c_ = np.clip((rgb * al + wrap) / np.maximum(al, 1e-4), 0, 1)
        return (np.dstack([c_ * (al > 0.002), al]) * 255 + 0.5).astype(np.uint8)
    return (np.clip(bg * (1 - al) + rgb * al + wrap, 0, 1) * 255 + 0.5).astype(np.uint8)

out = sys.argv[1]
rd = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", str(T0), "-i", SIM, "-vf", f"fps={FPS},format=bgr24", "-frames:v", str(N), "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
want = [int(v) for v in sys.argv[2:]] if len(sys.argv) > 2 else None
enc = None; c = r = None
if want is None and out.endswith(".mp4"):
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", "12", "-preset", "slow", "-profile:v", "high", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
elif want is None: os.makedirs(out, exist_ok=True)
for i in range(N):
    src = np.frombuffer(rd.stdout.read(SRC * SRC * 3), np.uint8).reshape(SRC, SRC, 3).astype(np.float32) / 255.0
    if c is None: c, r = hole(src); print("hole", c, r, flush=True)
    if enc: enc.stdin.write(frame(i, src, c, r).tobytes())
    elif want is None: cv2.imwrite(f"{out}/f_{i + 1:04d}.png", frame(i, src, c, r))
    elif i in want: cv2.imwrite(f"{out}_{want.index(i) + 1}.png", frame(i, src, c, r))
    if want and i >= max(want): break
rd.kill()
if enc: enc.stdin.close(); enc.wait()
