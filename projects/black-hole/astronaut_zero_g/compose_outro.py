"""Outro (6 s, 1080x1920, 30 fps): slow pullback from the black hole (0-4 s), hold wide (4-5 s), final line of text (5-6 s).
The 16:9 clip is made symmetric about the hole (its left side is cut off in the footage) and extended with black space and stars, so a
vertical frame can pull far back. Ship-free footage, same grade and same astronaut look as the Scene 1 final video.
usage: compose_outro.py SRC_DIR(s_%04d.jpg, 2400x2160 crops) ASTRO_DIR(f_%04d.png) still OUT.png T | ... video OUT.mp4"""
import cv2, numpy as np, sys, math, os, subprocess, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SRC, FG, MODE = sys.argv[1], sys.argv[2], sys.argv[3]
W, H, DUR = 1080, 1920, 6.0
NS = len(glob.glob(f'{SRC}/s_*.jpg')); HX, HY = 614.0, 1040.0             # hole centre in the footage
MODE_BG = os.environ.get('OUT_BG', 'wide')       # wide: the real footage, unmirrored, pulled far back with space added above and below | real: footage only, small pullback | mirror
REAL = MODE_BG == 'real'; FULL = MODE_BG == 'full'; WIDE = MODE_BG == 'wide' or FULL      # full: pulls all the way back to the whole 16:9 clip, as in the supplied 9:16 video
S0, S1 = 1.105, float(os.environ.get('OUT_S1', 0.885 if REAL else (1080 / 3840 if FULL else (0.62 if WIDE else 0.40)))); Y0, Y1 = 683.0, (925.0 if REAL else (949.0 if FULL else (900.0 if WIDE else 800.0)))   # start matches the last frame of the Scene 1 video
K = 0.388; xs = np.array([0.0, 0.12, 0.35, 0.62, 0.85, 1.0], np.float32)
rng = np.random.default_rng(11); STARS = [(rng.uniform(-3000, 3000), rng.uniform(-4200, 4200), rng.uniform(0.25, 1.0), rng.choice([1, 1, 1, 2])) for _ in range(2600)]
FX = os.environ.get('OUT_FX') == '1'              # realism pass: distant stars that barely move, glow off the disk, fine grain, darker corners
rngf = np.random.default_rng(23)
FAR = [(rngf.uniform(-1.0, 1.0), rngf.uniform(-1.0, 1.0), min(1.0, 0.22 + rngf.pareto(2.0) * 0.26), rngf.choice([0, 0, 0, 1, 2])) for _ in range(2200)]
sm = lambda a, b, x: (lambda v: v * v * (3 - 2 * v))(max(0.0, min(1.0, (x - a) / (b - a))))
def plate(t, fade=1.0):
    f = t / DUR * (NS - 1); i = int(f); u = f - i                           # the 3.6 s of ship-free footage stretched over 6 s
    a = cv2.imread(f'{SRC}/s_{i+1:04d}.jpg').astype(np.float32); b = cv2.imread(f'{SRC}/s_{min(NS, i+2):04d}.jpg').astype(np.float32)
    img = (a * (1 - u) + b * u) / 255
    if REAL: return img, HX
    if WIDE:                                                      # the real hole, uncut and unmirrored; only its top and bottom edges melt into space
        fb = (1 - np.clip((np.arange(img.shape[0]) - 1620) / 520.0, 0, 1)) ** 2.2; ft = np.clip(np.arange(img.shape[0]) / 260.0, 0, 1)
        m = 1 - fade * (1 - fb * ft)                                   # edges only melt away as the camera pulls back: the first frame is the untouched footage
        return img * m[:, None, None], HX
    right = img[:, int(HX):]; right = right * ((1 - np.clip((np.arange(right.shape[0]) - 1250) / 760.0, 0, 1)) ** 2.6)[:, None, None]   # the cut-off lower ring fades out well before the footage ends
    right = right * np.clip(np.arange(right.shape[0]) / 260.0, 0, 1)[:, None, None]
    right = right * (1 - np.clip((np.arange(right.shape[1]) - 1500) / 286.0, 0, 1))[None, :, None]
    return np.concatenate([right[:, ::-1], right], 1), 1786.0                # mirrored about the hole: (2160, 3572, 3), hole centre at x = 1786
