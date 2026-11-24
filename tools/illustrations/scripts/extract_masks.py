"""Calcule un masque (niveaux de gris) par groupe musculaire du pack :
partie rouge (saturée) de Anatomy_Highlight_<Groupe>_4K.png, le reste du corps y étant gris.
Sortie : model/masks/<Groupe>.png (dossier ignoré par git : dérivé du modèle acheté)."""
import bpy, os, sys, glob
import numpy as np
tex = sys.argv[sys.argv.index("--") + 1]
out = os.path.join(os.path.dirname(os.path.dirname(tex.rstrip("/\\"))), "masks")
os.makedirs(out, exist_ok=True)
def load(p):
    im = bpy.data.images.load(p); im.colorspace_settings.name = "Non-Color"
    w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    bpy.data.images.remove(im); return a.reshape(h, w, 4)[..., :3], (w, h)
for p in sorted(glob.glob(os.path.join(tex, "Anatomy_Highlight_*_4K.png"))):
    g = os.path.basename(p)[len("Anatomy_Highlight_"):-len("_4K.png")]
    hl, (w, h) = load(p)
    sat = hl[..., 0] - np.maximum(hl[..., 1], hl[..., 2])
    m = np.clip((sat - 0.06) / 0.12, 0, 1)
    img = bpy.data.images.new("m_" + g, w, h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = "Non-Color"
    px = np.ones((h, w, 4), np.float32); px[..., 0] = px[..., 1] = px[..., 2] = m
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = os.path.join(out, g + ".png"); img.file_format = "PNG"; img.save()
    print("MASK", g, f"{(m > 0.5).mean() * 100:.2f}% des pixels")
