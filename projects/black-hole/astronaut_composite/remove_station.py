"""Remove the space station: keep 0-10.5s (station small over static stars -> patched from clean frames)
and 19.2-22.9s (already clean), crossfaded. Output clean1080.mp4 (24 fps)."""
import subprocess, numpy as np, sys
W, H, FPS = 1920, 1080, 24
def read(src, ss, n):
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(ss), "-i", src, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    a = np.frombuffer(p.stdout, np.uint8).reshape(-1, H, W, 3)
    return a
B = read("v1080.mp4", 19.25, 88)            # clean tail
A = read("v1080.mp4", 0, 252)               # station small, over stars
print("A", A.shape, "B", B.shape)
d = np.abs(B[0].astype(int) - B[-1].astype(int)).max(axis=2)
print("static check (clean tail, star box) mean diff:", d[250:640, 900:1600].mean().round(2), " disk area:", d[700:900, 600:1400].mean().round(2))
plate = np.median(B[::8], axis=0)
moving = B[::4].astype(np.float32).std(axis=0).max(axis=2)        # where the clean footage itself is animated (disk)
def blur(m, k):
    # separable box blur
    c = np.cumsum(np.pad(m, ((k, k), (0, 0)), mode="edge"), axis=0); m = (c[2 * k:] - c[:-2 * k]) / (2 * k)
    c = np.cumsum(np.pad(m, ((0, 0), (k, k)), mode="edge"), axis=1); m = (c[:, 2 * k:] - c[:, :-2 * k]) / (2 * k)
    return m
out = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p", "clean1080.mp4"], stdin=subprocess.PIPE)
X0, X1, Y0, Y1 = 860, 1640, 200, 640        # search box for the station during 0-10.5 s
XF = 24
frames = []
for i in range(len(A)):
    f = A[i].astype(np.float32)
    diff = np.abs(f[Y0:Y1, X0:X1] - plate[Y0:Y1, X0:X1]).max(axis=2)
    if i == 0:
        still = (blur((moving[Y0:Y1, X0:X1] > 6).astype(np.float32), 10) < 0.02).astype(np.float32)   # static-star pixels only
    m = (blur((diff > 22).astype(np.float32) * still, 6) > 0.04).astype(np.float32) * still       # station blob (dilated)
    m = np.clip(blur(m, 14) * 2.2, 0, 1) * np.clip(blur(still, 8) * 1.0, 0, 1)   # grow + feather, never into the disk
    src = B[i % len(B)].astype(np.float32)
    f[Y0:Y1, X0:X1] = f[Y0:Y1, X0:X1] * (1 - m[..., None]) + src[Y0:Y1, X0:X1] * m[..., None]
    frames.append(f)
    if i == 200:
        print("mask px at f200:", int((m > 0.5).sum()))
n = 0
for i in range(len(A) - XF):
    out.stdin.write(frames[i].astype(np.uint8).tobytes()); n += 1
for k in range(XF):                                                              # crossfade A -> B
    a = (k + 1) / (XF + 1); a = a * a * (3 - 2 * a)
    out.stdin.write((frames[len(A) - XF + k] * (1 - a) + B[k].astype(np.float32) * a).astype(np.uint8).tobytes()); n += 1
for k in range(XF, len(B)):
    out.stdin.write(B[k].tobytes()); n += 1
out.stdin.close(); out.wait()
print("frames out", n, "seconds", n / FPS)
