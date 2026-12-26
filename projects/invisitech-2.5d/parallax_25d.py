"""2.5D parallax from one still: the depth map splits the plate into far / mid / near layers with soft edges; what each
layer hides is filled in (inpainted) so the camera can move. Slow push-in with a sideways drift, near layers moving most.
usage: parallax_25d.py PLATE.png DEPTH.png OUTDIR [seconds]   -> OUTDIR/parallax.mp4, layers.png, frame_mid.png"""
import cv2, numpy as np, sys, subprocess, math, os
P = cv2.imread(sys.argv[1]).astype(np.float32) / 255; D = cv2.imread(sys.argv[2], 0).astype(np.float32) / 255; OUT = sys.argv[3]
DUR = float(sys.argv[4]) if len(sys.argv) > 4 else 5.0; H, W = P.shape[:2]
D = cv2.bilateralFilter(D, 9, 0.1, 9)
def band(lo, hi, soft=0.04):                                  # soft 0..1 mask for depth between lo and hi
    a = np.clip((D - lo) / soft + 0.5, 0, 1); b = np.clip((hi - D) / soft + 0.5, 0, 1) if hi < 1 else 1; return a * b
near = band(0.52, 1.0); mid = band(0.27, 0.52)
def fill(img, hole):                                          # inpaint at half size, keep original pixels outside the hole
    small = cv2.resize(img, (W // 2, H // 2), interpolation=cv2.INTER_AREA); m = cv2.resize((hole > 0.2).astype(np.uint8) * 255, (W // 2, H // 2))
    m = cv2.dilate(m, np.ones((15, 15), np.uint8)); f = cv2.inpaint((small * 255).astype(np.uint8), m, 9, cv2.INPAINT_TELEA).astype(np.float32) / 255
    f = cv2.resize(cv2.GaussianBlur(f, (0, 0), 2), (W, H)); hm = cv2.resize(m, (W, H)).astype(np.float32)[..., None] / 255
    return img * (1 - hm) + f * hm
far_rgb = fill(P, np.maximum(near, mid)); mid_rgb = fill(P, near)
far_rgb = cv2.GaussianBlur(far_rgb, (0, 0), 1.2)              # a touch of depth of field on the back wall
LAYERS = [(far_rgb, np.ones((H, W), np.float32), 0.15), (mid_rgb, np.clip(mid + near, 0, 1), 0.55), (P, near, 1.0)]
sm = lambda x: x * x * (3 - 2 * x)
def frame(t):
    u = sm(min(1.0, t / DUR)); out = np.zeros_like(P)
    for k, (rgb, a, z) in enumerate(LAYERS):
        s = 1.04 + 0.06 * z * u; dx = (14 - 34 * u) * z; dy = (-6 * u) * z
        if k == 1: dy += 5 * math.sin(2 * math.pi * t / 2.6)                     # the robot hovers
        M = np.float32([[s, 0, W / 2 * (1 - s) + dx], [0, s, H * 0.45 * (1 - s) + dy]])
        L = cv2.warpAffine(rgb, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        A = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR)[..., None]
        out = out * (1 - A) + L * A
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)
os.makedirs(OUT, exist_ok=True)
cv2.imwrite(f'{OUT}/frame_mid.png', frame(DUR / 2))
show = lambda img, a: cv2.resize((img * a[..., None] * 255).astype(np.uint8), (360, 640))
cv2.imwrite(f'{OUT}/layers.png', np.hstack([show(far_rgb, np.ones((H, W))), show(mid_rgb, np.clip(mid, 0, 1)), show(P, near)]))
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
    '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', f'{OUT}/parallax.mp4'], stdin=subprocess.PIPE)
for n in range(int(DUR * 30)): ff.stdin.write(np.ascontiguousarray(frame(n / 30)).tobytes())
ff.stdin.close(); ff.wait()
