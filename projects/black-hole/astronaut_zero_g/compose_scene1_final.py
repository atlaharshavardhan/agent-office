"""Scene 1 final look (5 s, 1080x1920, 30 fps): astronaut in shadow with real edge light, over the toned-down golden-orange black hole.
usage: compose_scene1_final.py BG_DIR(b_%04d.png) ASTRO_DIR(f_%04d.png RGBA, documentary lighting) OUT.mp4
env: S1F_K suit level (0.388), S1F_AY astronaut centre as a fraction of frame height (0.545)"""
import cv2, numpy as np, math, sys, os, subprocess
BG, FG, OUT = sys.argv[1:4]; W, H, N = 1080, 1920, 150
K = float(os.environ.get('S1F_K', 0.388)); AY = float(os.environ.get('S1F_AY', 0.545))
ff = subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-',
    '-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p','-movflags','+faststart',OUT], stdin=subprocess.PIPE)
xs = np.array([0.0, 0.12, 0.35, 0.62, 0.85, 1.0], np.float32)
for i in range(N):
    t = i / 30.0
    bg = cv2.imread(f'{BG}/b_{i+1:04d}.png').astype(np.float32) / 255
    ez = (t / 5) ** 2 * (3 - 2 * t / 5)
    bg = cv2.warpAffine(bg, cv2.getRotationMatrix2D((W / 2, H), 0, 1.13 * (1 + 0.10 * ez)), (W, H), flags=cv2.INTER_LANCZOS4)   # slow push-in
    l_ = 0.114 * bg[..., 0] + 0.587 * bg[..., 1] + 0.299 * bg[..., 2]
    ramp = [np.interp(l_, xs, c).astype(np.float32) for c in ([0.0, 0.16, 0.74, 1.0, 1.0, 1.0], [0.0, 0.055, 0.33, 0.60, 0.84, 0.95], [0.0, 0.012, 0.045, 0.13, 0.42, 0.78])]
    amber = bg * 0.12 + np.dstack([ramp[2], ramp[1], ramp[0]]) * 0.88                       # golden-orange disk
    g = (0.114 * amber[..., 0] + 0.587 * amber[..., 1] + 0.299 * amber[..., 2])[..., None]
    bg = (g + (amber - g) * 0.74) * 0.86                                                    # colour down about a quarter, a little dimmer
    sh = np.clip(1 - l_ / 0.10, 0, 1)[..., None] ** 2; bg = np.clip(bg + sh * np.array([0.024, 0.011, 0.0], np.float32), 0, 1)   # faint navy in empty space
    bg = cv2.GaussianBlur(bg, (0, 0), 1.2)
    a = cv2.imread(f'{FG}/f_{i+1:04d}.png', -1).astype(np.float32) / 255; R = a.shape[0]
    s = (1.02 + 0.02 * t / 5) * 1.4 * (1 - 0.07 * ez) * 960 / R
    cx = W / 2 + 14 * math.sin(2 * math.pi * t / 5); cy = H * (AY + 0.03 * (t / 5) ** 1.2) + 16 * math.sin(2 * math.pi * t / 3.7 + 0.6)   # slow downward float
    M = cv2.getRotationMatrix2D((R / 2, R / 2), 2.2 * math.sin(2 * math.pi * t / 5 + 1), s); M[0, 2] += cx - R / 2; M[1, 2] += cy - R / 2
    lay = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_AREA, borderValue=0); al = np.clip(lay[..., 3:4], 0, 1); rgb = np.clip(lay[..., :3], 0, 1)
    lum = rgb.mean(2, keepdims=True); a1 = al[..., 0]
    dist = cv2.distanceTransform((a1 > 0.5).astype(np.uint8), cv2.DIST_L2, 5)[..., None]
    back = cv2.GaussianBlur(bg, (0, 0), 60).mean(2, keepdims=True); lit = np.clip(0.25 + back * 2.6, 0.25, 1.2)     # edge light follows the disk behind each part of him
    rim = (np.exp(-dist / 5.0) * 0.55 + np.exp(-dist / 22.0) * 0.10) * lit * (0.5 + 0.8 * lum)
    ys = np.where(a1.max(1) > 0.5)[0]; top, bot = ys.min(), ys.max(); v = (np.arange(H)[:, None, None] - top) / max(1, bot - top)
    up = np.clip(a1 - np.roll(a1, 7, axis=0), 0, 1); side = np.clip(a1 - np.roll(a1, 7, axis=1), 0, 1) + np.clip(a1 - np.roll(a1, -7, axis=1), 0, 1)
    toprim = cv2.GaussianBlur(up + side * 0.45, (0, 0), 2.2)[..., None] * np.clip(1.25 - 2.6 * v, 0, 1) * (0.5 + 0.8 * lum) * 0.85   # ring light on helmet and shoulders
    shade = 1 - 0.16 * np.clip(dist / 42.0, 0, 1)                                                                     # the middle of his back falls off
    rgb = rgb * K * shade * np.array([1.08, 1.0, 0.94], np.float32) + (rim + toprim) * np.array([0.30, 0.62, 1.0], np.float32)
    ff.stdin.write((np.clip(bg * (1 - al) + rgb * al, 0, 1) * 255).astype(np.uint8).tobytes())
ff.stdin.close(); ff.wait()
