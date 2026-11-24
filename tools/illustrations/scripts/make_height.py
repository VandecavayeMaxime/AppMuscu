"""Fabrique une carte de relief des muscles à partir de la texture du pack.

Dans la texture d'origine, les séparations entre muscles (tendons,
aponévroses) sont claires et les muscles plus sombres : sa luminosité
inversée, floutée pour effacer les fines fibres, sert de hauteur
(blanc = bombé, noir = creux).
Sortie : model/masks/Height.png (dossier ignoré par git).

Usage : blender -b --python make_height.py -- <dossier_textures> [flou_px]
"""
import bpy, os, sys
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
tex = args[0]
blur = int(args[1]) if len(args) > 1 else 10
out = os.path.join(os.path.dirname(os.path.dirname(tex.rstrip("/\\"))), "masks", "Height.png")

im = bpy.data.images.load(os.path.join(tex, "Anatomy_Original_4K.jpg"))
im.colorspace_settings.name = "Non-Color"
w, h = im.size
px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px)
rgb = px.reshape(h, w, 4)[..., :3]
lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)

def box(a, r, axis):
    """Moyenne glissante de rayon r le long d'un axe (sommes cumulées)."""
    pad = [(0, 0), (0, 0)]; pad[axis] = (r + 1, r)
    c = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis, dtype=np.float64)
    n = a.shape[axis]
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
    lo = np.take(c, np.arange(0, n), axis=axis)
    return ((hi - lo) / (2 * r + 1)).astype(np.float32)

hgt = lum
for _ in range(3):  # trois flous en boîte ≈ un flou gaussien
    hgt = box(box(hgt, blur, 0), blur, 1)
# normaliser sur les valeurs courantes (2e–98e centiles)
lo, hi = np.percentile(hgt, [2, 98])
hgt = 1.0 - np.clip((hgt - lo) / (hi - lo), 0, 1)

img = bpy.data.images.new("Height", w, h, alpha=False, float_buffer=False)
img.colorspace_settings.name = "Non-Color"
o = np.ones((h, w, 4), np.float32); o[..., 0] = o[..., 1] = o[..., 2] = hgt
img.pixels.foreach_set(o.ravel())
img.filepath_raw = out; img.file_format = "PNG"; img.save()
print("HEIGHT", out, f"moyenne {hgt.mean():.2f}")
