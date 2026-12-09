"""Builds the journal page texture (A4 at 300 dpi) used by build_scene.py.
Only real details are printed: journal (Nature), date (April 2025), title.
Body copy is non-readable grey placeholder bars, so no research details are invented.
Run: python3 make_page_texture.py
"""
import os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 2480, 3508
M = 210                                   # page margin (px)
INK = (22, 22, 24)
GREY = (150, 150, 152)
SERIF_B = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
SANS_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

random.seed(7)
img = Image.new("RGB", (W, H), (244, 241, 234))
# paper fibre noise
noise = Image.effect_noise((W, H), 9).filter(ImageFilter.GaussianBlur(0.8))
img = Image.blend(img, Image.merge("RGB", [noise] * 3).point(lambda v: 244 + (v - 128) * 0.06), 0.35)
d = ImageDraw.Draw(img)

# header: journal name + date
f_journal = ImageFont.truetype(SERIF_B, 170)
d.text((M, 150), "Nature", font=f_journal, fill=INK)
f_date = ImageFont.truetype(SANS, 62)
tw = d.textlength("April 2025", font=f_date)
d.text((W - M - tw, 238), "April 2025", font=f_date, fill=(60, 60, 64))
d.rectangle((M, 380, W - M, 386), fill=INK)

# title (large, wrapped to fit)
f_title = ImageFont.truetype(SERIF_B, 186)
lines = ["Universal photonic", "artificial intelligence", "acceleration"]
y = 470
for ln in lines:
    d.text((M, y), ln, font=f_title, fill=INK)
    y += 218
title_bottom = y

# kicker under the title: red accent bar + letter-spaced caps
ky = title_bottom + 40
d.rectangle((M, ky - 4, M + 12, ky + 62), fill=(200, 30, 36))
f_kick = ImageFont.truetype(SANS_B, 54)
x = M + 46
for ch in "RESEARCH BREAKTHROUGH \u00b7 PHOTONIC AI":
    d.text((x, ky), ch, font=f_kick, fill=(38, 38, 44))
    x += d.textlength(ch, font=f_kick) + 6
title_bottom = ky + 60

def bars(x0, x1, y0, n, h=20, gap=46, col=GREY, last_short=True):
    for i in range(n):
        w = x1 - x0
        if last_short and (i == n - 1 or random.random() < 0.08):
            w = int(w * random.uniform(0.35, 0.8))
        d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=h // 2, fill=col)
        y0 += gap
    return y0

y = title_bottom + 90
# abstract block (bold-ish placeholders)
y = bars(M, W - M, y, 9, h=22, gap=50, col=(120, 120, 124)) + 70
# two body columns
cw = (W - 2 * M - 110) // 2
yc = y
for c in range(2):
    x0 = M + c * (cw + 110)
    yy = yc
    for para in range(5):
        if yy + 12 * 46 > H - 300:
            break
        yy = bars(x0, x0 + cw, yy, random.randint(7, 12)) + 34
        if yy > H - 330:
            break
d.rectangle((M, H - 250, W - M, H - 247), fill=(200, 200, 202))

img = img.filter(ImageFilter.GaussianBlur(0.35))   # soften like ink on paper
out = os.path.join(HERE, "textures", "page_nature_2025.png")
img.save(out)
print("saved", out, "title spans y 520 ->", title_bottom)
