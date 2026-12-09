"""Scene 3 picture: the clean glass clip retimed so the beam fully exits, with a faint dotted line for the straight path the
light would have taken; then the amber black-hole footage with the same idea: a thin beam bending around the hole, dotted
straight path beside it. usage: lens_fx.py still OUT.png T | video OUT.mp4"""
import cv2, numpy as np, sys, subprocess, math
W, H = 1080, 1920; GL, XF, NA = 3.0, 0.3, 4.65; DUR = GL + NA - XF
def read(p):
    c = cv2.VideoCapture(p); fr = []
    while True:
        ok, f = c.read()
        if not ok: break
        fr.append(f)
    return fr
G, N = read('glass_clean.mp4'), read('nasa_amber.mp4')
sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(max(0.0, min(1.0, (x - a) / (b - a))))
def dotted(img, x0, x1, y, head, col, a):                          # dots appear as the light would have reached them
    ov = np.zeros_like(img, np.float32)
    for x in range(int(x0), int(min(x1, head)), 26): cv2.circle(ov, (x, int(y)), 4, col, -1, cv2.LINE_AA)
    g = cv2.GaussianBlur(ov, (0, 0), 6); return np.clip(img + (ov * 0.75 + g * 0.9) * a, 0, 255)
def glass(t):
    k = min(len(G) - 1, t * 30 * 1.5); i = int(k); f = G[i].astype(np.float32)        # 1.5x: the beam is out of the glass by 1.6 s, then the result holds
    z = 1 + 0.035 * sm(1.4, GL, t)
    f = dotted(f, EX + 30, W, EY, EX + (W - EX) * sm(0.55, 1.5, t) + 1, (255, 215, 170), 0.85 * sm(0.5, 0.8, t))
    M = cv2.getRotationMatrix2D((540, 760), 0, z); return cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR)
# straight in from the left above the hole, then curving down around it: the same picture as the glass
BY, BX = 548.0, 330.0; TH = math.radians(24); RAD = 520.0
def path(s):
    if s <= BX: return s, BY
    arc = RAD * TH
    if s - BX <= arc: a = (s - BX) / RAD; return BX + RAD * math.sin(a), BY + RAD * (1 - math.cos(a))
    r = s - BX - arc; return BX + RAD * math.sin(TH) + r * math.cos(TH), BY + RAD * (1 - math.cos(TH)) + r * math.sin(TH)
SMAX = 1400.0
def nasa(t):
    f = N[min(len(N) - 1, int(t * 30))].astype(np.float32); z = 1.04 + 0.03 * t / NA
    f = cv2.warpAffine(f, cv2.getRotationMatrix2D((540, 890), 0, z), (W, H), flags=cv2.INTER_LINEAR)
    head = SMAX * sm(0.45, 2.0, t); a = sm(0.35, 0.6, t)
    if head > 2:
        ov = np.zeros((H, W, 3), np.float32); pts = np.array([path(s) for s in np.arange(0, head, 4.0)], np.float32)
        cv2.polylines(ov, [pts.astype(np.int32).reshape(-1, 1, 2)], False, (255, 225, 190), 3, cv2.LINE_AA)
        hx, hy = path(head); cv2.circle(ov, (int(hx), int(hy)), 7, (255, 245, 230), -1, cv2.LINE_AA)
        f = np.clip(f + (ov * 1.0 + cv2.GaussianBlur(ov, (0, 0), 5) * 1.6 + cv2.GaussianBlur(ov, (0, 0), 18) * 1.2) * a, 0, 255)
        f = dotted(f, BX + 30, W, BY, max(BX, min(W, head)), (255, 215, 170), 0.85 * a)
    return f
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
