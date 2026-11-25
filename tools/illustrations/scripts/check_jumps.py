"""Détecte les sauts (« téléportations ») dans les vidéos rendues : pour chaque
séquence out/pack/<clip>_seq, écart entre images successives (bouclage compris,
dernière → première). Un écart très supérieur à l'écart habituel est signalé.

Usage : python scripts/check_jumps.py [seuil, défaut 3]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
ratio = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
for seq in sorted((ROOT / "out" / "pack").glob("*_seq")):
    frames = sorted(seq.glob("*.png"))
    if len(frames) < 3:
        continue
    ims = [np.asarray(Image.open(f).convert("RGBA").resize((160, 160)), dtype=np.float32) for f in frames]
    diffs = [float(np.abs(ims[(i + 1) % len(ims)] - ims[i]).mean()) for i in range(len(ims))]
    # écart « habituel » : médiane des images où il se passe quelque chose (une vidéo
    # avec de longues pauses aurait sinon une médiane quasi nulle)
    moving = [d for d in diffs if d > 0.05] or diffs
    med = float(np.median(moving)) or 1e-6
    # saut = écart isolé : grand devant l'écart habituel ET devant ses voisins (un
    # mouvement simplement rapide donne plusieurs grands écarts d'affilée)
    n = len(diffs)
    def around(i):  # écarts voisins, sans les deux plus proches (un saut aller-retour en fait deux)
        return float(np.median([diffs[(i + k) % n] for k in (-5, -4, -3, -2, 2, 3, 4, 5)]))
    bad = [(i, d) for i, d in enumerate(diffs)
           if d > ratio * med and d > 0.5 and d > 2.0 * around(i)]
    name = seq.name[:-4]
    if bad:
        where = ", ".join(("bouclage" if i == len(ims) - 1 else f"{frames[i].stem}→{frames[i + 1].stem}") + f" ×{d / med:.1f}"
                          for i, d in bad)
        print(f"SAUT  {name} : {where}")
    else:
        print(f"ok    {name} (écart max ×{max(diffs) / med:.1f})")
