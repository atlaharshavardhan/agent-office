"""Scene 3 textures from the cat photo (source/cat_C_full_dark.png):
  textures/photo_2k.png      the photo, upscaled for the close opening shot
  textures/values_64.png     64x64 pixel brightness (0-255), one value per tile
  textures/tiles_numbers.png 8192x8192 mask: each tile = thin frame + its value as a decimal number
  textures/tiles_binary.png  8192x8192 mask: each tile = thin frame + the same value as 8 bits (2 rows of 4)
Glyph brightness follows the pixel value, so the cat stays visible in the wall of tiles.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
N, T = 64, 128                     # tiles per side, pixels per tile
FONT = os.path.join(HERE, "..", "02-research-paper", "textures", "fonts", "SourceSansPro-Bold.ttf")

src = Image.open(os.path.join(HERE, "source", "cat_C_full_dark.png")).convert("RGB")
src.resize((2048, 2048), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 60, 2)).save(os.path.join(HERE, "textures", "photo_2k.png"))
small = src.resize((N, N), Image.LANCZOS)
small.save(os.path.join(HERE, "textures", "tile_colors_64.png"))
# stronger-colour copy used only for the glowing tiles (keeps the cat's orange visible in the data wall)
from PIL import ImageEnhance
ImageEnhance.Color(small).enhance(2.6).save(os.path.join(HERE, "textures", "tile_hue_64.png"))
lum = np.asarray(small.convert("L")).astype(np.int32)
# stretch so the photo uses the full 0-255 range (still the photo's real relative brightness)
lo, hi = np.percentile(lum, 1), np.percentile(lum, 99.7)
val = np.clip((lum - lo) / (hi - lo) * 255, 0, 255).round().astype(np.uint8)
Image.fromarray(val).save(os.path.join(HERE, "textures", "values_64.png"))

f_num = ImageFont.truetype(FONT, 62)
f_bit = ImageFont.truetype(FONT, 40)


def sheet(kind):
    im = Image.new("L", (N * T, N * T), 0)
    d = ImageDraw.Draw(im)
    for j in range(N):
        for i in range(N):
            v = int(val[j, i])
            x0, y0 = i * T, j * T
            g = int(70 + v * 0.725)                  # glyph brightness follows the pixel value
            d.rectangle((x0 + 3, y0 + 3, x0 + T - 4, y0 + T - 4), fill=int(4 + v * 0.085))       # faintly lit plate
            d.rounded_rectangle((x0 + 9, y0 + 9, x0 + T - 10, y0 + T - 10), radius=5, outline=int(g * 0.42), width=3)
            if kind == "numbers":
                d.text((x0 + T / 2, y0 + T / 2 - 2), str(v), font=f_num, fill=g, anchor="mm")
            else:
                bits = format(v, "08b")
                for r in range(2):
                    for c in range(4):
                        d.text((x0 + 26 + c * 25.5, y0 + 42 + r * 44), bits[r * 4 + c], font=f_bit, fill=g, anchor="mm")
    im.save(os.path.join(HERE, "textures", f"tiles_{kind}.png"))


sheet("numbers")
sheet("binary")
print("value range", val.min(), val.max(), "mean", val.mean().round(1))
