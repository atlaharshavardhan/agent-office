"""Scene 2 (the approach) over the red/orange accretion-disk simulation footage (1080x1080, black background).

Layers, back to front: drifting star field -> the footage, scaled as one piece around the hole (its own motion is the
rotating disk) -> the rear-view astronaut layer (Zero-Gravity Float GLB, rendered by render_zero_g.py), relit by the
disk: an orange rim on the edges that face the hole plus a soft spill of the disk's light.
Usage: python compose_nasa_sim.py OUT.mp4   |   python compose_nasa_sim.py OUT_PREFIX I [I ...]   (stills by frame index)
Env:   SIM=footage mp4, STARS=star canvas png (1080x1920), ASTRO_SEQ=dir with f_%04d.png, ZG_DUR=7, SIM_T0=0.6"""
import os, subprocess, sys, math
import numpy as np, cv2
W, H, FPS = 1080, 1920, 30
SIM, STARS, SEQ = os.environ["SIM"], os.environ["STARS"], os.environ["ASTRO_SEQ"]
DUR, T0, LENS = float(os.environ.get("ZG_DUR", "7")), float(os.environ.get("SIM_T0", "0.6")), 140.0
N = int(DUR * FPS)
SRC = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width", "-of", "csv=p=0", SIM], capture_output=True, text=True).stdout.strip())   # square footage: 1080 or 3840 (4K)
F = SRC / 1080.0
S0, S1 = float(os.environ.get("SIM_S0", "2.7")), float(os.environ.get("SIM_S1", "4.3"))
KEYS = [dict(ah=0.40, ac=(560, 1390), u=0.00), dict(ah=0.42, ac=(545, 1370), u=0.35),
        dict(ah=0.43, ac=(540, 1330), u=0.68), dict(ah=0.40, ac=(535, 1270), u=1.00)]

def key_at(u):
    us = [k["u"] for k in KEYS]
    i = max(j for j in range(len(KEYS) - 1) if us[j] <= u + 1e-9)
    a, b = KEYS[i], KEYS[i + 1]; w = (u - a["u"]) / (b["u"] - a["u"]); w = w * w * (3 - 2 * w) * 0.5 + w * 0.5
    return a["ah"] + (b["ah"] - a["ah"]) * w, (a["ac"][0] + (b["ac"][0] - a["ac"][0]) * w, a["ac"][1] + (b["ac"][1] - a["ac"][1]) * w)

def hole(src):
    """Centre and radius of the shadow, measured once: the widest dark gap on the centre column, centred on the lower arc."""
    g = src.max(axis=2); ys, xs = np.nonzero(g > 0.25); cx = (xs.min() + xs.max()) / 2.0
    col = g[:, int(cx - 3 * F):int(cx + 4 * F)].mean(axis=1); yb = np.nonzero(col > 0.25)[0]
    _, y0, y1 = max((yb[i + 1] - yb[i], yb[i], yb[i + 1]) for i in range(len(yb) - 1))
    low = np.nonzero(g[int(y1 + 40 * F):int(y1 + 90 * F)] > 0.25)[1]           # the arc under the disk is symmetric about the hole
    return np.array([(low.min() + low.max()) / 2.0, (y0 + y1) / 2.0]), (y1 - y0) / 2.0

stars = cv2.imread(STARS).astype(np.float32) / 255.0
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

