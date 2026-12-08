"""Time-dilation split screen (12.5 s, 1080x1920, 30 fps). Left: floating astronaut over the gold black-hole clip with a
blue HH:MM:SS timer. Right: the supplied Earth-rotation footage, speed-ramped, with a gold year counter. 2D overlays only.
usage: compose_time_dilation.py still OUT.png T | video OUT.mp4
env: BG (b_%04d.png gold hole frames), FG (f_%04d.png astronaut RGBA), EARTH (e_%04d.jpg, globe centred in 1000x1000)"""
import cv2, numpy as np, sys, os, math, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
BG, FG, EARTH = os.environ['BG'], os.environ['FG'], os.environ['EARTH']
W, H, FPS, DUR = 1080, 1920, 30, 13.1
HW = W // 2
BLUE, GOLD, WHITE = (40, 165, 255), (255, 206, 64), (240, 244, 250)      # electric blue, golden yellow
F = lambda n, s: ImageFont.truetype(n, s)
INTER = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'; INTERX = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
MONO = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf'
def smooth(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
# narration beats: 0-2.6 "something stranger" | 2.6-5.6 "near this black hole" | 5.6-8.2 "one hour passes" | 8.2-11.3 "seven years" | 11.3+ equation
def prog(t): return smooth(3.0, 10.6, t)                            # one shared progress, so both counters stay in step
def hour_secs(t): return float(np.interp(prog(t), [0, 0.5, 1], [523, 1800, 3600]))     # 00:08:43 -> 00:30:00 -> 01:00:00
def years(t): return float(np.interp(prog(t), [0, 0.5, 1], [1.0, 3.5, 7.0]))           # YEAR 1.0 -> 3.5 -> 7
def earth_pos(t):                                                   # source seconds into the 30 s rotation: slow, then ramping hard
    n = 400; ts = np.linspace(0, t, n); sp = 0.5 + 13.5 * np.array([smooth(2.6, 9.5, x) for x in ts]) * np.array([1 - 0.75 * smooth(10.8, 12.5, x) for x in ts])
    return float(np.trapezoid(sp, ts)), float(sp[-1])
def text(d, xy, s, font, fill, anchor='mm', spacing=0):
    if fill[3] == 0: return                                          # PIL overwrites rather than blends, so invisible text must not be drawn
    if spacing:
        w = sum(font.getlength(c) for c in s) + spacing * (len(s) - 1); x = xy[0] - w / 2
        for c in s:
            d.text((x, xy[1]), c, font=font, fill=fill, anchor='lm'); x += font.getlength(c) + spacing
    else: d.text(xy, s, font=font, fill=fill, anchor=anchor)
def frame(t):
    i = min(149, int(t * FPS) % 150)
    # ---------- left: gold black hole + floating astronaut (same footage as Scene 1, reframed into the half) ----------
    bg = cv2.imread(f'{BG}/b_{i+1:04d}.png').astype(np.float32) / 255
    s = 0.80; bw, bh = int(1080 * s), int(1920 * s)
    b = cv2.resize(bg, (bw, bh), interpolation=cv2.INTER_AREA)
    left = np.zeros((H, HW, 3), np.float32); y0 = 250; x0 = (bw - HW) // 2 - 6
    left[y0:y0 + bh] = b[:H - y0, x0:x0 + HW][:bh]
    fy = np.clip((np.arange(H) - 1280) / 260.0, 0, 1)[:, None, None]; left *= 1 - fy            # lower disk falls off to black under the timer
    ty = np.clip((np.arange(H) - 250) / 120.0, 0, 1)[:, None, None]; left *= ty
    a = cv2.imread(f'{FG}/f_{i+1:04d}.png', -1).astype(np.float32) / 255
    sa = 0.66; cx = HW / 2 + 6 * math.sin(2 * math.pi * t / 5); cy = 962 + 8 * math.sin(2 * math.pi * t / 3.7 + 0.6)
    M = cv2.getRotationMatrix2D((480, 480), 2 * math.sin(2 * math.pi * t / 5 + 1), sa); M[0, 2] += cx - 480; M[1, 2] += cy - 480
    lay = cv2.warpAffine(a, M, (HW, H), flags=cv2.INTER_AREA, borderValue=0); al = np.clip(lay[..., 3:4], 0, 1)
    rgb = np.clip(lay[..., :3], 0, 1) * np.array([0.90, 0.96, 1.04], np.float32)
    edge = al * (1 - cv2.erode(al, np.ones((7, 7), np.uint8))[..., None])
    left = left * (1 - al) + rgb * al + cv2.GaussianBlur(np.clip(left - 0.45, 0, 1), (0, 0), 14) * edge * 0.9
    # ---------- right: Earth footage, speed-ramped, frames blended when fast ----------
    pos, sp = earth_pos(t); n = max(1, min(9, int(round(sp * 0.9)))); acc = 0
    for k in range(n):
        fi = int(((pos + (k - (n - 1) / 2) * sp / FPS / max(1, n) * 1.0) * 30)) % 900
        acc = acc + cv2.imread(f'{EARTH}/e_{fi+1:04d}.jpg').astype(np.float32) / 255
    e = acc / n; es = float(os.environ.get('EARTH_SCALE', 0.70)) + 0.03 * smooth(0, DUR, t); ew = int(1000 * es)
    e = cv2.resize(e, (ew, ew), interpolation=cv2.INTER_AREA) * 1.25
    right = np.zeros((H, HW, 3), np.float32); ex = (HW - ew) // 2; ey = 880 - ew // 2
    sx0 = max(0, -ex); right[ey:ey + ew, max(0, ex):max(0, ex) + ew - 2 * sx0] = e[:, sx0:ew - sx0]
    img = np.concatenate([left, right], 1) * (1 - 0.68 * smooth(11.3, 11.8, t))   # footage dims so the final result carries the frame
    # ---------- 2D overlays ----------
    hud = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(hud)
    A = lambda c, a: c + (int(255 * max(0, min(1, a))),)
    for x, c in ((HW - 2, BLUE), (HW + 1, GOLD)): d.line([(x, 150), (x, 1560)], fill=A(c, 0.32), width=2)   # blue-and-gold divider
    lab = smooth(0.3, 1.0, t)
    text(d, (HW / 2, 215), 'NEAR THE', F(INTER, 34), A(BLUE, lab), spacing=5); text(d, (HW / 2, 262), 'BLACK HOLE', F(INTERX, 46), A(WHITE, lab), spacing=3)
    text(d, (HW + HW / 2, 215), 'FAR AWAY', F(INTER, 34), A(GOLD, lab), spacing=5); text(d, (HW + HW / 2, 262), 'ON EARTH', F(INTERX, 46), A(WHITE, lab), spacing=3)
    ct = smooth(2.4, 3.0, t)                                         # counters fade in as the narration reaches the black hole
    sec = int(round(hour_secs(t))); tm = f'{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}'
    d.rounded_rectangle([40, 1262, HW - 40, 1368], 14, outline=A(BLUE, 0.55 * ct), width=2, fill=(8, 20, 34, int(150 * ct)))
    text(d, (HW / 2, 1315), tm, F(MONO, 74), A(BLUE, ct))
    text(d, (HW / 2, 1240), 'TIME NEAR BLACK HOLE', F(INTER, 22), A(BLUE, 0.9 * ct), spacing=4)
    yr = years(t); ytxt = f'YEAR {yr:3.1f}' if yr < 6.95 else 'YEAR 7'
    d.rounded_rectangle([HW + 40, 1262, W - 40, 1368], 14, outline=A(GOLD, 0.55 * ct), width=2, fill=(34, 24, 8, int(150 * ct)))
    text(d, (HW + HW / 2, 1315), ytxt, F(MONO, 74), A(GOLD, ct))
    text(d, (HW + HW / 2, 1240), 'TIME ON EARTH', F(INTER, 22), A(GOLD, 0.8 * ct), spacing=6)
    c1 = smooth(10.5, 10.8, t) * (1 - smooth(11.0, 11.4, t)); c2 = c1
    text(d, (HW / 2, 1450), '1 HOUR', F(INTERX, 92), A(WHITE, c1)); text(d, (HW + HW / 2, 1450), '7 YEARS', F(INTERX, 92), A(GOLD, c2))
    fin = smooth(11.3, 11.8, t)                                      # final comparison: fades in, then holds 1.3 s (11.8 -> 13.1)
    if fin > 0:
        f = F(INTERX, 108); parts = [('1 HOUR', WHITE), (' = ', BLUE), ('7 YEARS', GOLD)]; tw = sum(f.getlength(p) for p, _ in parts); x = W / 2 - tw / 2
        d.rounded_rectangle([W / 2 - tw / 2 - 26, 1380, W / 2 + tw / 2 + 26, 1576], 26, fill=(0, 0, 0, int(240 * fin)), outline=A(WHITE, 0.35 * fin), width=2)
        for p, c in parts: d.text((x, 1466), p, font=f, fill=A(c, fin), anchor='lm'); x += f.getlength(p)
        d.line([(W / 2 - tw / 2, 1548), (W / 2, 1548)], fill=A(BLUE, fin), width=8); d.line([(W / 2, 1548), (W / 2 + tw / 2, 1548)], fill=A(GOLD, fin), width=8)
    if os.environ.get('CAPTIONS', '1') == '1':                        # narration captions, synced to the voice-over beats
        CAP = [(0.2, 2.6, ['BUT SOMETHING EVEN STRANGER', 'HAPPENS TO TIME.']), (2.6, 5.6, ["IMAGINE YOU'RE NEAR", 'THIS MASSIVE BLACK HOLE.']),
               (5.6, 8.2, ['FOR YOU, JUST', 'ONE HOUR PASSES.']), (8.2, 11.3, ['BUT FAR AWAY ON EARTH…', 'SEVEN YEARS HAVE PASSED.'])]
        for a0, a1, lines in CAP:
            ca = smooth(a0, a0 + 0.25, t) * (1 - smooth(a1 - 0.2, a1, t))
            if ca <= 0: continue
            f = F(INTERX, 50); wmax = max(f.getlength(l) for l in lines)
            d.rounded_rectangle([W / 2 - wmax / 2 - 30, 1560, W / 2 + wmax / 2 + 30, 1560 + 64 * len(lines) + 24], 18, fill=(0, 0, 0, int(190 * ca)))
            for k, l in enumerate(lines): d.text((W / 2, 1604 + 64 * k), l, font=f, fill=A(WHITE, ca), anchor='mm')
    glow = hud.filter(ImageFilter.GaussianBlur(9))
    if t > 11.3: glow = Image.alpha_composite(glow, hud.filter(ImageFilter.GaussianBlur(22)))   # stronger halo on the final result
    out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)[..., ::-1]).convert('RGBA')
    out = Image.alpha_composite(Image.alpha_composite(out, glow), hud)
    return np.asarray(out.convert('RGB'))[..., ::-1]
if sys.argv[1] == 'still':
    cv2.imwrite(sys.argv[2], frame(float(sys.argv[3])))
else:
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
        '-c:v', 'libx264', '-crf', '14', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', sys.argv[2]], stdin=subprocess.PIPE)
    for k in range(int(DUR * FPS)): ff.stdin.write(np.ascontiguousarray(frame(k / FPS)).tobytes())
    ff.stdin.close(); ff.wait()
