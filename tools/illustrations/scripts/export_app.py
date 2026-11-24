"""Copie les rendus 3D dans l'app et génère la table Dart correspondante (D66).

Pour chaque exercice du pack (pack_exercises.json) dont l'image fixe existe
dans out/pack/ :
  - assets/exercises/3d/<clip>.webp       image fixe (512 px, fond transparent)
  - assets/exercises/3d/<clip>_anim.webp  mini-vidéo en boucle, si elle a été rendue
et lib/core/database/seed/exercise_media_3d.dart associe l'identifiant de chaque
exercice intégré lié à ces fichiers (deux exercices identiques partagent les
mêmes fichiers).

Usage (PowerShell, depuis tools/illustrations) : python scripts/export_app.py
"""
import json
import re
import shutil
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT.parent.parent
OUT = ROOT / "out" / "pack"
ASSETS = APP / "assets" / "exercises" / "3d"
DART = APP / "lib" / "core" / "database" / "seed" / "exercise_media_3d.dart"
# Largeur des vidéos au format actuel (batch_pack.py) : les plus petites
# viennent d'un rendu plus ancien et ne sont pas copiées.
MIN_ANIM_WIDTH = 560


def app_ids():
    """Nom → identifiant des exercices intégrés."""
    src = (APP / "lib/core/database/seed/built_in_exercises.dart").read_text(encoding="utf8")
    out = {}
    for block in src.split("\n  (\n")[1:]:
        ident = re.search(r"id: '([0-9a-f-]+)'", block).group(1)
        name = re.search(r"name: '((?:[^'\\]|\\.)*)'", block).group(1).replace("\\'", "'")
        out[name] = ident
    return out


def main():
    mapping = {k: v for k, v in json.loads((ROOT / "pack_exercises.json").read_text(encoding="utf8")).items()
               if not k.startswith("_")}
    ids = app_ids()
    if ASSETS.exists():
        shutil.rmtree(ASSETS)
    ASSETS.mkdir(parents=True)
    entries = []
    for clip, entry in sorted(mapping.items()):
        still = OUT / f"{clip}.png"
        if not still.exists():
            print("pas encore rendu :", clip)
            continue
        Image.open(still).convert("RGBA").resize((512, 512), Image.LANCZOS).save(
            ASSETS / f"{clip}.webp", quality=85, method=6)
        anim = OUT / f"{clip}.webp"
        aspect = None
        if anim.exists():
            try:
                with Image.open(anim) as im:
                    width, aspect = im.width, round(im.width / im.height, 3)
            except OSError:  # vidéo en cours d'écriture par batch_pack.py
                width = 0
            if width < MIN_ANIM_WIDTH:  # vidéo d'un ancien rendu (ou pas finie) : ignorée
                aspect = None
            else:
                shutil.copyfile(anim, ASSETS / f"{clip}_anim.webp")
        for name in entry["exercises"]:
            entries.append((name, ids[name], clip, aspect))

    lines = [
        "// GÉNÉRÉ par tools/illustrations/scripts/export_app.py — ne pas modifier à la main.",
        "// Illustrations 3D (D66) : rendues avec Blender à partir d'un modèle acheté",
        "// (licence Royalty Free : seules les images rendues sont distribuées).",
        "",
        "import 'exercise_media.dart';",
        "",
        "/// Illustrations 3D des exercices intégrés, par identifiant : image fixe",
        "/// (vignette) et mini-vidéo en boucle (onglet « À propos »). Prioritaires",
        "/// sur les dessins RepDB (`builtInExerciseMedia`) : voir `exerciseMediaFor`.",
        "const Map<String, ExerciseMedia> builtIn3dExerciseMedia = {",
    ]
    for name, ident, clip, aspect in sorted(entries):
        lines.append(f"  // {name}")
        lines.append(f"  '{ident}': ExerciseMedia(")
        lines.append(f"    imageAsset: 'assets/exercises/3d/{clip}.webp',")
        if aspect:
            lines.append(f"    animationAsset: 'assets/exercises/3d/{clip}_anim.webp',")
            lines.append(f"    animationAspectRatio: {aspect},")
        lines.append("  ),")
    lines.append("};")
    DART.write_text("\n".join(lines) + "\n", encoding="utf8")
    size = sum(f.stat().st_size for f in ASSETS.iterdir()) / 1024 / 1024
    print(f"{len(entries)} exercices, {len(list(ASSETS.iterdir()))} fichiers, {size:.1f} Mo")


if __name__ == "__main__":
    main()