def frame(i, src, c, r):
    t = i / FPS; x = i / (N - 1.0); u = 0.35 * x + 0.65 * x * x          # the fall keeps gathering speed
    s = S0 / (1 - (1 - S0 / S1) * u)                                  # growth of something you are really approaching
    hx = 540 + 7 * math.sin(0.9 * t + 0.3); hy = 640 + 60 * u + 5 * math.sin(0.7 * t + 1.2)
    se = s / F                                                        # scale relative to the footage's real pixels
    if se < 0.6: src = cv2.resize(src, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA); se *= 2; c = c / 2
    pl = np.clip(cv2.warpAffine(src, np.array([[se, 0, hx - c[0] * se], [0, se, hy - c[1] * se]]), (W, H), flags=cv2.INTER_AREA if se < 1 else cv2.INTER_LANCZOS4, borderValue=0), 0, 1)
    k = 1.0 + 0.10 * u; ang = math.radians(0.9 * t)                   # stars: slow push, slight turn and sideways drift
    R = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]]) * k
    tr = np.array([hx + 6 * t, hy + 260]) - R @ np.array([540.0, 900.0])
    st = cv2.warpAffine(stars, np.hstack([R, tr[:, None]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    d = np.hypot(XX - hx, YY - hy) / (r / F * s)
    keep = np.clip((d - RING) / 0.2, 0, 1)[..., None] * (1 - np.clip(pl.max(axis=2, keepdims=True) * 4, 0, 1))   # none in the shadow or through bright gas
    bg = pl + st * keep * 0.9
    if PLATE:                                                         # nearer star layer and dust: only in the clean plate
        k2 = 1.0 + 0.30 * u; a2 = math.radians(180 + 1.6 * t)
        R2 = np.array([[math.cos(a2), -math.sin(a2)], [math.sin(a2), math.cos(a2)]]) * k2
        t2 = np.array([hx - 11 * t, hy + 180]) - R2 @ np.array([540.0, 900.0])
        st2 = cv2.warpAffine(stars, np.hstack([R2, t2[:, None]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        bg = bg + np.clip(st2 - 0.22, 0, 1) * 1.1 * keep               # only its brighter stars, sliding faster than the far field
        bg = bg + dust(t, u, hx, hy) * np.clip((d - RING) / 0.2, 0, 1)[..., None]
        if not WITH_ASTRO: return (np.clip(bg, 0, 1) * 255 + 0.5).astype(np.uint8)
    a = cv2.imread(f"{SEQ}/f_{i + 1:04d}.png", cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
    ah, ac = key_at(u); dist = 9.6 - 1.6 * u; ka = ah * H / (1.9 * a.shape[0] * LENS / (dist * 36.0))
    if ka < 0.8: a = cv2.resize(a, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA); ka *= 2
    ax = ac[0] + 4 * math.sin(0.8 * t + 2.0); ay = ac[1] + 5 * math.sin(0.6 * t)
    Ma = np.array([[ka, 0, ax - a.shape[1] * ka / 2], [0, ka, ay - a.shape[0] * ka / 2]])
    lay = np.clip(cv2.warpAffine(a, Ma, (W, H), flags=cv2.INTER_CUBIC, borderValue=0), 0, 1); al = lay[..., 3:4]
    rgb = lay[..., :3]
    # light from the disk: a warm grade that is strongest on the side facing the hole, an orange rim on the edges that
    # look toward it, and a soft spill of the brightest gas over the silhouette
    glow = cv2.GaussianBlur(pl, (0, 0), 60); lum = float(np.clip(pl.mean() * 6, 0.5, 1.6))
    face = np.clip(1.15 - (YY - (ay - 260)) / 620.0, 0.25, 1.0)[..., None]          # head and shoulders catch more than the boots
    tint = np.array([0.30, 0.55, 1.0], np.float32)                                # BGR: red-orange
    rgb = rgb * (1 - 0.30 * face * (1 - tint)) * (0.92 + 0.10 * face * lum)
    a1 = al[..., 0]; dirx, diry = hx - ax, (hy - ay)                              # toward the hole
    nrm = math.hypot(dirx, diry); sh = 7.0
    moved = cv2.warpAffine(a1, np.array([[1, 0, -dirx / nrm * sh], [0, 1, -diry / nrm * sh]]), (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
    rim = cv2.GaussianBlur(np.clip(a1 - moved, 0, 1), (0, 0), 2.2)[..., None] * al
    rgb = rgb + rim * np.array([0.10, 0.42, 1.0], np.float32) * 0.85 * lum
    edge = np.clip(1 - cv2.GaussianBlur(a1, (0, 0), 7) ** 3, 0, 1)[..., None]          # only the outline, the body stays solid
    wrap = cv2.GaussianBlur(np.clip(bg - 0.45, 0, 1), (0, 0), 18) * al * edge * 0.45
    if FG:                                                            # astronaut only, straight alpha, full frame: lays exactly over the plate
        c_ = np.clip((rgb * al + wrap) / np.maximum(al, 1e-4), 0, 1)
        return (np.dstack([c_ * (al > 0.002), al]) * 255 + 0.5).astype(np.uint8)
    out = bg * (1 - al) + rgb * al + wrap
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)

FG = os.environ.get("FG") == "1"                                      # FG=1: write the astronaut foreground as RGBA PNGs (OUT is a directory or prefix)
PLATE = os.environ.get("PLATE") in ("1", "2"); WITH_ASTRO = os.environ.get("PLATE") != "1"   # PLATE=1 clean plate, PLATE=2 plate + astronaut
RING = 2.0                                                        # the thin photon ring sits at about twice the measured gap radius: nothing shows inside it
_rng = np.random.default_rng(11); ND = 520
DX, DY = _rng.uniform(-1.6, 1.6, ND), _rng.uniform(-2.6, 2.6, ND); DZ = _rng.uniform(0.0, 6.0, ND)
DS, DB, DW = _rng.uniform(0.7, 1.5, ND), _rng.uniform(0.35, 1.0, ND), _rng.uniform(0.6, 1.4, ND)
def dust(t, u, hx, hy):
    """Grains at real depths in front of the camera: the nearer a grain, the faster it streams past (parallax). They also
    drift inward and swirl slowly around the line of sight to the hole."""
    img = np.zeros((H, W, 3), np.float32)
    z = (DZ - 2.6 * u + 0.10 * t * DW) % 6.0 + 0.35                   # camera advance minus the grains' own fall toward the hole
    ang = 0.05 * t * DW; ca, sa = np.cos(ang), np.sin(ang)
    x = (DX * ca - DY * sa) * (1 - 0.012 * t); y = (DX * sa + DY * ca) * (1 - 0.012 * t)
    px = hx + 620.0 * x / z; py = hy + 620.0 * y / z
    fade = np.clip((z - 0.35) / 0.5, 0, 1) * np.clip((6.35 - z) / 1.2, 0, 1)
    for i in range(ND):
        if not (-10 < px[i] < W + 10 and -10 < py[i] < H + 10): continue
        rad = min(3.2, max(0.7, 1.5 * DS[i] / z[i])); b = DB[i] * fade[i] * min(1.0, 0.25 + 0.5 / z[i])
        cv2.circle(img, (int(px[i] * 16), int(py[i] * 16)), int(rad * 16), (0.50 * b, 0.72 * b, 1.0 * b), -1, cv2.LINE_AA, 4)
    return cv2.GaussianBlur(img, (0, 0), 0.9) + cv2.GaussianBlur(img, (0, 0), 3.0) * 0.5

def reader():
    return subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", str(T0), "-i", SIM, "-vf", f"fps={FPS},format=bgr24", "-frames:v", str(N), "-f", "rawvideo", "-"], stdout=subprocess.PIPE)

out = sys.argv[1]; rd = reader(); c = r = None; enc = None
want = None if (out.endswith(".mp4") or (FG and len(sys.argv) == 2)) else [int(v) for v in sys.argv[2:]]
if want is None and FG: os.makedirs(out, exist_ok=True)
elif want is None:
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", "12", "-preset", "slow", "-profile:v", "high", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
for i in range(N):
    src = np.frombuffer(rd.stdout.read(SRC * SRC * 3), np.uint8).reshape(SRC, SRC, 3).astype(np.float32) / 255.0
    if c is None: c, r = hole(src); print("hole", c, r, flush=True)
    if want is None and FG: cv2.imwrite(f"{out}/f_{i + 1:04d}.png", frame(i, src, c, r))
    elif want is None: enc.stdin.write(frame(i, src, c, r).tobytes())
    elif i in want: cv2.imwrite(f"{out}_{want.index(i) + 1}.png", frame(i, src, c, r))
rd.kill()
if enc: enc.stdin.close(); enc.wait()
