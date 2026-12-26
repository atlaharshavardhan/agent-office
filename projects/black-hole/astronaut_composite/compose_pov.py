"""First-person shot: the astronaut's own legs in the foreground, the black hole ahead, slow push-in.

Background = the clean (no station) tail of the 4K source, slowed to fill the shot, behind the same star canvas
and feather mask used in v4/v5. Legs = RGBA sequence from render_pov_legs.py.

Usage: python compose_pov.py OUT.mp4          python compose_pov.py OUT.png T [T ...]   (preview stills)
Env:   LEGS=dir with p_%04d.png, SCRATCH=dir with v.mp4, stars.png, mask.png, POV_DUR=6
"""
import os, subprocess, sys, math
import numpy as np, cv2

D = os.environ.get("SCRATCH", "/tmp/claude-0/s/516252840724/scratchpad/drive")
LEGS = os.environ.get("LEGS", "/tmp/claude-0/s/516252840724/scratchpad/pov/seq")
W, H, FPS = 1080, 1920, 30
DUR = float(os.environ.get("POV_DUR", "6"))
N = int(DUR * FPS)
SRC0, SRC1 = 19.3, 22.85                    # clean part of the source (s)
SW, SH = 3840, 2160
HOLE = np.array([300.0, 1000.0])            # shadow centre in the v4 canvas (band 1728 wide at y = 474)
AIM = np.array([540.0, 780.0])              # where the shadow centre sits on screen
PREVIEW = sys.argv[1].endswith(".png")

def smooth(a, b, t):
    x = min(max((t - a) / (b - a), 0.0), 1.0)
    return x * x * (3 - 2 * x)

def zoom(t):
    return 1.8 * (2.3 / 1.8) ** (t / DUR)                            # steady push-in, 1.8x -> 2.3x of the v4 canvas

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
    while PREVIEW and j > 1 and not os.path.exists(f"{LEGS}/p_{j:04d}.png"):
        j -= 1
    legs = cv2.imread(f"{LEGS}/p_{j:04d}.png", cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
    d = shake(t + 10, 3.0)                                           # the body floats slightly against the view
    Ml = np.array([[1.04, 0, -0.02 * W + d[0]], [0, 1.04, 840 + d[1]]])
    lay = np.clip(cv2.warpAffine(legs, Ml, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0), 0, 1)
    out = out * (1 - lay[..., 3:4]) + lay[..., :3] * lay[..., 3:4]
    out *= smooth(0, 0.4, t)                                         # short fade-in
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
                tiles.append(cv2.resize(frame(i, src), (W // 3, H // 3), interpolation=cv2.INTER_AREA))
        rd.kill(); cv2.imwrite(out, np.hstack(tiles)); return
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-crf", "14", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                           stdin=subprocess.PIPE)
    for i in range(N):
        enc.stdin.write(frame(i, grab()).tobytes())
    enc.stdin.close(); enc.wait()

main()
