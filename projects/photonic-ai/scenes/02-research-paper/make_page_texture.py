"""Builds the journal page texture (A4 at 300 dpi) used by build_scene.py.
Printed text: journal (Nature), date (April 2025), the title, and the section label
"RESEARCH BREAKTHROUGH · PHOTONIC AI". The body is non-readable grey bars, so no research
details are invented. Fonts: Source Serif Pro / Source Sans Pro (SIL OFL), in textures/fonts.
Run: python3 make_page_texture.py   (writes textures/page_nature_2025.png and page_layout.json)
"""
import json, os, random
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "textures", "fonts")
W, H = 2480, 3508
M = 230
INK = (14, 14, 17)
PAPER = (246, 245, 241)
f = lambda name, size: ImageFont.truetype(os.path.join(FONTS, name), size)

random.seed(11)
img = Image.new("RGB", (W, H), PAPER)
d = ImageDraw.Draw(img)

# header
d.text((M, 150), "Nature", font=f("SourceSerifPro-Black.ttf", 210), fill=INK)
fd = f("SourceSansPro-Semibold.ttf", 76)
tw = d.textlength("April 2025", font=fd)
d.text((W - M - tw, 205), "April 2025", font=fd, fill=(30, 30, 34))
d.rectangle((M, 455, W - M, 461), fill=INK)

# title
ft = f("SourceSerifPro-Bold.ttf", 204)
y = 545
title_boxes = []
for ln in ["Universal photonic", "artificial intelligence", "acceleration"]:
    bb = d.textbbox((M, y), ln, font=ft)
    title_boxes.append(bb)
    d.text((M, y), ln, font=ft, fill=INK)
    y += 226
title_box = (M, title_boxes[0][1], max(b[2] for b in title_boxes), title_boxes[-1][3])

# section label with red accent bar
ky = title_box[3] + 70
fk = f("SourceSansPro-Semibold.ttf", 64)
d.rectangle((M, ky + 4, M + 11, ky + 70), fill=(205, 28, 34))
x = M + 52
for ch in "RESEARCH BREAKTHROUGH · PHOTONIC AI":
    d.text((x, ky), ch, font=fk, fill=(28, 28, 32))
    x += d.textlength(ch, font=fk) + 5
kicker_bottom = ky + 80

BAR = (128, 133, 143)
def bars(x0, x1, y0, n, h=17, gap=50):
    for i in range(n):
        w = x1 - x0
        if i == n - 1 or random.random() < 0.12:
            w = int(w * random.uniform(0.35, 0.85))
        d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=h // 2, fill=BAR)
        y0 += gap
    return y0

y = kicker_bottom + 60
d.rounded_rectangle((M, y, W - M, y + 12), radius=6, fill=(80, 84, 94)); y += 70
y = bars(M, W - M, y, 5, h=20, gap=56) + 70
cw = (W - 2 * M - 120) // 2
for c in range(2):
    x0, yy = M + c * (cw + 120), y
    while yy < H - 380:
        n = random.randint(6, 11)
        if yy + n * 50 > H - 300:
            break
        yy = bars(x0, x0 + cw, yy, n) + 40

# fine paper grain
grain = Image.effect_noise((W, H), 14).filter(ImageFilter.GaussianBlur(0.6))
grain = grain.point(lambda v: max(0, min(255, 247 + (v - 128) * 0.12)))
img = ImageChops.multiply(img, Image.merge("RGB", [grain] * 3).point(lambda v: min(255, v + 8)))
img = img.filter(ImageFilter.GaussianBlur(0.3))
img.save(os.path.join(HERE, "textures", "page_nature_2025.png"))
json.dump({"W": W, "H": H, "title_box": title_box, "kicker_bottom": kicker_bottom},
          open(os.path.join(HERE, "textures", "page_layout.json"), "w"), indent=1)
print("title box", title_box, "kicker bottom", kicker_bottom)
