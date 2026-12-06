"""Flat 2D-style black hole scene in Blender (vector look, no lighting, orthographic).

Run:  <venv>/bin/python build_flat_scene.py [out.png] [samples]
Writes flat_scene.blend next to this script. Everything is designed in pixel coordinates
(1080x1920, y down) and converted to Blender units (100 px = 1 unit). Each element lives in
its own collection (Background, Disk Back, Black Hole, Disk Front, Debris, Spaceship, Astronaut...)
so it can be animated later.
"""
import bpy, bmesh, math, os, sys, random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "flat_scene_preview.png")
SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 16
T = float(os.environ.get("BH_T", "0"))          # animation time in seconds
SAVE_BLEND = os.environ.get("BH_SAVE", "1") == "1"
DUR = 8.0
W, H = 1080, 1920
D = math.pi / 180

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ------------------------------------------------------------------ materials (flat emission)
_mats = {}
def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def mat(hexcol):
    if hexcol in _mats:
        return _mats[hexcol]
    h = hexcol.lstrip("#")
    rgb = [srgb_to_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)]
    m = bpy.data.materials.new("Flat " + hexcol)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs[0])
    _mats[hexcol] = m
    return m

# ------------------------------------------------------------------ collections + z ordering
_zbase = {}
def collection(name):
    """Each collection is a depth layer; later collections draw in front."""
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    _zbase[c.name] = [len(_zbase) * 10.0]
    return c

def to3(p):
    return ((p[0] - W / 2) / 100.0, (H / 2 - p[1]) / 100.0)

def _obj(name, bm, color, coll):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.materials.append(mat(color))
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    zb = _zbase[coll.name]
    zb[0] += 0.002
    o.location.z = zb[0]
    return o

def poly(name, pts, color, coll):
    bm = bmesh.new()
    vs = [bm.verts.new((*to3(p), 0)) for p in pts]
    if len(vs) >= 3:
        bm.faces.new(vs)
    return _obj(name, bm, color, coll)

def strip(name, left, right, color, coll):
    bm = bmesh.new()
    L = [bm.verts.new((*to3(p), 0)) for p in left]
    R = [bm.verts.new((*to3(p), 0)) for p in right]
    for i in range(len(L) - 1):
        bm.faces.new((L[i], L[i + 1], R[i + 1], R[i]))
    return _obj(name, bm, color, coll)

# ------------------------------------------------------------------ 2D shape helpers (pixel coords)
def rot_pts(pts, ang, cx, cy):
    c, s = math.cos(ang * D), math.sin(ang * D)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]

def circle_pts(cx, cy, r, n=48, ry=None):
    ry = r if ry is None else ry
    return [(cx + r * math.cos(t * math.tau / n), cy + ry * math.sin(t * math.tau / n)) for t in range(n)]

def roundrect_pts(x, y, w, h, r, n=8):
    r = min(r, w / 2, h / 2)
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for i in range(n + 1):
            a = (a0 + 90 * i / n) * D
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def capsule_pts(p1, p2, w, n=12):
    (x1, y1), (x2, y2) = p1, p2
    a = math.atan2(y2 - y1, x2 - x1)
    r = w / 2
    pts = []
    for i in range(n + 1):
        t = a - math.pi / 2 + math.pi * i / n
        pts.append((x2 + r * math.cos(t), y2 + r * math.sin(t)))
    for i in range(n + 1):
        t = a + math.pi / 2 + math.pi * i / n
        pts.append((x1 + r * math.cos(t), y1 + r * math.sin(t)))
    return pts

def crescent_pts(cx, cy, r, light_deg, d, n=24):
    """Lit crescent of a planet: outer arc on the light side, inner arc of a shifted circle."""
    h = math.sqrt(max(r * r - d * d / 4, 1))
    b1 = math.atan2(h, -d / 2)
    b2 = math.atan2(h, d / 2)
    pts = [(r * math.cos(-b1 + 2 * b1 * i / n), r * math.sin(-b1 + 2 * b1 * i / n)) for i in range(n + 1)]
    pts += [(-d + r * math.cos(b2 - 2 * b2 * i / n), r * math.sin(b2 - 2 * b2 * i / n)) for i in range(1, n)]
    c, s = math.cos(light_deg * D), math.sin(light_deg * D)
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]

