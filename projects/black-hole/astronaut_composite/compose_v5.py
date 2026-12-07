"""v5: same footage, shuttle and astronaut as v4, with the astronaut 2-3x larger and a camera that follows him in.

Everything is laid out in a 1080x1920 "world" canvas (stars + cleaned black hole footage + shuttle + flame +
astronaut), then a virtual camera pushes in on it with sub-pixel warps, so motion stays smooth.

Usage: python compose_v5.py OUT.mp4            full clip (13.0 s, 30 fps)
       python compose_v5.py OUT.png T [T ...]  preview stills at the given times, side by side
Env:   NO_SHUTTLE=1 leaves out the shuttle and flame; FULL=1 keeps stills at 1080x1920
       ASTRO=dir with a_%04d.png (896-px render cropped by AST_BORDER=0.22,0.74,0.06,0.84, 30 fps)
       SCRATCH=dir with clean1080.mp4, stars.png, mask.png
"""
import os, subprocess, sys, math
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.environ.get("SCRATCH", "/tmp/claude-0/s/516252840724/scratchpad/drive")
ASTRO = os.environ.get("ASTRO", "/tmp/claude-0/s/516252840724/scratchpad/v5/seq")
W, H, FPS, DUR = 1080, 1920, 30, 13.0
N = int(DUR * FPS)
T0 = 3.0                                   # the astronaut lets go of the shuttle
HOLE = np.array([300.0, 1000.0])           # centre of the shadow in the canvas
END = np.array([335.0, 1000.0])             # where the astronaut ends, inside the shadow

def smooth(a, b, t):
    x = min(max((t - a) / (b - a), 0.0), 1.0)
    return x * x * (3 - 2 * x)

def shuttle_pos(t):
    return np.array([140.0 + 118.0 * t, 250.0 + 10.0 * math.sin(t * 0.7)])

def astro_state(t):
    """Canvas position and size (1.0 = a 640-px box, the unit used in v4, where he was 0.5 -> 0.19)."""
    hang = shuttle_pos(min(t, T0)) + np.array([20.0, 238.0])
    if t <= T0:
        return hang, 0.8
    q = min((t - T0) / (12.0 - T0), 1.0)
    e = q ** 1.25
    start = shuttle_pos(T0) + np.array([20.0, 238.0])
    drift = 118.0 * (t - T0) * math.exp(-(t - T0) / 1.2) * 0.45      # keeps a little of the shuttle's speed, then loses it
    pos = start + (END - start) * e + np.array([drift, 0.0])
    size = (0.8 + 0.45 * smooth(T0, T0 + 2.5, t)) * 0.40 ** smooth(T0 + 1.5, DUR, t)
    return pos, size

def camera(t):
    """Zoom and the canvas point at the centre of the screen."""
    z = 1.0 + 0.55 * smooth(T0 - 0.3, DUR, t)
    a, _ = astro_state(t)
    k = smooth(T0 - 0.5, T0 + 3.5, t)
    c = np.array([W / 2, H / 2]) * (1 - k) + (0.6 * a + 0.4 * HOLE) * k
    c[0] = min(max(c[0], W / 2 / z), W - W / 2 / z)
    c[1] = min(max(c[1], H / 2 / z), H - H / 2 / z)
    return z, c

