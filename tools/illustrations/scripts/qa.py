"""Contrôle automatique d'un mouvement, en 3D, sur toutes les images de la vidéo.

Appelé par render_pack.py (clé "qa") une fois le corps, le matériel et la caméra
en place : rien n'est rendu, tout est mesuré sur le maillage réellement affiché.
Chaque contrôle correspond à un défaut déjà relevé sur une vidéo :

  objet     un élastique, une barre, un banc… entre dans le corps (mains exclues)
  sol       le corps passe sous le sol
  saut      un os se déplace d'un coup d'une image à l'autre (bouclage compris)
  à-coup    un coude ou un genou se plie / se verrouille d'un coup
  pli       un coude ou un genou se retourne (plie de l'autre côté)
  poignet   main cassée par rapport à l'avant-bras
  cheville  pied replié contre le tibia (ou tendu au-delà du possible)
  paume     main retournée : avant-bras tordu plus loin qu'une articulation ne le permet
  appui     un pied ou une main posé au sol glisse
  main      une main s'enfonce dans le reste du corps
  bras      un avant-bras ou un coude s'enfonce dans le buste ou la cuisse
  cadre     le corps ou le matériel sort de l'image
  tremble   accélération qui change de sens d'une image à l'autre
  saccade   pic d'accélération isolé
  va-vient  plus d'allers-retours que le mouvement lui-même
  calé      une partie qui devrait rester immobile par rapport au buste (ou au sol)
            bouge, même en douceur (mains qui montent et descendent…)

Réglages par exercice (pack_exercises.json, clé "qa") :
  {"ignore": ["poignet"], "press": {"nom d'objet": cm tolérés}, "floor": false,
   "still": {"Hand": 6}, "still_floor": {"Foot": 1}}   # cm permis, buste / sol
Résultat : une ligne « QA {json} » lue par batch_pack.py.
"""
import json
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import motion

HAND = ("Hand", "Thumb", "Index", "Middle", "Ring", "Pinky", "Little", "Palm")
SIDES = (("Left", "gauche"), ("Right", "droit"))
TRACKED = ["Hips", "UpperChest", "Head"] + [s + b for s, _ in SIDES for b in (
    "UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot")]
FR = {"Hips": "bassin", "UpperChest": "buste", "Spine": "dos", "Chest": "buste", "Neck": "cou", "Head": "tête",
      "Shoulder": "épaule", "UpperArm": "bras", "LowerArm": "avant-bras", "Hand": "main", "UpperLeg": "cuisse",
      "LowerLeg": "mollet", "Foot": "pied", "Toes": "orteils"}


_FACES = {}


def torso_frame(j):
    """Repère du buste : origine entre les épaules, axes gauche / avant / haut. Un
    point immobile dans ce repère accompagne le buste sans bouger pour lui-même."""
    o = (j["LeftUpperArm"] + j["RightUpperArm"]) / 2
    up = (o - j["Hips"]).normalized()
    x = j["LeftUpperArm"] - j["RightUpperArm"]
    x = (x - up * x.dot(up)).normalized()
    return o, (x, up.cross(x), up)


def part_name(bone):
    """Nom français lisible d'un os du squelette."""
    side = " gauche" if bone.startswith("Left") else " droit" if bone.startswith("Right") else ""
    base = bone.replace("Left", "").replace("Right", "")
    if any(k in base for k in HAND):
        return "main" + side
    for k in sorted(FR, key=len, reverse=True):
        if base.startswith(k):
            return FR[k] + side
    return bone


def mesh_points(ob, deps):
    """Sommets (monde) d'un objet tel qu'il est affiché, en tableau numpy."""
    ev = ob.evaluated_get(deps)
    me = ev.data
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    m = np.array(ev.matrix_world, dtype=np.float32)
    return co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


