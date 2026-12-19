"""Rend les exercices du pack 3D (pack_exercises.json) avec les muscles de l'app.

Pour chaque exercice animé du pack : lit dans built_in_exercises.dart le muscle
principal et les secondaires du premier exercice de l'app associé, les traduit
en groupes du pack, puis lance Blender (render_pack.py).

Usage (PowerShell, depuis tools/illustrations) :
  python scripts/batch_pack.py still [clip …]   → out/pack/<clip>.png + planche out/pack/_planche.png
  python scripts/batch_pack.py video [clip …]   → out/pack/<clip>.webp (+ _apercu.webp, fond blanc)
                                                  avec contrôle automatique de chaque image (qa.py)
  python scripts/batch_pack.py sheet clip …     → planche de contrôle out/controle/<clip>.png (5 vues × début, quart,
                                                  milieu) + contrôle automatique : à regarder avant la vidéo
  python scripts/batch_pack.py qa [clip …]      → contrôle automatique seul
  python scripts/batch_pack.py sweep clip "bend=60|70|80" ["angle=…"] → essaie plusieurs valeurs en parallèle
  (sheet et qa acceptent aussi « réglage=valeur », sans modifier pack_exercises.json)
  python scripts/batch_pack.py check clip …     → vérification chiffrée des machines (collisions, écarts aux cibles)
Sans nom de clip : tous les exercices du fichier de correspondance.
"""
import itertools
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # tools/illustrations
APP = ROOT.parent.parent                                 # racine du projet
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
BLEND = ROOT / "model" / "Anatomy_Skeletal_Exercises.blend"
OUT = ROOT / "out" / "pack"
SHEET = ROOT / "out" / "controle"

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


def run_blender(job):
    return subprocess.run([BLENDER, "-b", str(BLEND), "--python", str(ROOT / "scripts" / "render_pack.py"),
                           "--", json.dumps(job)], capture_output=True, text=True, encoding="utf8", errors="replace")


def blender(job):
    res = run_blender(job)
    if res.returncode != 0 or "Traceback" in res.stdout + res.stderr:
        both = res.stdout + res.stderr
        print(both[both.find("Traceback"):][:2500] if "Traceback" in both else both[-2500:])
        raise SystemExit(f"échec du rendu {job['clip']}")
    return res.stdout


def set_key(entry, dotted, value):
    """Règle entry["a"]["b"] pour « a.b=valeur » ; un nom court est cherché dans les
    réglages du mouvement (« bend=60 » → fix.good_morning.bend)."""
    try:
        value = json.loads(value)
    except ValueError:
        pass
    keys = dotted.split(".")
    if len(keys) == 1 and keys[0] not in ("angle", "elev", "azimuth", "side", "preset", "margin"):
        moves = [k for k, v in entry.get("fix", {}).items() if isinstance(v, dict)]
        if moves:
            keys = ["fix", moves[0], keys[0]]
    d = entry
    for k in keys[:-1]:
        d = d.setdefault(k, {})
    d[keys[-1]] = value


def base_job(clip, entry, exos):
    part, secs = exos[entry["exercises"][0]]
    job = {"clip": clip, "primary": groups([part]), "secondary": groups(secs)}
    job.update({k: v for k, v in entry.items() if k not in ("exercises", "hold")})
    return job


def report(clip, out, quiet=False):
    """Affiche le contrôle automatique (ligne « QA » de qa.py) ; renvoie les défauts."""
    line = next((l for l in out.splitlines() if l.startswith("QA ")), None)
    if line is None:
        print(f"??  {clip} : contrôle absent")
        return [{"type": "?"}]
    q = json.loads(line[3:])
    bad = q["defauts"]
    print(f"{'OK ' if not bad else '!! '} {clip} : " + (f"aucun défaut sur {q['images']} images" if not bad else f"{len(bad)} défaut(s)"))
    for d in bad:
        more = f" (×{d['fois']})" if d.get("fois") else ""
        print(f"     {d['type']:8} image {d['image']} : {d['texte']}{more}")
    if not quiet:
        print("     mesures :", ", ".join(f"{k} {v}" for k, v in q["mesures"].items()))
    sys.stdout.flush()
    return bad


