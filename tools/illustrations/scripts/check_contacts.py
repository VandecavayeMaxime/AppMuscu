"""Vérification chiffrée d'un exercice avec machine (appelé par render_pack.py
quand le JSON contient "check": true) : à quelques images du mouvement,

- collisions : pour chaque partie du corps, nombre de points du corps qui se
  trouvent À L'INTÉRIEUR de la machine, et profondeur maximale (cm) ;
- cibles : écart entre chaque main / cheville et sa cible (IK), en cm.

Un point est « dedans » si le point de machine le plus proche (moins de 6 cm)
a une normale qui regarde dans le même sens que le point : on est derrière la
surface.
"""
import math

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REGIONS = {  # partie du corps → groupes de sommets (os) du personnage
    "pieds": ("Foot", "Toes"), "mains": ("Hand", "Index", "Thumb", "Middle", "Ring", "Little", "Palm"),
    "avant-bras": ("LowerArm",), "bras": ("UpperArm", "Shoulder"), "jambes": ("LowerLeg", "UpperLeg"),
    "bassin": ("Hips", "pelvis"), "dos": ("Spine", "Chest", "UpperChest"), "tête": ("Neck", "Head"),
}


def run(sc, body, rig, machine_col, frames, goto):
    dg = bpy.context.evaluated_depsgraph_get()
    vg_region = {}
    for g in body.vertex_groups:
        for region, keys in REGIONS.items():
            if any(k in g.name for k in keys):
                vg_region[g.index] = region
    # partie dominante de chaque sommet (maillage de base, avant subdivision)
    vert_region = []
    for v in body.data.vertices:
        best = max(v.groups, key=lambda g: g.weight, default=None)
        vert_region.append(vg_region.get(best.group, "autre") if best else "autre")

    for f in frames:
        goto(f)
        dg = bpy.context.evaluated_depsgraph_get()
        trees = []; names = []
        for o in machine_col.all_objects:
            if o.type == "MESH" and not o.hide_render:
                names.append(o.name)
                ev = o.evaluated_get(dg)
                m = ev.matrix_world
                verts = [m @ v.co for v in ev.data.vertices]
                # pièce en miroir (échelle négative) : faces retournées, on rétablit leur sens
                flip = m.determinant() < 0
                polys = [p.vertices[::-1] if flip else p.vertices[:] for p in ev.data.polygons]
                trees.append(BVHTree.FromPolygons(verts, polys))
        # sommets du corps déformé, sans la subdivision (même numérotation que le maillage de base)
        mods = [(mod, mod.show_viewport) for mod in body.modifiers if mod.type in ("SUBSURF", "DISPLACE")]
        for mod, _ in mods:
            mod.show_viewport = False
        dg.update()
        ev = body.evaluated_get(dg)
        pts = [ev.matrix_world @ v.co for v in ev.data.vertices]
        for mod, shown in mods:
            mod.show_viewport = shown
        stats = {}; where = {}
        for i, p in enumerate(pts):
            for ti, t in enumerate(trees):
                hit = t.find_nearest(p, 0.06)
                if hit[0] is not None and (p - hit[0]).dot(hit[1]) < -0.002:
                    r = vert_region[i] if i < len(vert_region) else "autre"
                    n, depth = stats.get(r, (0, 0.0))
                    stats[r] = (n + 1, max(depth, (p - hit[0]).length))
                    w = where.setdefault(r, {}); k = names[ti]
                    c, acc = w.get(k, (0, Vector()))
                    w[k] = (c + 1, acc + p)
                    break
        txt = ", ".join(f"{r} {n} pts (≤{d * 100:.0f} cm)" for r, (n, d) in sorted(stats.items())) or "aucune"
        print(f"CHECK image {f} · collisions : {txt}")
        for r, w in sorted(where.items()):
            print(f"CHECK   {r} : " + ", ".join(f"{k} {c} pts vers {tuple(round(x, 2) for x in acc / c)}" for k, (c, acc) in w.items()))
        sk = sc.objects["DEF_Game_Skeleton"]
        for side, (hand, foot) in {"L": ("LeftHand", "LeftFoot"), "R": ("RightHand", "RightFoot")}.items():
            gaps = []
            for ctrl, bone in ((f"hand_ik.{side}", hand), (f"foot_ik.{side}", foot)):
                tgt = rig.matrix_world @ rig.pose.bones[ctrl].head
                real = sk.matrix_world @ sk.pose.bones[bone].head
                gaps.append(f"{bone} → cible {(real - tgt).length * 100:.0f} cm")
            mid = "LeftMiddle1" if side == "L" else "RightMiddle1"
            palm = (sk.matrix_world @ sk.pose.bones[hand].head + sk.matrix_world @ sk.pose.bones[mid].head) / 2
            near = min((t.find_nearest(palm, 1.0) for t in trees), key=lambda h: h[3] if h[0] else 9)
            gaps.append(f"paume → machine {near[3] * 100:.0f} cm" if near[0] else "paume → machine ?")
            # angle du coude (180° = bras tendu)
            pre = "Left" if side == "L" else "Right"
            sh = sk.matrix_world @ sk.pose.bones[f"{pre}UpperArm"].head
            el = sk.matrix_world @ sk.pose.bones[f"{pre}LowerArm"].head
            wr = sk.matrix_world @ sk.pose.bones[f"{pre}Hand"].head
            gaps.append(f"coude {math.degrees((sh - el).angle(wr - el)):.0f}°")
            print(f"CHECK image {f} · {side} : " + ", ".join(gaps))
