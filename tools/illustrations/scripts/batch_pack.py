"""Rend les exercices du pack 3D (pack_exercises.json) avec les muscles de l'app.

Pour chaque exercice animé du pack : lit dans built_in_exercises.dart le muscle
principal et les secondaires du premier exercice de l'app associé, les traduit
en groupes du pack, puis lance Blender (render_pack.py).

Usage (PowerShell, depuis tools/illustrations) :
  python scripts/batch_pack.py still [clip …]   → out/pack/<clip>.png + planche out/pack/_planche.png
  python scripts/batch_pack.py video [clip …]   → out/pack/<clip>.webp (+ _apercu.webp, fond blanc)
  python scripts/batch_pack.py check clip …     → vérification chiffrée (collisions, écarts aux cibles), sans rendu
Sans nom de clip : tous les exercices du fichier de correspondance.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # tools/illustrations
APP = ROOT.parent.parent                                 # racine du projet
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
BLEND = ROOT / "model" / "Anatomy_Skeletal_Exercises.blend"
OUT = ROOT / "out" / "pack"

# Groupe musculaire de l'app (BodyPart) → groupe(s) de masques du pack.
GROUPS = {
    "chest": ["Chest"], "trapeziusUpper": ["Trapezius_Upper"], "trapeziusLower": ["Trapezius_Lower"],
    "lats": ["Lats"], "lowerBack": ["Lower_Back"], "shoulders": ["Shoulders"],
    "biceps": ["Biceps"], "triceps": ["Triceps"], "forearms": ["Forearms"],
    "abs": ["Abs"], "obliques": ["Obliques"], "quads": ["Quadriceps"], "adductors": ["Adductors"],
    "hamstrings": ["Hamstrings"], "glutes": ["Glutes"], "calves": ["Calves"],
}


def app_exercises():
    """Nom → (muscle principal, [secondaires]) depuis la bibliothèque intégrée."""
    src = (APP / "lib/core/database/seed/built_in_exercises.dart").read_text(encoding="utf8")
    out = {}
    for block in src.split("\n  (\n")[1:]:
        name = re.search(r"name: '((?:[^'\\]|\\.)*)'", block).group(1).replace("\\'", "'")
        part = re.search(r"bodyPart: BodyPart\.(\w+)", block).group(1)
        sec = re.search(r"secondaryMuscles: \[(.*?)\]", block, re.S)
        secs = re.findall(r"BodyPart\.(\w+)", sec.group(1)) if sec else []
        out[name] = (part, secs)
    return out


def groups(parts):
    return [g for p in parts for g in GROUPS.get(p, [])]


def blender(job):
    res = subprocess.run([BLENDER, "-b", str(BLEND), "--python", str(ROOT / "scripts" / "render_pack.py"),
                          "--", json.dumps(job)], capture_output=True, text=True, encoding="utf8", errors="replace")
    if res.returncode != 0 or "Traceback" in res.stdout + res.stderr:
        print(res.stdout[-2000:], res.stderr[-2000:])
        raise SystemExit(f"échec du rendu {job['clip']}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # la console Windows ne gère pas « → », « é »…
    mode = sys.argv[1]
    mapping = {k: v for k, v in json.loads((ROOT / "pack_exercises.json").read_text(encoding="utf8")).items()
               if not k.startswith("_")}
    clips = sys.argv[2:] or list(mapping)
    exos = app_exercises()
    OUT.mkdir(parents=True, exist_ok=True)
    for clip in clips:
        entry = mapping[clip]
        part, secs = exos[entry["exercises"][0]]
        job = {"clip": clip, "primary": groups([part]), "secondary": groups(secs)}
        job.update({k: v for k, v in entry.items() if k not in ("exercises", "hold")})
        if mode == "check":
            job.update(out=str(OUT / "unused.png"), check=True)
            res0 = subprocess.run([BLENDER, "-b", str(BLEND), "--python", str(ROOT / "scripts" / "render_pack.py"),
                                   "--", json.dumps(dict(job, check=False, check_motion=True))],
                                  capture_output=True, text=True, encoding="utf8", errors="replace")
            for line in res0.stdout.splitlines():
                if line.startswith("MOTION"):
                    print(line)
            res = subprocess.run([BLENDER, "-b", str(BLEND), "--python", str(ROOT / "scripts" / "render_pack.py"),
                                  "--", json.dumps(job)], capture_output=True, text=True, encoding="utf8", errors="replace")
            for line in (res.stdout + res.stderr).splitlines():
                if line.startswith(("CHECK", "POIGN", "PLATEF", "SUIT", "Traceback")) or "Error" in line:
                    print(line)
            continue
        if mode == "still":
            job.update(out=str(OUT / f"{clip}.png"), size=512, margin=1.03)  # marge serrée : vignettes rondes
            blender(job)
        else:
            seq = OUT / f"{clip}_seq"
            seq.mkdir(exist_ok=True)
            for old in seq.glob("*.png"):
                old.unlink()
            job.pop("frame", None)
            # format adapté au mouvement, 640 px de large, contours un peu moins lissés (plus rapide)
            job.update(out=str(seq / "f_#.png"), size=640, frames="all", fit_aspect=True, samples=24, margin=1.06)
            blender(job)
            for white in (False, True):
                name = f"{clip}_apercu.webp" if white else f"{clip}.webp"
                cmd = [sys.executable, str(ROOT / "scripts" / "make_webp.py"), str(seq), str(OUT / name), "15", "560"]
                if "hold" in entry:
                    # "hold": [image, secondes] ou liste de ces paires : pauses
                    # marquées (exercices « paused », arrêt au sol du soulevé…)
                    holds = entry["hold"]
                    if not isinstance(holds[0], list):
                        holds = [holds]
                    for frame, sec in holds:
                        cmd.append(f"--hold=f_{int(frame):03d}.png:{sec}")
                subprocess.run(cmd + (["--white"] if white else []), check=True)
        print("OK", clip, job["primary"], job["secondary"], flush=True)
    if mode == "still":
        contact_sheet([c for c in mapping if (OUT / f"{c}.png").exists()])


def contact_sheet(clips):
    from PIL import Image, ImageDraw
    cell, cols = 256, 6
    rows = (len(clips) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * (cell + 18)), "white")
    draw = ImageDraw.Draw(sheet)
    for i, clip in enumerate(clips):
        im = Image.open(OUT / f"{clip}.png").convert("RGBA").resize((cell, cell))
        x, y = (i % cols) * cell, (i // cols) * (cell + 18)
        sheet.paste(im, (x, y), im)
        draw.text((x + 4, y + cell + 2), clip.replace("_", " ")[:40], fill="black")
    sheet.save(OUT / "_planche.png")
    print("planche :", OUT / "_planche.png")


if __name__ == "__main__":
    main()
