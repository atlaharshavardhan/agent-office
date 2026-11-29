"""Part 2 hook v8 (Harsh, 28 Nov 2026): the v5-free scenes are NOT redesigned. Only the camera (zoom and pan over the existing rendered shots), the transition timing and the narration change.
One uninterrupted camera journey: push-in to his phone -> accelerate through the window break -> pull out to Earth -> glance at the satellite -> whip to the ocean -> forward tracking along the cable -> glide to London -> push-in on her notification.
Narration = Michael (free voice), three sentences; every camera move is timed to its words. The existing sounds (tap, glass, soft cable tone, buzz and ding, notification chime) are kept.
Writes video/part2hook8/*.  Run from internet/ after voice/make_hook_v8_voice.py."""
import json, subprocess, os, numpy as np, soundfile as sf
from PIL import Image
W, H, FPS = 1080, 1920, 30; SRC = 'video/part2hook12k'; D = 'video/part2hook14'; os.makedirs(D, exist_ok=True); SR = 48000
# ---- timeline: Harsh's 6-line table (voice/p2v9) ----
Ld = json.load(open('voice/p2v9/lengths.json'))['lengths']
HL = 7.9   # hook length in seconds (29 Nov: Harsh found the globe part too long: 'thousands of kilometres' is dropped, the globe runs 5.1 s instead of 7.5)
V = {'w1': 0.15, 'w2': 1.55, 'w35': 4.1, 'w6': 6.65}   # 29 Nov: 'But how did it travel across an entire ocean,' is ONE recording now (the two separate clips were cut mid-word: the voice glitch Harsh heard)   # 29 Nov: faster hook (7.9 s): no gaps between the lines, the globe lines 12% quicker, globe shots sped up   # Liam's lines (29 Nov)   # light in the cable now comes before the globe (Harsh)
T_HYD = 1.60                           # his room ends as the window breaks; then London
T_FL = 2.30; T_LON = 3.00                           # her room glide ends, the phone notification begins
T_GS = 4.50                            # the short cable shot ends, the globe starts
T_CAB = 12.0
e1 = T_HYD
print('timeline', V, dict(T_HYD=T_HYD, T_LON=T_LON, T_GS=T_GS))
sm = lambda x: x * x * (3 - 2 * x); cl = lambda x: max(0.0, min(1.0, x)); acc = lambda x: x ** 2.6
def kf(keys, t):  # keys: [(t, z, fx, fy, ease)] -> (z, fx, fy) with the ease of the segment's end key
    if t <= keys[0][0]: return keys[0][1:4]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = (t - a[0]) / max(1e-6, b[0] - a[0]); u = {'s': sm(u), 'a': acc(u), 'l': u, 'p': u ** 1.7}[b[4]]
            return tuple(a[i] + (b[i] - a[i]) * u for i in (1, 2, 3))
    return keys[-1][1:4]
# camera: z = zoom, (fx, fy) = the point in the 1080x1920 picture the camera looks at
CAM = {
 'hyd': [(0, 1.0, 540, 960, 's'), (0.55, 1.1, 590, 1200, 's'), (T_HYD, 2.4, 741, 330, 'p')],   # 29 Nov: ONE gentle push-in, no sudden jump at the end (was a fast acceleration in the last 0.1 s)   # the phone is bigger now (29 Nov)
 'fl': [(0, 1.0, 540, 960, 's'), (0.7, 1.0, 540, 960, 's')],
 'lon': [(0, 1.3, 700, 700, 's'), (0.25, 1.0, 560, 900, 's'), (T_LON - T_FL, 1.12, 630, 1300, 's')],
 'ga': [(0, 1.0, 540, 960, 's'), (1.4, 1.0, 540, 960, 's')], 'sea': [(0, 1.0, 540, 960, 's'), (1.1, 1.08, 540, 900, 's')], 'gb': [(0, 1.0, 540, 960, 's'), (3.4, 1.03, 540, 960, 's')],
 'nt':  [(0, 1.12, 560, 1180, 's'), (1.0, 1.28, 540, 1130, 's'), (2.1, 1.42, 540, 1110, 's')],
 
 'gs':  [(0, 1.0, 540, 960, 's'), (HL - 4.5, 1.04, 540, 960, 's')],
}
# 29 Nov: he taps Send > the photo shoots away on a streak of light (0.7 s, beam sound) > flash > her room and notification > globe, zoom in on the light > the beam in the sea cable > zoom out, same globe, London
SHOTS = [('hyd', 0.0, T_HYD, 'hyd.mp4', 90, 8), ('fl', T_HYD - 0.1, T_FL, 'hf.mp4', 21, 0), ('lon', T_FL - 0.1, T_LON, 'lon.mp4', 30, 0), ('nt', T_LON - 0.15, 3.9, 'nt.mp4', 60, 0),
         ('ga', 3.9, 158 / 30, 'ga.mp4', 42, 0), ('sea', 158 / 30, 187 / 30, 'sea.mp4', 36, 0), ('gb', 187 / 30, HL, 'gb.mp4', 102, 0)]   # 29 Nov: clean CUTS between phone > globe > sea beam > globe (the short dissolves showed two pictures at once: doubled labels)