def control(mode, args, mapping, exos):
    """qa (contrôle seul), sheet (planche + contrôle), sweep (essai de valeurs)."""
    sets = [a.split("=", 1) for a in args if "=" in a]
    clips = [a for a in args if "=" not in a and not a.startswith("--")] or list(mapping)
    if mode == "sweep":
        # « cle=v1|v2|v3 » : une exécution par combinaison, en parallèle
        names = [k for k, _ in sets]
        jobs = []
        for combo in itertools.product(*[v.split("|") for _, v in sets]):
            entry = json.loads(json.dumps(mapping[clips[0]]))
            for k, v in zip(names, combo):
                set_key(entry, k, v)
            label = clips[0] + " " + " ".join(f"{k}={v}" for k, v in zip(names, combo))
            jobs.append((label, dict(base_job(clips[0], entry, exos), out="x", qa_run="only", qa_step=2)))
    else:
        jobs = []
        for clip in clips:
            entry = json.loads(json.dumps(mapping[clip]))
            for k, v in sets:
                set_key(entry, k, v)
            job = dict(base_job(clip, entry, exos), out="x", qa_run="only", fit_aspect=True, size=640, margin=1.06)
            if mode == "sheet":
                SHEET.mkdir(parents=True, exist_ok=True)
                for old in SHEET.glob(f"{clip}_[0-9]*.png"):
                    old.unlink()
                job.update(out=str(SHEET / f"{clip}_#.png"), qa_run=True, size=360, samples=8,
                           sheet=[["final"], [0, 10], [90, 5], [180, 15], [40, 55]])
            jobs.append((clip, job))
    failed = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for (label, job), res in zip(jobs, pool.map(lambda j: run_blender(j[1]), jobs)):
            both = res.stdout + res.stderr
            if "Traceback" in both:
                print("ERREUR", label, both[both.find("Traceback"):][:1800])
                failed += 1
                continue
            failed += bool(report(label, res.stdout, quiet=len(jobs) > 6))
            if mode == "sheet":
                print("     planche :", montage(label))
    print(f"{len(jobs) - failed}/{len(jobs)} sans défaut")


def montage(clip):
    """Assemble la planche de contrôle : une ligne par vue, une colonne par image."""
    from PIL import Image
    files = sorted(SHEET.glob(f"{clip}_[0-9]_[0-9]*.png"))
    rows = {}
    for p in files:
        rows.setdefault(p.stem.rsplit("_", 2)[1], []).append(p)
    cell, cols = 360, max(len(v) for v in rows.values())
    sheet = Image.new("RGB", (cell * len(rows), cell * cols), "white")
    for x, (_, ps) in enumerate(sorted(rows.items())):
        for y, p in enumerate(ps):
            im = Image.open(p).convert("RGBA")
            im.thumbnail((cell, cell))
            sheet.paste(im, (x * cell + (cell - im.width) // 2, y * cell + (cell - im.height) // 2), im)
    out = SHEET / f"{clip}.png"
    sheet.save(out)
    for p in files:
        p.unlink()
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # la console Windows ne gère pas « → », « é »…
    mode = sys.argv[1]
    mapping = {k: v for k, v in json.loads((ROOT / "pack_exercises.json").read_text(encoding="utf8")).items()
               if not k.startswith("_")}
    exos = app_exercises()
    OUT.mkdir(parents=True, exist_ok=True)
    if mode in ("qa", "sheet", "sweep"):
        control(mode, sys.argv[2:], mapping, exos)
        return
    clips = sys.argv[2:] or list(mapping)
    for clip in clips:
        entry = mapping[clip]
        job = base_job(clip, entry, exos)
        if mode == "check":
            job.update(out=str(OUT / "unused.png"), check=True)
            for line in run_blender(dict(job, check=False, check_motion=True)).stdout.splitlines():
                if line.startswith("MOTION"):
                    print(line)
            res = run_blender(job)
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
            # format adapté au mouvement, 640 px de large, contours un peu moins lissés (plus
            # rapide) ; contrôle automatique sur les mêmes images (qa.py)
            job.update(out=str(seq / "f_#.png"), size=640, frames="all", fit_aspect=True, samples=24, margin=1.06,
                       qa_run=True)
            report(clip, blender(job))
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