def ribbon(pts):
    """pts: [(x, y, w)] -> left/right edge lists."""
    left, right = [], []
    for i, (x, y, w) in enumerate(pts):
        ax, ay, _ = pts[max(0, i - 1)]
        bx, by, _ = pts[min(len(pts) - 1, i + 1)]
        dx, dy = bx - ax, by - ay
        l = math.hypot(dx, dy) or 1
        dx, dy = dx / l, dy / l
        left.append((x - dy * w / 2, y + dx * w / 2))
        right.append((x + dy * w / 2, y - dx * w / 2))
    return left, right

# ------------------------------------------------------------------ scene geometry
random.seed(23)
C = (840.0, 720.0); R = 290.0; K = 0.34; PHI = -25 * D
cph, sph = math.cos(PHI), math.sin(PHI)

def disk_pt(r, th):
    lx, ly = r * math.cos(th), r * K * math.sin(th)
    return (C[0] + lx * cph - ly * sph, C[1] + lx * sph + ly * cph, math.sin(th) > 0)

def omega(r):
    """Orbital speed (rad/s): inner matter swirls faster, like a real disk."""
    return 42 * D * (350.0 / r) ** 1.5

def tint(hexcol, k):
    h = hexcol.lstrip("#")
    c = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    return "#%02X%02X%02X" % tuple(int(v + (255 - v) * k) for v in c)

def spiral(th0, th1, r0, r1, w, col, back_coll, front_coll, head=1.15, N=120, taper=True, ta=0.0, tb=1.0):
    run, rf = [], None
    def flush():
        if len(run) > 1:
            l, r_ = ribbon(run)
            strip("Band", l, r_, col, front_coll if rf else back_coll)
    for i in range(N + 1):
        tl = i / N                                   # position within the drawn piece
        t = ta + (tb - ta) * tl                      # position along the whole band path
        th = th0 + (th1 - th0) * t
        e = 1 - (1 - t) ** 1.8
        x, y, front = disk_pt(r0 + (r1 - r0) * e, th)
        if taper == "streak":   # travelling flame: pointed at both ends
            shape = math.sin(math.pi * tl) ** 0.8
        elif taper:   # long pointed flame head, rounded tail into the disk
            u = min(1.0, t / 0.35)
            shape = (u * u * (3 - 2 * u)) ** 1.2 * (math.sin(math.pi * min(1.0, t * head)) ** 0.3)
        else:
            shape = 1.0
        ww = w * (shape * (0.55 + 0.45 * abs(math.cos(th))) + 0.02)
        if rf is None:
            rf = front
        if front != rf:
            run.append((x, y, ww)); flush(); run = [run[-1]]; rf = front
        else:
            run.append((x, y, ww))
    flush()

# Background, stepped halo and stars
c_bg = collection("Background")
poly("Sky", [(0, 0), (W, 0), (W, H), (0, H)], "#0E0618", c_bg)
for r, col in ((980, "#130722"), (800, "#18092B"), (640, "#1E0B35"), (500, "#250D40")):
    poly("Halo", circle_pts(C[0], C[1], r, 96), col, c_bg)
c_st = collection("Stars")
for i in range(150):
    x, y = random.random() * W, random.random() * H
    if math.hypot(x - C[0], (y - C[1]) * 1.3) < 560:
        continue
    r = 1.4 + random.random() * 1.6 if random.random() < 0.8 else 3 + random.random() * 2.2
    tw = 1.0 + 0.35 * math.sin(T * (1.3 + (i % 7) * 0.4) + i)
    poly("Star", circle_pts(x, y, r * tw, 10), random.choice(["#B9A2F0", "#FFFFFF", "#8E78D6"]), c_st)

# Planets with crescent lighting (light comes from the black hole)
c_pl = collection("Planets")
for cx, cy, r, body, lit, extra in ((190, 520, 54, "#3A2266", "#E8874A", "#7B4FA0"), (920, 1730, 92, "#4A2A72", "#F08C4A", "#5E3A8C")):
    ang = math.degrees(math.atan2(C[1] - cy, C[0] - cx))
    poly("Planet", circle_pts(cx, cy, r, 64), body, c_pl)
    poly("Planet Crescent", crescent_pts(cx, cy, r, ang, r * 0.32), lit, c_pl)
for cx, cy, r in ((900, 1760, 14), (950, 1790, 9), (868, 1712, 8)):
    poly("Crater", circle_pts(cx, cy, r, 16), "#3A1F5E", c_pl)

# Accretion disk: back + front collections
c_back = collection("Disk Back")
c_hole = collection("Black Hole")
c_lens = collection("Lensed Ring")
c_front = collection("Disk Front")

