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
def galaxy(zf, t):
    """Distant galaxy light: a soft glow layer and a separate layer of thousands of faint stars inside it. The two drift at different
    speeds and the stars shimmer, so the band has depth instead of sitting on the sky like a sticker."""
    if 'g' not in _GAL:
        r = np.random.default_rng(41); Hh, Ww = H + 700, W + 700
        yy, xx = np.mgrid[0:Hh, 0:Ww].astype(np.float32); ang = math.radians(-58)
        d = (xx - Ww * 0.50) * math.cos(ang) + (yy - Hh * 0.32) * math.sin(ang); along = -(xx - Ww * 0.5) * math.sin(ang) + (yy - Hh * 0.32) * math.cos(ang)
        nz = lambda c: cv2.resize(r.normal(0, 1, (Hh // c + 2, Ww // c + 2)).astype(np.float32), (Ww, Hh), interpolation=cv2.INTER_CUBIC)
        n1, n2, n3 = nz(140), nz(44), nz(14)
        wid = 190.0 * (1 + 0.25 * n1)                                                    # the band swells and thins along its length
        band = np.exp(-(d / wid) ** 2) * np.exp(-(along / 1700.0) ** 2); core = np.exp(-(d / (wid * 0.42)) ** 2) * np.exp(-(along / 700.0) ** 2)
        cloud = np.clip(0.80 + 0.22 * n1 + 0.20 * n2 + 0.12 * n3, 0.2, 1.5)
        lanes = np.clip(1 - 0.75 * np.exp(-((d + 26 + 55 * n1 + 20 * n2) / 30.0) ** 2) * np.clip(0.6 + 0.5 * n2, 0, 1), 0.2, 1)   # broken dust lanes
        glow = (band * cloud * lanes)[..., None] * np.array([0.074, 0.058, 0.050], np.float32) + (core * cloud * lanes)[..., None] * np.array([0.040, 0.052, 0.066], np.float32)
        _GAL['g'] = cv2.GaussianBlur(glow, (0, 0), 9)                                   # no hard edges anywhere
        dens = np.clip(band * 1.6 * lanes + 0.02, 0, 1)
        pts = (r.random((Hh, Ww)) < 0.022 * dens ** 1.5).astype(np.float32) * (0.30 + r.pareto(2.3, (Hh, Ww)).astype(np.float32) * 0.28)
        tint = np.where(r.random((Hh, Ww, 1)) < 0.25, np.array([[[1.0, 0.86, 0.70]]], np.float32), np.array([[[0.86, 0.93, 1.0]]], np.float32)).astype(np.float32)
        _GAL['s'] = np.clip(pts, 0, 1)[..., None] * tint; _GAL['ph'] = (r.random((Hh, Ww)) * 6.2832).astype(np.float32); _GAL['pr'] = (0.5 + r.random((Hh, Ww))).astype(np.float32)
    g, st = _GAL['g'], _GAL['s']; Hh, Ww = g.shape[:2]
    tw = (0.62 + 0.38 * np.sin(t * 1.25 * _GAL['pr'] + _GAL['ph']))[..., None]          # every star on its own slow rhythm
    def place(img, z, dx, dy, rot):
        M = cv2.getRotationMatrix2D((Ww / 2, Hh / 2), rot, z); M[0, 2] += W / 2 - Ww / 2 + dx; M[1, 2] += H / 2 - Hh / 2 + dy
        return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
    zg = zf ** 0.55                                                                      # the glow is farther than the stars, so it moves less
    glow = place(g, zg, -3.0 * t, 1.2 * t, 0.22 * t)
    stars = place(st * tw, zf ** 0.8, -6.5 * t, 2.6 * t, 0.30 * t)
    return glow + cv2.GaussianBlur(stars, (0, 0), 0.6) * 1.25 + cv2.GaussianBlur(stars, (0, 0), 2.0) * 0.35
def plate(t, fade=1.0):
    if os.environ.get('OUT_LIVE', '1') == '1':                              # footage at its real speed, looped with a cross-fade, so the disk and its sparks keep moving
        XF = 18; P = NS - 1 - XF; f = (t * 24.0) % P; i = int(f); u = f - i
        rd = lambda k: cv2.imread(f'{SRC}/s_{k+1:04d}.jpg').astype(np.float32)
        img = rd(i) * (1 - u) + rd(i + 1) * u
        if f < XF:                                                          # the end of the last pass melts into the start of this one
            w = f / XF; img = (rd(i + P) * (1 - u) + rd(min(NS - 1, i + P + 1)) * u) * (1 - w) + img * w
        img = img / 255
    else:
        f = t / DUR * (NS - 1); i = int(f); u = f - i                       # the 3.6 s of ship-free footage stretched over the clip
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
    q = min(1.0, t / 4.3); e = q * q * q * (q * (6 * q - 15) + 10)                                       # a real camera move: it gathers speed gently and settles slowly
    creep = 1 - 0.03 * sm(3.6, DUR, t)                                                                   # and never quite stops: a slow drift on through the hold and the text
    Sc = S0 * (S1 / S0) ** e * creep; hy = Y0 + (Y1 - Y0) * e; hx = min(W / 2, HX * Sc) if WIDE else W / 2             # wide: the footage's left edge stays pinned to the frame edge, so no gap ever opens beside the hole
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
            px, py = W / 2 + sx * W * 1.05 * zf - 9.0 * t, H / 2 + sy * H * 1.05 * zf + 3.6 * t     # the nearest stars drift fastest: three depths of sky
            if 0 <= px < W - 1 and 0 <= py < H - 1:
                tw = 0.60 + 0.40 * math.sin(t * (0.9 + 1.3 * abs(sy)) + sx * 47.0)       # slow blinking, each star at its own pace
                if br > 0.6: cv2.circle(st3, (int(px), int(py)), 1, (TINT[tn] * br * tw).tolist(), -1, cv2.LINE_AA)
                else: st3[int(py), int(px)] = TINT[tn] * br * 1.6 * tw
        st3 = cv2.GaussianBlur(st3, (0, 0), 0.7) + cv2.GaussianBlur(st3, (0, 0), 2.4) * 0.35
        if GALAXY: st3 = st3 + galaxy(zf, t) * np.array([1.14, 1.0, 0.90], np.float32)   # a touch of blue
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
    if FX:                                                                    # the camera floats: a few pixels of slow sway and a fraction of a degree of roll
        amp = sm(0.0, 1.4, t); sx_ = (6 * math.sin(0.70 * t + 0.4) + 3 * math.sin(1.9 * t)) * amp; sy_ = (5 * math.sin(0.55 * t + 1.3) + 2 * math.sin(1.6 * t + 2.0)) * amp
        Mc = cv2.getRotationMatrix2D((W / 2, H / 2), 0.32 * math.sin(0.45 * t + 0.8) * amp, 1 + 0.014 * amp); Mc[0, 2] += sx_; Mc[1, 2] += sy_
        out = cv2.warpAffine(out, Mc, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32); vg = np.clip(((xx_ - W / 2) / (W * 0.80)) ** 2 + ((yy_ - H / 2) / (H * 0.78)) ** 2, 0, 1) ** 1.6
        out = out * (1 - 0.34 * vg)[..., None]                                # a real lens darkens toward the corners
        gr = np.random.default_rng(int(t * 30) + 5).normal(0, 1, (H // 2, W // 2)).astype(np.float32)
        gr = cv2.resize(gr, (W, H), interpolation=cv2.INTER_LINEAR) * 0.6 + np.random.default_rng(int(t * 30) + 905).normal(0, 1, (H, W)).astype(np.float32) * 0.4
        out = np.clip(out + gr[..., None] * (0.012 + 0.020 * out.mean(2, keepdims=True)), 0, 1)             # fine grain ties the layers together
    TT = float(os.environ.get('OUT_TEXT_T', 5.0)); ta = sm(TT, TT + 0.5, t)
    if ta > 0:                                                                # final line
        hud = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(hud); f = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf', int(os.environ.get('OUT_TEXT_PX', 84))); LS = int(os.environ.get('OUT_TEXT_LS', 104))
        for n, line in enumerate(['TIME IS NOT', 'THE SAME', 'FOR EVERYONE.']):
            d.text((W / 2, (330 if REAL else (1230 if FULL else (1290 if WIDE else 1180))) + LS * n), line, font=f, fill=(245, 247, 252, int(255 * ta)) if n != 1 else (255, 206, 96, int(255 * ta)), anchor='mm')
        base = Image.fromarray((out * (1 - (0.45 if REAL else 0.25) * ta) * 255).astype(np.uint8)[..., ::-1]).convert('RGBA')
        if os.environ.get('OUT_TEXT_SHADOW') == '1':                       # a soft dark halo under the letters so they read over the bright disk
            sh = hud.getchannel('A').filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * 0.85))
            base = Image.alpha_composite(base, Image.merge('RGBA', [Image.new('L', (W, H), 0)] * 3 + [sh]))
        base = Image.alpha_composite(Image.alpha_composite(base, hud.filter(ImageFilter.GaussianBlur(10))), hud)
        return np.asarray(base.convert('RGB'))[..., ::-1].copy()
    return (out * 255).astype(np.uint8)
if MODE == 'still': cv2.imwrite(sys.argv[4], frame(float(sys.argv[5])))
else:
    ff = subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-',
        '-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[4]], stdin=subprocess.PIPE)
    T0, T1 = float(os.environ.get('OUT_T0', 0)), float(os.environ.get('OUT_T1', DUR))      # OUT_T0/T1 render just a stretch, e.g. an extra second of hold
    for n in range(int(round(T0 * 30)), int(round(T1 * 30))): ff.stdin.write(np.ascontiguousarray(frame(n / 30)).tobytes())
    ff.stdin.close(); ff.wait()
