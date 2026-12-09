"""Outro (6 s, 1080x1920, 30 fps): slow pullback from the black hole (0-4 s), hold wide (4-5 s), final line of text (5-6 s).
The 16:9 clip is made symmetric about the hole (its left side is cut off in the footage) and extended with black space and stars, so a
vertical frame can pull far back. Ship-free footage, same grade and same astronaut look as the Scene 1 final video.
usage: compose_outro.py SRC_DIR(s_%04d.jpg, 2400x2160 crops) ASTRO_DIR(f_%04d.png) still OUT.png T | ... video OUT.mp4"""
import cv2, numpy as np, sys, math, os, subprocess, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SRC, FG, MODE = sys.argv[1], sys.argv[2], sys.argv[3]
W, H, DUR = 1080, 1920, float(os.environ.get('OUT_DUR', 7.0))      # 0-4 pullback, 4-5 hold, 5-7 final line (readable for 1.5 s)
NS = len(glob.glob(f'{SRC}/s_*.jpg')); HX, HY = 614.0, 1040.0             # hole centre in the footage
MODE_BG = os.environ.get('OUT_BG', 'wide')       # wide: the real footage, unmirrored, pulled far back with space added above and below | real: footage only, small pullback | mirror
REAL = MODE_BG == 'real'; FULL = MODE_BG == 'full'; WIDE = MODE_BG == 'wide' or FULL      # full: pulls all the way back to the whole 16:9 clip, as in the supplied 9:16 video
S0, S1 = 1.105, float(os.environ.get('OUT_S1', 0.885 if REAL else (1080 / 3840 if FULL else (0.62 if WIDE else 0.40)))); Y0, Y1 = 683.0, (925.0 if REAL else (949.0 if FULL else (900.0 if WIDE else 800.0)))   # start matches the last frame of the Scene 1 video
K = 0.388; xs = np.array([0.0, 0.12, 0.35, 0.62, 0.85, 1.0], np.float32)
rng = np.random.default_rng(11); STARS = [(rng.uniform(-3000, 3000), rng.uniform(-4200, 4200), rng.uniform(0.25, 1.0), rng.choice([1, 1, 1, 2])) for _ in range(2600)]
EARTH = os.environ.get('OUT_EARTH')              # dir of g_%04d.jpg (900x900, globe centred): a small Earth far away, slowly turning
GALAXY = os.environ.get('OUT_GALAXY') == '1'     # a faint band of distant galaxy light across the sky
FX = os.environ.get('OUT_FX') == '1'              # realism pass: distant stars that barely move, glow off the disk, fine grain, darker corners
rngf = np.random.default_rng(23)
FAR = [(rngf.uniform(-1.0, 1.0), rngf.uniform(-1.0, 1.0), min(1.0, 0.22 + rngf.pareto(2.0) * 0.26), rngf.choice([0, 0, 0, 1, 2])) for _ in range(2200)]
sm = lambda a, b, x: (lambda v: v * v * (3 - 2 * v))(max(0.0, min(1.0, (x - a) / (b - a))))
_GAL = {}
def galaxy(zf):
    """A soft diagonal band of unresolved starlight with dark dust lanes, very faint; built once, then only drifts with the far stars."""
    if 'g' not in _GAL:
        r = np.random.default_rng(41); Hh, Ww = H + 400, W + 400
        yy, xx = np.mgrid[0:Hh, 0:Ww].astype(np.float32); ang = math.radians(-58)
        d = (xx - Ww * 0.50) * math.cos(ang) + (yy - Hh * 0.30) * math.sin(ang); along = -(xx - Ww * 0.5) * math.sin(ang) + (yy - Hh * 0.30) * math.cos(ang)
        band = np.exp(-(d / 150.0) ** 2) * np.exp(-(along / 1500.0) ** 2); core = np.exp(-(d / 60.0) ** 2) * np.exp(-(along / 520.0) ** 2)
        n1 = cv2.resize(r.normal(0, 1, (Hh // 60 + 2, Ww // 60 + 2)).astype(np.float32), (Ww, Hh), interpolation=cv2.INTER_CUBIC)
        n2 = cv2.resize(r.normal(0, 1, (Hh // 18 + 2, Ww // 18 + 2)).astype(np.float32), (Ww, Hh), interpolation=cv2.INTER_CUBIC)
        cloud = np.clip(0.75 + 0.45 * n1 + 0.25 * n2, 0, 1.6); lanes = np.clip(1 - 0.9 * np.exp(-((d + 18 + 40 * n1) / 26.0) ** 2), 0.15, 1)
        dust = (r.random((Hh, Ww)) > 0.9925).astype(np.float32) * r.random((Hh, Ww)).astype(np.float32)
        img = (band * cloud * lanes)[..., None] * np.array([0.085, 0.072, 0.066], np.float32) + (core * cloud * lanes)[..., None] * np.array([0.055, 0.075, 0.095], np.float32)
        img = cv2.GaussianBlur(img, (0, 0), 5) + cv2.GaussianBlur(dust * (band * 2.2 + 0.0), (0, 0), 0.6)[..., None] * np.array([1.0, 0.95, 0.90], np.float32) * 0.8
        _GAL['g'] = img
    g = _GAL['g']; Hh, Ww = g.shape[:2]
    M = np.float32([[zf, 0, W / 2 - Ww / 2 * zf], [0, zf, H / 2 - Hh / 2 * zf]])
    return cv2.warpAffine(g, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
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
    Sc = S0 * (S1 / S0) ** e; hy = Y0 + (Y1 - Y0) * e; hx = min(W / 2, HX * Sc) if WIDE else W / 2             # wide: the footage's left edge stays pinned to the frame edge, so no gap ever opens beside the hole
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
        if GALAXY: st3 = st3 + galaxy(zf) * np.array([1.14, 1.0, 0.90], np.float32)      # a touch of blue
        bg = bg + st3 * (1 - cover)[..., None] * sm(0.2, 2.0, t)
        bg = np.clip(bg + cv2.GaussianBlur(np.clip(bg - 0.55, 0, 1), (0, 0), max(6, 30 * Sc)) * 0.55 + cv2.GaussianBlur(np.clip(bg - 0.35, 0, 1), (0, 0), max(14, 90 * Sc)) * 0.16, 0, 1)   # light bleeding off the disk
    else:
        st = np.zeros((H, W), np.float32)                                     # stars fill the space the footage does not cover
        for sx, sy, br, r in STARS:
            px, py = hx + sx * Sc, hy + sy * Sc
            if 0 <= px < W and 0 <= py < H: cv2.circle(st, (int(px), int(py)), int(r), float(br), -1, cv2.LINE_AA)
        bg = bg + (cv2.GaussianBlur(st, (0, 0), 0.8) * (1 - cover))[..., None] * np.array([1.0, 0.92, 0.86], np.float32) * 0.55 * sm(0.3, 2.5, t)
    i = int(t * 30) % 150; a = cv2.imread(f'{FG}/f_{i+1:04d}.png', -1).astype(np.float32) / 255; R = a.shape[0]; k = Sc / S0 * ((1 - 0.30 * e) if WIDE else 1.0)      # he recedes a little faster than the camera, so the hole towers over him
    s = 1.354 * k * 960 / R; cx = hx + 14 * math.sin(2 * math.pi * t / 5) * k; cy = hy + (421 * (Sc / S0) * (1 - 0.12 * e if WIDE else 1.0) + 16 * math.sin(2 * math.pi * t / 3.7 + 0.6) * k)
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
    if EARTH:                                                                 # far-off Earth: tiny, turning slowly, arriving as the view widens
        ea = sm(1.2, 3.4, t)
        if ea > 0:
            gi = min(246, 96 + int(t * 12)); g = cv2.imread(f'{EARTH}/g_{gi+1:04d}.jpg').astype(np.float32) / 255      # the daylit stretch of the clip, turning slowly
            dpx = int(78 * (0.85 + 0.15 * ea)); g = cv2.resize(g, (dpx, dpx), interpolation=cv2.INTER_AREA)
            yy_, xx_ = np.mgrid[0:dpx, 0:dpx].astype(np.float32); rr = np.sqrt((xx_ - dpx / 2) ** 2 + (yy_ - dpx / 2) ** 2) / (dpx * 0.466)
            m = np.clip((1.0 - rr) * dpx * 0.12, 0, 1)[..., None] * ea     # soft limb, like a thin atmosphere
            zf2 = (Sc / S0) ** 0.10; ex, ey = int(W / 2 + 300 * zf2 / (S1 / S0) ** 0.10 - dpx / 2), int(H / 2 - 430 * zf2 / (S1 / S0) ** 0.10 - dpx / 2)
            halo = np.exp(-((rr - 1.0) / 0.10) ** 2)[..., None] * (rr > 0.9)[..., None] * 0.10 * ea * np.array([1.0, 0.72, 0.45], np.float32)
            out[ey:ey + dpx, ex:ex + dpx] = out[ey:ey + dpx, ex:ex + dpx] * (1 - m) + np.clip(cv2.GaussianBlur(g, (0, 0), 0.6) * 0.72, 0, 1) * m + halo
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
            d.text((W / 2, (330 if REAL else (1230 if FULL else (1290 if WIDE else 1180))) + 104 * n), line, font=f, fill=(245, 247, 252, int(255 * ta)) if n != 1 else (255, 206, 96, int(255 * ta)), anchor='mm')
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
