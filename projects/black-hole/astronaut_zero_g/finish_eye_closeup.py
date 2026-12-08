"""Finish the eye close-up: slow push-in, the visor reflection drifting slightly across the glass, then a hard cut to the wide shot.
usage: finish_eye_closeup.py EYE_FRAMES_DIR WIDE.mp4 OUT.mp4   (eye frames e_%04d.png at 1080x1920, 30 fps, blink already trimmed off)"""
import cv2, numpy as np, sys, subprocess, glob
D, WIDE, OUT = sys.argv[1:4]; W, H = 1080, 1920
fs = sorted(glob.glob(f'{D}/e_*.png')); N = len(fs); WN = 150 - N            # eye part, then the wide shot fills the rest of 5 s
ff = subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-',
    '-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p','-movflags','+faststart',OUT], stdin=subprocess.PIPE)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
RX, RY = 0.76 * W, 0.42 * H                                                  # centre of the black-hole reflection on the visor
mask = np.exp(-(((xx - RX) / 250) ** 2 + ((yy - RY) / 330) ** 2) ** 1.5)      # soft region: only the reflection slides, the face does not
for i, f in enumerate(fs):
    u = i / (N - 1); e = u * u * (3 - 2 * u)
    img = cv2.imread(f)
    dx = (-12 + 30 * e) * mask; dy = (8 - 14 * e) * mask                      # reflection glides across the curved glass
    img = cv2.remap(img, xx - dx, yy - dy, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    z = 1.0 + 0.16 * (0.35 * u + 0.65 * e)                                    # very slow push-in toward the eye and the reflection
    M = cv2.getRotationMatrix2D((0.50 * W, 0.42 * H), 0, z)
    ff.stdin.write(cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LANCZOS4).tobytes())
cap = cv2.VideoCapture(WIDE)
for k in range(WN):                                                           # quick cut: the astronaut facing the enormous black hole
    ok, fr = cap.read()
    z = 1.10 - 0.10 * min(1, k / 10) ** 0.5                                   # a short settle so the cut lands with weight
    M = cv2.getRotationMatrix2D((W / 2, H * 0.45), 0, z)
    ff.stdin.write(cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LANCZOS4).tobytes())
ff.stdin.close(); ff.wait()
