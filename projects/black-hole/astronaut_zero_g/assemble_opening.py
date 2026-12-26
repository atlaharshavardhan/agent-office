"""9-second opening (1080x1920, 30 fps): eye close-up with slow push-in (0-4 s) -> brief dark transition (4-5 s) -> wide reveal pulling back (5-9 s).
usage: assemble_opening.py EYE_FRAMES_DIR WIDE_FRAMES_DIR OUT.mp4   (e_%04d.png: 135 blink-free eye frames; w_%04d.png: >=135 wide frames)"""
import cv2, numpy as np, sys, subprocess
D, WD, OUT = sys.argv[1:4]; W, H = 1080, 1920; NE, NW = 135, 135
ff = subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-',
    '-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p','-movflags','+faststart',OUT], stdin=subprocess.PIPE)
sm = lambda a, b, x: (lambda v: v * v * (3 - 2 * v))(max(0.0, min(1.0, (x - a) / (b - a))))
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
mask = np.exp(-(((xx - 0.76 * W) / 250) ** 2 + ((yy - 0.42 * H) / 330) ** 2) ** 1.5)   # only the visor reflection slides
for i in range(NE):                                                                     # SHOT 1 - the mystery
    t = i / 30; u = i / (NE - 1); e = u * u * (3 - 2 * u)
    img = cv2.imread(f'{D}/e_{i+1:04d}.png')
    img = cv2.remap(img, xx - (-12 + 30 * e) * mask, yy - (8 - 14 * e) * mask, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    z = 1.0 + 0.18 * (0.35 * u + 0.65 * e) + 0.10 * sm(3.9, 4.5, t) ** 2               # slow push-in, leaning into the dark
    img = cv2.warpAffine(img, cv2.getRotationMatrix2D((0.50 * W, 0.42 * H), 0, z), (W, H), flags=cv2.INTER_LANCZOS4)
    ff.stdin.write((img.astype(np.float32) * (1 - sm(3.95, 4.5, t))).astype(np.uint8).tobytes())   # SHOT 2 - falls to black
for k in range(NW):                                                                     # SHOT 3 - the scale
    t = 4.5 + k / 30
    nxt = cv2.imread(f'{WD}/w_{k+1:04d}.png'); img = nxt if nxt is not None else img      # hold the last frame if the clip is a frame short
    ff.stdin.write((img.astype(np.float32) * sm(4.5, 5.05, t)).astype(np.uint8).tobytes())          # rises out of the dark
ff.stdin.close(); ff.wait()