for r, w, col in ((620, 190, "#3A1468"), (520, 140, "#7E1D88"), (445, 100, "#C9296E"), (390, 70, "#F2621F"), (348, 46, "#FFB12E"), (318, 22, "#FFE7B0")):
    spiral(-180 * D, 182 * D, r, r, w, col, c_back, c_front, N=180, taper=False)   # closed ring
STREAKS = []
def HIGHLIGHT(r):
    """Highlight colour for a band at radius r: the next-warmer colour of the disk palette."""
    for lim, col in ((590, "#7E2AA8"), (490, "#C13AA0"), (425, "#F26A8A"), (378, "#FFA54D"), (340, "#FFE38A")):
        if r > lim:
            return col
    return "#FFFFFF"
bands = [
    ((600, 680), (110, 150), ("#4A1878", "#5E1F95"), 3),
    ((500, 570), (80, 110), ("#9A2190", "#7A1A82"), 3),
    ((430, 480), (60, 84), ("#E0405F", "#C72A7A"), 3),
    ((380, 420), (44, 62), ("#FF7A1F", "#F56A1C"), 3),
    ((345, 375), (30, 42), ("#FFC233", "#FFD24A"), 3),
    ((320, 340), (16, 24), ("#FFF4D6", "#FFFFFF"), 2),
]
for (r0_, r1_), (w0, w1), cols, n in bands:
    for i in range(n):
        rEnd = r0_ + random.random() * (r1_ - r0_)
        th0 = (125 + random.random() * 45) * D
        th1 = th0 + (200 + random.random() * 160) * D
        r0b, wb = rEnd + 90 + random.random() * 200, w0 + random.random() * (w1 - w0)
        col = cols[i % len(cols)]
        spiral(th0, th1, r0b, rEnd, wb, col, c_back, c_front)
        STREAKS.append((th0, th1, r0b, rEnd, wb, col))
for i in range(6):
    rEnd = 350 + random.random() * 160
    th0 = (130 + random.random() * 30) * D
    spiral(th0, th0 + (70 + random.random() * 70) * D, rEnd + 80 + random.random() * 120, rEnd, 10 + random.random() * 10,
           ("#FFF4D6", "#FFD24A", "#FF9A3D")[i % 3], c_back, c_front)
# travelling flame streaks: matter flowing along each band toward the hole (loops every 4 s)
for j, (th0, th1, r0b, rEnd, wb, col) in enumerate(STREAKS):
    for k in range(2):
        u = ((j * 0.37 + k * 0.5) + T / (3.0 + (j % 3) * 0.5)) % 1.0
        ln = 0.22
        ta, tb = u - ln, u
        if ta < 0.02:
            continue
        hl = HIGHLIGHT(rEnd)                                  # saturated highlight, never greyish
        spiral(th0, th1, r0b, rEnd, wb * 0.55, hl, c_back, c_front, N=40, taper="streak", ta=ta, tb=min(tb, 0.995))
# bright arcs riding the closed rings, orbiting faster closer in
for r, w in ((620, 190), (520, 140), (445, 100), (390, 70), (348, 46)):
    for k in range(3):
        a0 = (k * 120 + r) * D + omega(r) * T
        spiral(a0, a0 + 38 * D, r, r, w * 0.35, HIGHLIGHT(r), c_back, c_front, N=30, taper="streak")

# speckles on the front of the disk (texture like flat editorial art)
for i in range(40):
    th = (20 + random.random() * 150) * D
    rr = 360 + random.random() * 260
    x, y, fr = disk_pt(rr, th + omega(rr) * T)
    poly("Speckle", circle_pts(x, y, 2.5 + random.random() * 3, 8), random.choice(["#FF9A3D", "#E0405F", "#2A0E45"]), c_front if fr else c_back)

poly("Event Horizon", circle_pts(C[0], C[1], R, 128), "#0A0412", c_hole)
poly("Shadow Core", circle_pts(C[0], C[1], R - 60, 128), "#06020C", c_hole)

for dr, w, col, a0, a1 in ((16, 26, "#FFF1C9", 125, 330), (42, 22, "#FFD24A", 120, 320), (64, 18, "#FF8A1F", 118, 305), (84, 12, "#E0457F", 125, 290), (100, 8, "#8E1E8C", 135, 280)):
    pts = []
    for i in range(101):
        t = i / 100
        a = (a0 + (a1 - a0) * t) * D
        pulse = 1.0 + 0.06 * math.sin(T * 2.2 + dr * 0.1 + t * 4)
        pts.append((C[0] + (R + dr) * math.cos(a), C[1] + (R + dr) * math.sin(a), w * pulse * (math.sin(math.pi * t) ** 0.5) + 0.5))
    l, r_ = ribbon(pts)
    strip("Lensed Band", l, r_, col, c_lens)

