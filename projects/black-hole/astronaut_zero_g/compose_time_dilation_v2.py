"""Hook beat 3 + time-dilation scene for the full Short (1080x1920, 30 fps). The final-look floating astronaut plays full
screen with a slow push-in (HOOK seconds), then the frame splits: he keeps the left half and Earth slides in from the right
with the blue timer (00:00:00 -> 01:00:00) and gold year counter (0 -> 7), ending on "1 HOUR = 7 YEARS".
usage: compose_time_dilation_v2.py still OUT.png T | video OUT.mp4      env: FL (final-look frames %04d.png), EARTH (e_%04d.jpg),
HOOK (3.05), SPLIT_DUR (10.8)"""
import cv2, numpy as np, sys, os, math, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FL, EARTH = os.environ['FL'], os.environ['EARTH']
HOOK, SD = float(os.environ.get('HOOK', 3.05)), float(os.environ.get('SPLIT_DUR', 10.8))
W, H, FPS = 1080, 1920, 30; HW = W // 2; DUR = HOOK + SD
BLUE, GOLD, WHITE = (40, 165, 255), (255, 206, 64), (240, 244, 250)
F = lambda n, s: ImageFont.truetype(n, s)
INTER = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'; INTERX = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
MONO = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf'
def smooth(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
C0, C1, FIN0 = 1.7, SD - float(os.environ.get('CNT_END', 1.9)), SD - float(os.environ.get('FIN_HOLD', 1.7))                              # counters run C0..C1 (scene time); the equation fades in at FIN0
def prog(u): return smooth(C0, C1, u)
def hour_secs(u): return float(np.interp(prog(u), [0, 1 / 3, 2 / 3, 1], [0, 523, 1800, 3600]))     # 00:00:00 -> 00:08:43 -> 00:30:00 -> 01:00:00
def years(u): return float(np.interp(prog(u), [0, 1 / 3, 2 / 3, 1], [0, 1.0, 3.5, 7.0]))
def earth_pos(u):
    n = 300; ts = np.linspace(0, max(u, 1e-3), n)
    sp = 0.5 + 13.5 * np.array([smooth(C0, C1 - 1.2, x) for x in ts]) * np.array([1 - 0.75 * smooth(C1 - 0.4, SD, x) for x in ts])
    return float(np.trapezoid(sp, ts)), float(sp[-1])
def text(d, xy, s, font, fill, spacing=0):
    if fill[3] == 0: return
    if spacing:
        w = sum(font.getlength(c) for c in s) + spacing * (len(s) - 1); x = xy[0] - w / 2
        for c in s: d.text((x, xy[1]), c, font=font, fill=fill, anchor='lm'); x += font.getlength(c) + spacing
    else: d.text(xy, s, font=font, fill=fill, anchor='mm')
def src(t):                                                         # 5 s loop with a short cross-fade over the seam
    k = int(round(t * FPS)) % 150; a = cv2.imread(f'{FL}/{k+1:04d}.png').astype(np.float32) / 255
    if k >= 138:
        w = (k - 137) / 13.0; b = cv2.imread(f'{FL}/{k-137:04d}.png').astype(np.float32) / 255     # blends toward the frames just before the loop start
        a = a * (1 - w) + b * w
    return a
def frame(t):
    u = t - HOOK; p = smooth(0.1, 1.2, u)                            # u = scene time; p = how far the screen has split
    z = 1.0 + 0.075 * min(1.0, t / (HOOK + 0.1)) ** 0.9              # slow push-in through the hook
    s = z + (0.80 - z) * p; wl = W + (HW - W) * p                    # scale of the astronaut shot; width of his panel
    ay = (960 + 86 * z) * (1 - p) + 962 * p                          # screen height of the astronaut (source y 1046)
    M = np.float32([[s, 0, wl / 2 - 540 * s], [0, s, ay - 1046 * s]])
    full = cv2.warpAffine(src(t), M, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR, borderValue=0)
    yy = np.arange(H)
    if p > 0:
        fade = (1 - np.clip((yy - 1280) / 260.0, 0, 1)) * np.clip((yy - 130) / 110.0, 0, 1)        # disk falls to black under the timer and above the label
        q = min(1.0, p * 3); full *= (1 - q + q * fade)[:, None, None]      # in early, so the shrinking shot never shows a hard edge
    img = full
    if p > 0:
        pos, sp = earth_pos(u); n = max(1, min(9, int(round(sp * 0.9)))); acc = 0
        for k in range(n):
            fi = int((pos + (k - (n - 1) / 2) * sp / FPS / n) * 30) % 900
            acc = acc + cv2.imread(f'{EARTH}/e_{fi+1:04d}.jpg').astype(np.float32) / 255
        es = 0.70 + 0.03 * smooth(0, SD, u); ew = int(1000 * es); e = cv2.resize(acc / n, (ew, ew), interpolation=cv2.INTER_AREA) * 1.25
        right = np.zeros((H, HW, 3), np.float32); ex = (HW - ew) // 2; ey = 880 - ew // 2; sx0 = max(0, -ex)
        right[ey:ey + ew, max(0, ex):max(0, ex) + ew - 2 * sx0] = e[:, sx0:ew - sx0]
        x0 = int(round(wl)); img = full.copy(); img[:, x0:] = right[:, :W - x0]                   # Earth's half slides in from the right edge
    fin = smooth(FIN0, FIN0 + 0.45, u); img = img * (1 - float(os.environ.get('FIN_DIM', 0.68)) * fin)
    hud = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(hud); A = lambda c, a: c + (int(255 * max(0, min(1, a))),)
    if p > 0:
        x0 = int(round(wl))
        for x, c in ((x0 - 2, BLUE), (x0 + 1, GOLD)): d.line([(x, 150), (x, 1560)], fill=A(c, 0.34 * min(1, p * 3)), width=2)
    lab = smooth(1.0, 1.6, u)
    text(d, (HW / 2, 215), 'NEAR THE', F(INTER, 34), A(BLUE, lab), spacing=5); text(d, (HW / 2, 262), 'BLACK HOLE', F(INTERX, 46), A(WHITE, lab), spacing=3)
    text(d, (HW + HW / 2, 215), 'FAR AWAY', F(INTER, 34), A(GOLD, lab), spacing=5); text(d, (HW + HW / 2, 262), 'ON EARTH', F(INTERX, 46), A(WHITE, lab), spacing=3)
    ct = smooth(1.1, 1.7, u)
    sec = int(round(hour_secs(u))); tm = f'{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}'
    d.rounded_rectangle([40, 1262, HW - 40, 1368], 14, outline=A(BLUE, 0.55 * ct), width=2, fill=(8, 20, 34, int(150 * ct)))
    text(d, (HW / 2, 1315), tm, F(MONO, 74), A(BLUE, ct)); text(d, (HW / 2, 1240), 'TIME NEAR BLACK HOLE', F(INTER, 22), A(BLUE, 0.9 * ct), spacing=4)
    yr = years(u); ytxt = 'YEAR 0' if yr < 0.05 else (f'YEAR {yr:3.1f}' if yr < 6.95 else 'YEAR 7')
    d.rounded_rectangle([HW + 40, 1262, W - 40, 1368], 14, outline=A(GOLD, 0.55 * ct), width=2, fill=(34, 24, 8, int(150 * ct)))
    text(d, (HW + HW / 2, 1315), ytxt, F(MONO, int(os.environ.get('YEAR_PX', 74))), A(GOLD, ct)); text(d, (HW + HW / 2, 1240), 'TIME ON EARTH', F(INTER, 22), A(GOLD, 0.8 * ct), spacing=6)
    if fin > 0:
        f = F(INTERX, int(os.environ.get('FIN_PX', 108))); parts = [('1 HOUR', WHITE), (' = ', BLUE), ('7 YEARS', GOLD)]; tw = sum(f.getlength(q) for q, _ in parts); x = W / 2 - tw / 2
        d.rounded_rectangle([W / 2 - tw / 2 - 26, 1380, W / 2 + tw / 2 + 26, 1576], 26, fill=(0, 0, 0, int(240 * fin)), outline=A(WHITE, 0.35 * fin), width=2)
        for q, c in parts: d.text((x, 1466), q, font=f, fill=A(c, fin), anchor='lm'); x += f.getlength(q)
        d.line([(W / 2 - tw / 2, 1548), (W / 2, 1548)], fill=A(BLUE, fin), width=8); d.line([(W / 2, 1548), (W / 2 + tw / 2, 1548)], fill=A(GOLD, fin), width=8)
    glow = hud.filter(ImageFilter.GaussianBlur(9))
    if fin > 0: glow = Image.alpha_composite(glow, hud.filter(ImageFilter.GaussianBlur(22)))
    out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)[..., ::-1]).convert('RGBA')
    return np.asarray(Image.alpha_composite(Image.alpha_composite(out, glow), hud).convert('RGB'))[..., ::-1]
if sys.argv[1] == 'still': cv2.imwrite(sys.argv[2], frame(float(sys.argv[3])))
else:
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
        '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p', sys.argv[2]], stdin=subprocess.PIPE)
    for k in range(int(round(DUR * FPS))): ff.stdin.write(np.ascontiguousarray(frame(k / FPS)).tobytes())
    ff.stdin.close(); ff.wait()
