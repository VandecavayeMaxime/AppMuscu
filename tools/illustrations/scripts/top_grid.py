"""Grille graduée (10 cm) sur une vue de dessus rendue avec "ortho_top": [x_min, y_min, largeur]."""
import sys
from PIL import Image, ImageDraw
src, x0, y0, w_m, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
im = Image.open(src).convert("RGBA"); bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); im = bg
d = ImageDraw.Draw(im); px = im.width / w_m
for i in range(int(w_m * 10) + 1):
    v = i * 0.1 * px
    major = i % 5 == 0
    d.line([(v, 0), (v, im.height)], fill=(0, 120, 255) if major else (190, 215, 255))
    d.line([(0, im.height - v), (im.width, im.height - v)], fill=(255, 120, 0) if major else (255, 222, 195))
    if major:
        d.text((v + 2, 2), f"x={x0 + i * 0.1:.1f}", fill="blue"); d.text((2, im.height - v - 12), f"y={y0 + i * 0.1:.1f}", fill="red")
im.convert("RGB").save(out)