def dups(f):      # indices of frames that repeat the previous one while the picture is moving (inside a source clip)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', 'scale=216:384,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, 384, 216).astype(float); d = np.abs(a[1:] - a[:-1]).mean((1, 2))
    return [i + 1 for i in range(1, len(d) - 1) if d[i] < 0.12 and (d[i - 1] + d[i + 1]) / 2 > 1.0]
class Src:
    """29 Nov: the hook stutter came from picking source frames with Python's round(): exact .5 positions round half-to-even, so some frames were shown twice. Now the source frame position is fractional and two neighbouring frames are BLENDED: no repeated frames."""
    def __init__(s, f, n):
        s.f = f'{SRC}/{f}'; s.dup = set(dups(s.f)); s.U = [i for i in range(n) if i not in s.dup]; s.n = len(s.U)
        s.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', s.f, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE); s.i = -1; s.buf = {}
    def raw(s, idx):
        while s.i < idx:
            b = s.p.stdout.read(W * H * 3)
            if len(b) < W * H * 3: break
            s.i += 1; s.buf[s.i] = np.frombuffer(b, np.uint8).reshape(H, W, 3)
            for k in [k for k in s.buf if k < s.i - 3]: del s.buf[k]
        return s.buf[min(idx, s.i)]
    def get(s, x):
        x = max(0.0, min(s.n - 1.0, x - sum(1 for d in s.dup if d <= x))); a = int(x); b = min(s.n - 1, a + 1); u = x - a; A = s.raw(s.U[a])
        if u < 0.02 or a == b: return A
        return (A.astype(np.float32) * (1 - u) + s.raw(s.U[b]).astype(np.float32) * u).astype(np.uint8)
def view(arr, z, fx, fy):
    img = Image.fromarray(arr); cw, ch = W / z, H / z; x0 = min(max(0, fx - cw / 2), W - cw); y0 = min(max(0, fy - ch / 2), H - ch)
    return img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
_bl = {}
def BLOOM(cy):
    if cy not in _bl:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H * cy) / W) ** 2); g = np.clip(1 - r / 1.1, 0, 1) ** 1.6
        _bl[cy] = g[..., None] * np.array([255, 236, 190], np.float32)
    return _bl[cy]
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '17', '-preset', 'fast', '-pix_fmt', 'yuv420p', f'{D}/camera.mp4'], stdin=subprocess.PIPE)
srcs = {n: Src(f, k) for n, a, b, f, k, h in SHOTS}
NOM = {'hyd': 0.0, 'fl': T_HYD, 'lon': T_FL, 'nt': T_LON, 'ga': 3.9, 'sea': 158 / 30, 'gb': 187 / 30}          # where each shot nominally starts (the camera keys are relative to this); the crossfade starts 0.2 s earlier
def frame_of(name, t):
    n, a, b, f, k, hold = next(s for s in SHOTS if s[0] == name); loc = t - NOM[name]
    if name == 'hyd': idx = max(0.0, loc * FPS - hold)                                  # real time, after a short hold on the first frame (the push-in towards his phone)
    elif name in ('gs', 'cab'): idx = max(0.0, loc) / (b - NOM[name]) * (k - 1)      # the shot is stretched a little to fill its words
    else: idx = max(0.0, loc * FPS)
    if name == 'gb': idx = loc * 60 if loc < 0.525 else 31.5 + (loc - 0.525) * 30   # 29 Nov: the last stretch to London plays at double speed, so the light is AT London by 6.76 s and 'in the blink of an eye' can follow 'ocean' with no long wait
    idx = float(int(idx + 0.5 + 1e-6))   # 29 Nov: always a WHOLE source frame (round half up): no repeated frames and no blended double pictures
    z, fx, fy = kf(CAM[name], loc); return view(srcs[name].get(idx), z, fx, fy)
for i in range(int(round(HL * FPS))):
    t = i / FPS; vis = [s for s in SHOTS if s[1] - 1e-6 <= t <= s[2] + 1e-6] or [SHOTS[-1]]
    if len(vis) == 1: out = np.asarray(frame_of(vis[0][0], t))
    else:
        o, n = vis[0], vis[1]; u = sm(cl((t - n[1]) / max(1e-6, o[2] - n[1])))
        out = (np.asarray(frame_of(o[0], t)).astype(np.float32) * (1 - u) + np.asarray(frame_of(n[0], t)).astype(np.float32) * u).astype(np.uint8)
    # 29 Nov: a real TRANSITION at the two globe <-> sea-cable changes (Harsh: it looked like a hard cut): the travelling light blooms to fill the screen, the next shot comes out of the glow
    for tc, cy in ((158 / 30, 0.5), (187 / 30, 0.52)):
        dt = abs(t - (tc - 1 / 60)); k = cl(1 - dt / 0.2)
        if k > 0: k = k * k * (3 - 2 * k); out = np.clip(out.astype(np.float32) * (1 - 0.55 * k) + BLOOM(cy) * (k * 1.25), 0, 255).astype(np.uint8)
    enc.stdin.write(out.tobytes())
enc.stdin.close(); enc.wait(); print('camera ok')
json.dump({'V': V, 'T_HYD': T_HYD, 'T_FL': T_FL, 'T_LON': T_LON, 'T_GS': T_GS}, open(f'{D}/timeline.json', 'w'))
