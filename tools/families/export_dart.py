"""Génère lib/core/database/seed/exercise_families.dart depuis families.py.

Usage (depuis la racine du projet) : python tools/families/export_dart.py
Identifiants des familles : UUID v5 dérivé du nom, donc stables d'une
génération à l'autre (une famille déjà en base garde son id).
"""
import re
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
from families import DUPLICATES, GROUPS  # noqa: E402
from labels import label  # noqa: E402

NS = uuid.UUID("5b0a4c7e-2f1d-4e8a-9c3b-6d7e8f901a2b")
src = (ROOT / "lib/core/database/seed/built_in_exercises.dart").read_text(encoding="utf-8")
ids = {}
for m in re.finditer(r"id: '([0-9a-f-]{36})',\s*name: (['\"])(.*?)\2,", src, re.S):
    ids[m.group(3).replace("\\'", "'")] = m.group(1)


def dart(s):
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


dups = {a: b for a, b in DUPLICATES}
lines = [
    "// Fichier généré par tools/families/export_dart.py — ne pas modifier à la main.",
    "// Familles d'exercices intégrées (D69, règle D74) et doublons fusionnés (D72).",
    "",
    "/// Familles livrées avec l'app : identifiant stable et nom.",
    "const builtInFamilies = <({String id, String name})>[",
]
family_of = []
for fams in GROUPS.values():
    for name, members in fams.items():
        fid = str(uuid.uuid5(NS, name))
        lines.append(f"  (id: '{fid}', name: {dart(name)}),")
        for n in members:
            if n in dups:
                continue
            family_of.append((ids[n], fid, n, name, label(n, name)))
lines += ["];", "", "/// Famille de chaque exercice intégré qui en a une (exercice → famille).",
          "const builtInExerciseFamily = <String, String>{"]
for eid, fid, n, f, _ in family_of:
    lines.append(f"  '{eid}': '{fid}', // {n} → {f}")
lines += ["};", "", "/// Libellé court de chaque variante dans sa famille (D77) : ce qui la",
          "/// distingue (matériel, prise). Affiché « Famille · Libellé ».",
          "const builtInVariantLabel = <String, String>{"]
for eid, fid, n, f, lab in family_of:
    lines.append(f"  '{eid}': {dart(lab)}, // {n}")
lines += ["};", "", "/// Ordre des variantes dans leur famille (la principale d'abord).",
          "const builtInVariantOrder = <String, int>{"]
for i, (eid, fid, n, f, lab) in enumerate(family_of):
    lines.append(f"  '{eid}': {i},")
lines += ["};", "", "/// Doublons de la bibliothèque (D72) : exercice retiré → exercice gardé.",
          "/// Leurs séances et modèles sont rattachés à l'exercice gardé (migration v20).",
          "const builtInMergedDuplicates = <String, String>{"]
for a, b in DUPLICATES:
    lines.append(f"  '{ids[a]}': '{ids[b]}', // {a} → {b}")
lines += ["};", ""]
out = ROOT / "lib/core/database/seed/exercise_families.dart"
out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
print(out.name, ":", sum(len(f) for f in GROUPS.values()), "familles,", len(family_of), "exercices,", len(DUPLICATES), "doublons")
