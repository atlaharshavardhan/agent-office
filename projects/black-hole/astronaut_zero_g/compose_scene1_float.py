"""Scene 1 (5 s): rear-view floating astronaut over the cropped 9:16 gold black-hole clip.
usage: compose_scene1_float.py BG_DIR ASTRO_SEQ_DIR OUT.mp4"""
import cv2, numpy as np, sys, subprocess, math, os
Z0 = float(os.environ.get('S1_ZOOM', 1.0))      # >1 zooms the plate about its bottom edge, which lifts the hole (Shorts safe area)
GRADE = os.environ.get('S1_GRADE') == '1'; AMBER = os.environ.get('S1_GRADE') == 'amber'      # refined grade: muted gold, neutral suit, cool shadows
AY = float(os.environ.get('S1_AY', 0.675))      # astronaut centre, fraction of frame height
CINE = os.environ.get('S1_CINE') == '1'         # backlit astronaut with an orange rim, softer and dimmer hole, dust in front, slow push-in
rng = np.random.default_rng(7)
DUST = [(rng.uniform(0, 1080), rng.uniform(0, 1920), rng.uniform(-14, 14), rng.uniform(-26, -6), rng.choice([1.2, 1.6, 2.2, 3.0, 7.0, 11.0], p=[.3, .25, .2, .13, .08, .04]), rng.uniform(0.35, 1.0)) for _ in range(90)]
BG, SEQ, OUT = sys.argv[1:4]
W, H, N = 1080, 1920, 150
ff = subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-',
    '-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p','-movflags','+faststart',OUT], stdin=subprocess.PIPE)