def frame(t):
    e = sm(0.0, 4.0, t) if t < 4 else 1.0; e = 0.5 * e + 0.5 * (min(t, 4.0) / 4.0) if t < 4 else 1.0     # steady pullback, eased at both ends
    Sc = S0 * (S1 / S0) ** e; hy = Y0 + (Y1 - Y0) * e; hx = W / 2 + ((HX * S1 - W / 2) * e if WIDE else 0)     # wide: the hole settles left, its disk sweeping right, as in the footage
    can, hxs = plate(t, 1.0); M = np.float32([[Sc, 0, hx - hxs * Sc], [0, Sc, hy - HY * Sc]])
    bg = cv2.warpAffine(can, M, (W, H), flags=cv2.INTER_AREA if Sc < 1 else cv2.INTER_LANCZOS4, borderValue=0)
    l_ = 0.114 * bg[..., 0] + 0.587 * bg[..., 1] + 0.299 * bg[..., 2]
    ramp = [np.interp(l_, xs, c).astype(np.float32) for c in ([0.0, 0.16, 0.74, 1.0, 1.0, 1.0], [0.0, 0.055, 0.33, 0.60, 0.84, 0.95], [0.0, 0.012, 0.045, 0.13, 0.42, 0.78])]
    amber = bg * 0.12 + np.dstack([ramp[2], ramp[1], ramp[0]]) * 0.88
    g = (0.114 * amber[..., 0] + 0.587 * amber[..., 1] + 0.299 * amber[..., 2])[..., None]
    bg = (g + (amber - g) * 0.74) * 0.86                                      # the Scene 1 grade, unchanged
    sh = np.clip(1 - l_ / 0.10, 0, 1)[..., None] ** 2; bg = np.clip(bg + sh * np.array([0.024, 0.011, 0.0], np.float32), 0, 1)
    cover = np.clip(l_ * 14, 0, 1)
    if FX:                                                                    # far stars: they drift only slightly while the hole shrinks, which reads as depth
        zf = (Sc / S0) ** 0.10; st3 = np.zeros((H, W, 3), np.float32)
        TINT = [np.array([1.0, 0.96, 0.92], np.float32), np.array([1.0, 0.86, 0.72], np.float32), np.array([0.74, 0.86, 1.0], np.float32)]
        for sx, sy, br, tn in FAR:
            px, py = W / 2 + sx * W * 0.95 * zf, H / 2 + sy * H * 0.95 * zf
            if 0 <= px < W - 1 and 0 <= py < H - 1:
                tw = 0.85 + 0.15 * math.sin(t * 2.3 + sx * 40)               # the faintest shimmer
                if br > 0.6: cv2.circle(st3, (int(px), int(py)), 1, (TINT[tn] * br * tw).tolist(), -1, cv2.LINE_AA)
                else: st3[int(py), int(px)] = TINT[tn] * br * 1.6 * tw
        st3 = cv2.GaussianBlur(st3, (0, 0), 0.7) + cv2.GaussianBlur(st3, (0, 0), 2.4) * 0.35
        bg = bg + st3 * (1 - cover)[..., None] * sm(0.2, 2.0, t)
        bg = np.clip(bg + cv2.GaussianBlur(np.clip(bg - 0.55, 0, 1), (0, 0), max(6, 30 * Sc)) * 0.55 + cv2.GaussianBlur(np.clip(bg - 0.35, 0, 1), (0, 0), max(14, 90 * Sc)) * 0.16, 0, 1)   # light bleeding off the disk
    else:
        st = np.zeros((H, W), np.float32)                                     # stars fill the space the footage does not cover
        for sx, sy, br, r in STARS:
            px, py = hx + sx * Sc, hy + sy * Sc
            if 0 <= px < W and 0 <= py < H: cv2.circle(st, (int(px), int(py)), int(r), float(br), -1, cv2.LINE_AA)
        bg = bg + (cv2.GaussianBlur(st, (0, 0), 0.8) * (1 - cover))[..., None] * np.array([1.0, 0.92, 0.86], np.float32) * 0.55 * sm(0.3, 2.5, t)
    i = int(t * 30) % 150; a = cv2.imread(f'{FG}/f_{i+1:04d}.png', -1).astype(np.float32) / 255; R = a.shape[0]; k = Sc / S0
    s = 1.354 * k * 960 / R; cx = hx + 14 * math.sin(2 * math.pi * t / 5) * k; cy = hy + (421 + 16 * math.sin(2 * math.pi * t / 3.7 + 0.6)) * k
    Ma = cv2.getRotationMatrix2D((R / 2, R / 2), 2.2 * math.sin(2 * math.pi * t / 5 + 1), s); Ma[0, 2] += cx - R / 2; Ma[1, 2] += cy - R / 2
    lay = cv2.warpAffine(a, Ma, (W, H), flags=cv2.INTER_AREA, borderValue=0); al = np.clip(lay[..., 3:4], 0, 1); rgb = np.clip(lay[..., :3], 0, 1)
    lum = rgb.mean(2, keepdims=True); a1 = al[..., 0]
    dist = cv2.distanceTransform((a1 > 0.5).astype(np.uint8), cv2.DIST_L2, 5)[..., None] / max(k, 0.2)      # the same edge light, scaled with him
    back = cv2.GaussianBlur(bg, (0, 0), max(8, 60 * k)).mean(2, keepdims=True); lit = np.clip(0.25 + back * 2.6, 0.25, 1.2)
    rim = (np.exp(-dist / 5.0) * 0.55 + np.exp(-dist / 22.0) * 0.10) * lit * (0.5 + 0.8 * lum)
    ys = np.where(a1.max(1) > 0.5)[0]; top, bot = (ys.min(), ys.max()) if len(ys) else (0, 1); v = (np.arange(H)[:, None, None] - top) / max(1, bot - top)
    d7 = max(2, int(round(7 * k))); up = np.clip(a1 - np.roll(a1, d7, axis=0), 0, 1); side = np.clip(a1 - np.roll(a1, d7, axis=1), 0, 1) + np.clip(a1 - np.roll(a1, -d7, axis=1), 0, 1)
    toprim = cv2.GaussianBlur(up + side * 0.45, (0, 0), max(0.8, 2.2 * k))[..., None] * np.clip(1.25 - 2.6 * v, 0, 1) * (0.5 + 0.8 * lum) * 0.85
    shade = 1 - 0.16 * np.clip(dist / 42.0, 0, 1)
    rgb = rgb * K * shade * np.array([1.08, 1.0, 0.94], np.float32) + (rim + toprim) * np.array([0.30, 0.62, 1.0], np.float32)
    out = np.clip(bg * (1 - al) + rgb * al, 0, 1)
    if FX:
        yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32); vg = np.clip(((xx_ - W / 2) / (W * 0.80)) ** 2 + ((yy_ - H / 2) / (H * 0.78)) ** 2, 0, 1) ** 1.6
        out = out * (1 - 0.34 * vg)[..., None]                                # a real lens darkens toward the corners
        gr = np.random.default_rng(int(t * 30) + 5).normal(0, 1, (H // 2, W // 2)).astype(np.float32)
        gr = cv2.resize(gr, (W, H), interpolation=cv2.INTER_LINEAR) * 0.6 + np.random.default_rng(int(t * 30) + 905).normal(0, 1, (H, W)).astype(np.float32) * 0.4
        out = np.clip(out + gr[..., None] * (0.012 + 0.020 * out.mean(2, keepdims=True)), 0, 1)             # fine grain ties the layers together
    ta = sm(5.0, 5.5, t)
    if ta > 0:                                                                # final line
        hud = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(hud); f = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf', 84)
        for n, line in enumerate(['TIME IS NOT', 'THE SAME', 'FOR EVERYONE.']):
            d.text((W / 2, (330 if REAL else (1400 if FULL else (1290 if WIDE else 1180))) + 104 * n), line, font=f, fill=(245, 247, 252, int(255 * ta)) if n != 1 else (255, 206, 96, int(255 * ta)), anchor='mm')
        base = Image.fromarray((out * (1 - (0.45 if REAL else 0.25) * ta) * 255).astype(np.uint8)[..., ::-1]).convert('RGBA')
        base = Image.alpha_composite(Image.alpha_composite(base, hud.filter(ImageFilter.GaussianBlur(10))), hud)
        return np.asarray(base.convert('RGB'))[..., ::-1].copy()
    return (out * 255).astype(np.uint8)
if MODE == 'still': cv2.imwrite(sys.argv[4], frame(float(sys.argv[5])))
else:
    ff = subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-',
        '-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[4]], stdin=subprocess.PIPE)
    for n in range(int(DUR * 30)): ff.stdin.write(np.ascontiguousarray(frame(n / 30)).tobytes())
    ff.stdin.close(); ff.wait()
