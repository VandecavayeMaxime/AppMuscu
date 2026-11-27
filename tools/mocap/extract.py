"""Signaux d'une répétition, tirés de la détection (detect.py), pour piloter un
exercice dans Blender (option "mocap" de tools/illustrations/scripts/machine.py).

    .venv/Scripts/python extract.py <pose.json> <t0> <t1> <sortie.json> [--side R|L]

t0, t1 : début et fin de la répétition (s), en position de départ.
--side : bras le mieux vu (l'autre est son miroir : mouvement symétrique).

Signaux (une valeur par image de la vidéo d'origine, lissés, bouclés) :
  progress : 0 en position de départ → 1 au point le plus loin (hauteur du poignet
             dans l'image : la caméra est fixe) ;
  elbow    : direction épaule → coude du bras GAUCHE, dans le repère du buste
             [vers l'extérieur, vers le haut, vers l'avant] ;
  lean     : inclinaison du buste vers l'arrière (degrés), par rapport au départ.
"""
import json
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d

# indices MediaPipe
SH = {"L": 11, "R": 12}
EL = {"L": 13, "R": 14}
WR = {"L": 15, "R": 16}
HIP = {"L": 23, "R": 24}
NOSE = 0


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def main():
    src, t0, t1, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    side = sys.argv[sys.argv.index("--side") + 1] if "--side" in sys.argv else "R"
    P = json.load(open(src))
    fps = P["fps"]
    i0, i1 = int(round(t0 * fps)), int(round(t1 * fps))
    F = P["frames"][i0:i1 + 1]
    W = np.array([f["world"] for f in F])[:, :, :3]      # mètres, y vers le bas
    I = np.array([f["image"] for f in F])[:, :, :2]      # 0..1, y vers le bas
    n = len(F)

    # repère du buste (MediaPipe) : droite du sujet, haut, avant
    sh_mid = (W[:, SH["L"]] + W[:, SH["R"]]) / 2
    hip_mid = (W[:, HIP["L"]] + W[:, HIP["R"]]) / 2
    right = unit(W[:, SH["R"]] - W[:, SH["L"]])
    up = sh_mid - hip_mid
    up = unit(up - right * (up * right).sum(1, keepdims=True))
    fwd = np.cross(right, up)
    if "--view" in sys.argv:
        # --view back : filmé de dos (l'avant du sujet s'éloigne de la caméra, z > 0) ;
        # --view front : filmé de face. Le nez, deviné de dos, ne suffit pas.
        away = sys.argv[sys.argv.index("--view") + 1] == "back"
        if (fwd[:, 2].mean() > 0) != away:
            fwd = -fwd
    else:
        nose = W[:, NOSE] - sh_mid
        if (nose * fwd).sum(1).mean() < 0:
            fwd = -fwd

    # coude du bras le mieux vu, exprimé comme pour le bras GAUCHE (miroir)
    d = unit(W[:, EL[side]] - W[:, SH[side]])
    outward = right if side == "R" else -right
    elbow = np.stack([(d * outward).sum(1), (d * up).sum(1), (d * fwd).sum(1)], 1)

    # poignet par rapport à l'épaule, dans le repère du buste (comme pour le coude),
    # en longueurs de bras (bras + avant-bras) : sert à placer la fin du mouvement
    arm_len = (np.linalg.norm(W[:, EL[side]] - W[:, SH[side]], axis=1)
               + np.linalg.norm(W[:, WR[side]] - W[:, EL[side]], axis=1)).mean()
    dw = (W[:, WR[side]] - W[:, SH[side]]) / arm_len
    wrist = np.stack([(dw * outward).sum(1), (dw * up).sum(1), (dw * fwd).sum(1)], 1)

    # avancée : hauteur du poignet dans l'image (caméra fixe)
    wy = I[:, WR[side], 1]
    prog = (wy - wy[0]) / (wy.max() - wy[0] + 1e-9) if wy.max() - wy[0] > abs(wy.min() - wy[0]) \
        else (wy[0] - wy) / (wy[0] - wy.min() + 1e-9)

    # inclinaison du buste vers l'arrière, par rapport au départ (autour de l'axe
    # gauche-droite) : angle du vecteur haut dans le plan (haut, avant) du départ
    up0, fwd0 = up[0], fwd[0]
    lean = np.degrees(np.arctan2(-(up * fwd0).sum(1), (up * up0).sum(1)))

    # lissage (les points détectés tremblent) puis bouclage : la fin rejoint le début
    sig = gaussian_filter1d(np.column_stack([prog, elbow, lean]), sigma=fps * 0.06, axis=0, mode="nearest")
    ramp = np.linspace(0, 1, n)[:, None]
    sig = sig - ramp * (sig[-1] - sig[0])
    prog, elbow, lean = sig[:, 0], sig[:, 1:4], sig[:, 4]
    prog = np.clip((prog - prog.min()) / (prog.max() - prog.min()), 0, 1)
    elbow = unit(elbow)

    # poignet au point le plus loin (moyenne des images à plus de 95 % d'avancée)
    far = gaussian_filter1d(wrist, sigma=fps * 0.06, axis=0, mode="nearest")[prog > 0.95].mean(0)
    print(f"poignet au plus loin : ext {far[0]:+.2f} haut {far[1]:+.2f} avant {far[2]:+.2f} (longueurs de bras)")
    json.dump({"fps": fps, "source": [t0, t1], "side": side, "wrist_far": far.round(4).tolist(),
               "progress": prog.round(4).tolist(),
               "elbow": elbow.round(4).tolist(), "lean": lean.round(2).tolist()}, open(out, "w"))
    for k in range(0, n, max(1, n // 16)):
        e = elbow[k]
        print(f"{k / fps:5.2f}s  avancée {prog[k]:.2f}  coude [ext {e[0]:+.2f} haut {e[1]:+.2f} avant {e[2]:+.2f}]"
              f"  buste {lean[k]:+5.1f}°")
    print(f"{n} images, {n / fps:.2f} s")


if __name__ == "__main__":
    main()
