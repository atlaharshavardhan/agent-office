"""Light refracting through a glass sphere (1080x1920, 30 fps). The beam path is traced with Snell's law (glass n = 1.5) and drawn over the
rendered sphere: it bends at the entry surface, crosses the glass, bends again at the exit. Pure black background, slow push-in.
usage: compose_refraction.py SPHERE.png still OUT.png T | SPHERE.png video OUT.mp4 [seconds=8]"""
import cv2, numpy as np, sys, math, subprocess, os
LABELED = os.environ.get('LABELED') == '1'      # explainer style: blue-tinted glass, glowing beam, callout labels at each stage
LASER = os.environ.get('LASER') == '1' or LABELED
ANIM = os.environ.get('ANIM') == '1'            # the beam travels in: 0-1.5 s incoming, 1.5-3 enters, 3-4.5 crosses the glass, 4.5-6 exits and holds
lin = lambda a, b, x: max(0.0, min(1.0, (x - a) / (b - a)))
SPEED = float(os.environ.get('SPEED', 1.0))      # 2.0 plays the whole sequence in 3 s instead of 6
TRANSP = os.environ.get('TRANSP') == '1'           # clear glass: neutral, see-through sphere bending a faint star field behind it, bright beam, no blue glow
POP = os.environ.get('POP') == '1'               # extra life: glass lights up along the beam, star glints, a pulse running down the beam, soft pool of light under the sphere        # thin sharp laser, fixed camera, no surface-reflection streak, glass highlights kept off the beam
SPH = cv2.imread(sys.argv[1]).astype(np.float32) / 255; MODE = sys.argv[2]
W, H, SS = 1080, 1920, 2; N_GLASS = 1.5
def refract(d, n, eta):
    c = -float(np.dot(n, d)); k = 1 - eta * eta * (1 - c * c)
    return None if k < 0 else eta * d + (eta * c - math.sqrt(k)) * n
def trace(y0):                                                  # one ray, sphere radius 1 at the origin, travelling +x at height y0
    p1 = np.array([-math.sqrt(1 - y0 * y0), y0]); n1 = p1.copy()
    d1 = refract(np.array([1.0, 0.0]), n1, 1 / N_GLASS); d1 /= np.linalg.norm(d1)
    p2 = p1 + d1 * (-2 * float(np.dot(d1, p1))); n2 = -p2
    d2 = refract(d1, n2, N_GLASS); d2 /= np.linalg.norm(d2)
    rfl = np.array([1.0, 0.0]) - 2 * float(np.dot([1.0, 0.0], n1)) * n1          # weak surface reflection at entry
    return p1, p2, d2, rfl
def labels(out, cx, cy, R, hmid, t=99.0):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    p1, p2, d2, _ = trace(hmid); P = lambda v: (cx + v[0] * R, cy - v[1] * R)
    e, x = P(p1), P(p2); mid = ((e[0] + x[0]) / 2, (e[1] + x[1]) / 2); inc = (e[0] * 0.5, e[1])
    BLUE, GOLD, WHITE = (70, 170, 255), (255, 206, 90), (245, 248, 255)
    font = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Medium.otf' if os.path.exists('/usr/share/fonts/opentype/inter/Inter-Medium.otf') else '/usr/share/fonts/opentype/inter/Inter-Bold.otf', 32)
    hud = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    def call(pt, box_c, lines, col, dot, t0=0.0):
        nonlocal hud
        al = lin(t0, t0 + 0.4, t) if ANIM else 1.0                   # each label fades in with its stage; all four are in place for the final hold
        if al <= 0: return
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        tw = max(font.getlength(l) for l in lines) + 44; th = 40 * len(lines) + 26
        bx0, by0 = box_c[0] - tw / 2, box_c[1] - th / 2
        ax = min(max(pt[0], bx0 + 20), bx0 + tw - 20); ay = by0 + th if pt[1] > box_c[1] else by0
        d.line([(ax, ay), pt], fill=col + (255,), width=2)
        d.rounded_rectangle([bx0, by0, bx0 + tw, by0 + th], 16, fill=(4, 8, 16, 235), outline=col + (255,), width=3)
        for k, l in enumerate(lines): d.text((box_c[0], by0 + 13 + 20 + 40 * k), l, font=font, fill=(WHITE if col == BLUE else GOLD) + (255,), anchor='mm')
        r = 10; d.ellipse([pt[0] - r, pt[1] - r, pt[0] + r, pt[1] + r], fill=dot + (255,))
        if al < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * al)))
        hud = Image.alpha_composite(hud, lay)
    call(inc, (150, inc[1] - 150), ['Incoming Light', '(Straight Path)'], BLUE, WHITE, 0.55)
    call(e, (e[0] + 175, e[1] - 250), ['Bends In', '(Refraction)'], GOLD, GOLD, 1.5)
    call(mid, (mid[0] - 40, mid[1] + 160), ['Bent Path', 'Inside Glass'], BLUE, WHITE, 3.6)
    call(x, (W - 170, x[1] - 215), ['Bends Out', '(Refraction)'], GOLD, GOLD, 4.5)
    base = Image.fromarray(out[..., ::-1]).convert('RGBA')
    base = Image.alpha_composite(Image.alpha_composite(base, hud.filter(ImageFilter.GaussianBlur(7))), hud)
    return np.asarray(base.convert('RGB'))[..., ::-1].copy()