# Debris, lit orange on the side facing the hole
c_deb = collection("Debris")
for x, y, s, rt in ((560, 1060, 34, 15), (700, 990, 20, -10), (420, 1180, 26, 30), (800, 1120, 14, 5), (330, 1320, 30, -20),
                    (620, 1250, 12, 40), (980, 1180, 22, 10), (1030, 1290, 12, -30), (470, 1460, 18, 20), (260, 1430, 10, 0),
                    (720, 1520, 26, -15), (880, 1420, 10, 25), (520, 1600, 9, 0)):
    vx, vy = x - C[0], y - C[1]
    dist, ang = math.hypot(vx, vy), math.atan2(vy, vx)
    ang += (3.5 * D) * (700 / dist) ** 1.3 * T               # orbit (clockwise on screen)
    dist *= max(0.0, 1 - 0.02 * T * (700 / dist))            # pulled inward
    if dist < R + 70:
        continue                                             # swallowed
    x, y = C[0] + dist * math.cos(ang), C[1] + dist * math.sin(ang)
    if y < C[1] and abs(x - C[0]) < R + 40:
        continue                                             # behind the hole
    s *= min(1.0, (dist - R) / 220)                          # shrink as it nears the edge
    rt += (35 + s) * T * (1 if rt >= 0 else -1)
    body = [(x - s, y - s * .2), (x - s * .5, y - s * .75), (x + s * .7, y - s * .65), (x + s, y), (x + s * .6, y + s * .6), (x - s * .7, y + s * .55)]
    top = [(x - s, y - s * .2), (x - s * .5, y - s * .75), (x + s * .7, y - s * .65), (x + s * .3, y - s * .15)]
    lit = [(x + s * .7, y - s * .65), (x + s, y), (x + s * .75, y + s * .2), (x + s * .45, y - s * .3)]
    poly("Rock", rot_pts(body, rt, x, y), "#3E2063", c_deb)
    poly("Rock Top", rot_pts(top, rt, x, y), "#7A4FA3", c_deb)
    poly("Rock Lit", rot_pts(lit, rt, x, y), "#F07A3A", c_deb)

# Spaceship hull, bottom-left
c_ship = collection("Spaceship")
poly("Hull Top", [(-30, 1530), (300, 1470), (560, 1700), (220, 1780)], "#F4F0FB", c_ship)
poly("Hull Front", [(220, 1780), (560, 1700), (600, 1940), (250, 1940)], "#9C88DC", c_ship)
poly("Hull Side", [(-30, 1530), (220, 1780), (250, 1940), (-30, 1940)], "#C8B9EF", c_ship)
poly("Hull Edge", capsule_pts((220, 1780), (560, 1700), 10), "#E4DAF8", c_ship)
hatch = rot_pts(circle_pts(250, 1600, 74, 64, 38), -12, 250, 1600)
poly("Hatch Ring", hatch, "#FF9A1F", c_ship)
poly("Hatch", rot_pts(circle_pts(250, 1600, 64, 64, 30), -12, 250, 1600), "#DCD2F2", c_ship)
poly("Hatch Core", rot_pts(circle_pts(250, 1600, 36, 48, 16), -12, 250, 1600), "#B9A9E8", c_ship)
for p1, p2, w, col in (((60, 1640), (150, 1730), 16, "#FFFFFF"), ((40, 1700), (120, 1780), 16, "#3E2470"), ((30, 1790), (110, 1870), 16, "#FFFFFF"),
                       ((300, 1820), (420, 1792), 12, "#FFC233"), ((460, 1782), (520, 1768), 12, "#FFC233"), ((310, 1880), (470, 1844), 14, "#3E2470"),
                       ((330, 1520), (380, 1565), 10, "#FFC233"), ((410, 1592), (460, 1637), 10, "#FFC233"), ((490, 1662), (520, 1690), 10, "#FFC233")):
    poly("Panel Mark", capsule_pts(p1, p2, w), col, c_ship)

# ------------------------------------------------------------------ flat astronaut (reusable collection)
c_astro = collection("Astronaut")
AX, AY, AS = 40, 1110, 1.15                     # placement of the 300x300 design box
A_ROT = 5 * math.sin(math.tau * T / DUR) - 2 * T / DUR          # degrees
A_DX = 8 * math.sin(math.tau * T / 4.0) + 26 * T / DUR
A_DY = 12 * math.sin(math.tau * T / 5.0) - 30 * T / DUR
L1, L2, L3, DK, GL = "#ECE4FB", "#CDBDF0", "#B3A0E6", "#3E2470", "#4A2A7A"
def A(pts):
    pts = rot_pts(pts, A_ROT, 150, 170)
    return [(AX + A_DX + x * AS, AY + A_DY + y * AS) for x, y in pts]
