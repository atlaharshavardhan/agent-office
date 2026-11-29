"""Hook v15 = the VERSION 9 hook (rooms 5% faster) + the GLOBE ZOOM and the BEAM IN THE OCEAN CABLE that v9 did not have (Harsh 29 Nov): globe zooms in on the travelling light > the beam of light in the sea cable with speed lines > zoom out, the light reaches London and rests there on "in the blink of an eye".
Same shots as v9 (his room, her room, her notification, the globe), same camera moves; everything runs 5% faster (design time = output time x 1.05).
Fixes the stutter: source frames are BLENDED (fractional frame position), never repeated or skipped, and a duplicated frame inside a source clip is dropped.
Writes video/part2hook15/camera.mp4 and timeline.json. Run from internet/ after rendering video/rf6/gt2.mp4 (HookTravelRestV)."""
import json, subprocess, os, numpy as np
from PIL import Image
W, H, FPS = 1080, 1920, 30; SRC = 'video/part2hook12k'; D = 'video/part2hook16'; os.makedirs(D, exist_ok=True)
SP = 1.05; NF = 282; HL = NF / FPS; HLd = HL * SP; T_HYD = 1.70; T_LON = 2.60
V = {'w1': 0.10, 'w2': 1.52, 'w3': 3.95, 'w5': 5.15, 'w6': 7.20}      # output seconds (voice lines, Liam, 5% faster)
sm = lambda x: x * x * (3 - 2 * x); cl = lambda x: max(0.0, min(1.0, x)); acc = lambda x: x ** 2.6
def kf(keys, t):
    if t <= keys[0][0]: return keys[0][1:4]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = (t - a[0]) / max(1e-6, b[0] - a[0]); u = {'s': sm(u), 'a': acc(u), 'l': u, 'p': u ** 1.7}[b[4]]
            return tuple(a[i] + (b[i] - a[i]) * u for i in (1, 2, 3))
    return keys[-1][1:4]
CAM = {
 'hyd': [(0, 1.0, 540, 960, 's'), (0.55, 1.1, 590, 1200, 's'), (T_HYD, 2.4, 741, 330, 'p')],      # one gentle push-in (v9 accelerated hard in the last 0.1 s: a visible jump)
 'lon': [(0, 1.6, 780, 520, 's'), (0.25, 1.0, 560, 900, 's'), (T_LON - T_HYD, 1.12, 630, 1300, 's')],
 'nt':  [(0, 1.12, 560, 1180, 's'), (1.0, 1.28, 540, 1130, 's'), (2.1, 1.42, 540, 1110, 's')],
 'ga': [(0, 1.0, 540, 960, 's'), (1.3, 1.0, 540, 960, 's')], 'sea': [(0, 1.0, 540, 960, 's'), (1.0, 1.08, 540, 900, 's')], 'gb': [(0, 1.0, 540, 960, 's'), (3.4, 1.03, 540, 960, 's')],
}
# all in OUTPUT seconds: (name, start, end, file, frames, hold, speed); rooms run at SP (5% faster), the globe shots at normal speed
SHOTS = [('hyd', 0.0, T_HYD / SP, 'hyd.mp4', 90, 8, SP), ('lon', (T_HYD - 0.2) / SP, T_LON / SP, 'lon.mp4', 30, 0, SP), ('nt', (T_LON - 0.15) / SP, 4.1, 'nt.mp4', 60, 0, SP),
         ('ga', 3.95, 5.25, 'ga.mp4', 42, 0, 1.0), ('sea', 5.15, 6.15, 'sea.mp4', 36, 0, 1.0), ('gb', 6.05, HL, 'gb.mp4', 102, 0, 1.0)]
NOM = {'hyd': 0.0, 'lon': T_HYD / SP, 'nt': T_LON / SP, 'ga': 3.95, 'sea': 5.2, 'gb': 6.1}
def dups(f):      # indices of frames that repeat the previous one while the picture is moving
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', 'scale=216:384,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, 384, 216).astype(float); d = np.abs(a[1:] - a[:-1]).mean((1, 2))
    return [i + 1 for i in range(1, len(d) - 1) if d[i] < 0.35 * (d[i - 1] + d[i + 1]) / 2 and (d[i - 1] + d[i + 1]) / 2 > 1.0]
class Src:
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
srcs = {sh[0]: Src(sh[3], sh[4]) for sh in SHOTS}
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '17', '-preset', 'fast', '-pix_fmt', 'yuv420p', f'{D}/camera.mp4'], stdin=subprocess.PIPE)
def frame_of(name, t):
    n, a, b, f, k, hold, sp = next(s for s in SHOTS if s[0] == name); loc = t - NOM[name]; td = max(0.0, loc) * sp
    if name == 'ga': x = max(0.0, loc) / 1.3 * (k - 1)            # the whole zoom-in clip over the shot
    elif name == 'hyd': x = max(0.0, td * FPS - hold)
    else: x = max(0.0, td * FPS)
    z, fx, fy = kf(CAM[name], td if name in ('hyd', 'lon', 'nt') else max(0.0, loc)); return np.asarray(view(srcs[name].get(x), z, fx, fy))
for i in range(NF):
    t = i / FPS; vis = [s for s in SHOTS if s[1] - 1e-6 <= t <= s[2] + 1e-6] or [SHOTS[-1]]
    if len(vis) == 1: out = frame_of(vis[0][0], t)
    else:
        o, n = vis[0], vis[1]; u = sm(cl((t - n[1]) / max(1e-6, o[2] - n[1])))
        out = (frame_of(o[0], t).astype(np.float32) * (1 - u) + frame_of(n[0], t).astype(np.float32) * u).astype(np.uint8)
    enc.stdin.write(out.tobytes())
enc.stdin.close(); enc.wait(); print('camera ok', NF, 'frames')
json.dump({'V': V, 'HL': HL}, open(f'{D}/timeline.json', 'w'))
