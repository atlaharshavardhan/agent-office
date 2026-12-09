"""Scene 4 "Your friend is now 60" split screen (12.5 s, 1080x1920, 30 fps), same look as the time-dilation scene.
Left: floating astronaut over the gold black hole, timer to 05:00:00. Right: the friend ageing 25 -> 35 -> 45 -> 60.
Then the reunion (front-view astronaut beside the friend) and the final age comparison. 2D overlays only.
The friend is a grey PLACEHOLDER unless FRIEND=dir holds age_25.png, age_35.png, age_45.png, age_60.png (portraits, same person).
usage: compose_friend_aging.py still OUT.png T | video OUT.mp4     env: BG, FG, EARTH, FRONT (front-view astronaut RGBA png), FRIEND"""
import cv2, numpy as np, sys, os, math, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
BG, FG, EARTH, FRONT = os.environ['BG'], os.environ['FG'], os.environ['EARTH'], os.environ['FRONT']
FRIEND = os.environ.get('FRIEND')
import glob, re
KEYS = sorted(int(re.search(r'age_(\d+)', f).group(1)) for f in glob.glob(f'{FRIEND}/age_*.png')) if FRIEND else []
HELMETOFF = os.environ.get('HELMETOFF')                             # RGBA still of the astronaut with the helmet under his arm (reunion)
BGBLUR, BGDIM = float(os.environ.get('BG_BLUR', 0)), float(os.environ.get('BG_DIM', 1.0))
BGS, BGY, BGX = float(os.environ.get('BG_SCALE', 0.8)), int(os.environ.get('BG_Y0', 250)), int(os.environ.get('BG_X', -6))   # how the black-hole clip sits in the left half
W, H, FPS, DUR = 1080, 1920, 30, float(os.environ.get('S4_DUR', 12.5))
T0, TL, TR, TF = [float(x) for x in os.environ.get('S4_TIMES', '3.2,4.0,7.5,8.4').split(',')]   # ageing start, ageing length, reunion start, cards start
HW = W // 2
BLUE, GOLD, WHITE = (40, 165, 255), (255, 206, 64), (240, 244, 250)
F = lambda n, s: ImageFont.truetype(n, s)
INTER = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'; INTERX = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
MONO = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf'
def smooth(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
# narration: 0-3.4 "a friend on Earth, both 25" | 3.4-6.4 "five hours near the black hole" | 6.4-9.6 "when you return... friend is 60" | 9.6+ "you're still 25"
def prog(t):                                                        # four seconds at a nearly constant rate, eased only at the two ends
    u = max(0.0, min(1.0, (t - T0) / TL)); return 0.78 * u + 0.22 * u * u * (3 - 2 * u)
def age(t): return 25 + 35 * prog(t)
REUNION = lambda t: smooth(TR, TR + 0.8, t)                             # the two worlds merge: he is back, standing next to his friend
def text(d, xy, s, font, fill, spacing=0):
    if fill[3] == 0: return                                          # PIL overwrites rather than blends, so invisible text must not be drawn
    if spacing:
        w = sum(font.getlength(c) for c in s) + spacing * (len(s) - 1); x = xy[0] - w / 2
        for c in s: d.text((x, xy[1]), c, font=font, fill=fill, anchor='lm'); x += font.getlength(c) + spacing
    else: d.text(xy, s, font=font, fill=fill, anchor='mm')
def paste(dst, lay, cx, cy, s, rot=0.0, ycut=None):
    h, w = lay.shape[:2]; M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, s); M[0, 2] += cx - w / 2; M[1, 2] += cy - h / 2
    L = cv2.warpAffine(lay, M, (dst.shape[1], dst.shape[0]), flags=cv2.INTER_LINEAR if s > 1 else cv2.INTER_AREA, borderValue=0); a = np.clip(L[..., 3:4], 0, 1)
    if ycut: a = a * np.clip((ycut - np.arange(dst.shape[0])) / 70.0, 0, 1)[:, None, None]      # half-length framing: fades out below the waist
    return dst * (1 - a) + np.clip(L[..., :3], 0, 1) * a