def dense(ob, pts, deps, step=0.02):
    """Sommets de l'objet plus des points tous les 2 cm le long de ses grandes arêtes :
    une barre n'a de sommets qu'à ses bouts, elle traverserait le corps sans être vue."""
    me = ob.evaluated_get(deps).data
    if not len(me.edges):
        return pts
    e = np.empty(len(me.edges) * 2, dtype=np.int32)
    me.edges.foreach_get("vertices", e)
    a, b = pts[e[::2]], pts[e[1::2]]
    n = np.linalg.norm(b - a, axis=1) / step
    out = [pts]
    for i in np.nonzero(n > 1.5)[0][:4000]:
        k = min(int(n[i]), 120)
        t = (np.arange(1, k + 1) / (k + 1))[:, None]
        out.append(a[i] * (1 - t) + b[i] * t)
    return np.concatenate(out).astype(np.float32)


def mesh_bvh(ob, pts, deps):
    """Arbre de recherche sur la surface affichée, en coordonnées du monde. Les faces
    du corps ne changent pas d'une image à l'autre : relevées une seule fois."""
    me = ob.evaluated_get(deps).data
    key = (ob.name, len(me.vertices), len(me.polygons))
    if key not in _FACES:
        _FACES[key] = [tuple(p.vertices) for p in me.polygons]
    return BVHTree.FromPolygons(pts.tolist(), _FACES[key])


def depth_in(bvh, q, limit=0.12):
    """Profondeur (m) du point q sous la surface (0 s'il est dehors). Le sens des
    faces pouvant être trompeur (cavités, faces retournées), l'intérieur est
    confirmé en comptant les traversées dans trois directions."""
    loc, nrm, _, d = bvh.find_nearest(q, limit)
    if loc is None or (q - loc).dot(nrm) >= 0:
        return 0.0
    inside = 0
    for ray in (Vector((0.31, 0.22, 0.92)), Vector((-0.87, 0.4, 0.29)), Vector((0.2, -0.95, -0.24))):
        n, o = 0, q
        for _ in range(24):
            hit, _, _, _ = bvh.ray_cast(o, ray)
            if hit is None:
                break
            n += 1
            o = hit + ray * 1e-4
        inside += n % 2
    return d if inside >= 2 else 0.0


def props(body):
    """Objets affichés autres que le corps (matériel du pack, objets construits)."""
    out = []
    for o in bpy.context.view_layer.objects:
        if o.type != "MESH" or o == body or o.hide_render or not o.visible_get():
            continue
        if o.name.startswith("Eyes") or any(c.hide_render for c in o.users_collection):
            continue
        out.append(o)
    return out


