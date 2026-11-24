"""Diagnostic : vue de profil orthographique (sans perspective) d'une scène
rendue par render_pack.py, avec une grille graduée tous les 10 cm (plan Y-Z).

Usage : python side_grid.py <image.png> <y_min> <z_min> <largeur_m> <sortie.png>
L'image doit avoir été rendue avec "ortho": [y_min, z_min, largeur_m].
"""
import sys

from PIL import Image, ImageDraw

src, y0, z0, w_m, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
im = Image.open(src).convert("RGBA")
bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); im = bg
d = ImageDraw.Draw(im)
px = im.width / w_m
for i in range(int(w_m * 10) + 1):
    x = i * 0.1 * px
    d.line([(x, 0), (x, im.height)], fill=(0, 120, 255, 255) if i % 5 == 0 else (180, 210, 255, 255))
    if i % 5 == 0:
        d.text((x + 2, 2), f"y={y0 + i * 0.1:.1f}", fill="blue")
for j in range(int(im.height / px * 10) + 1):
    yv = im.height - j * 0.1 * px
    d.line([(0, yv), (im.width, yv)], fill=(255, 120, 0, 255) if j % 5 == 0 else (255, 220, 190, 255))
    if j % 5 == 0:
        d.text((2, yv - 12), f"z={z0 + j * 0.1:.1f}", fill="red")
im.convert("RGB").save(out)
