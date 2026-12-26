"""Starlink hologram, 2.5D: flat layers at different depths (background, far orbit arcs, globe, near orbit arcs and
satellites, projector base), each with its own blur, glow and parallax offset. usage: holo_starlink_25d.py EARTH.jpg OUT.png [t]"""
import cv2, numpy as np, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 1080, 1920; t = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
CY, CX, R = 900, 540, 300                                     # globe centre and radius
CYAN = np.array([255, 225, 90], np.float32) / 255            # BGR: electric cyan-blue
def blank(): return np.zeros((H, W, 3), np.float32)
def glow(img, s1=3, s2=14, s3=40, k=(0.9, 0.6, 0.35)):
    return img + cv2.GaussianBlur(img, (0, 0), s1) * k[0] + cv2.GaussianBlur(img, (0, 0), s2) * k[1] + cv2.GaussianBlur(img, (0, 0), s3) * k[2]
# ---------- layer 0: dark lab background with bokeh and a perspective grid floor ----------
bg = blank(); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
bg += (0.035 + 0.05 * np.exp(-((xx - CX) ** 2 / 9e5 + (yy - CY) ** 2 / 1.4e6)))[..., None] * np.array([1.0, 0.75, 0.45], np.float32)
rng = np.random.default_rng(4)
for _ in range(38):                                           # out-of-focus workshop lights
    x, y, r = rng.uniform(0, W), rng.uniform(150, 1150), rng.uniform(10, 34); c = (rng.choice([0.25, 0.55, 1.0]), 0.6, 0.35 + rng.uniform(0, 0.5))
    cv2.circle(bg, (int(x), int(y)), int(r), tuple(float(v) * rng.uniform(0.04, 0.12) for v in c), -1, cv2.LINE_AA)
bg = cv2.GaussianBlur(bg, (0, 0), 9)
fl = blank(); hor = 1330
for k in range(-14, 15):                                      # floor grid, converging to the globe
    cv2.line(fl, (int(CX + k * 22), hor), (int(CX + k * 190), H), (0.55, 0.45, 0.2), 1, cv2.LINE_AA)
for k in range(1, 16):
    y = int(hor + (H - hor) * (k / 15) ** 1.8); cv2.line(fl, (0, y), (W, y), (0.55, 0.45, 0.2), 1, cv2.LINE_AA)
fl *= np.clip((yy - hor) / 500, 0, 1)[..., None] * np.clip(1 - np.abs(xx - CX) / 620, 0, 1)[..., None] * 0.55
bg += cv2.GaussianBlur(fl, (0, 0), 1.2)
# ---------- orbit shells: ellipses tilted in depth; the back half is a far layer, the front half a near layer ----------
SHELLS = [(1.13, 0.28, -14, 20), (1.21, 0.34, 9, 18), (1.29, 0.24, -4, 22)]     # low orbit: shells hug the globe (stylised, ~3x real height)     # radius factor, flattening, tilt deg, satellites
def shell_pts(rf, fl_, tilt, n=720):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); x, y = rf * R * np.cos(a), rf * R * fl_ * np.sin(a)
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt)); return np.stack([CX + x * c - y * s, CY + x * s + y * c], 1), np.sin(a)
far, near, sats = blank(), blank(), []
for j, (rf, f_, tl, ns) in enumerate(SHELLS):
    P, front = shell_pts(rf, f_, tl)
    for i in range(len(P) - 1):
        L = near if front[i] > 0 else far
        cv2.line(L, tuple(P[i].astype(int)), tuple(P[i + 1].astype(int)), tuple(float(v) for v in CYAN * (0.55 if front[i] > 0 else 0.22)), 2, cv2.LINE_AA)
    for k in range(ns):
        i = int((k / ns + t * 0.03 * (j + 1)) * len(P)) % len(P); sats.append((P[i], front[i] > 0, j))
# ---------- layer: the globe (night Earth turned into a hologram: city lights as dots, land as faint mesh, lat/long lines) ----------
e = cv2.imread(sys.argv[1]).astype(np.float32) / 255
m = (cv2.GaussianBlur(e.max(2), (0, 0), 3) > 0.04).astype(np.uint8); ys, xs = np.where(m); cx0, cy0 = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2; r0 = max(xs.max() - xs.min(), ys.max() - ys.min()) / 2
e = e[int(cy0 - r0):int(cy0 + r0), int(cx0 - r0):int(cx0 + r0)]      # crop to the Earth disc so it fills the hologram exactly
e = cv2.resize(e, (2 * R, 2 * R), interpolation=cv2.INTER_AREA)
lum = e.mean(2); land = cv2.GaussianBlur((lum > 0.06).astype(np.float32), (0, 0), 1.5); city = np.clip((lum - 0.25) / 0.5, 0, 1)
g = np.zeros((2 * R, 2 * R, 3), np.float32); gy, gx = np.mgrid[0:2 * R, 0:2 * R]; rr = np.sqrt((gx - R) ** 2 + (gy - R) ** 2) / R; inside = rr < 1
dots = ((gx % 7 < 2) & (gy % 7 < 2)).astype(np.float32)                             # halftone dot matrix
g += (land * dots * 0.55 + city * 1.4)[..., None] * CYAN
g += (np.clip((rr - 0.82) / 0.18, 0, 1) ** 2 * inside)[..., None] * CYAN * 0.9       # fresnel rim
g += (inside * 0.05)[..., None] * CYAN
for lat in range(-75, 90, 15):                                # latitude lines
    yv = int(R - R * math.sin(math.radians(lat))); hw = int(R * math.cos(math.radians(lat))); cv2.ellipse(g, (R, yv), (hw, max(1, int(hw * 0.10))), 0, 0, 360, tuple(float(v) * 0.32 for v in CYAN), 1, cv2.LINE_AA)
