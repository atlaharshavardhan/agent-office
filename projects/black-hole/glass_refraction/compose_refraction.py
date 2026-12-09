"""Light refracting through a glass sphere (1080x1920, 30 fps). The beam path is traced with Snell's law (glass n = 1.5) and drawn over the
rendered sphere: it bends at the entry surface, crosses the glass, bends again at the exit. Pure black background, slow push-in.
usage: compose_refraction.py SPHERE.png still OUT.png T | SPHERE.png video OUT.mp4 [seconds=8]"""
import cv2, numpy as np, sys, math, subprocess, os
LASER = os.environ.get('LASER') == '1'        # thin sharp laser, fixed camera, no surface-reflection streak, glass highlights kept off the beam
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
def frame(t, dur):
    u = t / dur; e = u * u * (3 - 2 * u)
    R = (335 if LASER else 385 + 85 * e) * SS; cx, cy = W * SS / 2, H * SS * (0.50 if LASER else 0.48)                 # slow push-in: the sphere grows, always fully in frame
    Wc, Hc = W * SS, H * SS
    img = np.zeros((Hc, Wc, 3), np.float32)
    s = int(round(R / 0.40)); sp = cv2.resize(SPH, (s, s), interpolation=cv2.INTER_AREA) * (1.5 if LASER else 2.3)
    x0, y0 = int(cx - s / 2), int(cy - s / 2); xa, ya = max(0, x0), max(0, y0); xb, yb = min(Wc, x0 + s), min(Hc, y0 + s)
    img[ya:yb, xa:xb] = sp[ya - y0:yb - y0, xa - x0:xb - x0]
    rim = np.zeros((Hc, Wc), np.float32); cv2.circle(rim, (int(cx), int(cy)), int(R), 1.0, 2 * SS, cv2.LINE_AA)
    img += cv2.GaussianBlur(rim, (0, 0), 1.2 * SS)[..., None] * np.array([0.34, 0.28, 0.24], np.float32)      # the curved edge of the glass, faint
    core = np.zeros((Hc, Wc), np.float32); inner = np.zeros((Hc, Wc), np.float32); spots = np.zeros((Hc, Wc), np.float32); refl = np.zeros((Hc, Wc), np.float32)
    P = lambda v: (int(round(cx + v[0] * R)), int(round(cy - v[1] * R)))
    hmid, bw = (0.64, 0.026) if LASER else (0.66, 0.10); NR = 9 if LASER else 21; LW = 2 * SS if LASER else SS
    for k in range(NR):
        y = hmid + bw * (k / (NR - 1) - 0.5); wgt = math.exp(-((k / (NR - 1) - 0.5) / 0.33) ** 2)
        p1, p2, d2, rfl = trace(y)
        cv2.line(core, (0, P(p1)[1]), P(p1), wgt, LW, cv2.LINE_AA)                 # incoming beam from the left edge
        cv2.line(inner, P(p1), P(p2), wgt, LW, cv2.LINE_AA)                        # bent path inside the glass
        cv2.line(core, P(p2), P(p2 + d2 * 9), wgt, LW, cv2.LINE_AA)                # bent again on leaving
        cv2.line(refl, P(p1), P(p1 + rfl * 6), wgt, SS, cv2.LINE_AA)
        cv2.circle(spots, P(p1), 2 * SS, wgt, -1, cv2.LINE_AA); cv2.circle(spots, P(p2), 2 * SS, wgt * 0.8, -1, cv2.LINE_AA)
    breathe = 1 + (0.0 if LASER else 0.04) * math.sin(2 * math.pi * t / 2.7)
    if LASER:
        path = cv2.GaussianBlur(np.maximum(core, inner), (0, 0), 26 * SS); path = np.clip(path / max(1e-6, path.max()) * 1.6, 0, 1)
        img *= (1 - 0.88 * path)[..., None]; refl[:] = 0; spots *= 0.55       # reflections fade near the beam so nothing hides the light path
    b = lambda m, sg: cv2.GaussianBlur(m, (0, 0), sg * SS)
    WHITE = np.array([1.0, 1.0, 1.0], np.float32); COOL = np.array([1.0, 0.80, 0.55], np.float32)               # BGR: cool blue-white
    if LASER:
        nrm = lambda m: m / max(1e-6, m.max())
        img += nrm(b(core, 0.55))[..., None] * 1.0 * WHITE + nrm(b(core, 3.0))[..., None] * 0.42 * COOL + nrm(b(core, 12))[..., None] * 0.10 * COOL
        img += nrm(b(inner, 0.55))[..., None] * 0.92 * WHITE + nrm(b(inner, 3.0))[..., None] * 0.42 * COOL + nrm(b(inner, 12))[..., None] * 0.10 * COOL
        core[:] = 0; inner[:] = 0
    img += (b(core, 0.9)[..., None] * 0.80 * WHITE + b(core, 4)[..., None] * 0.34 * COOL + b(core, 18)[..., None] * 0.11 * COOL) * breathe
    img += (b(inner, 0.9)[..., None] * 0.62 * WHITE + b(inner, 5)[..., None] * 0.32 * COOL + b(inner, 22)[..., None] * 0.10 * COOL) * breathe
    img += b(refl, 1.2)[..., None] * 0.035 * COOL + b(refl, 6)[..., None] * 0.012 * COOL
    img += (b(spots, 2.5)[..., None] * 0.55 * WHITE + b(spots, 12)[..., None] * 0.22 * COOL + b(spots, 38)[..., None] * 0.07 * COOL) * breathe   # where the light meets the glass
    out = cv2.resize(np.clip(img, 0, 1), (W, H), interpolation=cv2.INTER_AREA)
    return (out * 255).astype(np.uint8)
if MODE == 'still': cv2.imwrite(sys.argv[3], frame(float(sys.argv[4]), 8.0))
else:
    dur = float(sys.argv[4]) if len(sys.argv) > 4 else 8.0
    ff = subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-',
        '-c:v','libx264','-crf','13','-preset','slow','-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[3]], stdin=subprocess.PIPE)
    for i in range(int(dur * 30)): ff.stdin.write(frame(i / 30, dur).tobytes())
    ff.stdin.close(); ff.wait()
