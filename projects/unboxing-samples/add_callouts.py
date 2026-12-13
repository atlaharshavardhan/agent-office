"""Bloom + spec callouts on the raw stills."""
import json, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
D = sys.argv[1]; F = sys.argv[2]
GOLD = (255, 196, 84); W = (255, 255, 255)
def font(n, s): return ImageFont.truetype(f"{F}/SourceSansPro-{n}.ttf", s)
def bloom(im):
    g = im.point(lambda v: max(0, v - 150) * 2).filter(ImageFilter.GaussianBlur(28))
    return ImageChops.screen(im, g)
def tag(d, text, xy, f, fill, anchor='la'):
    d.text((xy[0] + 2, xy[1] + 3), text, font=f, fill=(0, 0, 0), anchor=anchor); d.text(xy, text, font=f, fill=fill, anchor=anchor)
for n in ['01_hook_box_opens', '02_hero_reveal', '03_specs']:
    im = bloom(Image.open(f"{D}/{n}_raw.png").convert('RGB')); d = ImageDraw.Draw(im)
    if n == '01_hook_box_opens':
        tag(d, "IT'S FINALLY", (540, 1500), font('Bold', 92), W, 'ma'); tag(d, "HERE", (540, 1595), font('Bold', 120), GOLD, 'ma')
    if n == '02_hero_reveal':
        tag(d, "CONCEPT PHONE", (540, 1560), font('Bold', 88), W, 'ma'); tag(d, "FIRST LOOK", (540, 1660), font('Bold', 88), GOLD, 'ma')
    if n == '03_specs':
        a = json.load(open(f"{D}/{n}_anchors.json"))
        specs = [('camera', '200 MP', 'TRIPLE CAMERA', 'L', 290), ('chip', '3 nm', 'AI CHIP', 'R', 700),
                 ('battery', '6,000 mAh', 'BATTERY', 'L', 1040), ('display', '144 Hz', '6.8" OLED', 'R', 1260), ('charge', '120 W', 'FAST CHARGE', 'L', 1560)]
        for k, big, small, side, ty in specs:
            x, y = a[k]; tx = 120 if side == 'L' else 960; ex = (400 if k == 'camera' else 330) if side == 'L' else 750
            d.line([(x, y), (ex, ty), (tx, ty)], fill=GOLD, width=4)
            d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=GOLD, outline=W, width=3)
            an = 'ls' if side == 'L' else 'rs'
            tag(d, big, (tx, ty - 14), font('Bold', 70), GOLD, an); tag(d, small, (tx, ty + 44), font('Semibold', 40), W, an)
    im.save(f"{D}/{n}.png")