def run(sc, body, skel, frames, goto, cam, opts=None, after=None):
    """after(f) : appelé une fois l'image f mesurée (rendu), sans la recalculer."""
    opts = opts or {}
    ignore = set(opts.get("ignore", []))
    press = opts.get("press", {})
    sk = skel.matrix_world
    bones = skel.pose.bones
    issues, info = [], {}
    joints, contacts = {}, {}
    worst_prop = {}
    floor_low = (9.0, None, None)
    out_frame = (0.0, None)
    tracked = [b for b in TRACKED if b in bones]
    part_of, worst_hand, worst_arm = None, {}, {}

    def nearest_bone(q):
        def d(b):
            a, t = sk @ b.head, sk @ b.tail
            s = t - a
            u = max(0.0, min(1.0, (q - a).dot(s) / max(s.length_squared, 1e-9)))
            return (q - (a + s * u)).length
        return min(bones, key=d).name

    for f in frames:
        goto(f)
        deps = bpy.context.evaluated_depsgraph_get()
        skin = mesh_points(body, deps)
        joints[f] = {b: (sk @ bones[b].head).copy() for b in tracked}
        for n_, _ in SIDES:
            t = n_ + "Toes"
            if t in bones:
                joints[f][t] = (sk @ bones[t].head).copy()
            k1, k2 = n_ + "Index1", n_ + "Ring1"
            if k1 in bones and k2 in bones:
                joints[f][n_ + "Knuckles"] = ((sk @ bones[k2].head) - (sk @ bones[k1].head)).normalized()
        joints[f].update({b + "~": (sk @ bones[b].tail).copy() for b in tracked if b.endswith("Hand")})
        # --- sol
        k = int(skin[:, 2].argmin())
        if skin[k, 2] < floor_low[0]:
            floor_low = (float(skin[k, 2]), f, nearest_bone(Vector(skin[k].tolist())))
        contacts[f] = {}
        for n, _ in SIDES:
            for b in ("Foot", "Hand"):
                c = np.array(joints[f][n + b])
                near = skin[((skin - c) ** 2).sum(1) < 0.14 ** 2]
                if len(near):
                    contacts[f][n + b] = float(near[:, 2].min())
        # --- matériel dans le corps
        if "objet" not in ignore:
            hand_c = np.array([list(p) for b in bones if any(h in b.name for h in HAND)
                               for p in (sk @ b.head, sk @ b.tail)], dtype=np.float32)
            body_bvh = None
            lo, hi = skin.min(0), skin.max(0)
            for o in props(body):
                pts = mesh_points(o, deps)
                if not len(pts) or (pts.max(0) < lo).any() or (pts.min(0) > hi).any():
                    continue
                best = (0.0, None)

                def scan(cand, bvh):
                    nonlocal best
                    if not len(cand):
                        return
                    # mains exclues : elles tiennent le matériel
                    d2 = ((cand[:, None, :] - hand_c[None]) ** 2).sum(2).min(1)
                    cand = cand[d2 > 0.045 ** 2]
                    if len(cand) > 1500:
                        cand = cand[:: len(cand) // 1500 + 1]
                    for p in cand:
                        q = Vector(p.tolist())
                        d = depth_in(bvh, q)
                        if d > best[0]:
                            best = (d, q)
                # sommets du corps dans l'objet (barre, banc) puis sommets de l'objet
                # dans le corps (élastique, plus fin que les mailles de la peau)
                a, b = pts.min(0) - 0.005, pts.max(0) + 0.005
                if len(o.evaluated_get(deps).data.polygons):
                    scan(skin[((skin > a) & (skin < b)).all(1)], mesh_bvh(o, pts, deps))
                body_bvh = body_bvh or mesh_bvh(body, skin, deps)
                fine = dense(o, pts, deps)
                scan(fine[((fine > lo) & (fine < hi)).all(1)], body_bvh)
                if best[1] is not None and best[0] > worst_prop.get(o.name, (0.0,))[0]:
                    worst_prop[o.name] = (best[0], f, nearest_bone(best[1]))
        # --- main dans le corps (sommets de la main sous la peau du reste du corps)
        if "main" not in ignore and f in frames[:: max(1, len(frames) // 12)]:
            if part_of is None:
                names = {g.index: g.name for g in body.vertex_groups}
                side_of = {i: n[0] for i, n in names.items() if n.startswith(("Left", "Right")) and any(h in n for h in HAND)}
                arm = {i for i, n in names.items() if "LowerArm" in n or any(h in n for h in HAND)}
                vs = body.evaluated_get(deps).data.vertices
                part_of = [max(v.groups, key=lambda g: g.weight).group if len(v.groups) else -1 for v in vs]
                hand_v = {x: [i for i, g in enumerate(part_of) if side_of.get(g) == x][::4] for x in "LR"}
                # avant-bras et moitié basse du bras, contre le corps sans les bras
                upper = {i for i, n in names.items() if "UpperArm" in n or "Shoulder" in n}
                low = {x: {i for i, n in names.items() if n.startswith(w) and "LowerArm" in n} for x, w in (("L", "Left"), ("R", "Right"))}
                up_ = {x: {i for i, n in names.items() if n.startswith(w) and "UpperArm" in n} for x, w in (("L", "Left"), ("R", "Right"))}
                arm_v = {}
                for x, w in (("L", "Left"), ("R", "Right")):
                    S, E = (np.array(joints[f][w + b]) for b in ("UpperArm", "LowerArm"))
                    u_ = (E - S) / max(((E - S) ** 2).sum(), 1e-9)
                    arm_v[x] = [i for i, g in enumerate(part_of) if g in low[x] or (g in up_[x] and (skin[i] - S) @ u_ > 0.55)][::4]
                trunk = [tuple(p.vertices) for p in body.evaluated_get(deps).data.polygons
                         if not any(part_of[i] in arm or part_of[i] in upper for i in p.vertices)]
                rest = [tuple(p.vertices) for p in body.evaluated_get(deps).data.polygons
                        if not any(part_of[i] in arm for i in p.vertices)]
            others = BVHTree.FromPolygons(skin.tolist(), rest)
            for x, fr in (("L", "gauche"), ("R", "droite")):
                ds = []
                for i in hand_v[x]:
                    q = Vector(skin[i].tolist())
                    loc, nrm, _, d = others.find_nearest(q, 0.1)
                    if loc is not None and (q - loc).dot(nrm) < 0:
                        ds.append(d)
                # médiane des points enfoncés, et au moins un cinquième de la main : un
                # doigt qui frôle la peau n'est pas un défaut
                if len(ds) > 0.2 * len(hand_v[x]):
                    d = sorted(ds)[len(ds) // 2]
                    if d > worst_hand.get(fr, (0,))[0]:
                        worst_hand[fr] = (d, f)
            trunk_bvh = BVHTree.FromPolygons(skin.tolist(), trunk)
            for x, fr in (("L", "gauche"), ("R", "droit")):
                ds = []
                for i in arm_v[x]:
                    q = Vector(skin[i].tolist())
                    loc, nrm, _, d = trunk_bvh.find_nearest(q, 0.1)
                    ds.append(d if loc is not None and (q - loc).dot(nrm) < 0 else 0.0)
                # dépassé par un vingtième du bras : un simple contact ne compte pas
                d = sorted(ds)[int(len(ds) * 0.95)] if ds else 0.0
                if d > worst_arm.get(fr, (0,))[0]:
                    worst_arm[fr] = (d, f)
        # --- cadre
        if cam is not None:
            m = np.array(cam.calc_matrix_camera(deps, x=sc.render.resolution_x, y=sc.render.resolution_y)
                         @ cam.matrix_world.inverted())
            h = np.c_[skin[::5], np.ones(len(skin[::5]))] @ m.T
            over = float((np.abs(h[:, :2]) / h[:, 3:4]).max()) - 1.0
            if over > out_frame[0]:
                out_frame = (over, f)
        if after:
            after(f)

    def add(kind, text, value=None, frame=None):
        if kind not in ignore:
            issues.append({"type": kind, "image": frame, "valeur": value, "texte": text})

    # --- bilan du matériel
    for name, (d, f, b) in sorted(worst_prop.items(), key=lambda kv: -kv[1][0]):
        # nom de l'objet seul (« Cable_Triceps_Pushdown · Pushdown bar » est une barre)
        soft = any(k in name.split("·")[-1].lower() for k in ("band", "cable", "rope"))
        # un coussin ou un tapis s'écrase un peu sous le corps ; pas un élastique
        padded = any(k in name.lower() for k in ("station", "seat", "back", "pad", "bench", "mat", "roller"))
        tol = next((v for k, v in press.items() if k in name), 1.0 if soft else 6.0 if padded else 2.5)
        info.setdefault("objets", {})[name] = round(d * 100, 1)
        if d * 100 > tol:
            add("objet", f"« {name} » entre de {d * 100:.1f} cm dans : {part_name(b)}", round(d * 100, 1), f)
    for fr, (d, f) in worst_hand.items():
        info[f"main {fr} dans le corps"] = round(d * 100, 1)
        if d > 0.02:
            add("main", f"main {fr} enfoncée de {d * 100:.1f} cm dans le corps", round(d * 100, 1), f)
    for fr, (d, f) in worst_arm.items():
        info[f"bras {fr} dans le corps"] = round(d * 100, 1)
        if d * 100 > opts.get("arm", 2.5):
            add("bras", f"bras {fr} enfoncé de {d * 100:.1f} cm dans le corps", round(d * 100, 1), f)
    # --- sol
    info["sol"] = round(floor_low[0] * 100, 1)
    if opts.get("floor", True) and floor_low[0] < -0.02:
        add("sol", f"{part_name(floor_low[2])} {-floor_low[0] * 100:.1f} cm sous le sol",
            round(-floor_low[0] * 100, 1), floor_low[1])
    # --- sauts (bouclage compris)
    n = len(frames)
    if n > 8:
        for b in tracked:
            d = [(joints[frames[(i + 1) % n]][b] - joints[frames[i]][b]).length for i in range(n)]
            for i, v in enumerate(d):
                around = sorted(d[(i + k) % n] for k in (-3, -2, 2, 3))
                if v > 0.03 and v > 2.5 * around[-1]:
                    add("saut", f"{part_name(b)} se déplace de {v * 100:.0f} cm d'un coup", round(v * 100, 1), frames[i])
    # --- fluidité : position, accélération et trajet des points suivis
    if n > 8:
        local = {}
        for b in tracked:
            rows = []
            for f in frames:
                o, ax = torso_frame(joints[f])
                d = joints[f][b] - o
                rows.append([d.dot(a) * 100 for a in ax])
            local[b] = np.array(rows)
        world = {b: np.array([list(joints[f][b]) for f in frames]) * 100 for b in tracked}
        # une ligne par type de défaut : tout le corps saccade souvent en même temps
        found = {}
        for b, kind, v, i in motion.defects(world, local):
            found.setdefault(kind, []).append((v, b, i))
        for kind, rows in found.items():
            v, b, i = max(rows)
            names = ", ".join(dict.fromkeys(part_name(x[1]) for x in sorted(rows, reverse=True)[:4]))
            more = f" et {len(rows) - 4} autres" if len(rows) > 4 else ""
            unit = "allers-retours" if kind == "va-vient" else "cm/image²"
            add(kind, f"{names}{more} ({v:g} {unit})", v, frames[i])
        for key, src, ref in (("still", local, "buste"), ("still_floor", world, "sol")):
            for part, most in opts.get(key, {}).items():
                for side, _ in SIDES:
                    b = side + part if side + part in tracked else part
                    d = np.linalg.norm(src[b][:, None] - src[b][None], axis=2)
                    i = int(d.max(1).argmax())
                    if d.max() > most:
                        add("calé", f"{part_name(b)} bouge de {d.max():.1f} cm par rapport au {ref} (permis : {most})",
                            round(float(d.max()), 1), frames[i])
        for part, nom in (("Hand", "mains/buste"), ("LowerArm", "coudes/buste")):
            info[f"trajet {nom}"] = [round(float(np.linalg.norm(local[s + part][:, None] - local[s + part][None], axis=2).max()), 1)
                                     for s, _ in SIDES]
    # --- articulations
    for side, fr in SIDES:
        for a, j, c, nom in (("UpperArm", "LowerArm", "Hand", "coude"), ("UpperLeg", "LowerLeg", "Foot", "genou")):
            ang, bend = [], []
            for f in frames:
                A, B, C = (joints[f][side + k] for k in (a, j, c))
                ang.append(math.degrees((A - B).angle(C - B)))
                ax = (C - A).normalized()
                w = (B - A) - ax * (B - A).dot(ax)
                # direction du pli dans le repère du buste (le corps peut tourner)
                up = (joints[f]["UpperChest"] - joints[f]["Hips"]).normalized()
                lat = joints[f]["LeftUpperLeg"] - joints[f]["RightUpperLeg"]
                lat = (lat - up * lat.dot(up)).normalized()
                fw = up.cross(lat)
                bend.append(Vector((w.dot(lat), w.dot(up), w.dot(fw))))
            info[f"{nom} {fr}"] = [round(min(ang)), round(max(ang))]
            if n > 8:
                step = [abs(ang[(i + 1) % n] - ang[i]) for i in range(n)]
                for i, v in enumerate(step):
                    a, b = step[i - 1], step[(i + 1) % n]
                    # isolé (un mouvement rapide donne plusieurs grands pas d'affilée), ou
                    # bras / jambe qui arrive en butée : grand pas, puis plus rien
                    lock = max(ang[i], ang[(i + 1) % n]) > 175 and min(a, b) < 1.5
                    if v > 15 and (v > 2.2 * max(a, b, 2) or lock):
                        add("à-coup", f"{nom} {fr} : {ang[i]:.0f}° → {ang[(i + 1) % n]:.0f}° en une image", round(v), frames[i])
                for i in range(n):
                    b0, b1 = bend[i], bend[(i + 1) % n]
                    if min(b0.length, b1.length) > 0.015 and b0.angle(b1) > math.radians(70):
                        add("pli", f"{nom} {fr} change de côté", round(math.degrees(b0.angle(b1))), frames[i])
        wr = [math.degrees((joints[f][side + "Hand"] - joints[f][side + "LowerArm"]).angle(
            joints[f][side + "Hand~"] - joints[f][side + "Hand"])) for f in frames]
        info[f"poignet {fr}"] = [round(min(wr)), round(max(wr))]
        # au sol (pompe, quatre pattes), la main est à plat : poignet plié normal
        on_floor = min(c.get(side + "Hand", 1.0) for c in contacts.values()) < 0.03
        if max(wr) > 60 and not on_floor:
            add("poignet", f"poignet {fr} plié de {max(wr):.0f}°", round(max(wr)), frames[wr.index(max(wr))])
        # --- cheville : angle tibia / pied (90° debout, environ 150° sur la pointe)
        if side + "Toes" in joints[frames[0]]:
            an = [math.degrees((joints[f][side + "LowerLeg"] - joints[f][side + "Foot"]).angle(
                joints[f][side + "Toes"] - joints[f][side + "Foot"])) for f in frames]
            info[f"cheville {fr}"] = [round(min(an)), round(max(an))]
            for v in (min(an), max(an)):
                if not 70 <= v <= 178:
                    add("cheville", f"cheville {fr} à {v:.0f}°", round(v), frames[an.index(v)])
        # --- paume : torsion de l'avant-bras, entre l'axe du coude et les jointures
        if side + "Knuckles" in joints[frames[0]]:
            tw = []
            for f in frames:
                A, B, C = (joints[f][side + k] for k in ("UpperArm", "LowerArm", "Hand"))
                ax = (C - B).normalized()
                hinge = (B - A).cross(C - B)
                if hinge.length < 0.25 * (B - A).length * (C - B).length:
                    continue                                   # bras presque tendu : axe du coude mal défini
                k = joints[f][side + "Knuckles"]
                u, v = hinge - ax * hinge.dot(ax), k - ax * k.dot(ax)
                a = math.degrees(math.atan2(ax.dot(u.cross(v)), u.dot(v)))
                tw.append((a if side == "Left" else (180 - a) % 360 - (360 if (180 - a) % 360 > 180 else 0), f))
            for v, f in (min(tw), max(tw)) if tw else ():
                if not -30 <= v <= 185 and v > -170:
                    add("paume", f"main {fr} retournée ({v:.0f}°)", round(v), f)
            if tw:
                info[f"torsion {fr}"] = [round(min(tw)[0]), round(max(tw)[0])]
        # --- appuis qui glissent
        for b in ("Foot", "Hand"):
            k = side + b
            grounded = [f for f in frames if contacts[f].get(k, 1.0) < 0.015]
            if len(grounded) == n:
                xs = [joints[f][k] for f in frames]
                slide = max((p.xy - xs[0].xy).length for p in xs)
                if slide > 0.02 and opts.get("floor", True):
                    add("appui", f"{part_name(k)} au sol glisse de {slide * 100:.0f} cm", round(slide * 100, 1), frames[0])
    if out_frame[0] > 0.0:
        add("cadre", f"dépasse du cadre de {out_frame[0] * 50:.1f} %", round(out_frame[0] * 50, 1), out_frame[1])
    # une seule ligne par défaut : le pire, les répétitions d'une image à l'autre
    # (et au retour du mouvement) sont regroupées
    seen, merged = {}, []
    for it in issues:
        key = (it["type"], it["texte"].split(":")[0].split(" de ")[0])
        if key in seen:
            s = seen[key]
            s["fois"] = s.get("fois", 1) + 1
            if (it["valeur"] or 0) > (s["valeur"] or 0):
                s.update({k: it[k] for k in ("valeur", "texte", "image")})
        else:
            seen[key] = it
            merged.append(it)
    print("QA " + json.dumps({"images": n, "defauts": merged, "mesures": info}, ensure_ascii=False))
    return merged

