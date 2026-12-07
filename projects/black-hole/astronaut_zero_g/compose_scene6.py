"""Scene 6 composite: the stretched astronaut layer (scene6_spaghetti.py) over the face-on part of the red/orange
simulation footage, which reads as the glowing gas he is falling into. The hole sits low in the frame, so his body
is drawn out toward it. Usage: python compose_scene6.py OUT.mp4 | OUT_PREFIX I [I ...]
Env: SIM=4K footage, FG=dir with f_%04d.png (1080x1920 RGBA), LAYER=both|bg"""
import os, subprocess, sys, math
import numpy as np, cv2
W, H, FPS, N = 1080, 1920, 30, 240
SIM, FG, LAYER = os.environ["SIM"], os.environ["FG"], os.environ.get("LAYER", "both")
SRC = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width", "-of", "csv=p=0", SIM], capture_output=True, text=True).stdout.strip())
T0 = 12.6                                                             # the footage looks straight down on the disk here
def smooth(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
def background(i, src):
    t = i / FPS; x = i / (N - 1.0)
    g = src.max(axis=2); ys, xs = np.nonzero(g > 0.2); c = np.array([(xs.min() + xs.max()) / 2.0, (ys.min() + ys.max()) / 2.0])
    s = (2.6 + 2.4 * (0.3 * x + 0.7 * x * x)) * 1080.0 / SRC            # still falling: the gas keeps growing
    hx, hy = 540 + 8 * math.sin(0.5 * t), 1560 + 240 * x
    ang = math.radians(-6.0 * t)                                      # and it turns slowly around the hole
    R = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]]) * s
    tr = np.array([hx, hy]) - R @ c
    pl = np.clip(cv2.warpAffine(src, np.hstack([R, tr[:, None]]), (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LANCZOS4, borderValue=0), 0, 1)
    return pl * (0.80 - 0.25 * smooth(0.5, 1.0, x))
def frame(i, src):
    bg = background(i, src)
    if LAYER == "bg": return (np.clip(bg, 0, 1) * 255 + 0.5).astype(np.uint8)
    j = i + 1
    while not os.path.exists(f"{FG}/f_{j:04d}.png") and j > 1: j -= 1
    a = cv2.imread(f"{FG}/f_{j:04d}.png", cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
    if a.shape[0] != H: a = cv2.resize(a, (W, H), interpolation=cv2.INTER_LANCZOS4)
    a = np.clip(a, 0, 1); al = a[..., 3:4]
    edge = np.clip(1 - cv2.GaussianBlur(al[..., 0], (0, 0), 6) ** 3, 0, 1)[..., None]
    wrap = cv2.GaussianBlur(np.clip(bg - 0.4, 0, 1), (0, 0), 16) * al * edge * 0.5
    return (np.clip(bg * (1 - al) + a[..., :3] * al + wrap, 0, 1) * 255 + 0.5).astype(np.uint8)
out = sys.argv[1]; want = [int(v) for v in sys.argv[2:]] if len(sys.argv) > 2 else None
# only about two seconds of the footage look straight down on the disk, so that stretch is played four times slower
rd = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", str(T0), "-t", "2.1", "-i", SIM, "-vf", f"setpts=4*PTS,framerate=fps={FPS},format=bgr24", "-frames:v", str(N), "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
enc = None
if want is None:
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", "12", "-preset", "slow", "-profile:v", "high", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
for i in range(N):
    src = np.frombuffer(rd.stdout.read(SRC * SRC * 3), np.uint8).reshape(SRC, SRC, 3).astype(np.float32) / 255.0
    if enc: enc.stdin.write(frame(i, src).tobytes())
    elif i in want: cv2.imwrite(f"{out}_{want.index(i) + 1}.png", frame(i, src))
    if want and i >= max(want): break
rd.kill()
if enc: enc.stdin.close(); enc.wait()