for i in range(N):
    t = i / 30.0
    bg = cv2.imread(f'{BG}/b_{i+1:04d}.png').astype(np.float32) / 255
    ez = (t / 5) ** 2 * (3 - 2 * t / 5)
    z = Z0 * (1.0 + (0.10 * ez if CINE else 0.03 * t / 5))           # slow push-in toward the hole
    M = cv2.getRotationMatrix2D((W/2, H*0.5 if Z0 == 1.0 else H), 0, z)
    bg = cv2.warpAffine(bg, M, (W, H), flags=cv2.INTER_LANCZOS4)
    if os.environ.get('S1_GRADE') == 'amber':                # deep golden-orange disk, like the Higgsfield reveal shot
        l_ = (0.114 * bg[..., 0] + 0.587 * bg[..., 1] + 0.299 * bg[..., 2])
        xs = np.array([0.0, 0.12, 0.35, 0.62, 0.85, 1.0], np.float32)                      # luma -> colour ramp (R, G, B)
        ramp = [np.interp(l_, xs, c).astype(np.float32) for c in ([0.0, 0.16, 0.74, 1.0, 1.0, 1.0], [0.0, 0.055, 0.33, 0.60, 0.84, 0.95], [0.0, 0.012, 0.045, 0.13, 0.42, 0.78])]
        tinted = np.dstack([ramp[2], ramp[1], ramp[0]])
        bg = bg * 0.12 + tinted * 0.88
        sh = np.clip(1 - l_ / 0.10, 0, 1)[..., None] ** 2; bg = np.clip(bg + sh * np.array([0.022, 0.010, 0.0], np.float32), 0, 1)   # faint navy in empty space
    elif GRADE:                                                # softer champagne gold, cool blue in the shadows
        l_ = (0.114 * bg[..., 0] + 0.587 * bg[..., 1] + 0.299 * bg[..., 2])[..., None]
        bg = l_ + (bg - l_) * 0.76                           # gold intensity down about a quarter, highlights and detail kept
        bg = bg * np.array([1.04, 1.0, 0.975], np.float32)   # a touch less yellow in the disk itself
        sh = np.clip(1 - l_ / 0.35, 0, 1) ** 1.5             # shadows and dark space only
        bg = np.clip(bg + sh * np.array([0.030, 0.012, 0.0], np.float32) * (0.4 + 2.0 * l_ / 0.35), 0, 1)
    if CINE:                                                 # the hole sits back: a little dimmer, slightly soft, with a glow that blooms off the ring
        bg = cv2.GaussianBlur(bg, (0, 0), 1.4) * 0.84
        bg = np.clip(bg + cv2.GaussianBlur(np.clip(bg - 0.5, 0, 1), (0, 0), 34) * 0.40, 0, 1)
    a = cv2.imread(f'{SEQ}/f_{i+1:04d}.png', -1).astype(np.float32) / 255
    s = (1.02 + 0.02 * t / 5) * float(os.environ.get('S1_ASCALE', 1.0)) * ((1 - 0.07 * ez) if CINE else 1.0)                                  # astronaut 960 px tile -> ~750 px tall
    cx = W/2 + 14 * math.sin(2*math.pi*t/5.0)                # gentle weightless drift
    cy = H*(AY + float(os.environ.get('S1_DRIFT', 0)) * (t / 5) ** 1.2) + 16 * math.sin(2*math.pi*t/3.7 + 0.6)   # S1_DRIFT: slow downward float, fraction of frame height
    rot = 2.2 * math.sin(2*math.pi*t/5.0 + 1.0)
    M = cv2.getRotationMatrix2D((480, 480), rot, s); M[0,2] += cx - 480; M[1,2] += cy - 480
    lay = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LANCZOS4, borderValue=0)
    al = np.clip(lay[..., 3:4], 0, 1); rgb = np.clip(lay[..., :3], 0, 1)
    if GRADE:                                                # neutral white suit: weak (spill) colour is drained, the strong orange patches keep theirs
        g_ = rgb.mean(2, keepdims=True); sat = (rgb.max(2, keepdims=True) - rgb.min(2, keepdims=True)) / (rgb.max(2, keepdims=True) + 1e-4)
        rgb = g_ + (rgb - g_) * np.clip((sat - 0.18) / 0.30, 0.15, 1.0)
        rgb = rgb * np.array([1.015, 1.0, 0.985], np.float32)
    else:
        rgb = rgb * (np.array([0.86, 0.95, 1.05], np.float32) if AMBER else np.array([0.90, 0.96, 1.04], np.float32))   # warm tint (BGR) to sit in the disk light
    if CINE:                                                 # backlit: his back falls dark, the disk light catches only his outline
        lum = rgb.mean(2, keepdims=True)
        dist = cv2.distanceTransform((al[..., 0] > 0.5).astype(np.uint8), cv2.DIST_L2, 5)[..., None]
        ys_ = np.where(al[..., 0].max(1) > 0.5)[0]; top, bot = (ys_.min(), ys_.max()) if len(ys_) else (0, 1)
        fall = np.clip(1.15 - 0.55 * (np.arange(H)[:, None, None] - top) / max(1, bot - top), 0.45, 1.15)      # strongest on helmet and shoulders
        back = cv2.GaussianBlur(bg, (0, 0), 60).mean(2, keepdims=True)                       # how bright the disk is behind each part of him
        lit = np.clip(0.18 + back * 3.2, 0.18, 1.5)
        rim = (np.exp(-dist / 6.0) * 1.5 + np.exp(-dist / 30.0) * 0.16) * fall * lit * (0.45 + 0.9 * lum)
        rgb = rgb * 0.27 * np.array([1.12, 1.0, 0.90], np.float32) + rim * np.array([0.16, 0.56, 1.0], np.float32)
    edge = al * (1 - cv2.erode(al, np.ones((9, 9), np.uint8))[..., None])
    glow = cv2.GaussianBlur(np.clip(bg - 0.45, 0, 1), (0, 0), 22)
    wrap = glow * edge * (0.45 if GRADE else 0.9)                                 # disk light spilling on his outline only
    out = bg * (1 - al) + rgb * al + wrap
    if CINE:                                                 # dust drifting between the camera and him, large grains out of focus
        lay2 = np.zeros((H, W), np.float32)
        for x0, y0, vx, vy, sz, br in DUST:
            px, py = (x0 + vx * t) % W, (y0 + vy * t) % H
            cv2.circle(lay2, (int(px), int(py)), max(1, int(round(sz))), br * (0.9 if sz < 4 else 0.22), -1, cv2.LINE_AA)
        lay2 = cv2.GaussianBlur(lay2, (0, 0), 1.2) + cv2.GaussianBlur(lay2, (0, 0), 5) * 0.6
        out = out + lay2[..., None] * np.array([0.25, 0.62, 1.0], np.float32) * 0.55
        yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32); out = out * (1 - 0.30 * np.clip((((xx_ - W / 2) / (W * 0.75)) ** 2 + ((yy_ - H / 2) / (H * 0.72)) ** 2), 0, 1) ** 1.5)[..., None]
    ff.stdin.write((np.clip(out, 0, 1) * 255).astype(np.uint8).tobytes())
ff.stdin.close(); ff.wait()
