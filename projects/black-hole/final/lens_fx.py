"""Scene 3 picture: the clean glass clip retimed so the beam fully exits, with a faint dotted line for the straight path the
light would have taken; then the sphere turns into the amber black hole: a match dissolve with the hole
sitting exactly where the glass was. usage: lens_fx.py still OUT.png T | video OUT.mp4"""
import cv2, numpy as np, sys, subprocess, math
W, H = 1080, 1920; GL, XF, NA = 3.0, 0.5, 4.85; DUR = GL + NA - XF
def read(p):
    c = cv2.VideoCapture(p); fr = []
    while True:
        ok, f = c.read()
        if not ok: break
        fr.append(f)
    return fr
import os; G, N = read(os.environ.get('GLASS', 'glass_clean.mp4')), read('nasa_amber.mp4')
sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(max(0.0, min(1.0, (x - a) / (b - a))))
def dotted(img, x0, x1, y, head, col, a):                          # dots appear as the light would have reached them
    ov = np.zeros_like(img, np.float32)
    for x in range(int(x0), int(min(x1, head)), 26): cv2.circle(ov, (x, int(y)), 4, col, -1, cv2.LINE_AA)
    g = cv2.GaussianBlur(ov, (0, 0), 6); return np.clip(img + (ov * 0.75 + g * 0.9) * a, 0, 255)
def glass(t):
    k = min(len(G) - 1, t * 30 * 1.5); i = int(k); f = G[i].astype(np.float32)        # 1.5x: the beam is out of the glass by 1.6 s, then the result holds
    z = 1 + 0.035 * sm(1.4, GL, t)
    f = dotted(f, EX + 30, W, EY, EX + (W - EX) * sm(0.55, 1.5, t) + 1, (255, 215, 170), 0.85 * sm(0.5, 0.8, t))
    M = cv2.getRotationMatrix2D((540, 874), 0, z); return cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR)
# the black hole takes the sphere's place: it starts scaled so its bright ring sits on the glass rim, then eases back
m = cv2.cvtColor(N[len(N) // 2], cv2.COLOR_BGR2GRAY)[650:1100, 300:780]; ys, xs = np.where(m < 28); keep = np.abs(xs - 240) < 200
HX, HY = 300 + float(np.median(xs[keep])), 650 + float(np.median(ys[keep & (ys < 300)]))
SX, SY, SR, RING = 540.0, 874.0, 385.0, 262.0
def nasa(t):
    f = N[min(len(N) - 1, int(t * 30))].astype(np.float32); z = 1.06 + (SR / RING - 1.06) * (1 - sm(0.0, 1.7, t)) + 0.02 * t / NA
    M = np.float32([[z, 0, SX - HX * z], [0, z, SY - HY * z]]); return cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR)
def frame(t):
    if t < GL - XF: return glass(t).astype(np.uint8)
    if t >= GL: return nasa(t - (GL - XF)).astype(np.uint8)
    w = sm(GL - XF, GL, t); return (glass(t) * (1 - w) + nasa(t - (GL - XF)) * w).astype(np.uint8)
# entry point of the beam into the sphere: where the incoming line stops being flat in the finished frame
last = G[-1].astype(np.float32).sum(2); EY = int(last[:, 60].argmax()); EX = 60
for x in range(60, 700, 2):
    if abs(int(last[EY - 40:EY + 120, x].argmax()) - 40) > 5: EX = x; break
if sys.argv[1] == 'still': print('entry', EX, EY); cv2.imwrite(sys.argv[2], frame(float(sys.argv[3])))
else:
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
        '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p', sys.argv[2]], stdin=subprocess.PIPE)
    for n in range(int(round(DUR * 30))): ff.stdin.write(np.ascontiguousarray(frame(n / 30)).tobytes())
    ff.stdin.close(); ff.wait()
