"""Assemble une séquence d'images PNG en WebP animé (boucle infinie).

Usage : python make_webp.py <dossier_png> <sortie.webp> [fps] [largeur] [--white]
  La hauteur suit le format des images (carré, 16:9…).
  --white : fond blanc (aperçu) au lieu de transparent (app).
Le mouvement est joué aller puis retour s'il ne revient pas seul au départ
(option --pingpong).
"""
import sys
from pathlib import Path

from PIL import Image

args = [a for a in sys.argv[1:] if not a.startswith("--")]
flags = {a for a in sys.argv[1:] if a.startswith("--")}
src, out = Path(args[0]), Path(args[1])
fps = float(args[2]) if len(args) > 2 else 15
size = int(args[3]) if len(args) > 3 else 400
QUALITY = 75

frames = []
for p in sorted(src.glob("*.png")):
    im = Image.open(p).convert("RGBA")
    im = im.resize((size, round(size * im.height / im.width)), Image.LANCZOS)
    if "--white" in flags:
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        im = bg.convert("RGB")
    frames.append(im)
if "--pingpong" in flags:
    frames = frames + frames[-2:0:-1]

frames[0].save(
    out,
    save_all=True,
    append_images=frames[1:],
    duration=round(1000 / fps),
    loop=0,
    quality=QUALITY,
    method=6,
)
print(f"{out.name} : {len(frames)} images, {out.stat().st_size / 1024:.0f} Ko")