_SF = {}
def starfield_through(Hc, Wc, cx, cy, R):
    if 'v' not in _SF:
        rng = np.random.default_rng(7); st = np.zeros((Hc, Wc), np.float32)
        for _ in range(int(Hc * Wc / 9000)): cv2.circle(st, (int(rng.uniform(0, Wc)), int(rng.uniform(0, Hc))), int(rng.choice([1, 1, 2, 3])), float(rng.uniform(0.15, 0.7)), -1, cv2.LINE_AA)
        st = cv2.GaussianBlur(st, (0, 0), 0.8)
        yy, xx = np.mgrid[0:Hc, 0:Wc].astype(np.float32); dx, dy = (xx - cx) / R, (yy - cy) / R; rr = np.sqrt(dx * dx + dy * dy); ins = rr < 1
        mx = np.where(ins, cx - dx * R * 0.55, xx); my = np.where(ins, cy - dy * R * 0.55, yy)          # a ball lens flips and magnifies what is behind it
        thr = cv2.remap(st, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR)
        out = np.where(ins, thr * (0.75 + 0.25 * (1 - rr)), st * 0.55)
        _SF['v'] = out[..., None] * np.array([1.0, 0.95, 0.9], np.float32)
    return _SF['v']
def frame(t, dur):
    t_real = t; t = t * SPEED if ANIM else t
    u = t / dur; e = u * u * (3 - 2 * u)
    R = ((385 if (LABELED or TRANSP) else 335) if LASER else 385 + 85 * e) * SS; cx, cy = W * SS / 2, H * SS * ((0.455 if (LABELED or TRANSP) else 0.50) if LASER else 0.48)                 # slow push-in: the sphere grows, always fully in frame
    Wc, Hc = W * SS, H * SS
    img = np.zeros((Hc, Wc, 3), np.float32)
    s = int(round(R / 0.40)); sp = cv2.resize(SPH, (s, s), interpolation=cv2.INTER_AREA) * (1.5 if LASER else 2.3)
    if TRANSP: sp = sp[::-1].mean(2, keepdims=True) * np.array([1.0, 0.97, 0.94], np.float32) * 1.7     # neutral highlights, no colour cast
    elif LABELED: sp = sp[::-1].mean(2, keepdims=True) * np.array([1.0, 0.78, 0.56], np.float32) * 3.2    # blue-tinted reflections; flipped so the big highlight sits low, away from the beam
    x0, y0 = int(cx - s / 2), int(cy - s / 2); xa, ya = max(0, x0), max(0, y0); xb, yb = min(Wc, x0 + s), min(Hc, y0 + s)
    img[ya:yb, xa:xb] = sp[ya - y0:yb - y0, xa - x0:xb - x0]
    rim = np.zeros((Hc, Wc), np.float32); cv2.circle(rim, (int(cx), int(cy)), int(R), 1.0, 2 * SS, cv2.LINE_AA)
    img += cv2.GaussianBlur(rim, (0, 0), 1.2 * SS)[..., None] * np.array([0.34, 0.28, 0.24], np.float32)      # the curved edge of the glass, faint
    if TRANSP:                                               # see-through: stars behind the ball show inverted and magnified inside it, like a real glass sphere
        img += starfield_through(Hc, Wc, cx, cy, R)
        img += cv2.GaussianBlur(rim, (0, 0), 2 * SS)[..., None] * np.array([0.30, 0.30, 0.30], np.float32)
    if LABELED and not TRANSP:
        yy, xx = np.mgrid[0:Hc, 0:Wc].astype(np.float32); rr = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / R
        shell = np.clip((rr - 0.80) / 0.20, 0, 1) ** 2.2 * (rr <= 1.0)                                       # glass thickens toward the edge
        img += shell[..., None] * np.array([0.62, 0.36, 0.16], np.float32) * 0.55
        body = (rr <= 1.0) * (0.035 + 0.085 * np.clip(rr, 0, 1) ** 2.5)                                     # a faint tint through the whole ball: solid glass, not a bubble
        img += body[..., None] * np.array([1.0, 0.55, 0.24], np.float32)
        img += cv2.GaussianBlur(rim, (0, 0), 3 * SS)[..., None] * np.array([1.0, 0.72, 0.45], np.float32) * 1.3 + cv2.GaussianBlur(rim, (0, 0), 12 * SS)[..., None] * np.array([1.0, 0.55, 0.25], np.float32) * 0.5
    if POP:                                                  # a soft pool of light and a contact shadow under the sphere, so it sits in space
        yy2, xx2 = np.mgrid[0:Hc, 0:Wc].astype(np.float32); ex = (xx2 - cx) / (R * 1.05); ey = (yy2 - (cy + R * 1.13)) / (R * 0.16)
        pool = np.exp(-(ex ** 2 + ey ** 2) * 1.6); dark = np.exp(-((ex * 1.9) ** 2 + (ey * 1.5) ** 2) * 1.6)
        img += (pool * 0.42 * (1 - 0.85 * dark))[..., None] * np.array([1.0, 0.60, 0.28], np.float32)
    core = np.zeros((Hc, Wc), np.float32); inner = np.zeros((Hc, Wc), np.float32); spots = np.zeros((Hc, Wc), np.float32); refl = np.zeros((Hc, Wc), np.float32)
    P = lambda v: (int(round(cx + v[0] * R)), int(round(cy - v[1] * R))); STARS = []
    hmid, bw = (0.64, 0.026) if LASER else (0.66, 0.10); NR = (1 if LABELED else 9) if LASER else 21; LW = (5 * SS if (LABELED or TRANSP) else 2 * SS) if LASER else SS
    for k in range(NR):
        f_ = (k / (NR - 1) - 0.5) if NR > 1 else 0.0; y = hmid + bw * f_; wgt = math.exp(-(f_ / 0.33) ** 2)       # one ray keeps an even width; a bundle converges like real light
        p1, p2, d2, rfl = trace(y)
        q1, q2, q3 = (lin(0.0, 1.5, t), 0.22 * lin(1.5, 3.0, t) + 0.78 * lin(3.0, 4.5, t), lin(4.5, 5.5, t)) if ANIM else (1, 1, 1)
        A0 = np.array([-cx / R, p1[1]]); L = lambda a, b, q: (P(a), P(a + (b - a) * q))
        cv2.line(core, *L(A0, p1, q1), wgt, LW, cv2.LINE_AA)                       # incoming beam from the left edge
        if q2 > 0: cv2.line(inner, *L(p1, p2, q2), wgt, LW, cv2.LINE_AA)           # bent path inside the glass
        if q3 > 0: cv2.line(core, *L(p2, p2 + d2 * 2.2, q3), wgt, LW, cv2.LINE_AA) # bent again on leaving
        if ANIM:                                                                    # entry and exit glints, and a bright head on the travelling beam
            head = A0 + (p1 - A0) * q1 if q2 <= 0 else (p1 + (p2 - p1) * q2 if q3 <= 0 else p2 + d2 * 2.2 * q3)
            g1 = lin(1.45, 1.75, t); g2 = lin(4.45, 4.75, t); hd = 1 - lin(5.3, 5.6, t)
            cv2.circle(spots, P(p1), 3 * SS, g1 * (1.0 + 0.8 * (1 - lin(1.75, 2.6, t))), -1, cv2.LINE_AA)
            cv2.circle(spots, P(p2), 3 * SS, g2 * (0.9 + 0.8 * (1 - lin(4.75, 5.4, t))), -1, cv2.LINE_AA)
            cv2.circle(spots, P(head), 3 * SS, 0.9 * hd, -1, cv2.LINE_AA)
            if g1 > 0: STARS.append((*P(p1), g1 * (0.55 + 0.45 * (1 - lin(1.75, 2.6, t)))))
            if g2 > 0: STARS.append((*P(p2), g2 * (0.55 + 0.45 * (1 - lin(4.75, 5.4, t)))))
            continue
        cv2.line(refl, P(p1), P(p1 + rfl * 6), wgt, SS, cv2.LINE_AA)
        cv2.circle(spots, P(p1), 2 * SS, wgt, -1, cv2.LINE_AA); cv2.circle(spots, P(p2), 2 * SS, wgt * 0.8, -1, cv2.LINE_AA)
    breathe = 1 + (0.0 if LASER else 0.04) * math.sin(2 * math.pi * t / 2.7)
    if LASER:
        path = cv2.GaussianBlur(np.maximum(core, inner), (0, 0), 26 * SS); path = np.clip(path / max(1e-6, path.max()) * 1.6, 0, 1)
        img *= (1 - (0.80 if LABELED else 0.88) * path)[..., None]; refl[:] = 0; spots *= (1.0 if ANIM else 0.55)       # reflections fade near the beam so nothing hides the light path
    b = lambda m, sg: cv2.GaussianBlur(m, (0, 0), sg * SS)
    WHITE = np.array([1.0, 1.0, 1.0], np.float32); COOL = np.array([1.0, 0.80, 0.55], np.float32)               # BGR: cool blue-white
    if LASER:
        nrm = lambda m: m / max(1e-6, m.max())
        img += nrm(b(core, 0.55))[..., None] * 1.0 * WHITE + nrm(b(core, 3.0))[..., None] * 0.42 * COOL + nrm(b(core, 12))[..., None] * 0.10 * COOL
        img += nrm(b(inner, 0.55))[..., None] * 0.92 * WHITE + nrm(b(inner, 3.0))[..., None] * 0.30 * COOL + nrm(b(inner, 12))[..., None] * 0.05 * COOL
        if TRANSP:                                              # bright beam with a tight halo, so it reads on a phone without making the glass glow
            BL = np.array([1.0, 0.72, 0.42], np.float32)
            img += nrm(b(core, 1.2))[..., None] * 0.6 * WHITE + (nrm(b(core, 6))[..., None] * 0.45 + nrm(b(inner, 6))[..., None] * 0.32) * BL
        elif LABELED:                                             # stronger blue glow around the beam
            BLUE = np.array([1.0, 0.55, 0.20], np.float32)
            img += (nrm(b(core, 7))[..., None] * 0.55 + nrm(b(core, 22))[..., None] * 0.22 + nrm(b(inner, 7))[..., None] * 0.28 + nrm(b(inner, 22))[..., None] * 0.09) * BLUE
        if POP and not TRANSP:
            lit = nrm(b(inner, 60))[..., None] * 0.15 + nrm(b(inner, 120))[..., None] * 0.07             # the glass itself glows where the light runs through it
            img += lit * np.array([1.0, 0.62, 0.30], np.float32)
        if POP:
            ph = (t_real * 1.6) % 1.0                                                              # a brighter pulse travelling along the beam
            gx = (np.arange(Wc, dtype=np.float32)[None, :] / Wc); pulse = np.exp(-((gx - ph * 1.3 + 0.15) / 0.07) ** 2)
            img += (nrm(b(core, 1.6)) + nrm(b(inner, 1.6)))[..., None] * pulse[..., None] * 0.55
            star = np.zeros((Hc, Wc), np.float32)
            for (px_, py_, a_) in STARS:
                for ang in (0, 90, 45, 135):
                    ln = (100 if ang in (0, 90) else 46) * SS * a_; dxy = (math.cos(math.radians(ang)) * ln, math.sin(math.radians(ang)) * ln)
                    cv2.line(star, (int(px_ - dxy[0]), int(py_ - dxy[1])), (int(px_ + dxy[0]), int(py_ + dxy[1])), a_, SS, cv2.LINE_AA)
            img += (b(star, 1.0)[..., None] * 0.55 + b(star, 5)[..., None] * 0.35) * np.array([1.0, 0.86, 0.66], np.float32)
        core[:] = 0; inner[:] = 0
    img += (b(core, 0.9)[..., None] * 0.80 * WHITE + b(core, 4)[..., None] * 0.34 * COOL + b(core, 18)[..., None] * 0.11 * COOL) * breathe
    img += (b(inner, 0.9)[..., None] * 0.62 * WHITE + b(inner, 5)[..., None] * 0.32 * COOL + b(inner, 22)[..., None] * 0.10 * COOL) * breathe
    img += b(refl, 1.2)[..., None] * 0.035 * COOL + b(refl, 6)[..., None] * 0.012 * COOL
    img += (b(spots, 2.5)[..., None] * 0.55 * WHITE + b(spots, 12)[..., None] * 0.22 * COOL + b(spots, 38)[..., None] * 0.07 * COOL) * breathe   # where the light meets the glass
    out = cv2.resize(np.clip(img, 0, 1), (W, H), interpolation=cv2.INTER_AREA)
    out = (out * 255).astype(np.uint8)
    if LABELED and os.environ.get('NOLABELS') != '1': out = labels(out, cx / SS, cy / SS, R / SS, hmid, t)     # NOLABELS=1 keeps the look, drops the callouts
    return out
if MODE == 'still': cv2.imwrite(sys.argv[3], frame(float(sys.argv[4]), 8.0))
else:
    dur = float(sys.argv[4]) if len(sys.argv) > 4 else 8.0
    ff = subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-',
        '-c:v','libx264','-crf','13','-preset','slow','-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[3]], stdin=subprocess.PIPE)
    for i in range(int(dur * 30)): ff.stdin.write(frame(i / 30, dur).tobytes())
    ff.stdin.close(); ff.wait()