_IMG, _FLOW = {}, {}
def key_img(k, size):
    if (k, size) not in _IMG: _IMG[(k, size)] = cv2.resize(cv2.imread(f'{FRIEND}/age_{k}.png')[..., :3], (size, int(size * 1.25)), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    return _IMG[(k, size)]
def key_flow(ka, kb, size):
    if (ka, kb, size) not in _FLOW:
        ga, gb = [cv2.cvtColor((key_img(k, size) * 255).astype(np.uint8), cv2.COLOR_BGR2GRAY) for k in (ka, kb)]
        dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        f1 = cv2.GaussianBlur(dis.calc(gb, ga, None), (0, 0), 9); f2 = cv2.GaussianBlur(dis.calc(ga, gb, None), (0, 0), 9)   # smooth, so only the broad shape moves
        _FLOW[(ka, kb, size)] = (f1, f2)
    return _FLOW[(ka, kb, size)]
def friend_layer(a_years, size=420):
    """RGBA portrait of the friend at this age. Real portraits are cross-dissolved between the four ages; otherwise a labelled placeholder."""
    if FRIEND:
        ks = KEYS; j = max(0, min(len(ks) - 2, np.searchsorted(ks, a_years, side='right') - 1)); u = float(np.clip((a_years - ks[j]) / (ks[j + 1] - ks[j]), 0, 1))   # every portrait found is a keyframe
        A, B = [key_img(k, size) for k in (ks[j], ks[j + 1])]
        fab, fba = key_flow(ks[j], ks[j + 1], size)                    # true morph: each face is moved part-way toward the other before they are mixed
        hh_, ww_ = A.shape[:2]; gy, gx = np.mgrid[0:hh_, 0:ww_].astype(np.float32)
        Aw = cv2.remap(A, gx - fab[..., 0] * u, gy - fab[..., 1] * u, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        Bw = cv2.remap(B, gx - fba[..., 0] * (1 - u), gy - fba[..., 1] * (1 - u), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        w_ = u * u * (3 - 2 * u); out = Aw * (1 - w_) + Bw * w_
        hh, ww = out.shape[:2]; yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
        m = np.clip((yy - 0) / (0.16 * hh), 0, 1) * np.clip(1.25 - np.abs(xx - ww / 2) / (0.42 * ww), 0, 1) ** 0.8      # soft top and sides so Earth shows around him
        return np.dstack([out[..., :3], m])
    im = Image.new('RGBA', (size, int(size * 1.25)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); g = int(88 + 40 * (a_years - 25) / 35)
    d.rounded_rectangle([0, 0, size - 1, int(size * 1.25) - 1], 26, fill=(26, 28, 34, 255))
    d.ellipse([size * 0.31, size * 0.20, size * 0.69, size * 0.66], fill=(g, g, g + 4, 255))                 # head
    d.pieslice([size * 0.10, size * 0.74, size * 0.90, size * 1.70], 180, 360, fill=(g - 24, g - 24, g - 18, 255))   # shoulders
    text(d, (size / 2, size * 1.13), 'FRIEND PLACEHOLDER', F(INTER, 22), (150, 155, 165, 255), spacing=2)
    return np.asarray(im).astype(np.float32)[..., [2, 1, 0, 3]] / 255
def frame(t):
    i = min(149, int(t * FPS) % 150); r = REUNION(t)
    # ---------- left world: black hole + floating astronaut ----------
    j = int(t * FPS) % 300; j = j if j < 150 else 299 - j           # the 5 s black-hole clip plays forward then back, so it never jumps
    bg = cv2.imread(f'{BG}/b_{j+1:04d}.png').astype(np.float32) / 255; s = BGS; bw, bh = int(1080 * s), int(1920 * s)
    b = cv2.resize(bg, (bw, bh), interpolation=cv2.INTER_AREA); left = np.zeros((H, HW, 3), np.float32); y0 = BGY; x0 = (bw - HW) // 2 + BGX
    hh = min(bh, H - y0); left[y0:y0 + hh] = b[:hh, x0:x0 + HW]
    if BGBLUR > 0: left = cv2.GaussianBlur(left, (0, 0), BGBLUR) * BGDIM          # the black hole sits back, softly out of focus
    left *= (1 - np.clip((np.arange(H) - 1280) / 260.0, 0, 1))[:, None, None] * np.clip((np.arange(H) - 250) / 120.0, 0, 1)[:, None, None]
    left0 = left.copy()
    a = cv2.imread(f'{FG}/f_{i+1:04d}.png', -1)
    if a is None: a = cv2.imread(FRONT, -1)                          # until the animated frames exist, the still stands in
    a = a.astype(np.float32) / 255
    gold = np.clip((a[..., 2] - a[..., 0] - 0.22) / 0.2, 0, 1)[..., None]            # the gold visor: red far above blue
    hot = np.clip(a[..., :3] - 0.55, 0, None); a[..., :3] -= hot * 0.55 * gold                 # its glare is pulled down so the helmet detail holds
    a[..., :3] *= np.array([0.90, 0.96, 1.04], np.float32)
    bob = 6 * math.sin(2 * math.pi * t / 3.7 + 0.6)
    left = paste(left, a, HW / 2, 1112 + bob, 1.6, 0, ycut=1215)        # head-and-shoulders, same scale as the friend
    # ---------- right world: Earth (dim, behind) + the friend's portrait ----------
    fi = int(t * 30 * 0.5 + 420 * prog(t)) % 900                       # Earth spins fast through the jump
    e = cv2.imread(f'{EARTH}/e_{fi+1:04d}.jpg').astype(np.float32) / 255; ew = 700; e = cv2.resize(e, (ew, ew), interpolation=cv2.INTER_AREA) * 1.15
    right = np.zeros((H, HW, 3), np.float32); ex = (HW - ew) // 2; ey = 640 - ew // 2; sx0 = -ex; right[ey:ey + ew] = e[:, sx0:ew - sx0]
    right = paste(right, friend_layer(age(t), 640), HW / 2, 800, 1.0, ycut=1215)                  # same half-length framing as the astronaut
    img = np.concatenate([left, right], 1)
    # ---------- reunion (the climax): one shared shot, the astronaut at 25 standing next to his friend at 60 ----------
    if r > 0:
        meet = np.zeros((H, W, 3), np.float32)
        e2 = cv2.resize(cv2.imread(f'{EARTH}/e_0200.jpg').astype(np.float32) / 255, (1500, 1500), interpolation=cv2.INTER_AREA) * 0.75
        meet[520:H] = e2[20:20 + H - 520, 210:1290]                  # Earth rising behind both of them
        meet *= np.clip((1500 - np.arange(H)) / 300.0, 0, 1)[:, None, None]
        fl = friend_layer(60, 640); fl[..., :3] = np.clip(fl[..., :3] * 1.16, 0, 1)
        meet = paste(meet, fl, HW + HW / 2 - 6, 790, 1.10, ycut=1215)                               # both faces the same size, height and brightness
        fr = cv2.imread(HELMETOFF or FRONT, -1).astype(np.float32) / 255; fr[..., :3] *= np.array([0.96, 0.99, 1.01], np.float32)
        fr[..., :3] *= 0.93
        meet = paste(meet, fr, HW / 2 + 6, 1090 + bob, 1.56 * 960 / fr.shape[0], 0, ycut=1215)     # faces matched in size, eye line and brightness, barely overlapping
        img = img * (1 - r) + meet * r
    fin = smooth(TF, TF + 0.6, t)
    # ---------- 2D overlays ----------
    hud = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(hud); A = lambda c, al: c + (int(255 * max(0, min(1, al))),)
    for x, c in ((HW - 2, BLUE), (HW + 1, GOLD)):
        if r < 1: d.line([(x, 150), (x, 1560)], fill=A(c, 0.32 * (1 - r)), width=2)      # the divider dissolves when they meet
    lab = smooth(0.3, 1.0, t)
    lab2 = lab * (1 - r)                                             # the top labels leave at the reunion: the cards below name each person once
    text(d, (HW / 2, 215), 'NEAR THE BLACK HOLE', F(INTER, 30), A(BLUE, lab2), spacing=4); text(d, (HW / 2, 264), 'YOU', F(INTERX, 54), A(WHITE, lab2), spacing=4)
    text(d, (HW + HW / 2, 215), 'ON EARTH', F(INTER, 30), A(GOLD, lab2), spacing=4); text(d, (HW + HW / 2, 264), 'YOUR FRIEND', F(INTERX, 54), A(WHITE, lab2), spacing=3)
    ct = smooth(0.8, 1.4, t) * (1 - fin)
    pj = prog(t)
    d.rounded_rectangle([40, 1262, HW - 40, 1368], 14, outline=A(BLUE, 0.55 * ct), width=2, fill=(8, 20, 34, int(150 * ct)))
    sec = int(round(pj * 18000)); text(d, (HW / 2, 1315), f'{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}', F(MONO, 74), A(BLUE, ct)); text(d, (HW / 2, 1240), 'YOUR TIME', F(INTER, 22), A(BLUE, 0.9 * ct), spacing=4)
    d.rounded_rectangle([HW + 40, 1262, W - 40, 1368], 14, outline=A(GOLD, 0.55 * ct), width=2, fill=(34, 24, 8, int(150 * ct)))
    text(d, (HW + HW / 2, 1315), f'AGE {int(round(age(t)))}', F(MONO, 74), A(GOLD, ct)); text(d, (HW + HW / 2, 1240), "FRIEND'S AGE", F(INTER, 22), A(GOLD, 0.9 * ct), spacing=4)
    if fin > 0:                                                      # final comparison, one card per half
        for cx, col, who, ag, sub in ((HW / 2, BLUE, 'YOU', 'AGE 25', 'AFTER 5 HOURS'), (HW + HW / 2, GOLD, 'YOUR FRIEND', 'AGE 60', 'AFTER 35 YEARS')):
            d.rounded_rectangle([cx - 250, 1196, cx + 250, 1560], 26, fill=(0, 0, 0, int(235 * fin)), outline=A(col, 0.7 * fin), width=3)
            text(d, (cx, 1256), who, F(INTERX, 50), A(WHITE, fin), spacing=3); text(d, (cx, 1380), ag, F(INTERX, 128), A(col, fin))
            text(d, (cx, 1500), sub, F(INTER, 40), A(WHITE, fin), spacing=2)
    if os.environ.get('CAPTIONS', '1') == '1':
        CAP = [(0.2, 3.4, ['NOW IMAGINE YOU HAVE A FRIEND', 'ON EARTH. BOTH OF YOU ARE 25.']), (3.4, 6.4, ['YOU SPEND JUST FIVE HOURS', 'NEAR THE BLACK HOLE.']),
               (6.4, 9.6, ['BUT WHEN YOU RETURN…', 'YOUR FRIEND IS NOW 60.']), (9.6, 12.5, ["AND YOU'RE STILL 25."])]
        for a0, a1, lines in CAP:
            ca = smooth(a0, a0 + 0.25, t) * (1 - smooth(a1 - 0.2, a1, t)) if a1 < DUR else smooth(a0, a0 + 0.25, t)
            if ca <= 0: continue
            f = F(INTERX, 50)
            for k, l in enumerate(lines): d.text((W / 2, 1640 + 64 * k), l, font=f, fill=A(WHITE, ca), anchor='mm')
    glow = hud.filter(ImageFilter.GaussianBlur(9))
    out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)[..., ::-1]).convert('RGBA')
    return np.asarray(Image.alpha_composite(Image.alpha_composite(out, glow), hud).convert('RGB'))[..., ::-1]
if sys.argv[1] == 'still': cv2.imwrite(sys.argv[2], frame(float(sys.argv[3])))
else:
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
        '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', sys.argv[2]], stdin=subprocess.PIPE)
    for k in range(int(DUR * FPS)): ff.stdin.write(np.ascontiguousarray(frame(k / FPS)).tobytes())
    ff.stdin.close(); ff.wait()
