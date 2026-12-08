"""Scene 1 (5 s): rear-view floating astronaut over the cropped 9:16 gold black-hole clip.
usage: compose_scene1_float.py BG_DIR ASTRO_SEQ_DIR OUT.mp4"""
import cv2, numpy as np, sys, subprocess, math, os
Z0 = float(os.environ.get('S1_ZOOM', 1.0))      # >1 zooms the plate about its bottom edge, which lifts the hole (Shorts safe area)
AY = float(os.environ.get('S1_AY', 0.675))      # astronaut centre, fraction of frame height
BG, SEQ, OUT = sys.argv[1:4]
W, H, N = 1080, 1920, 150
ff = subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-',
    '-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p','-movflags','+faststart',OUT], stdin=subprocess.PIPE)
for i in range(N):
    t = i / 30.0
    bg = cv2.imread(f'{BG}/b_{i+1:04d}.png').astype(np.float32) / 255
    z = Z0 * (1.0 + 0.03 * t / 5)                                   # very slow push-in
    M = cv2.getRotationMatrix2D((W/2, H*0.5 if Z0 == 1.0 else H), 0, z)
    bg = cv2.warpAffine(bg, M, (W, H), flags=cv2.INTER_LANCZOS4)
    a = cv2.imread(f'{SEQ}/f_{i+1:04d}.png', -1).astype(np.float32) / 255
    s = (1.02 + 0.02 * t / 5) * float(os.environ.get('S1_ASCALE', 1.0))                                  # astronaut 960 px tile -> ~750 px tall
    cx = W/2 + 14 * math.sin(2*math.pi*t/5.0)                # gentle weightless drift
    cy = H*(AY + float(os.environ.get('S1_DRIFT', 0)) * (t / 5) ** 1.2) + 16 * math.sin(2*math.pi*t/3.7 + 0.6)   # S1_DRIFT: slow downward float, fraction of frame height
    rot = 2.2 * math.sin(2*math.pi*t/5.0 + 1.0)
    M = cv2.getRotationMatrix2D((480, 480), rot, s); M[0,2] += cx - 480; M[1,2] += cy - 480
    lay = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LANCZOS4, borderValue=0)
    al = np.clip(lay[..., 3:4], 0, 1); rgb = np.clip(lay[..., :3], 0, 1)
    rgb = rgb * np.array([0.90, 0.96, 1.04], np.float32)     # warm tint (BGR) to sit in the gold light
    edge = al * (1 - cv2.erode(al, np.ones((9, 9), np.uint8))[..., None])
    glow = cv2.GaussianBlur(np.clip(bg - 0.45, 0, 1), (0, 0), 22)
    wrap = glow * edge * 0.9                                 # disk light spilling on his outline only
    out = bg * (1 - al) + rgb * al + wrap
    ff.stdin.write((np.clip(out, 0, 1) * 255).astype(np.uint8).tobytes())
ff.stdin.close(); ff.wait()
