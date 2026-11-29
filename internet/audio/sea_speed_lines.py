"""Speed lines on the sea-cable light shot (Harsh 29 Nov): streaks rush out from the point of light on the horizon towards the viewer, so the light feels fast.
Reads video/rf6/sbb.mp4, finds the light in every frame, writes video/rf6/sbs.mp4. Run from internet/."""
import subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFilter
W, H, FPS = 1080, 1920, 30; SRC, OUT = 'video/rf6/sbb.mp4', 'video/rf6/sbs.mp4'
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3); n = len(fr)
# the light = the centre of the brightest warm pixels in the band round the horizon
pts = []
for a in fr:
    band = a[760:1120:4, ::4].astype(float); lum = band[..., 0] * 0.5 + band[..., 1] * 0.4 + band[..., 2] * 0.1; th = np.percentile(lum, 99.5); ys, xs = np.nonzero(lum >= th); w = lum[ys, xs] - th + 1
    pts.append(((xs * w).sum() / w.sum() * 4, 760 + (ys * w).sum() / w.sum() * 4))
pts = np.array(pts); k = np.hanning(21); k /= k.sum(); pad = np.pad(pts, ((10, 10), (0, 0)), mode='edge'); pts = np.stack([np.convolve(pad[:, i], k, 'valid') for i in (0, 1)], 1)
rng = np.random.default_rng(5); N = 70; ang = rng.uniform(0, 2 * np.pi, N); ph0 = rng.uniform(0, 1, N); spd = rng.uniform(0.9, 1.9, N); wid = rng.uniform(2, 5.5, N); cool = rng.uniform(0, 1, N) < 0.3
ang = np.where(np.abs(np.sin(ang)) < 0.12, ang + 0.3, ang)      # few lines lying flat along the horizon
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '14', '-preset', 'fast', '-pix_fmt', 'yuv420p', OUT], stdin=subprocess.PIPE)
for i in range(n):
    t = i / FPS; cx, cy = pts[i]; lay = Image.new('RGB', (W, H), (0, 0, 0)); d = ImageDraw.Draw(lay)
    for q in range(N):
        p = (ph0[q] + t * spd[q]) % 1.0; r0 = 60 + (p ** 1.8) * 1500; L = 30 + (p ** 1.5) * 330; al = np.sin(np.pi * p) ** 0.8 * (0.35 + 0.65 * p)
        c, s = np.cos(ang[q]), np.sin(ang[q]); col = (int(190 * al), int(215 * al), int(255 * al)) if cool[q] else (int(255 * al), int(222 * al), int(150 * al))
        d.line([(cx + c * r0, cy + s * r0), (cx + c * (r0 + L), cy + s * (r0 + L))], fill=col, width=int(round(wid[q] * (0.5 + p))))
    lay = lay.filter(ImageFilter.GaussianBlur(1.6)); out = np.minimum(255, fr[i].astype(np.uint16) + (np.asarray(lay).astype(np.uint16) * 0.6).astype(np.uint16)).astype(np.uint8)
    enc.stdin.write(out.tobytes())
enc.stdin.close(); enc.wait(); print('ok', n, 'frames')