def load_rgba(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
    im[..., :3] *= im[..., 3:4]                                      # premultiplied alpha
    return im

def put(dst, spr, centre, scale, offset=(0.0, 0.0)):
    """Composite a premultiplied BGRA sprite at a sub-pixel screen position and scale."""
    if scale < 0.75:                                                 # area-filter big reductions to avoid aliasing
        nw, nh = max(2, round(spr.shape[1] * scale)), max(2, round(spr.shape[0] * scale))
        sx, sy = nw / spr.shape[1], nh / spr.shape[0]
        spr = cv2.resize(spr, (nw, nh), interpolation=cv2.INTER_AREA)
    else:
        sx = sy = 1.0
    h, w = spr.shape[:2]
    ax, ay = scale / sx, scale / sy
    cx = centre[0] + offset[0] * scale - (w - 1) / 2 * ax
    cy = centre[1] + offset[1] * scale - (h - 1) / 2 * ay
    M = np.array([[ax, 0, cx], [0, ay, cy]], dtype=np.float64)
    lay = cv2.warpAffine(spr, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    lay = np.clip(lay, 0, 1)
    dst *= 1 - lay[..., 3:4]
    dst += lay[..., :3]

shuttle = load_rgba(os.path.join(HERE, "shuttle_side.png"))          # 900 px, shown 620 wide as in v4
flame = load_rgba(os.path.join(HERE, "flame_level.png"))             # 400 px

def background_reader(first_only=None):
    """Stars + cleaned footage band, exactly as in v4, converted 24 -> 30 fps by frame blending."""
    fc = ("[0:v]scale=1728:972:flags=lanczos,crop=1080:972:0:0,format=rgba[band];[2:v]format=gray[m];"
          "[band][m]alphamerge[bandA];[1:v][bandA]overlay=0:474,framerate=fps=30,format=bgr24[out]")
    cmd = ["ffmpeg", "-loglevel", "error", "-i", f"{D}/clean1080.mp4", "-loop", "1", "-framerate", "24", "-i", f"{D}/stars.png",
           "-loop", "1", "-framerate", "24", "-i", f"{D}/mask.png", "-filter_complex", fc, "-map", "[out]",
           "-frames:v", str(N), "-f", "rawvideo", "-"]
    return subprocess.Popen(cmd, stdout=subprocess.PIPE)

def frame(i, bg):
    t = i / FPS
    z, c = camera(t)
    M = np.array([[z, 0, W / 2 - c[0] * z], [0, z, H / 2 - c[1] * z]], dtype=np.float64)
    out = cv2.warpAffine(bg.astype(np.float32) / 255.0, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    out = np.clip(out, 0, 1)
    scr = lambda p: (np.asarray(p) - c) * z + np.array([W / 2, H / 2])
    s = shuttle_pos(t)
    fl = 1 + 0.14 * math.sin(t * 41) + 0.09 * math.sin(t * 27 + 1) + 0.06 * math.sin(t * 67 + 2)
    if not os.environ.get("NO_SHUTTLE"):
        put(out, flame, scr(s + np.array([-196.0, 31.0])), z * fl)
        put(out, shuttle, scr(s), z * 620 / 900)
    a, size = astro_state(t)
    k = min(i + 1, N)
    while PREVIEW and k > 1 and not os.path.exists(os.path.join(ASTRO, f"a_{k:04d}.png")):
        k -= 1                                                       # previews may run before the layer has finished rendering
    spr = load_rgba(os.path.join(ASTRO, f"a_{k:04d}.png"))
    put(out, spr, scr(a), z * size * 640 / 896, offset=(-18.0, 45.0))  # offset: crop centre vs. full-frame centre
    out *= 1 - smooth(11.7, 12.9, t)                                 # into darkness, ready for the next scene
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)

PREVIEW = sys.argv[1].endswith(".png")

def main():
    out = sys.argv[1]
    rd = background_reader()
    if out.endswith(".png"):
        want = sorted(int(round(float(x) * FPS)) for x in sys.argv[2:])
        tiles = []
        for i in range(N):
            buf = rd.stdout.read(W * H * 3)
            if i in want:
                fr = frame(i, np.frombuffer(buf, np.uint8).reshape(H, W, 3))
                tiles.append(fr if os.environ.get("FULL") else cv2.resize(fr, (W // 3, H // 3), interpolation=cv2.INTER_AREA))
            if i >= want[-1]:
                break
        rd.kill()
        cv2.imwrite(out, np.hstack(tiles))
        return
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-crf", "14", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                           stdin=subprocess.PIPE)
    for i in range(N):
        buf = rd.stdout.read(W * H * 3)
        enc.stdin.write(frame(i, np.frombuffer(buf, np.uint8).reshape(H, W, 3)).tobytes())
    enc.stdin.close(); enc.wait()

main()
