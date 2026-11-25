"""Vérification visuelle d'un exercice : planche de vues sous plusieurs angles,
au début et au milieu du mouvement (à regarder avant de montrer un rendu).

Usage (PowerShell, depuis tools/illustrations) :
  python scripts/check_views.py <clip> [sortie.jpg]
Les réglages de l'exercice viennent de pack_exercises.json.
"""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
clip = sys.argv[1]
out = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "out" / "try" / f"_check_{clip}.jpg"
tmp = ROOT / "out" / "try" / "check"
tmp.mkdir(parents=True, exist_ok=True)
entry = json.loads((ROOT / "pack_exercises.json").read_text(encoding="utf8"))[clip]
cfg_base = {k: v for k, v in entry.items() if k not in ("exercises", "azimuth", "elev", "side", "head", "preset")}
if "machine" in cfg_base:
    cfg_base["machine"] = dict(cfg_base["machine"], frame_machine=False)

VIEWS = [("avant-gauche", -50, 20), ("avant-droite", 50, 20), ("côté", 90, 5), ("arrière", 160, 30)]
cells = []
for frame in (1, 45):
    for name, az, el in VIEWS:
        p = tmp / f"{clip}_{frame}_{az}.png"
        job = dict(cfg_base, clip=clip, frame=frame, out=str(p), size=360, samples=8,
                   primary=["Quadriceps"], azimuth=az, elev=el, margin=1.05)
        r = subprocess.run([BLENDER, "-b", str(ROOT / "model" / "Anatomy_Skeletal_Exercises.blend"), "--python",
                            str(ROOT / "scripts" / "render_pack.py"), "--", json.dumps(job)],
                           capture_output=True, text=True, encoding="utf8", errors="replace")
        if "Traceback" in r.stdout + r.stderr:
            print(r.stdout[-1500:], r.stderr[-1500:]); raise SystemExit("échec du rendu")
        cells.append((f"image {frame} · {name}", p))

sheet = Image.new("RGB", (4 * 360, 2 * 378), "white")
d = ImageDraw.Draw(sheet)
for i, (label, p) in enumerate(cells):
    im = Image.open(p).convert("RGBA")
    x, y = (i % 4) * 360, (i // 4) * 378
    sheet.paste(im, (x, y), im)
    d.text((x + 4, y + 362), label, fill="black")
sheet.save(out)
print("planche :", out)
