"""Rear-view astronaut over the uploaded accretion-disk simulation (1080x1080 footage, black background).
The footage is scaled as one piece around the hole and laid over a star field; stars are hidden inside the shadow.
Usage: python compose_nasa_sim.py OUT_PREFIX      -> three stills (start / middle / end of the approach)
Env:   SIM=footage mp4, STARS=star canvas png (1080x1920), ASTRO_SEQ=dir with f_%04d.png"""
import os, subprocess, sys, math
import numpy as np, cv2
W, H = 1080, 1920
SIM, STARS, SEQ = os.environ["SIM"], os.environ["STARS"], os.environ["ASTRO_SEQ"]
LENS = 140.0
#          footage time, scale, hole on screen, astronaut frame, travel u, height, centre
SHOTS = [(2.0, 2.7, (540, 640), 1, 0.00, 0.40, (560, 1390)),
         (3.2, 3.4, (540, 665), 106, 0.42, 0.42, (543, 1360)),
         (4.4, 4.3, (540, 700), 210, 1.00, 0.40, (535, 1270))]

def grab(t):
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", SIM, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(1080, 1080, 3).astype(np.float32) / 255.0

def hole(src):
    """Centre and radius of the shadow: the dark disc enclosed by the bright ring."""
    g = src.max(axis=2); ys, xs = np.nonzero(g > 0.25)
    cx = (xs.min() + xs.max()) / 2.0
    col = g[:, int(cx) - 3:int(cx) + 4].mean(axis=1); yb = np.nonzero(col > 0.25)[0]
    gaps = [(yb[i + 1] - yb[i], yb[i], yb[i + 1]) for i in range(len(yb) - 1)]
    _, y0, y1 = max(gaps)                                             # the widest dark gap on the centre column is the shadow
    return np.array([cx, (y0 + y1) / 2.0]), (y1 - y0) / 2.0

stars = cv2.imread(STARS).astype(np.float32) / 255.0
for n, (t, s, (hx, hy), fi, u, ah, ac) in enumerate(SHOTS, start=1):
    src = grab(t); c, r = hole(src)
    M = np.array([[s, 0, hx - c[0] * s], [0, s, hy - c[1] * s]])
    pl = np.clip(cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=0), 0, 1)
    k = 1.0 + 0.10 * u
    st = cv2.warpAffine(stars, np.array([[k, 0, hx - 540 * k], [0, k, hy + 260 - 900 * k]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    yy, xx = np.mgrid[0:H, 0:W]; d = np.hypot(xx - hx, yy - hy) / (r * s)
    keep = np.clip((d - 1.0) / 0.25, 0, 1)[..., None] * (1 - np.clip(pl.max(axis=2, keepdims=True) * 4, 0, 1))   # no stars in the shadow or through bright gas
    bg = pl + st * keep * 0.9
    a = cv2.imread(f"{SEQ}/f_{fi:04d}.png", cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
    dist = 9.6 - 1.6 * u; ka = ah * H / (1.9 * a.shape[0] * LENS / (dist * 36.0))
    a = cv2.resize(a, (round(a.shape[1] * ka), round(a.shape[0] * ka)), interpolation=cv2.INTER_AREA if ka < 1 else cv2.INTER_LANCZOS4)
    lay = np.zeros((H, W, 4), np.float32); x0, y0 = int(ac[0] - a.shape[1] / 2), int(ac[1] - a.shape[0] / 2)
    xa, ya = max(0, x0), max(0, y0); xb, yb = min(W, x0 + a.shape[1]), min(H, y0 + a.shape[0])
    lay[ya:yb, xa:xb] = a[ya - y0:yb - y0, xa - x0:xb - x0]; lay = np.clip(lay, 0, 1); al = lay[..., 3:4]
    wrap = cv2.GaussianBlur(np.clip(bg - 0.5, 0, 1), (0, 0), 16) * al * 0.22
    out = bg * (1 - al) + lay[..., :3] * al + wrap
    cv2.imwrite(f"{sys.argv[1]}_{n}.png", (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)); print(n, c, r, flush=True)