def ap(name, pts, col):
    return poly("Astro " + name, A(pts), col, c_astro)

# tether first (behind the astronaut): backpack -> hatch
bx, by = 72, 168
tpts = []
P0 = A([(bx, by)])[0]
sway = 22 * math.sin(math.tau * T / 3.0)
P1 = (P0[0] - 60 + sway, P0[1] + 120); P2 = (P0[0] + 80 - sway * 0.6, P0[1] + 230); P3 = (250, 1598)
for i in range(61):
    t = i / 60
    x = (1 - t) ** 3 * P0[0] + 3 * (1 - t) ** 2 * t * P1[0] + 3 * (1 - t) * t * t * P2[0] + t ** 3 * P3[0]
    y = (1 - t) ** 3 * P0[1] + 3 * (1 - t) ** 2 * t * P1[1] + 3 * (1 - t) * t * t * P2[1] + t ** 3 * P3[1]
    tpts.append((x, y, 8))
l, r_ = ribbon(tpts)
strip("Tether", l, r_, "#5E3A9C", c_astro)

ap("Backpack", rot_pts(roundrect_pts(62, 82, 74, 104, 20), -22, 100, 135), L3)
ap("Backpack Stripe", rot_pts(roundrect_pts(72, 100, 18, 62, 9), -22, 100, 135), "#FF8A1F")
ap("Arm Back", capsule_pts((118, 142), (88, 186), 30), L3)
ap("Glove Back", circle_pts(83, 194, 15, 24), GL)
ap("Leg Back", capsule_pts((126, 196), (104, 252), 36), L2)
ap("Boot Back", rot_pts(roundrect_pts(78, 244, 46, 32, 12), -12, 101, 260), GL)
ap("Body", rot_pts(roundrect_pts(98, 98, 104, 108, 42), -22, 148, 150), L1)
ap("Body Shade", rot_pts(roundrect_pts(106, 156, 88, 46, 23), -22, 148, 150), L2)
ap("Chest Band", rot_pts([(99, 132), (201, 132), (201, 150), (99, 150)], -22, 148, 150), DK)
ap("Chest Light", rot_pts(roundrect_pts(150, 162, 30, 10, 5), -22, 148, 150), L3)
ap("Thigh Front", capsule_pts((166, 196), (198, 226), 36), L1)
ap("Shin Front", capsule_pts((198, 226), (186, 266), 36), L1)
ap("Boot Front", rot_pts(roundrect_pts(162, 258, 48, 32, 12), 8, 186, 274), GL)
ap("Arm Front", capsule_pts((190, 136), (258, 112), 31), L1)
ap("Glove Front", circle_pts(270, 108, 17, 24), GL)
ap("Helmet", circle_pts(176, 78, 54, 64), L1)
ap("Helmet Shade", crescent_pts(176, 78, 54, 135, 22), L2)
ap("Visor", rot_pts(circle_pts(197, 82, 31, 48, 36), -10, 197, 82), "#FF8A1F")
ap("Visor Light", rot_pts(circle_pts(192, 74, 24, 40, 27), -10, 192, 74), "#FFC233")
ap("Visor Glint", capsule_pts((192, 58), (210, 63), 6), "#FFF0B8")

# ------------------------------------------------------------------ camera + render
cam_d = bpy.data.cameras.new("Cam")
k_zoom = 1 - 0.05 * (T / DUR) ** 1.2                    # slow push-in
cam_d.type = "ORTHO"; cam_d.ortho_scale = H / 100.0 * k_zoom
cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam)
px, py = to3((C[0] - 120, C[1] + 200))                  # zoom toward a point just below-left of the hole
cam.location = (px * (1 - k_zoom), py * (1 - k_zoom), 500)
cam_d.clip_end = 2000
scene.camera = cam
r = scene.render
r.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 0
r.filter_size = 1.0
r.resolution_x, r.resolution_y = W, H
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
w = bpy.data.worlds.new("World"); scene.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
r.filepath = OUT
if SAVE_BLEND:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "flat_scene.blend"))
bpy.ops.render.render(write_still=True)
print("DONE", OUT, "objects:", len(bpy.data.objects))