for lon in range(-75, 90, 25):                                # meridians
    cv2.ellipse(g, (R, R), (int(abs(R * math.sin(math.radians(lon)))), R), 0, 0, 360, tuple(float(v) * 0.28 for v in CYAN), 1, cv2.LINE_AA)
g *= inside[..., None]; g *= (0.88 + 0.12 * (np.sin(gy * 0.9) > 0))[..., None]      # scanlines
globe = blank(); globe[CY - R:CY + R, CX - R:CX + R] = g
# ---------- satellites, laser links between neighbours, and one ground beam from a dish ----------
sl, sf = blank(), blank()
pts = [(p, fr) for p, fr, _ in sats]
for a in range(len(pts)):
    for b in range(a + 1, len(pts)):
        pa, fa = pts[a]; pb, fb = pts[b]; d = np.linalg.norm(pa - pb)
        if 60 < d < 115 and fa and fb and (a + b) % 3 == 0: cv2.line(sl, tuple(pa.astype(int)), tuple(pb.astype(int)), (1.0, 0.95, 0.8), 1, cv2.LINE_AA)
for p, fr, j in sats:
    L = sl if fr else sf; s = 7 if fr else 4; x, y = int(p[0]), int(p[1])
    cv2.fillConvexPoly(L, np.array([[x, y - s], [x + s, y], [x, y + s], [x - s, y]], np.int32), (1.0, 1.0, 1.0) if fr else tuple(float(v) * 0.5 for v in CYAN), cv2.LINE_AA)
dish = np.array([CX + 30, CY + int(R * 0.45)]); top = min((p for p, fr, _ in sats if fr and p[0] > CX + 120 and p[1] < dish[1] - 90), key=lambda p: np.linalg.norm(p - np.array([CX + 250, CY - 30])))      # beam rises up and out to a satellite
for k, w in ((0, 3), (1, 1)): cv2.line(sl, tuple(dish.astype(int)), tuple(top.astype(int)), (0.6, 0.95, 1.0) if k == 0 else (1, 1, 1), w, cv2.LINE_AA)
cv2.circle(sl, tuple(dish.astype(int)), 7, (0.6, 0.95, 1.0), -1, cv2.LINE_AA)
# ---------- projector base: concentric rings and a light cone ----------
base = blank(); by = CY + R + 260
for k, (rx, a_) in enumerate(((330, 0.9), (270, 0.55), (205, 0.4), (140, 0.3))):
    cv2.ellipse(base, (CX, by), (rx, int(rx * 0.16)), 0, 0, 360, tuple(float(v) * a_ for v in CYAN), 3 if k == 0 else 2, cv2.LINE_AA)
cone = np.clip(1 - np.abs(xx - CX) / (60 + (by - yy) * 0.55), 0, 1) * ((yy > CY - R) & (yy < by)) * np.clip((yy - (CY - R)) / (by - CY + R), 0, 1) ** 1.5
base += (cone * 0.10)[..., None] * CYAN
# ---------- depth composite: far layers softer and shifted (parallax), near layers sharp ----------
sh = lambda L, dx: np.roll(L, dx, 1)
img = bg + sh(cv2.GaussianBlur(far, (0, 0), 1.6), -6) * 0.9 + sh(cv2.GaussianBlur(sf, (0, 0), 1.2), -6)
img = img * (1 - 0.65 * np.clip(globe.max(2, keepdims=True) * 3, 0, 1)) + glow(globe, 2, 10, 34, (0.5, 0.45, 0.3))
img += glow(near, 2, 9, 26, (0.8, 0.5, 0.3)) + glow(sl, 2, 7, 22, (1.1, 0.7, 0.35)) + glow(base, 2, 12, 36, (0.7, 0.5, 0.3))
img += np.random.default_rng(9).normal(0, 0.012, img.shape).astype(np.float32)                 # fine grain
ca = img.copy(); ca[..., 2] = np.roll(img[..., 2], 2, 1); ca[..., 0] = np.roll(img[..., 0], -2, 1); img = ca          # slight chromatic fringe
img = 1 - np.exp(-img * 1.25)                                                                      # soft highlight roll-off
out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)[..., ::-1]).convert('RGBA')
hud = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(hud)
fb = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 30); fm = ImageFont.truetype('/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf', 26)
C = (110, 225, 255, 255)
d.text((CX, 290), 'STARLINK', font=ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf', 58), fill=(235, 248, 255, 255), anchor='mm')
d.text((CX, 345), 'LOW EARTH ORBIT  ·  ~550 KM', font=fm, fill=C, anchor='mm')
lx, ly = int(top[0]), int(top[1]); d.line([(lx, ly - 10), (lx + 30, ly - 120), (lx + 30, ly - 140)], fill=C, width=2); d.text((min(lx + 30, W - 110), ly - 162), 'SATELLITE', font=fb, fill=C, anchor='mm')
dx_, dy_ = int(dish[0]), int(dish[1]); d.line([(dx_ - 8, dy_ + 8), (dx_ - 120, dy_ + 240), (dx_ - 120, dy_ + 260)], fill=C, width=2); d.text((dx_ - 120, dy_ + 282), 'YOUR DISH', font=fb, fill=C, anchor='mm')
out = Image.alpha_composite(Image.alpha_composite(out, hud.filter(ImageFilter.GaussianBlur(6))), hud)
cv2.imwrite(sys.argv[2], np.asarray(out.convert('RGB'))[..., ::-1])
