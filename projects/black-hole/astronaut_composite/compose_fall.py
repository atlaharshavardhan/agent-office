"""Falling shot from behind: the camera travels with the astronaut (same pose, size and place on screen) while the black hole zooms in, faster and faster.

Background = the clean (no station) tail of the 4K source, slowed to fill the shot, behind the same star canvas
and feather mask used in v4/v5. Astronaut = RGBA sequence from render_fall_anim.py.

Usage: python compose_fall.py OUT.mp4         python compose_fall.py OUT_PREFIX.png T [T ...]   (full-size stills, one file per time)
Env:   LEGS=dir with f_%04d.png, SCRATCH=dir with v.mp4, stars.png, mask.png, POV_DUR=8
"""
import os, subprocess, sys, math
import numpy as np, cv2

D = os.environ.get("SCRATCH", "/tmp/claude-0/s/516252840724/scratchpad/drive")
LEGS = os.environ.get("LEGS", "/tmp/claude-0/s/516252840724/scratchpad/fa/seq")
W, H, FPS = 1080, 1920, 30
DUR = float(os.environ.get("POV_DUR", "8"))
N = int(DUR * FPS)
SRC0, SRC1 = 19.3, 22.85                    # clean part of the source (s)
SW, SH = 3840, 2160
HOLE = np.array([300.0, 1000.0])            # shadow centre in the v4 canvas (band 1728 wide at y = 474)
AIM = np.array([540.0, 620.0])              # where the shadow centre sits on screen
PREVIEW = sys.argv[1].endswith(".png")
END_SIZE = float(os.environ.get("END_SIZE", "1.0"))    # astronaut size at the end: 1.0 = camera stays with him, 0.4 = he falls away
END_ZOOM = float(os.environ.get("END_ZOOM", "3.0"))    # black hole zoom at the end (starts at 1.8)

def smooth(a, b, t):
    x = min(max((t - a) / (b - a), 0.0), 1.0)
    return x * x * (3 - 2 * x)

def zoom(t):
    u = t / DUR
    return 1.8 * (END_ZOOM / 1.8) ** (0.3 * u + 0.7 * u ** 2.6)          # slow drift first, then accelerating toward the hole

def shake(t, amp):
    """Slow float plus a faint tremble, in pixels."""
    return np.array([amp * (math.sin(t * 0.9) + 0.5 * math.sin(t * 2.3 + 1)) + 0.12 * amp * math.sin(t * 31),
                     amp * (math.sin(t * 0.7 + 2) + 0.5 * math.sin(t * 1.9)) + 0.12 * amp * math.sin(t * 37 + 1)])

stars = cv2.imread(f"{D}/stars.png").astype(np.float32) / 255.0      # 1080x1920 canvas
mask = cv2.imread(f"{D}/mask.png", cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255.0   # 1080x972 band feather

def reader():
    stretch = DUR / (SRC1 - SRC0)
    cmd = ["ffmpeg", "-loglevel", "error", "-ss", str(SRC0), "-t", str(SRC1 - SRC0), "-i", f"{D}/v.mp4",
           "-vf", f"setpts={stretch}*PTS,framerate=fps={FPS},format=bgr24", "-frames:v", str(N), "-f", "rawvideo", "-"]
    return subprocess.Popen(cmd, stdout=subprocess.PIPE)

def frame(i, src):
    t = i / FPS
    k = zoom(t)
    off = AIM + shake(t, 5.0) - HOLE * k                             # canvas -> screen: p * k + off
    Mc = np.array([[k, 0, off[0]], [0, k, off[1]]])
    s = k * 1728 / SW                                                # source -> screen
    Ms = np.array([[s, 0, off[0]], [0, s, off[1] + 474 * k]])
    Mm = np.array([[k, 0, off[0]], [0, k, off[1] + 474 * k]])
    bg = cv2.warpAffine(stars, Mc, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    band = cv2.warpAffine(src, Ms, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32) / 255.0
    m = cv2.warpAffine(mask, Mm, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)[..., None]
    out = bg * (1 - m) + band * m
    j = min(i + 1, N)
    legs = cv2.imread(f"{LEGS}/f_{j:04d}.png", cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
    d = shake(t + 10, 3.0)                                           # the body floats slightly against the view
    u = t / DUR
    g = 0.25 * u + 0.75 * u ** 2.4                                   # he pulls away from the camera, faster and faster
    sc = 1.0 * (END_SIZE / 1.0) ** g                                     # size on screen: 100% -> 40%
    cx, cy = 540 + d[0], 1340 + (880 - 1340) * g * (1 - END_SIZE) / 0.6 + d[1]              # body centre climbs toward the shadow
    if sc < 0.98:
        nw = max(2, round(legs.shape[1] * sc))
        legs = cv2.resize(legs, (nw, nw), interpolation=cv2.INTER_AREA)
    r_ = sc * 1080 / legs.shape[1]
    Ml = np.array([[r_, 0, cx - 540 * sc], [0, r_, cy - 540 * sc]])
    lay = np.clip(cv2.warpAffine(legs, Ml, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0), 0, 1)
    out = out * (1 - lay[..., 3:4]) + lay[..., :3] * lay[..., 3:4]
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)

def main():
    out = sys.argv[1]
    rd = reader()
    grab = lambda: np.frombuffer(rd.stdout.read(SW * SH * 3), np.uint8).reshape(SH, SW, 3)
    if PREVIEW:
        want = sorted(int(round(float(x) * FPS)) for x in sys.argv[2:])
        tiles = []
        for i in range(want[-1] + 1):
            src = grab()
            if i in want:
                cv2.imwrite(out.replace(".png", f"_{i / FPS:.0f}s.png"), frame(i, src))
        rd.kill(); return
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-crf", "14", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                           stdin=subprocess.PIPE)
    for i in range(N):
        enc.stdin.write(frame(i, grab()).tobytes())
    enc.stdin.close(); enc.wait()

main()
