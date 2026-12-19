"""Fluidité d'un mouvement : accélération et allers-retours de points suivis.

Calcul pur (numpy, sans Blender), vérifié par `python scripts/motion.py`.
Positions en cm, une ligne par image de la vidéo ; la vidéo boucle, la première et la
dernière image se suivent.
"""
import numpy as np

TREMBLE = 0.8   # cm/image² : accélération qui s'inverse, en dessous c'est invisible
JERK = 3.0      # cm/image² : pic isolé


def acceleration(p):
    """Accélération en chaque image : écart à la trajectoire régulière."""
    return np.roll(p, -1, 0) - 2 * p + np.roll(p, 1, 0)


def turns(v, least):
    """Changements de direction d'un signal en boucle, allers-retours plus petits
    que `least` ignorés (un mouvement simple en a 2 : un en haut, un en bas)."""
    k = int(v.argmin())
    v = np.r_[v[k:], v[:k + 1]]
    n, way, ext = 1, 1, v[0]
    for x in v[1:]:
        if (x - ext) * way >= 0:
            ext = x
        elif abs(x - ext) > least:
            n, way, ext = n + 1, -way, x
    # retour au minimum de départ : le dernier demi-tour est celui du bouclage
    return n if way < 0 else n - 1 if n > 1 else 0


def swings(p, least=2.0):
    """Allers-retours d'un point le long de sa direction principale."""
    c = p - p.mean(0)
    return turns(c @ np.linalg.svd(c, full_matrices=False)[2][0], least)


def defects(world, local):
    """Défauts de fluidité : [(point, type, valeur, image)].

    world : positions dans la scène ; local : dans le repère du buste.
    """
    out = []
    main = max(world, key=lambda b: np.ptp(world[b], axis=0).max())
    reps = max(swings(world[main]), 2)
    for b, p in world.items():
        acc = acceleration(p)
        a = np.linalg.norm(acc, axis=1)
        nxt, an = np.roll(acc, -1, 0), np.roll(a, -1)
        # tremblement : l'accélération change de sens, plusieurs fois de suite (une
        # seule fois, c'est un simple arrêt ou un départ)
        flip = np.where((acc * nxt).sum(1) < -0.3 * a * an, np.minimum(a, an), 0.0)
        run = flip > TREMBLE
        near = sum(np.roll(run, k).astype(int) for k in (-2, -1, 0, 1, 2))
        if (near >= 3).any():
            i = int(np.where(near >= 3, flip, 0).argmax())
            out.append((b, "tremble", round(float(flip[i]), 1), i))
        # saccade : pic très au-dessus de l'accélération habituelle de ce point
        i = int(a.argmax())
        if a[i] > JERK and a[i] > 4 * max(float(np.percentile(a, 80)), 0.3):
            out.append((b, "saccade", round(float(a[i]), 1), i))
        # va-et-vient : au moins deux allers-retours de plus que le mouvement (un
        # coude qui avance puis recule un peu pendant un curl est normal)
        t = swings(local[b], 2.5)
        if t > 2 * reps:
            out.append((b, "va-vient", t // 2, 0))
    return out


def self_test():
    """Défauts fabriqués : chaque mesure doit attraper le sien, et rien d'autre."""
    t = np.linspace(0, 2 * np.pi, 45, endpoint=False)
    still = np.zeros((45, 3))

    def move(amp, k=1):
        return np.c_[np.zeros(45), np.zeros(45), amp * (1 - np.cos(k * t)) / 2]
    body = move(50)
    rng = np.random.default_rng(1)
    jerk = move(30)
    jerk[20:] += [0, 0, 6]
    jerk[40:] -= np.outer(np.linspace(0, 1, 5), [0, 0, 6])
    cases = {
        "fluide": (move(30), set()),
        "immobile": (still, set()),
        "petit aller-retour de plus": (move(30) + move(4, 2), set()),
        "tremblement de 1 cm": (move(30) + rng.normal(0, 1, (45, 3)), {"tremble"}),
        "saccade de 6 cm": (jerk, {"saccade"}),
        "trois va-et-vient": (move(12, 3), {"va-vient"}),
    }
    ok = True
    for name, (p, want) in cases.items():
        got = {k for b, k, _, _ in defects({"corps": body, "main": p}, {"corps": still, "main": p}) if b == "main"}
        good = got == want
        ok &= good
        print("ok   " if good else "ÉCHEC", name, "→", got or "rien")
    return ok


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(0 if self_test() else 1)
