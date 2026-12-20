"""Remplace la machine simplifiée d'un exercice du pack par une machine du pack
de matériel (model/machines, D66), appelé par render_pack.py.

Configuration (pack_exercises.json → "machine") :
  collection   nom de la collection de la machine dans le pack de matériel
  armature     son squelette (pièces mobiles)
  rot_z        rotation autour de la verticale, en degrés (la machine doit
               faire face au personnage)
  at           position (m) où placer le point de référence de la machine :
               le centre du plateau au repos (drive.rest), au sol pour z = None
  hide         pièces du pack à masquer (suffixes : "Station", "Footplate"…)
  drive        pièce mobile pilotée par l'animation :
     control   os de contrôle de la machine (ex. leg_press_control)
     axis      axe de ce contrôle (0, 1, 2 = X, Y, Z)
     part      objet qui bouge (ex. leg_press_machine_foot_support)
     rest      valeur du contrôle au début du mouvement
     follow    "feet" : la pièce avance autant que les pieds du personnage le
               long de son rail, et les pieds sont recollés dessus (IK)
     sole      distance plateau → cheville (m), side : écart des pieds (m)
     knee      hauteur du point de visée des genoux (m)
"""
import math
import os

import bpy
from mathutils import Matrix, Quaternion, Vector

BLEND = os.path.join("machines", "Gym Equipments Blend", "Gym Equipments.blend")


def _load(model_dir, mcfg):
    """Ajoute la collection de la machine et son squelette à la scène."""
    path = os.path.join(model_dir, BLEND)
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.collections = [mcfg["collection"]]
        # extra_objects : pièces rangées ailleurs dans le pack (ex. disque de la machine à mollets)
        dst.objects = [mcfg["armature"]] + list(mcfg.get("extra_objects", []))
    col = dst.collections[0]
    bpy.context.scene.collection.children.link(col)
    arm = dst.objects[0]
    for o in dst.objects:
        if o.name not in bpy.context.scene.objects:
            col.objects.link(o)
    # toutes les pièces enfants du squelette doivent être dans la scène
    for o in arm.children_recursive:
        if o.name not in bpy.context.scene.objects:
            col.objects.link(o)
    return col, arm


def _centre(obj):
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return sum(pts, Vector()) / 8


def setup(cfg, action, rig, skel):
    """Installe la machine ; renvoie une fonction à appeler à chaque image."""
    mcfg = cfg["machine"]
    sc = bpy.context.scene
    model_dir = os.path.dirname(bpy.data.filepath)
    col, arm = _load(model_dir, mcfg)

    # masquer la machine simplifiée du pack
    for suffix in mcfg.get("hide", ["Station"]):
        o = bpy.data.objects.get(f"{action.name} · {suffix}")
        if o:
            o.hide_render = True
            # masqué dans la vue aussi (plus évalué), sauf s'il sert de repère au mode câble
            o.hide_viewport = suffix != mcfg["drive"].get("attach")
    if "station_keep" in mcfg:
        # ne garder du poste simplifié que la partie dans la boîte (ex. le repose-pieds)
        _keep_box(bpy.data.objects[f"{action.name} · Station"], *mcfg["station_keep"])
    for prop in mcfg.get("props", []):
        _add_prop(sc, prop)

    per_frame = _setup_mode(sc, mcfg, col, arm, action, rig, skel)
    if mcfg.get("hand_grips"):
        per_frame = _with_hand_grips(sc, mcfg, action, rig, skel, per_frame)
    # pièces de la machine masquées, une fois la machine installée
    for name in mcfg.get("hide_parts", []):
        sc.objects[name].hide_render = True
    return per_frame


def _with_hand_grips(sc, mcfg, action, rig, skel, inner):
    """Mains sur des poignées fixes de la machine (hand_grips = {"L": [x, y, z],
    "R": [...], "axis": axe de la poignée, "fingers": direction poignet → doigts}, en
    coordonnées de la scène) : poing autour de la poignée, pouce vers le haut,
    poignets figés."""
    hg = mcfg["hand_grips"]
    start = int(action.frame_range[0])
    sc.frame_set(start)
    hand0 = {s: (rig.matrix_world @ rig.pose.bones[f"hand_fk.{s}"].matrix).to_quaternion() for s in ("L", "R")}
    _mute_arm_fk(rig, action)
    grips = {s: Vector(hg[s]) for s in ("L", "R")}
    # axe de la poignée et direction des doigts donnés pour la main gauche (+x),
    # symétriques pour la droite
    mir = Vector((-1, 1, 1))
    ax = Vector(hg.get("axis", (0, 0, 1))).normalized()
    ax = ax if ax.z < 0 else -ax          # index en haut, annulaire en bas : pouce vers le haut
    axes = {"L": ax, "R": ax * mir}
    fing = Vector(hg.get("fingers", (-1, 0, 0)))
    gdrives = {s: {"bar_grip": tuple(fing if s == "L" else fing * mir), "bar_depth": hg.get("depth", 0.03),
                   "bar_down": True, "wrist_straight": hg.get("wrist_straight", False)} for s in ("L", "R")}
    locked = {}

    def per_frame(f):
        if inner:
            inner(f)
        for s, sx in (("L", 1), ("R", -1)):
            done = _grip_hands(sc, rig, skel, gdrives[s], ((s, sx),), {s: grips[s]}, hand0, {}, axes,
                               hg.get("elbow", (0.3, 0.1, 0.2)), fixed={s: locked[s]} if s in locked else None)
            if s not in locked:
                locked.update(done)
    return per_frame


def _setup_mode(sc, mcfg, col, arm, action, rig, skel):
    drive = mcfg["drive"]
    if drive.get("follow") == "pivot":
        return _pivot_mode(sc, mcfg, col, arm, action, rig, skel)
    if drive.get("follow") == "fly":
        return _fly_mode(sc, mcfg, col, arm, action, rig, skel)
    if drive.get("follow") == "lever":
        return _lever_mode(sc, mcfg, col, arm, action, rig, skel)
    if drive.get("follow") == "cable":
        return _cable_mode(sc, mcfg, col, arm, action, rig, skel)
    if drive.get("follow") == "calf":
        return _calf_mode(sc, mcfg, col, arm, action, rig, skel)
    ctrl = arm.pose.bones[drive["control"]]
    part = sc.objects[drive["part"]]
    axis = drive.get("axis", 2)

    def set_control(v):
        loc = list(ctrl.location); loc[axis] = v; ctrl.location = loc

    # rail de la pièce mobile, dans le repère d'origine de la machine
    set_control(drive["rest"]); p0 = _centre(part)
    set_control(drive["rest"] - 0.1); p1 = _centre(part)
    per_unit = (p1 - p0) / -0.1           # déplacement par unité de contrôle
    rail_m = per_unit.normalized()         # sens « on pousse »
    if rail_m.dot(p1 - p0) < 0:
        rail_m = -rail_m
    push_sign = 1 if (p1 - p0).dot(rail_m) > 0 else -1  # contrôle qui diminue = on pousse ?

    # placement : point de référence (pièce mobile au repos, au sol) → "at", tourné de rot_z
    floor = min((o.matrix_world @ Vector(c)).z for o in col.all_objects if o.type == "MESH" for c in o.bound_box)
    ref = Vector((p0.x, p0.y, floor))
    at = Vector(mcfg["at"])
    rot = Matrix.Rotation(math.radians(mcfg.get("rot_z", 0)), 4, "Z")
    place = Matrix.Translation(at) @ rot @ Matrix.Translation(-ref)
    root = bpy.data.objects.new("machine_root", None)
    sc.collection.objects.link(root)
    for o in [arm] + [o for o in col.all_objects if o.parent is None and o is not arm]:
        o.parent = root
    root.matrix_world = place
    bpy.context.view_layer.update()
    rail_w = (rot.to_3x3() @ rail_m).normalized()

    # La pièce mobile glisse directement sur son rail (son os, drive.bone) : le
    # contrôle de la machine la bloque trop haut pour un corps qui s'y adapte.
    slide_pb = arm.pose.bones[drive["bone"]] if drive.get("bone") else None
    if slide_pb:
        for c in slide_pb.constraints:
            if c.type == "ACTION":
                c.mute = True
        set_control(0.0)
        slide_rest = slide_pb.bone.matrix_local.copy()
        rail_arm = rail_m  # le squelette de la machine n'est ni tourné ni agrandi dans le pack
        bpy.context.view_layer.update()

    def slide(d):
        if slide_pb:
            slide_pb.matrix = Matrix.Translation(rail_arm * d) @ slide_rest
        else:
            set_control(drive["rest"] - push_sign * d / per_unit.length)

    # plaque d'appui : la plus grande surface plane de la pièce mobile tournée
    # vers le personnage (normale opposée au rail) — pas le cadre ni le chariot
    slide(0.0); bpy.context.view_layer.update()
    ev = part.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mw = ev.matrix_world; nmat = mw.to_3x3().inverted().transposed()
    by_plane = {}
    for poly in ev.data.polygons:
        n = (nmat @ poly.normal).normalized()
        if n.dot(-rail_w) < 0.9:
            continue
        c = mw @ poly.center
        key = round(c.dot(rail_w), 2)  # plans espacés d'au moins 1 cm
        area, acc = by_plane.get(key, (0.0, Vector()))
        a = poly.area
        by_plane[key] = (area + a, acc + c * a)
    if by_plane:
        area, acc = max(by_plane.values(), key=lambda t: t[0])
        plate0_w = acc / area              # centre de la plaque, pièce à d = 0
    else:                                  # pas de face tournée vers le personnage (chariot de dos…)
        plate0_w = _centre(part)

    # personnage déplacé pour s'asseoir sur la nouvelle machine : "body" = {"offset":
    # [dx, dy, dz] (m), "rot_x": degrés, basculement autour du bassin (négatif = buste en arrière)}
    body = dict(mcfg.get("body", {}))
    if mcfg.get("debug_parts"):
        # positions des pièces de la machine une fois placée (repérer poignées, assise…)
        for o in col.all_objects:
            if o.type == "MESH":
                pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
                print("PART", o.name, [round(min(p[i] for p in pts), 2) for i in range(3)],
                      [round(max(p[i] for p in pts), 2) for i in range(3)])
                if o.name == mcfg["debug_parts"]:
                    # sommets de la pièce, par tranches de 5 cm le long de Y (repérer une poignée)
                    sl = {}
                    for v in o.data.vertices:
                        w = o.matrix_world @ v.co; k = round(w.y * 20) / 20
                        lo_, hi_ = sl.get(k, ((9, 9, 9), (-9, -9, -9)))
                        sl[k] = (tuple(min(a, b) for a, b in zip(lo_, w)), tuple(max(a, b) for a, b in zip(hi_, w)))
                    for k in sorted(sl):
                        print("SLICE", k, [round(x, 2) for x in sl[k][0]], [round(x, 2) for x in sl[k][1]])
    if "hips_to" in body:
        # placement par repères : bassin (articulation des hanches) au point
        # hips_to = [y, z], et buste (bassin → haut du dos) incliné de torso_angle
        # degrés au-dessus de l'horizontale, comme le dossier
        sc.frame_set(int(action.frame_range[0]))
        hips = skel.matrix_world @ skel.pose.bones["Hips"].head
        chest = skel.matrix_world @ skel.pose.bones["UpperChest"].head
        now = math.degrees(math.atan2(chest.z - hips.z, chest.y - hips.y))
        body["rot_x"] = body["torso_angle"] - now if chest.y > hips.y else now - body["torso_angle"]
        body["offset"] = (0.0, body["hips_to"][0] - hips.y, body["hips_to"][1] - hips.z)
        print("BODY rot_x", round(body["rot_x"], 1), "offset", tuple(round(x, 2) for x in body["offset"]))
    if body.get("fit"):
        body.update(_fit_body(sc, skel, action, [sc.objects[n] for n in body["fit"]], body))
    if body:
        sc.frame_set(int(action.frame_range[0]))
        hips = skel.matrix_world @ skel.pose.bones["Hips"].head
        move = (Matrix.Translation(hips + Vector(body.get("offset", (0, 0, 0))))
                @ Matrix.Rotation(math.radians(body.get("rot_x", 0)), 4, "X")
                @ Matrix.Translation(-hips))
        rig.matrix_world = move @ rig.matrix_world
        bpy.context.view_layer.update()

    # avance des pieds du pack le long du rail, image par image (avant toute retouche)
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    feet = {}
    for f in range(start, end + 1):
        sc.frame_set(f)
        l = skel.matrix_world @ skel.pose.bones["LeftFoot"].head
        r = skel.matrix_world @ skel.pose.bones["RightFoot"].head
        feet[f] = (l + r) / 2
    travel = {f: (feet[f] - feet[start]).dot(rail_w) * drive.get("gain", 1.0) for f in feet}

    ik = drive.get("follow") == "feet"
    up_plate = (Vector((0, 0, 1)) - rail_w * rail_w.z).normalized()
    sole, down = drive.get("sole", 0.07), drive.get("down", 0.05)

    def ankle_at(d):
        return plate0_w + rail_w * d - rail_w * sole - up_plate * down

    # position de départ : la cheville à drive.reach (m) de la hanche en bas du
    # mouvement (genoux pliés comme dans l'animation d'origine)
    d_rest = drive.get("rest_d", 0.0)
    if "reach" in drive:
        sc.frame_set(start)
        hip = skel.matrix_world @ skel.pose.bones["LeftUpperLeg"].head
        hip = Vector((0, hip.y, hip.z))
        D = ankle_at(0.0) - hip; D.x = 0
        b = D.dot(rail_w); c = D.length_squared - drive["reach"] ** 2
        disc = b * b - c
        # deux solutions, une de chaque côté du point du rail le plus proche de la
        # hanche : on garde celle côté plateau (devant le personnage, pas derrière)
        d_rest = -b + math.sqrt(max(disc, 0.0))
        print("REST", round(d_rest, 3), "m le long du rail")

    def legs_to_ik():
        for side in ("L", "R"):
            for fc in _fcurves(action):
                if any(f'"{b}.{side}"' in fc.data_path for b in ("thigh_parent", "thigh_fk", "shin_fk", "foot_fk")):
                    fc.mute = True
            rig.pose.bones[f"thigh_parent.{side}"]["IK_FK"] = 0.0
            rig.pose.bones[f"thigh_parent.{side}"]["pole_vector"] = True
            for mch in (f"MCH-foot_ik.parent.{side}", f"MCH-thigh_ik_target.parent.{side}"):
                for c in rig.pose.bones[mch].constraints:
                    c.mute = True

    if ik:
        legs_to_ik()
    inv = rig.matrix_world.inverted()

    # mains : "hands" = {"near": "Hips", "offset": [x, dy, dz]} → mains posées de
    # chaque côté (±x) de ce point, bras en mode cible (sinon elles pendent dans le
    # vide là où le pack plaçait les poignées de sa machine simplifiée)
    hands = mcfg.get("hands")
    if hands and drive.get("follow") != "body":  # mode « corps qui suit le rail » : mains gérées à chaque image
        for side in ("L", "R"):
            for fc in _fcurves(action):
                if any(f'"{b}.{side}"' in fc.data_path for b in ("upper_arm_parent", "upper_arm_fk", "forearm_fk", "hand_fk")):
                    fc.mute = True
            rig.pose.bones[f"upper_arm_parent.{side}"]["IK_FK"] = 0.0
            for mch in (f"MCH-hand_ik.parent.{side}", f"MCH-upper_arm_ik_target.parent.{side}"):
                if mch in rig.pose.bones:
                    for c in rig.pose.bones[mch].constraints:
                        c.mute = True
        sc.frame_set(start)
        for side, sx in (("L", 1), ("R", -1)):
            if "grip" in hands:
                # poignée de la machine : point (x, y, z) côté gauche, symétrique à droite
                gx, gy, gz = hands["grip"]
                target = Vector((sx * gx, gy, gz))
            else:
                anchor = skel.matrix_world @ skel.pose.bones[hands.get("near", "Hips")].head
                hx, hdy, hdz = hands.get("offset", (0.3, 0.0, 0.0))
                target = anchor + Vector((sx * hx, hdy, hdz))
            pb = rig.pose.bones[f"hand_ik.{side}"]
            rest = pb.bone.matrix_local.to_quaternion().to_matrix().to_4x4()
            pb.matrix = Matrix.Translation(inv @ target) @ rest
            if "elbow" in hands:
                # coudes vers l'extérieur (et au-dessus) : les bras ne traversent pas le dossier
                rig.pose.bones[f"upper_arm_parent.{side}"]["pole_vector"] = True
                ex, edy, edz = hands["elbow"]
                pole = rig.pose.bones[f"upper_arm_ik_target.{side}"]
                pole.matrix = Matrix.Translation(inv @ (target + Vector((sx * ex, edy, edz))))
    if drive.get("follow") == "body":
        recolor(col)
        return _follow_body(sc, mcfg, action, rig, skel, rail_w, slide, start, end)

    # orientation du pied : semelle contre le plateau, orteils vers le haut du plateau
    t1, s1 = up_plate, rail_w
    x1 = t1.cross(s1)
    target_basis = Matrix((x1, t1, s1)).transposed()
    rest_basis = Matrix((Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, -1)))).transposed()
    foot_rot = (target_basis @ rest_basis.inverted()).to_4x4()

    def per_frame(f):
        f = min(max(int(f), start), end)
        d = d_rest + travel[f]
        slide(d)
        if ik:
            ankle = ankle_at(d)
            for side, sx in (("L", 1), ("R", -1)):
                pb = rig.pose.bones[f"foot_ik.{side}"]
                rest = pb.bone.matrix_local.to_quaternion().to_matrix().to_4x4()
                pos = ankle + Vector((sx * drive.get("side", 0.16), 0, 0))
                pb.matrix = inv @ (Matrix.Translation(pos) @ foot_rot @ rest)  # orientation voulue dans la scène
                pole = rig.pose.bones[f"thigh_ik_target.{side}"]
                pole.matrix = Matrix.Translation(inv @ Vector((sx * 0.25, ankle.y + rail_w.y * 0.2, drive.get("knee", 1.6))))

    recolor(col)
    if mcfg.get("debug_feet"):
        # écart cheville réelle ↔ cible, et portée de la jambe, à quelques images
        thigh = (skel.pose.bones["LeftUpperLeg"].head - skel.pose.bones["LeftLowerLeg"].head).length
        shin = (skel.pose.bones["LeftLowerLeg"].head - skel.pose.bones["LeftFoot"].head).length
        for f in (start, (start + end) // 2, end - 10):
            sc.frame_set(f); per_frame(f); bpy.context.view_layer.update()
            hip = skel.matrix_world @ skel.pose.bones["LeftUpperLeg"].head
            ank = skel.matrix_world @ skel.pose.bones["LeftFoot"].head
            tgt = rig.matrix_world @ rig.pose.bones["foot_ik.L"].head
            print("FEET", f, "cheville", tuple(round(x, 2) for x in ank), "cible", tuple(round(x, 2) for x in tgt),
                  "écart", round((ank - tgt).length, 3), "hanche-cible", round((tgt - hip).length, 2), "jambe", round(thigh + shin, 2),
                  "plateau", tuple(round(x, 2) for x in _centre(part)))
    if mcfg.get("debug_profile"):
        # profil de la sellerie (hauteur max de la surface par tranche de 10 cm le long de Y)
        o = sc.objects[mcfg["debug_profile"]]
        dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg)
        prof = {}
        for v in ev.data.vertices:
            w = ev.matrix_world @ v.co
            if abs(w.x) < 0.15:
                k = round(w.y, 1); prof[k] = max(prof.get(k, -9), w.z)
        print("PROFILE", {k: round(v, 2) for k, v in sorted(prof.items())})
        sc.frame_set(start)
        print("BODY", {n: tuple(round(x, 2) for x in skel.matrix_world @ skel.pose.bones[n].head)
                       for n in ("Hips", "Spine", "Chest", "UpperChest", "Neck", "Head")})
    print("MACHINE", mcfg["collection"], "rail", tuple(round(x, 2) for x in rail_w), "course",
          round(max(travel.values()) - min(travel.values()), 2), "m")
    return per_frame


def _stack_driver(arm, mcfg):
    """Pile de poids, câbles, poulies : pilotés par le contrôle de la machine
    ("stack" = nom de l'os de contrôle). Renvoie set(t) avec t = 0 au repos, 1 à
    la contraction maximale ; la course vient de la limite de position du contrôle."""
    name = mcfg.get("stack")
    if not name:
        return lambda t: None
    ctrl = arm.pose.bones[name]
    # "plates" : nombre de plaques soulevées (la plaque mobile + celles juste en dessous,
    # comme avec la goupille placée sous la N-ième plaque)
    n = mcfg.get("plates", 1)
    mover = next((o for o in arm.children if o.parent_type == "BONE" and o.parent_bone == "weight"), None)
    if mover and n > 1:
        bpy.context.view_layer.update()
        c0 = sum((mover.matrix_world @ Vector(c) for c in mover.bound_box), Vector()) / 8
        below = []
        for o in bpy.context.scene.objects:
            # plaques fixes : sans parent, ou rattachées au point d'ancrage de la machine
            if o is mover or o.type != "MESH" or not o.name.startswith("weight_") \
                    or (o.parent and o.parent.name != "machine_root"):
                continue
            c = sum((o.matrix_world @ Vector(cc) for cc in o.bound_box), Vector()) / 8
            if abs(c.x - c0.x) < 0.05 and abs(c.y - c0.y) < 0.05 and c.z < c0.z:
                below.append((c0.z - c.z, o))
        picked = sorted(below, key=lambda p: p[0])[: n - 1]
        for _, o in picked:
            mw = o.matrix_world.copy(); o.parent = mover; o.matrix_world = mw
        print("PILE", 1 + len(picked), "plaques soulevées")
    lim = next(c for c in ctrl.constraints if c.type == "LIMIT_LOCATION")
    axis, span = max(((i, getattr(lim, f"max_{a}") or getattr(lim, f"min_{a}")) for i, a in enumerate("xyz")),
                     key=lambda p: abs(p[1]))

    def set_t(t):
        loc = [0.0, 0.0, 0.0]; loc[axis] = span * min(max(t, 0.0), 1.0)
        ctrl.location = loc
    return set_t


def _unwrap(angles):
    """Angles par image rendus continus (sans saut de 360° au passage de ±180°)."""
    out, prev = {}, None
    for f in sorted(angles):
        a = angles[f]
        if prev is not None:
            while a - prev > math.pi:
                a -= 2 * math.pi
            while a - prev < -math.pi:
                a += 2 * math.pi
        out[f] = prev = a
    return out


def _stack_progress(values, start, end):
    """Avancée du mouvement pour la pile, par image : 0 tant que le mouvement ne
    dépasse pas les positions de début ET de fin (l'animation ne revient pas
    exactement au départ : sans ce seuil la plaque retomberait d'un coup en
    bouclant la vidéo), 1 à la contraction maximale."""
    v0 = values[start]
    far = max(values.values(), key=lambda v: abs(v - v0))
    span = far - v0
    if span == 0:
        return {f: 0.0 for f in values}
    raw = {f: (v - v0) / span for f, v in values.items()}
    rest = max(raw[start], raw[end], 0.0) + 0.02
    out = {f: max(0.0, (t - rest) / (1.0 - rest)) for f, t in raw.items()}
    print("PILE_T", " ".join(f"{f}:{out[f]:.2f}" for f in sorted(out) if f % 2 == 1))
    return out


def _seat_place(sc, mcfg, col, arm, skel, action):
    """Place la machine (sans rotation) : son point "seat" (repère d'origine : x du
    plan médian, y de la face avant du dossier, z du dessus de l'assise) va sur le
    corps (y du dos, z du dessous des fesses), mesurés sur le maillage au début du
    mouvement. "nudge" corrige ensuite (m)."""
    import numpy as np
    sc.frame_set(int(action.frame_range[0]))
    dg = bpy.context.evaluated_depsgraph_get()
    ev = sc.objects["Basemesh"].evaluated_get(dg)
    n = len(ev.data.vertices)
    co = np.empty(n * 3, np.float32); ev.data.vertices.foreach_get("co", co)
    m = np.array(ev.matrix_world); co = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    mid = co[np.abs(co[:, 0]) < 0.15]
    hips = skel.matrix_world @ skel.pose.bones["Hips"].head
    torso = mid[(mid[:, 2] > hips.z + 0.2) & (mid[:, 2] < hips.z + 0.5)]
    seatz = mid[(mid[:, 1] > hips.y - 0.15) & (mid[:, 1] < hips.y + 0.15)]
    back_y, glute_z = float(torso[:, 1].max()), float(seatz[:, 2].min())
    sx, sy, sz = mcfg["seat"]
    # "seat_ref": "hips" (assise sans dossier) : le point d'assise va sous le bassin
    ref_y = hips.y if mcfg.get("seat_ref") == "hips" else back_y
    target = Vector((0.0, ref_y, glute_z)) + Vector(mcfg.get("nudge", (0, 0, 0)))
    # "scale" : machine réduite (ou agrandie) autour de son point d'assise, pour
    # l'adapter à la taille du personnage ; "rot_z" : machine tournée (degrés)
    k = mcfg.get("scale", 1.0)
    rz = Matrix.Rotation(math.radians(mcfg.get("rot_z", 0)), 4, "Z")
    place = Matrix.Translation(target) @ rz @ Matrix.Scale(k, 4) @ Matrix.Translation(-Vector((sx, sy, sz)))
    # pièces réglables (assise…) : décalées dans le repère d'origine avant le placement
    for name, (dx, dy, dz) in mcfg.get("adjust", {}).items():
        o = sc.objects[name]; o.location = o.location + Vector((dx, dy, dz))
    root = bpy.data.objects.new("machine_root", None)
    sc.collection.objects.link(root)
    for o in [arm] + [o for o in col.all_objects if o.parent is None and o is not arm]:
        o.parent = root
    root.matrix_world = place
    bpy.context.view_layer.update()
    print("ASSISE dos y", round(back_y, 2), "fesses z", round(glute_z, 2))
    return place


def _mute_arm_fk(rig, action):
    for side in ("L", "R"):
        for fc in _fcurves(action):
            if any(f'"{b}.{side}"' in fc.data_path for b in ("upper_arm_parent", "upper_arm_fk", "forearm_fk", "hand_fk")):
                fc.mute = True
        rig.pose.bones[f"upper_arm_parent.{side}"]["IK_FK"] = 0.0
        rig.pose.bones[f"upper_arm_parent.{side}"]["pole_vector"] = True
        for mch in (f"MCH-hand_ik.parent.{side}", f"MCH-upper_arm_ik_target.parent.{side}"):
            if mch in rig.pose.bones:
                for c in rig.pose.bones[mch].constraints:
                    c.mute = True


def _feet_shift(sc, mcfg, rig, skel, action, start, end):
    """"feet_shift" = [dx, dy, dz] : pieds déplacés (posés sur un repose-pieds…), jambes
    en mode cible ; orientation des pieds et direction des genoux de l'animation
    d'origine. Renvoie la fonction à appeler à chaque image (rien si pas de réglage)."""
    shift = mcfg.get("feet_shift")
    if not shift:
        return lambda f: None
    shift = Vector(shift)
    pos, rot, knee = {}, {}, {}
    for f in range(start, end + 1):
        sc.frame_set(f)
        pos[f], rot[f], knee[f] = {}, {}, {}
        for s, name in (("L", "Left"), ("R", "Right")):
            pb = rig.pose.bones[f"foot_fk.{s}"]
            # contrôles FK et IK orientés différemment au repos : écart corrigé, sinon
            # le pied se replie contre le tibia
            m = (rig.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted()
                 @ rig.data.bones[f"foot_ik.{s}"].matrix_local)
            pos[f][s], rot[f][s] = m.translation.copy(), m.to_quaternion()
            knee[f][s] = skel.matrix_world @ skel.pose.bones[f"{name}LowerLeg"].head
    for s in ("L", "R"):
        for fc in _fcurves(action):
            if any(f'"{b}.{s}"' in fc.data_path for b in ("thigh_parent", "thigh_fk", "shin_fk", "foot_fk")):
                fc.mute = True
        rig.pose.bones[f"thigh_parent.{s}"]["IK_FK"] = 0.0
        rig.pose.bones[f"thigh_parent.{s}"]["pole_vector"] = True
        for mch in (f"MCH-foot_ik.parent.{s}", f"MCH-thigh_ik_target.parent.{s}"):
            for c in rig.pose.bones[mch].constraints:
                c.mute = True

    def fix(f):
        f = min(max(int(f), start), end)
        inv = rig.matrix_world.inverted()
        for s in ("L", "R"):
            pb = rig.pose.bones[f"foot_ik.{s}"]
            pb.matrix = inv @ (Matrix.Translation(pos[f][s] + shift) @ rot[f][s].to_matrix().to_4x4())
            rig.pose.bones[f"thigh_ik_target.{s}"].matrix = Matrix.Translation(
                inv @ (knee[f][s] + shift * 0.5 + Vector((0, -0.5, 0))))
    return fix


def _grip_hands(sc, rig, skel, drive, side_order, grips, hand_rot_f, pack_axis_f, grip_axes, elbow, fixed=None):
    """Mains sur des poignées (poing de l'animation, réorienté selon l'axe de la
    poignée ; paume — pas le poignet — sur la poignée ; coudes orientés).
    fixed = {côté: matrice 3×3} : orientation imposée (main bloquée sur la poignée).
    Renvoie l'orientation utilisée pour chaque main."""
    inv = rig.matrix_world.inverted()
    mirror_of = drive.get("mirror_hand")
    done = {}
    for s, sx in side_order:
        # elbow : décalage du pôle, le même pour les deux côtés (en miroir) ou
        # {côté: décalage}
        eo, ey, ez = elbow[s] if isinstance(elbow, dict) else elbow
        grip = grips[s]
        hb = rig.pose.bones[f"hand_ik.{s}"]
        if fixed:
            hrot = fixed[s].to_4x4()
        elif mirror_of and s != mirror_of and mirror_of in done:
            sym = Matrix.Diagonal((-1, 1, 1))
            hrot = (sym @ done[mirror_of] @ sym).to_4x4()
        elif s in pack_axis_f:
            # axes déjà orientés de façon cohérente sur tout le mouvement (_steady_axes) :
            # pas de choix de sens image par image (sinon la main pivote d'un demi-tour)
            new_ax, old_ax = grip_axes[s], pack_axis_f[s]
            hrot = (old_ax.rotation_difference(new_ax).to_matrix() @ hand_rot_f[s].to_matrix()).to_4x4()
        else:
            hrot = hand_rot_f[s].to_matrix().to_4x4()
        hb.matrix = inv @ (Matrix.Translation(grip) @ hrot)
        bar = drive.get("bar_grip")
        if bar and not fixed:
            # prise en pronation sur une barre : ligne des jointures (index → annulaire)
            # le long de la barre, annulaire vers l'extérieur, doigts tendus vers
            # drive.bar_grip (direction monde) ; la paume se place d'elle-même
            bpy.context.view_layer.update()
            a, b = _hand_axes(skel, s)
            out = grip - sum(grips.values(), Vector()) / len(grips)
            ax = grip_axes[s].normalized()
            if drive.get("knuckles"):
                # sens imposé de la ligne des jointures (index → annulaire), dans la scène
                A = ax if ax.dot(Vector(drive["knuckles"])) > 0 else -ax
            elif drive.get("bar_down"):
                A = ax if ax.z < 0 else -ax   # poignée verticale : annulaire en bas, pouce en haut
            else:
                A = ax if ax.dot(out) > 0 else -ax
                if drive.get("supinate"):
                    # supination (paume vers soi) : annulaire vers l'intérieur
                    A = -A
            B = Vector(bar) - A * Vector(bar).dot(A)
            B.normalize()
            cur = Matrix((a, b, a.cross(b))).transposed()
            new = Matrix((A, B, A.cross(B))).transposed()
            hrot = ((new @ cur.transposed()) @ hrot.to_3x3()).to_4x4()
        done[s] = hrot.to_3x3()
        hb.matrix = inv @ (Matrix.Translation(grip) @ hrot)
        rig.pose.bones[f"upper_arm_ik_target.{s}"].matrix = Matrix.Translation(inv @ (grip + Vector((sx * eo, ey, ez))))
        target = grip.copy()
        straight = bar and drive.get("wrist_straight")
        for i in range(6 if straight else 3 if bar else 2):
            bpy.context.view_layer.update()
            if straight and i % 2 == 1:
                # poignet droit : la main prolonge l'avant-bras (direction coude → poignet),
                # jointures toujours dans l'axe de la poignée — pas de torsion
                n = "Left" if s == "L" else "Right"
                fdir = (skel.matrix_world @ skel.pose.bones[f"{n}Hand"].head
                        - skel.matrix_world @ skel.pose.bones[f"{n}LowerArm"].head).normalized()
                a, b = _hand_axes(skel, s)
                A = a                                    # sens actuel des jointures, gardé
                ax = grip_axes[s].normalized() if grip_axes and s in grip_axes else a
                A = ax if ax.dot(a) > 0 else -ax
                B = (fdir - A * fdir.dot(A)).normalized()
                cur = Matrix((a, b, a.cross(b))).transposed()
                new = Matrix((A, B, A.cross(B))).transposed()
                hrot = ((new @ cur.transposed()) @ hrot.to_3x3()).to_4x4()
                done[s] = hrot.to_3x3()
            # barre au creux du poing (bar_grip) ou paume sur la poignée
            target += grip - (_fist_hole(skel, s, drive.get("bar_depth", 0.03), drive.get("hole")) if bar else _palm(skel, s))
            hb.matrix = inv @ (Matrix.Translation(target) @ hrot)
    return done


def _hand_pts(skel, s):
    p = "Left" if s == "L" else "Right"
    mw, pb = skel.matrix_world, skel.pose.bones
    return p, (lambda n, tail=False: mw @ (pb[p + n].tail if tail else pb[p + n].head))


def _palm(skel, s):
    _, pt = _hand_pts(skel, s)
    return (pt("Hand") + pt("Middle1")) / 2


def _fist_hole(skel, s, depth=0.03, mode=None):
    """Barre dans la paume : point à `depth` de l'os de la paume (demi-épaisseur de
    la main + rayon de la barre), du côté où les doigts se replient.
    mode "fingers" : centre du cercle que décrit le majeur replié (articulations
    1, 2, 3 et bout) — la poignée est là où les doigts l'entourent (prise ferme au
    creux des doigts, pas contre le talon de la main)."""
    _, pt = _hand_pts(skel, s)
    if mode == "mesh":
        hm = skel.matrix_world @ skel.pose.bones["LeftHand" if s == "L" else "RightHand"].matrix
        if s not in _HOLE:
            _HOLE[s] = hm.inverted() @ _measure_fist(skel, s)
        return hm @ _HOLE[s]
    if mode == "knuckle":
        # prise ferme : poignée au niveau des jointures (base des doigts), du côté
        # paume, là où les doigts se referment — pas contre le poignet
        a, b = _hand_axes(skel, s)
        curl = sum((pt("Middle2"), pt("Middle3"), pt("Middle3", True)), Vector()) / 3
        n = curl - _palm(skel, s)
        n = (n - a * n.dot(a) - b * n.dot(b)).normalized()
        return pt("Middle1") + n * depth + b * 0.005
    if mode == "fingers":
        A, B, C = pt("Middle1"), pt("Middle2"), pt("Middle3", True)
        a, b = A - C, B - C
        axb = a.cross(b)
        if axb.length > 1e-6:
            centre = C + (b * a.length_squared - a * b.length_squared).cross(axb) / (2 * axb.length_squared)
            return centre
    palm = _palm(skel, s)
    curl = sum((pt("Middle2"), pt("Middle3"), pt("Middle3", True)), Vector()) / 3
    a, b = _hand_axes(skel, s)
    n = curl - palm
    n -= a * n.dot(a) + b * n.dot(b)   # normale à la paume, vers les doigts repliés
    return palm + n.normalized() * depth


_HOLE = {}   # creux du poing mesuré sur le maillage, dans le repère de l'os de la main


def _measure_fist(skel, s):
    """Creux du poing mesuré sur la peau : dans le plan perpendiculaire aux jointures
    (passant par le majeur), le point entouré de peau dans toutes les directions
    (8 rayons qui touchent la main) le plus éloigné de la peau. Les doigts sont figés :
    calculé une fois."""
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene
    body = sc.objects["Basemesh"]
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = ev.to_mesh(); mw = ev.matrix_world
    _, pt = _hand_pts(skel, s)
    c0 = pt("Middle1")
    vs = [mw @ v.co for v in me.vertices]
    keep = {i for i, v in enumerate(vs) if (v - c0).length < 0.14}
    polys = [p.vertices[:] for p in me.polygons if all(i in keep for i in p.vertices)]
    tree = BVHTree.FromPolygons(vs, polys)
    ev.to_mesh_clear()
    a, b = _hand_axes(skel, s)
    curl = sum((pt("Middle2"), pt("Middle3"), pt("Middle3", True)), Vector()) / 3
    n = curl - _palm(skel, s)
    n = (n - a * n.dot(a) - b * n.dot(b)).normalized()
    dirs = [b * math.cos(t) + n * math.sin(t) for t in (k * math.pi / 4 for k in range(8))]
    best, best_p = -1.0, c0
    for i in range(-14, 9):
        for j in range(-4, 17):
            p = c0 + b * (i * 0.005) + n * (j * 0.005)
            near = tree.find_nearest(p)
            if near[0] is None:
                continue
            # dehors de la peau ? (normale de la face la plus proche tournée vers p)
            if (p - near[0]).dot(near[1]) < 0:
                continue
            if all(tree.ray_cast(p, d, 0.1)[0] is not None for d in dirs) and near[3] > best:
                best, best_p = near[3], p
    print("CREUX", s, "dégagement", round(best * 100, 1), "cm")
    return best_p


def _hand_axes(skel, s):
    """Repère de la main (monde) : a = ligne des jointures index → annulaire,
    b = poignet → jointures, orthogonalisé."""
    _, pt = _hand_pts(skel, s)
    a = (pt("Ring1") - pt("Index1")).normalized()
    b = pt("Middle1") - pt("Hand")
    b = (b - a * b.dot(a)).normalized()
    return a, b


def _steady_axes(pack_axis, start, ref_axis):
    """Sens des axes de poignée du pack rendus continus d'une image à l'autre, et
    alignés au départ sur l'axe de la nouvelle poignée (ref_axis[s])."""
    for s in ref_axis:
        prev = None
        for f in sorted(pack_axis):
            if s not in pack_axis[f]:
                continue
            a = pack_axis[f][s]
            if prev is None:
                if a.dot(ref_axis[s]) < 0:
                    a = -a
            elif a.dot(prev) < 0:
                a = -a
            pack_axis[f][s] = prev = a


def _lever_mode(sc, mcfg, col, arm, action, rig, skel):
    """Mode « leviers » (chest press…) : les leviers de la machine sont pilotés par
    son propre contrôle ("stack"), selon l'avancée de la poussée des mains dans
    l'animation d'origine ; les mains saisissent les poignées (drive.grip : point
    côté gauche dans le repère d'origine, sur l'objet drive.arms["L"] ; symétrique
    à droite), qui suivent les leviers."""
    drive = mcfg["drive"]
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    place = _seat_place(sc, mcfg, col, arm, skel, action)
    stack = _stack_driver(arm, mcfg)
    stack(0.0); bpy.context.view_layer.update()
    gx, gy, gz = drive["grip"]
    cx = mcfg["seat"][0]
    arms = {s: sc.objects[n] for s, n in drive["arms"].items()}
    gax = Vector(drive.get("grip_axis", (0, 0, 1))).normalized()
    local, local_ax = {}, {}
    for s, sgn in (("L", 1), ("R", -1)):
        p = place @ Vector((cx + sgn * gx, gy, gz))
        if p.x * (1 if s == "L" else -1) < 0:
            # machine tournée : la poignée « gauche » du repère d'origine est à droite
            sgn = -sgn
            p = place @ Vector((cx + sgn * gx, gy, gz))
        mw_inv = arms[s].matrix_world.inverted()
        local[s] = mw_inv @ p
        ax = place.to_3x3() @ Vector((sgn * gax.x, gax.y, gax.z))
        local_ax[s] = (mw_inv.to_3x3() @ ax).normalized()
    pack_handles = {s: sc.objects.get(f"{action.name} · {n}") for s, n in drive.get("pack_handles", {}).items()}
    push, hand_rot, pack_axis = {}, {}, {}
    for f in range(start, end + 1):
        sc.frame_set(f)
        hl = skel.matrix_world @ skel.pose.bones["LeftHand"].head
        # avancée : poussée vers l'avant (-Y), ou descente des mains (tirage vertical)
        push[f] = -hl.z if drive.get("progress") == "down" else -hl.y
        hand_rot[f] = {s: (rig.matrix_world @ rig.pose.bones[f"hand_fk.{s}"].matrix).to_quaternion() for s in ("L", "R")}
        pack_axis[f] = {}
        for s, o in pack_handles.items():
            if o:
                bb = [Vector(c) for c in o.bound_box]
                size = [max(c[i] for c in bb) - min(c[i] for c in bb) for i in range(3)]
                i = size.index(max(size))
                pack_axis[f][s] = (o.matrix_world.to_3x3() @ Vector([1.0 if j == i else 0.0 for j in range(3)])).normalized()
    stack_t = _stack_progress(push, start, end)
    # mcfg.mocap : mouvement filmé (tools/mocap) — avancée et direction des coudes
    # d'une vraie répétition, rééchantillonnées sur les images de l'animation
    mocap = None
    if mcfg.get("mocap"):
        import json as _json
        mc = mcfg["mocap"]
        data = _json.load(open(mc["file"], encoding="utf8"))
        nm = len(data["progress"])

        def sample(key, f):
            u = (f - start) / max(end - start, 1) * (nm - 1)
            i = min(int(u), nm - 2)
            a = u - i
            v0, v1 = data[key][i], data[key][i + 1]
            if isinstance(v0, list):
                return Vector([x0 * (1 - a) + x1 * a for x0, x1 in zip(v0, v1)])
            return v0 * (1 - a) + v1 * a
        mocap = {"elbow": {f: sample("elbow", f).normalized() for f in range(start, end + 1)},
                 "reach": mc.get("pole", 0.6), "fwd": mc.get("fwd", 1.0)}
        stack_t = {f: sample("progress", f) for f in range(start, end + 1)}
        print("MOCAP", mc["file"], nm, "échantillons →", end - start + 1, "images")

    def elbow_of(f, grips):
        """Décalage du pôle du coude (gauche ; le droit en miroir) : direction filmée
        du coude, exprimée dans le repère du buste du personnage."""
        if "elbow_fixed" in mcfg:
            # pôle immobile à côté de l'épaule (m, côté gauche ; droite en miroir) :
            # le bras plie toujours dans le même plan, le coude ne tourne pas
            sh = skel.matrix_world @ skel.pose.bones["LeftUpperArm"].head
            el = sh + Vector(mcfg["elbow_fixed"]) - grips["L"]
            return (el.x, el.y, el.z)
        if mcfg.get("forearm") == "cable":
            # avant-bras dans le prolongement du câble (vu de profil ; vertical vu de
            # face) : pôle à l'opposé de cette direction, perpendiculairement à l'axe
            # épaule → main ; en haut (bras presque tendus) pôle "elbow_top"
            sk = skel.matrix_world
            shl = sk @ skel.pose.bones["LeftUpperArm"].head
            centre = sum(grips.values(), Vector()) / len(grips)
            d = arm.matrix_world @ arm.pose.bones[drive["cable_top"]].head - centre
            d.x = 0.0
            d.normalize()
            n = (grips["L"] - shl).normalized()
            perp = d - n * d.dot(n)
            pole = (shl + grips["L"]) / 2 - perp.normalized() * 0.6
            # mcfg.elbow_out : pôle poussé vers l'extérieur (m) — coudes plus écartés
            el = pole - grips["L"] + Vector((mcfg.get("elbow_out", 0.0), 0.0, 0.0))
            if "elbow_top" in mcfg:
                k = min(stack_t[f] / mcfg.get("forearm_from", 0.35), 1.0)
                k = k * k * (3 - 2 * k)
                el = Vector(mcfg["elbow_top"]) * (1 - k) + el * k
            return (el.x, el.y, el.z)
        if not mocap or not mcfg["mocap"].get("elbow", True):
            el = mcfg.get("elbow", (0.3, 0.2, -0.3))
            if "elbow_top" in mcfg:
                # bras levés : pôle vers l'extérieur (sinon, sous la main, le coude
                # plie vers l'intérieur, « à l'envers ») → "elbow" au point le plus loin
                k = stack_t[f]
                el = tuple(a * (1 - k) + b * k for a, b in zip(mcfg["elbow_top"], el))
            return el
        sk = skel.matrix_world
        shl = sk @ skel.pose.bones["LeftUpperArm"].head
        shr = sk @ skel.pose.bones["RightUpperArm"].head
        lat = (shl - shr).normalized()                       # vers l'extérieur (gauche)
        up = sk @ skel.pose.bones["UpperChest"].head - sk @ skel.pose.bones["Hips"].head
        up = (up - lat * up.dot(lat)).normalized()
        fwd = lat.cross(up)
        if fwd.y > 0:                                         # le personnage regarde vers -y
            fwd = -fwd
        e = mocap["elbow"][f]
        # mocap.fwd : part de l'avant/arrière gardée (profondeur peu fiable de dos)
        d = (lat * e.x + up * e.y + fwd * e.z * mocap["fwd"]).normalized()
        pole = shl + d * mocap["reach"]
        off = pole - grips["L"]
        return (off.x, off.y, off.z)
    # drive.grip_flip : poing retourné (pouce de l'autre côté de la poignée)
    flip = -1.0 if drive.get("grip_flip") else 1.0
    _steady_axes(pack_axis, start, {s: flip * (arms[s].matrix_world.to_3x3() @ local_ax[s]).normalized() for s in arms})
    feet_fix = _feet_shift(sc, mcfg, rig, skel, action, start, end)
    _mute_arm_fk(rig, action)
    order = (("R", -1), ("L", 1)) if drive.get("mirror_hand") == "R" else (("L", 1), ("R", -1))

    reach = mcfg.get("reach")
    sh_l = skel.pose.bones["LeftUpperArm"]

    def grip_dist(t):
        stack(t); bpy.context.view_layer.update()
        return (arms["L"].matrix_world @ local["L"] - skel.matrix_world @ sh_l.head).length

    # course totale réduite pour que la poussée maximale reste à portée des bras :
    # toute la course est mise à l'échelle (et non bloquée en butée), pour un
    # mouvement régulier du début à la fin
    t_max = drive.get("travel", 1.0)
    if reach and grip_dist(t_max) > reach:
        lo_t, hi_t = 0.0, t_max
        for _ in range(16):
            m_t = (lo_t + hi_t) / 2
            if grip_dist(m_t) > reach:
                hi_t = m_t
            else:
                lo_t = m_t
        t_max = lo_t
    t_min = 0.0

    def solve(fn, target_val, lo_t, hi_t):
        """t (entre lo_t et hi_t) tel que fn(t) ≈ target_val, fn monotone."""
        f_lo = fn(lo_t)
        for _ in range(20):
            m_t = (lo_t + hi_t) / 2
            if (fn(m_t) - target_val) * (f_lo - target_val) > 0:
                lo_t, f_lo = m_t, fn(m_t)
            else:
                hi_t = m_t
        return (lo_t + hi_t) / 2
    if drive.get("start_reach"):
        # départ : poignée à bout de bras (bras tendus vers elle)
        t_min = solve(grip_dist, drive["start_reach"], 0.0, 1.0)
    if mocap and "wrist_far" in data:
        # fin du mouvement filmée : poignet au plus loin, en longueurs de bras sous
        # (ou au-dessus de) l'épaule
        sk = skel.matrix_world
        sh = sk @ skel.pose.bones["LeftUpperArm"].head
        arm_len = ((sk @ skel.pose.bones["LeftLowerArm"].head) - sh).length + \
            ((sk @ skel.pose.bones["LeftHand"].head) - (sk @ skel.pose.bones["LeftLowerArm"].head)).length
        zt = sh.z + data["wrist_far"][1] * arm_len + mcfg["mocap"].get("dz", 0.0)
        print("MOCAP fin du mouvement : poignet à", round(zt - sh.z, 3), "m de l'épaule")

        def grip_z(t):
            stack(t); bpy.context.view_layer.update()
            return (arms["L"].matrix_world @ local["L"]).z
        t_max = solve(grip_z, zt, t_min, 1.0)
    elif drive.get("end_at"):
        # fin du mouvement : poignée à la hauteur d'un repère du corps (+ décalage)
        bone, dz = drive["end_at"]
        zt = (skel.matrix_world @ skel.pose.bones[bone].head).z + dz

        def grip_z(t):
            stack(t); bpy.context.view_layer.update()
            return (arms["L"].matrix_world @ local["L"]).z
        t_max = solve(grip_z, zt, t_min, 1.0)
    print("LEVIER course", round(t_min, 2), "→", round(t_max, 2))
    # drive.end_y = [os, dy] : la barre est aussi ramenée vers le corps (axe avant/
    # arrière) pour finir devant ce repère (+ dy, m) — le câble s'incline depuis la
    # poulie. Le contrôle de la machine, d'ordinaire bloqué sur sa course, est
    # libéré et décalé en plus de sa course normale.
    pull = drive.get("end_y")
    if pull:
        ctrl_pb = arm.pose.bones[mcfg["stack"]]
        for c in ctrl_pb.constraints:
            if c.type == "LIMIT_LOCATION":
                c.mute = True
        to_local = (arm.matrix_world.to_3x3() @ ctrl_pb.bone.matrix_local.to_3x3()).inverted()
        stack(t_max); bpy.context.view_layer.update()
        nat_y = sum((arms[s].matrix_world @ local[s] for s in arms), Vector()).y / len(arms)

    def pull_bar(f):
        if not pull:
            return
        bone, dy = pull
        ty = (skel.matrix_world @ skel.pose.bones[bone].head).y + dy
        ctrl_pb.location = ctrl_pb.location + to_local @ Vector((0.0, stack_t[f] * (ty - nat_y), 0.0))
        bpy.context.view_layer.update()
    lock = drive.get("lock_hands", True)   # True : bloquée sur la poignée ; "world" : figée
    lock_rel, lock_world = {}, {}

    lean = mcfg.get("lean", 0.0)
    # mocap.lean_pull : inclinaison en arrière ajoutée au fil de la traction (degrés
    # au point le plus loin, même sens que "lean") — poitrine sortie en bas
    lean_pull = mcfg["mocap"].get("lean_pull", 0.0) if mocap else 0.0
    chest_animated = any('"chest"' in fc.data_path for fc in _fcurves(action))
    chest_base = rig.pose.bones["chest"].rotation_quaternion.copy()
    chest_q = {}
    if mocap and chest_animated:
        # rotation d'origine gardée image par image, puis piste coupée : sinon le
        # rendu réapplique l'animation par-dessus notre inclinaison
        for f in range(start, end + 1):
            sc.frame_set(f)
            chest_q[f] = rig.pose.bones["chest"].rotation_quaternion.copy()
        for fc in _fcurves(action):
            if fc.data_path == 'pose.bones["chest"].rotation_quaternion':
                fc.mute = True

    # mcfg.scapula = [abaissement, recul] (degrés au point le plus loin) : épaules
    # abaissées et omoplates serrées au fil de la traction (contrôles shoulder.L/R,
    # valeurs d'origine gardées image par image puis pistes coupées, comme le buste)
    # mcfg.shoulders_fixed : épaules immobiles (position de départ de l'animation)
    scap = mcfg.get("scapula") or ((0.0, 0.0) if mcfg.get("shoulders_fixed") else None)
    scap_e = {}
    if scap:
        for f in range(start, end + 1):
            sc.frame_set(f)
            scap_e[f] = {s: rig.pose.bones[f"shoulder.{s}"].rotation_euler.copy() for s in ("L", "R")}
        for fc in _fcurves(action):
            if fc.data_path in ('pose.bones["shoulder.L"].rotation_euler', 'pose.bones["shoulder.R"].rotation_euler'):
                fc.mute = True

    def apply_scapula(f):
        if not scap:
            return
        for s, sx in (("L", 1), ("R", -1)):
            pb = rig.pose.bones[f"shoulder.{s}"]
            pb.rotation_euler = scap_e[start if mcfg.get("shoulders_fixed") else f][s]
        bpy.context.view_layer.update()
        k = stack_t[f]
        if not any(scap):
            return
        for s, sx in (("L", 1), ("R", -1)):
            pb = rig.pose.bones[f"shoulder.{s}"]
            mw = rig.matrix_world @ pb.matrix
            h = mw.to_translation()
            # bout de l'épaule vers le bas (autour de l'axe avant/arrière), puis vers
            # l'arrière (+y : le personnage regarde vers -y) autour de la verticale
            r = Matrix.Rotation(math.radians(sx * scap[1] * k), 4, "Z") @ \
                Matrix.Rotation(math.radians(sx * scap[0] * k), 4, "Y")
            pb.matrix = rig.matrix_world.inverted() @ (Matrix.Translation(h) @ r @ Matrix.Translation(-h) @ mw)
        bpy.context.view_layer.update()

    def apply_lean(f):
        if lean or lean_pull:
            # buste incliné en arrière (degrés) depuis le milieu du dos : rotation
            # ajoutée à celle de l'animation sur le contrôle de la poitrine
            pb = rig.pose.bones["chest"]
            base = chest_q[f] if chest_q else (pb.rotation_quaternion.copy() if chest_animated else chest_base)
            pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(lean + lean_pull * stack_t[f])) @ base
            bpy.context.view_layer.update()

    # drive.bar_line = {"to": os, "offset": [x, y, z], "reach": r} : la barre va en
    # ligne droite de la poulie (drive.cable_top) vers ce repère du corps (+ décalage,
    # m, pris dans la pose de fin de mouvement) — la corde garde la même inclinaison
    # et ne fait que raccourcir. Départ : poignée à r (m) de l'épaule (bras tendus).
    line = drive.get("bar_line")
    if line:
        ctrl_pb = arm.pose.bones[mcfg["stack"]]
        for c in ctrl_pb.constraints:
            if c.type == "LIMIT_LOCATION":
                c.mute = True
        to_local = (arm.matrix_world.to_3x3() @ ctrl_pb.bone.matrix_local.to_3x3()).inverted()
        ctrl_pb.location = (0.0, 0.0, 0.0)
        bpy.context.view_layer.update()
        c0 = sum((arms[s].matrix_world @ local[s] for s in arms), Vector()) / len(arms)
        grip_l0 = arms["L"].matrix_world @ local["L"] - c0
        pulley = arm.matrix_world @ arm.pose.bones[drive["cable_top"]].head
        fe = max(stack_t, key=lambda k: stack_t[k])
        sc.frame_set(fe); apply_lean(fe); apply_scapula(fe)
        goal = skel.matrix_world @ skel.pose.bones[line["to"]].head + Vector(line.get("offset", (0, 0, 0)))
        sc.frame_set(start); apply_lean(start); apply_scapula(start)
        sh0 = skel.matrix_world @ skel.pose.bones["LeftUpperArm"].head
        s0 = solve(lambda s: (pulley + (goal - pulley) * s + grip_l0 - sh0).length, line["reach"], 0.0, 1.0)
        print("LIGNE barre : poulie", tuple(round(x, 2) for x in pulley), "→", tuple(round(x, 2) for x in goal),
              "départ à", round(s0, 2), "inclinaison", round(math.degrees((pulley - goal).angle(Vector((0, 0, 1)))), 1), "°")

    def place_line(f):
        s = s0 + stack_t[f] * (1.0 - s0)
        ctrl_pb.location = to_local @ (pulley + (goal - pulley) * s - c0)
        bpy.context.view_layer.update()

    def per_frame(f):
        f = min(max(int(f), start), end)
        apply_lean(f)
        apply_scapula(f)
        if line:
            place_line(f)
            t = stack_t[f]
        else:
            t = t_min + stack_t[f] * (t_max - t_min)
            stack(t)
            bpy.context.view_layer.update()
            pull_bar(f)
        grips = {s: arms[s].matrix_world @ local[s] for s in arms}
        axes = {s: (arms[s].matrix_world.to_3x3() @ local_ax[s]).normalized() for s in arms}
        feet_fix(f)
        if mcfg.get("debug_grips") and f in (start, (start + end) // 2):
            print("TÊTE", f, "tête y", round((skel.matrix_world @ skel.pose.bones["Head"].head).y, 2),
                  "haut poitrine y", round((skel.matrix_world @ skel.pose.bones["UpperChest"].head).y, 2))
            print("GRIPS", f, "t", round(t, 2), {s: tuple(round(x, 2) for x in g) for s, g in grips.items()},
                  "| repères z : Chest", round((skel.matrix_world @ skel.pose.bones["Chest"].head).z, 2),
                  "UpperChest", round((skel.matrix_world @ skel.pose.bones["UpperChest"].head).z, 2),
                  "épaule", round((skel.matrix_world @ skel.pose.bones["LeftUpperArm"].head).z, 2))
        # main bloquée sur la poignée : orientation calculée au début du mouvement dans
        # le repère du levier, puis seulement entraînée par le levier (le poignet ne
        # reproduit pas les rotations de l'animation d'origine)
        fixed = None
        if lock:
            if not lock_rel:
                sc_f = sc.frame_current
                if line:
                    place_line(start)
                else:
                    stack(t_min); bpy.context.view_layer.update()
                g0 = {s: arms[s].matrix_world @ local[s] for s in arms}
                a0 = {s: (arms[s].matrix_world.to_3x3() @ local_ax[s]).normalized() for s in arms}
                done = _grip_hands(sc, rig, skel, drive, order, g0, hand_rot[start], pack_axis[start], a0,
                                   elbow_of(start, g0))
                for s in arms:
                    lock_rel[s] = arms[s].matrix_world.to_3x3().normalized().inverted() @ done[s]
                    lock_world[s] = done[s].copy()
                if line:
                    place_line(f)
                else:
                    stack(t); bpy.context.view_layer.update()
            if lock == "world":
                # orientation figée dans la scène : le poignet ne tourne pas du tout,
                # même si la poignée s'incline un peu avec le levier
                fixed = {s: lock_world[s] for s in arms}
            else:
                fixed = {s: arms[s].matrix_world.to_3x3().normalized() @ lock_rel[s] for s in arms}
        _grip_hands(sc, rig, skel, drive, order, grips, hand_rot[f], pack_axis[f], axes,
                    elbow_of(f, grips), fixed)
        if mcfg.get("debug_elbows") and f in mcfg.get("debug_frames", (1, 5, 9, 13, 17, 23, 46, 70, 80)):
            bpy.context.view_layer.update()
            sk = skel.matrix_world
            e = sk @ skel.pose.bones["LeftLowerArm"].head
            sh = sk @ skel.pose.bones["LeftUpperArm"].head
            w = sk @ skel.pose.bones["LeftHand"].head
            hips = sk @ skel.pose.bones["Hips"].head
            print("COUDES", f, "coude-épaule", tuple(round(x, 3) for x in e - sh), "main-épaule",
                  tuple(round(x, 3) for x in w - sh), "épaule x", round(sh.x - hips.x, 3), "épaule z", round(sh.z, 3), "épaule-hanches y", round(sh.y - hips.y, 3),
                  "avant-bras/verticale", round(math.degrees((w - e).angle(Vector((0, 0, 1)))), 1), "°")
            if drive.get("cable_top"):
                g = sum(grips.values(), Vector()) / len(grips)
                cd = arm.matrix_world @ arm.pose.bones[drive["cable_top"]].head - g
                fa = w - e
                print("CABLE", f, "câble/verticale", round(math.degrees(cd.angle(Vector((0, 0, 1)))), 1),
                      "avant-bras/câble (profil)", round(math.degrees(Vector((0, fa.y, fa.z)).angle(Vector((0, cd.y, cd.z)))), 1),
                      "coude-dos y", round(e.y - max((sk @ skel.pose.bones[b].head).y for b in ("Chest", "UpperChest")), 3),
                      "coude-épaule y", round(e.y - sh.y, 3))
                shr = sk @ skel.pose.bones["RightUpperArm"].head
                lat = (sh - shr).normalized()
                tup = sk @ skel.pose.bones["UpperChest"].head - sk @ skel.pose.bones["Hips"].head
                tup = (tup - lat * tup.dot(lat)).normalized()
                tfw = lat.cross(tup)
                if tfw.y > 0:
                    tfw = -tfw
                print("BUSTE", f, "inclinaison", round(math.degrees(tup.angle(Vector((0, 0, 1)))), 1),
                      "coude devant l'épaule (repère du buste)", round((e - sh).dot(tfw), 3),
                      "main devant", round((w - sh).dot(tfw), 3))
        if vbar:
            # poignées neutres du pack au creux des poings (axe de la poignée), sangles
            # tendues de chaque poignée au point d'accroche du câble (barre masquée)
            bpy.context.view_layer.update()
            top = arms["L"].matrix_world @ vb_attach
            if mcfg.get("debug_grips") and f in (start, end // 4, end // 2):
                for s_ in ("L", "R"):
                    a_, b_ = _hand_axes(skel, s_)
                    _, pt_ = _hand_pts(skel, s_)
                    cu = (pt_("Middle2") + pt_("Middle3")) / 2 - _palm(skel, s_)
                    pn = (cu - a_ * cu.dot(a_) - b_ * cu.dot(b_)).normalized()
                    print("PAUME", f, s_, "vers", tuple(round(x, 2) for x in pn), "doigts", tuple(round(x, 2) for x in b_), "index→annulaire", tuple(round(x, 2) for x in a_))
            if mcfg.get("debug_grips") and f in (start, end // 2):
                print("VBAR", f, {s: (tuple(round(x, 3) for x in grips[s]), tuple(round(x, 3) for x in _fist_hole(skel, s, 0.03, drive.get("hole"))),
                                      tuple(round(x, 3) for x in skel.matrix_world @ skel.pose.bones[("Left" if s == "L" else "Right") + "Hand"].head)) for s in arms})
            for s in arms:
                h, y = vb_objs[s]
                c = _fist_hole(skel, s, drive.get("bar_depth", 0.03), drive.get("hole"))
                ax = axes[s]
                xa = ax; za = Vector((0, 0, 1)) - ax * ax.z; za.normalize(); ya = za.cross(xa)
                h.matrix_world = Matrix.Translation(c) @ Matrix((xa, ya, za)).transposed().to_4x4() @ vb_hscale[s]
                # sangle accrochée au bout de la poignée qui dépasse du poing (côté vbar.end)
                tip = Vector(vbar.get("end", (0, -1, 0)))
                c = c + (xa if xa.dot(tip) > 0 else -xa) * (vb_hlen[s] / 2)
                d = top - c
                if mcfg.get("debug_grips") and f == start:
                    print("SANGLE", s, "bout poignée", tuple(round(x, 3) for x in c), "accroche", tuple(round(x, 3) for x in top), "longueur", round(d.length, 3))
                zz = d.normalized(); xx = Vector((1, 0, 0)) - zz * zz.x; xx.normalize(); yy = zz.cross(xx)
                y.matrix_world = Matrix.Translation(c) @ Matrix((xx, yy, zz)).transposed().to_4x4() @ Matrix.Diagonal((vb_yscale[s].x, vb_yscale[s].y, d.length, 1))

    vbar = drive.get("vbar")
    if vbar:
        stack(0.0); bpy.context.view_layer.update()   # même position de levier que pour les prises
        vb_attach = arms["L"].matrix_world.inverted() @ (place @ Vector(vbar["attach"]))
        vb_objs, vb_hscale, vb_yscale, vb_hlen = {}, {}, {}, {}
        for s, (hn, yn) in vbar["objects"].items():
            h = sc.objects[f"{action.name} · {hn}"]; y = sc.objects[f"{action.name} · {yn}"]
            for o in (h, y):
                if o.animation_data:
                    o.animation_data.action = None    # sinon le rendu réapplique l'animation
                o.hide_render = o.hide_viewport = False
            vb_objs[s] = (h, y)
            vb_hscale[s] = Matrix.Diagonal(h.matrix_world.to_scale().to_4d())
            bb = [Vector(c) for c in h.bound_box]
            vb_hlen[s] = (max(c.x for c in bb) - min(c.x for c in bb)) * h.matrix_world.to_scale().x
            vb_yscale[s] = y.matrix_world.to_scale()
        for n in vbar.get("hide", []):
            sc.objects[n].hide_render = True       # la barre droite de la machine
    recolor(col)
    return per_frame


def _fly_mode(sc, mcfg, col, arm, action, rig, skel):
    """Mode « bras tournants » (pec deck…) : deux bras de machine tournant autour
    d'axes verticaux (drive.bones = {"L": os, "R": os}) ; à chaque image chaque bras
    tourne pour que sa poignée (drive.grip = {"L": [x, y, z]} dans le repère
    d'origine, symétrique pour R) suive la direction de la main de l'animation
    d'origine autour de son axe ; les mains saisissent la poignée."""
    drive = mcfg["drive"]
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    place = _seat_place(sc, mcfg, col, arm, skel, action)
    pbs = {s: arm.pose.bones[b] for s, b in drive["bones"].items()}
    for pb in pbs.values():
        for c in pb.constraints:
            if c.type == "ACTION":
                c.mute = True
    gx, gy, gz = drive["grip"]
    cx = mcfg["seat"][0]
    grip0 = {"L": place @ Vector((cx + gx, gy, gz)), "R": place @ Vector((cx - gx, gy, gz))}
    pivot = {s: arm.matrix_world @ pb.bone.head_local for s, pb in pbs.items()}
    rest = {s: arm.matrix_world @ pb.bone.matrix_local for s, pb in pbs.items()}
    ang0 = {s: math.atan2(grip0[s].y - pivot[s].y, grip0[s].x - pivot[s].x) for s in pbs}
    # trajectoire des mains et orientation des poings dans l'animation d'origine
    hand_pts, hand_rot, pack_axis = {}, {}, {}
    pack_handles = {s: sc.objects.get(f"{action.name} · {n}") for s, n in drive.get("pack_handles", {}).items()}

    def long_axis(o):
        """Axe le plus long de la boîte d'un objet, dans la scène."""
        bb = [Vector(c) for c in o.bound_box]
        size = [max(c[i] for c in bb) - min(c[i] for c in bb) for i in range(3)]
        i = size.index(max(size))
        return (o.matrix_world.to_3x3() @ Vector([1.0 if j == i else 0.0 for j in range(3)])).normalized()
    for f in range(start, end + 1):
        sc.frame_set(f)
        hand_pts[f] = {s: skel.matrix_world @ skel.pose.bones[("Left" if s == "L" else "Right") + "Hand"].head for s in pbs}
        hand_rot[f] = {s: (rig.matrix_world @ rig.pose.bones[f"hand_fk.{s}"].matrix).to_quaternion() for s in pbs}
        pack_axis[f] = {s: long_axis(o) for s, o in pack_handles.items() if o}
    gax = Vector(drive.get("grip_axis", (0, 0, 1))).normalized()
    grip_axis0 = {"L": gax.copy(), "R": Vector((-gax.x, gax.y, gax.z))}
    _steady_axes(pack_axis, start, grip_axis0)
    _mute_arm_fk(rig, action)
    inv_arm = arm.matrix_world.inverted()
    eo, ey, ez = mcfg.get("elbow", (0.35, 0.3, -0.2))
    # avancée du mouvement (pile de poids) : angle de la main gauche autour de son axe
    hang = _unwrap({f: math.atan2(hand_pts[f]["L"].y - pivot["L"].y, hand_pts[f]["L"].x - pivot["L"].x) for f in hand_pts})
    stack = _stack_driver(arm, mcfg)
    stack_t = _stack_progress(hang, start, end)
    bar_base = {}

    def per_frame(f):
        f = min(max(int(f), start), end)
        stack(stack_t[f])
        inv = rig.matrix_world.inverted()
        mirror_of = drive.get("mirror_hand")          # ex. "R" : main gauche = miroir de la droite
        order = (("R", -1), ("L", 1)) if mirror_of == "R" else (("L", 1), ("R", -1))
        done_rot = {}
        for s, sx in order:
            h = hand_pts[f][s]
            d = math.atan2(h.y - pivot[s].y, h.x - pivot[s].x) - ang0[s]

            def rot(a):
                return Matrix.Translation(pivot[s]) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation(-pivot[s])
            # portée maximale épaule → poignée (bras légèrement fléchi) : si la poignée
            # sortirait de la portée, le bras de la machine se referme moins
            reach = mcfg.get("reach")
            if reach:
                sh0 = skel.matrix_world @ skel.pose.bones[("Left" if s == "L" else "Right") + "UpperArm"].head
                if (rot(d) @ grip0[s] - sh0).length > reach:
                    lo_a, hi_a = 0.0, d   # rotation 0 (bras ouverts) supposée atteignable
                    for _ in range(20):
                        m_a = (lo_a + hi_a) / 2
                        if (rot(m_a) @ grip0[s] - sh0).length > reach:
                            hi_a = m_a
                        else:
                            lo_a = m_a
                    d = lo_a
            r = rot(d)
            pbs[s].matrix = inv_arm @ r @ rest[s]
            grip = r @ grip0[s]
            if drive.get("bar_grip"):
                # poing autour de la poignée (pouce en haut, jointures dans son axe),
                # orientation calculée une fois puis entraînée par le bras de la machine
                r3 = r.to_3x3()
                axis = {s: (r3 @ grip_axis0[s]).normalized()}
                if s not in bar_base:
                    done = _grip_hands(sc, rig, skel, drive, ((s, sx),), {s: grip}, hand_rot[f], {}, axis, (eo, ey, ez))
                    bar_base[s] = r3.inverted() @ done[s]
                else:
                    _grip_hands(sc, rig, skel, drive, ((s, sx),), {s: grip}, None, {}, axis, (eo, ey, ez),
                                fixed={s: r3 @ bar_base[s]})
                continue
            hb = rig.pose.bones[f"hand_ik.{s}"]
            # poing de l'animation, tourné autour de la verticale pour faire face à la
            # nouvelle poignée (direction épaule → main avant / après)
            if mirror_of and s != mirror_of and mirror_of in done_rot:
                sym = Matrix.Diagonal((-1, 1, 1))
                hrot = (sym @ done_rot[mirror_of] @ sym).to_4x4()
            elif s in pack_axis[f]:
                # poing : rotation qui amène l'axe de la poignée du pack sur l'axe de la
                # nouvelle poignée, appliquée à l'orientation de la main de l'animation
                new_ax = (r.to_3x3() @ grip_axis0[s]).normalized()
                old_ax = pack_axis[f][s]   # sens rendu continu par _steady_axes
                q = old_ax.rotation_difference(new_ax)
                hrot = (q.to_matrix() @ hand_rot[f][s].to_matrix()).to_4x4()
            else:
                sh = skel.matrix_world @ skel.pose.bones[("Left" if s == "L" else "Right") + "UpperArm"].head
                yaw = (math.atan2(grip.y - sh.y, grip.x - sh.x) - math.atan2(h.y - sh.y, h.x - sh.x))
                hrot = Matrix.Rotation(yaw, 4, "Z") @ hand_rot[f][s].to_matrix().to_4x4()
            done_rot[s] = hrot.to_3x3()
            hb.matrix = inv @ (Matrix.Translation(grip) @ hrot)
            rig.pose.bones[f"upper_arm_ik_target.{s}"].matrix = Matrix.Translation(
                inv @ (grip + Vector((sx * eo, ey, ez))))
            hand, mid = ("LeftHand", "LeftMiddle1") if s == "L" else ("RightHand", "RightMiddle1")
            target = grip.copy()
            for _ in range(2):  # la paume, pas le poignet, sur la poignée
                bpy.context.view_layer.update()
                palm = (skel.matrix_world @ skel.pose.bones[hand].head + skel.matrix_world @ skel.pose.bones[mid].head) / 2
                target += grip - palm
                hb.matrix = inv @ (Matrix.Translation(target) @ hrot)

    recolor(col)
    print("FLY axes", {s: tuple(round(x, 2) for x in p) for s, p in pivot.items()},
          "poignées", {s: tuple(round(x, 2) for x in g) for s, g in grip0.items()})
    return per_frame


def _pivot_mode(sc, mcfg, col, arm, action, rig, skel):
    """Mode « bras pivotant » (leg extension, leg curl…) : l'axe de rotation de la
    machine (os drive.bone) est placé sur le genou du personnage ; à chaque image,
    le bras tourne d'autant que le tibia de l'animation d'origine, rouleau posé
    contre la jambe (drive.ahead : avance angulaire du rouleau, en degrés).
    Pièces réglables (dossier…) : "adjust" = {objet: [dx, dy, dz]} dans le repère
    d'origine de la machine."""
    drive = mcfg["drive"]
    pb = arm.pose.bones[drive["bone"]]
    for c in pb.constraints:
        if c.type == "ACTION":
            c.mute = True
    # pièces mobiles pilotées par le même contrôle (poids, câbles…) : laissées au repos
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    side = mcfg.get("knee_side", "Left")

    def knee_ankle(f):
        sc.frame_set(f)
        k = skel.matrix_world @ skel.pose.bones[f"{side}LowerLeg"].head
        a = skel.matrix_world @ skel.pose.bones[f"{side}Foot"].head
        return k, a

    k0, _ = knee_ankle(start)
    tilt = mcfg.get("body", {}).get("knee_tilt", 0.0)
    if tilt:
        # corps basculé autour de l'axe des genoux (négatif : bassin vers le bas, buste en arrière),
        # pour poser les fesses sur une assise plus basse que l'axe de la machine
        knee_axis = Vector((0.0, k0.y, k0.z))
        rig.matrix_world = (Matrix.Translation(knee_axis) @ Matrix.Rotation(math.radians(tilt), 4, "X")
                            @ Matrix.Translation(-knee_axis)) @ rig.matrix_world
        bpy.context.view_layer.update()
        k0, _ = knee_ankle(start)
    # repères d'origine de la machine : axe (tête de l'os), plan médian (centre de la pièce mobile)
    bpy.context.view_layer.update()
    pivot_m = arm.matrix_world @ pb.bone.head_local
    part = sc.objects[drive["part"]]
    centre_x = _centre(part).x
    for name, (dx, dy, dz) in mcfg.get("adjust", {}).items():
        o = sc.objects[name]; o.location = o.location + Vector((dx, dy, dz))
    ref = Vector((centre_x, pivot_m.y, pivot_m.z))
    target = Vector((0.0, k0.y, k0.z)) + Vector(mcfg.get("nudge", (0, 0, 0)))
    rot = Matrix.Rotation(math.radians(mcfg.get("rot_z", 0)), 4, "Z")
    place = Matrix.Translation(target) @ rot @ Matrix.Translation(-ref)
    root = bpy.data.objects.new("machine_root", None)
    sc.collection.objects.link(root)
    for o in [arm] + [o for o in col.all_objects if o.parent is None and o is not arm]:
        o.parent = root
    root.matrix_world = place
    bpy.context.view_layer.update()

    pivot_w = arm.matrix_world @ pb.bone.head_local
    rest_w = arm.matrix_world @ pb.bone.matrix_local
    if drive.get("raise"):
        # rouleau remonté le long du bras, vers l'axe (réglage de longueur de la machine)
        to_axis = pivot_w - _centre(part); to_axis.x = 0; to_axis.normalize()
        part.matrix_world = Matrix.Translation(to_axis * drive["raise"]) @ part.matrix_world
        bpy.context.view_layer.update()
    pad_dir0 = (_centre(part) - pivot_w); pad_dir0.x = 0
    ang_pad0 = math.atan2(pad_dir0.z, pad_dir0.y)
    ahead = math.radians(drive.get("ahead", 0.0))
    inv_arm = arm.matrix_world.inverted()

    shin = {}
    for f in range(start, end + 1):
        k, a = knee_ankle(f)
        v = a - k; v.x = 0
        shin[f] = math.atan2(v.z, v.y)
    shin = _unwrap(shin)

    # avance du rouleau variable : "ahead" au début du mouvement, "ahead_end" à la
    # flexion maximale (la forme de la jambe change en se pliant)
    s_lo, s_hi = shin[start], max(shin.values(), key=lambda v: abs(v - shin[start]))
    ahead_end = math.radians(drive.get("ahead_end", drive.get("ahead", 0.0)))

    stack = _stack_driver(arm, mcfg)
    stack_t = _stack_progress(shin, start, end)

    def per_frame(f):
        f = min(max(int(f), start), end)
        t = (shin[f] - s_lo) / (s_hi - s_lo) if s_hi != s_lo else 0.0
        stack(stack_t[f])
        d = shin[f] + ahead + (ahead_end - ahead) * t - ang_pad0
        r = Matrix.Translation(pivot_w) @ Matrix.Rotation(d, 4, "X") @ Matrix.Translation(-pivot_w)
        pb.matrix = inv_arm @ r @ rest_w

    recolor(col)
    if mcfg.get("debug_gaps"):
        # écarts corps ↔ assise (vertical) et corps ↔ dossier (horizontal), bande |x| < 0,15 m
        from mathutils.bvhtree import BVHTree
        per_frame(start); bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        bev = sc.objects["Basemesh"].evaluated_get(dg)
        bp = [bev.matrix_world @ v.co for v in bev.data.vertices]
        bp = [p for p in bp if abs(p.x) < 0.15]
        trees = [BVHTree.FromObject(o, dg) for o in col.all_objects if o.type == "MESH" and not o.hide_render]
        mats = [o.matrix_world.copy() for o in col.all_objects if o.type == "MESH" and not o.hide_render]

        def ray(origin, direction):
            best = None
            for t, m in zip(trees, mats):
                inv = m.inverted()
                h = t.ray_cast(inv @ origin, (inv.to_3x3() @ direction).normalized())
                if h[0] is not None:
                    d = (m @ h[0] - origin).length
                    best = d if best is None else min(best, d)
            return best
        under = [p for p in bp if -0.25 < p.y < 0.25 and p.z < 0.7]
        low = min(under, key=lambda p: p.z)
        print("ÉCART assise", round((ray(low, Vector((0, 0, -1))) or -1) * 100, 1), "cm sous", tuple(round(x, 2) for x in low))
        back = [p for p in bp if 0.75 < p.z < 1.0]
        rear = max(back, key=lambda p: p.y)
        print("ÉCART dossier", round((ray(rear, Vector((0, 1, 0))) or -1) * 100, 1), "cm derrière", tuple(round(x, 2) for x in rear))
    print("PIVOT", "axe", tuple(round(x, 2) for x in pivot_w), "genou", tuple(round(x, 2) for x in k0),
          "tibia de", round(math.degrees(min(shin.values())), 0), "à", round(math.degrees(max(shin.values())), 0), "°")
    return per_frame


def _follow_body(sc, mcfg, action, rig, skel, rail_w, slide, start, end):
    """Mode « le corps suit le rail » (hack squat…) : pieds fixes sur la plateforme,
    corps porté par le chariot. À chaque image, le chariot descend le long du rail
    d'autant qu'il faut pour garder la distance bassin ↔ cheville de l'animation
    d'origine (donc la même flexion des genoux)."""
    drive = mcfg["drive"]
    feet = mcfg["feet"]
    # pose de départ (personnage déjà calé par body.hips_to / torso_angle)
    m0 = rig.matrix_world.copy()
    hip_pts, dist = {}, {}
    hand_rot = {}  # orientation des mains dans l'animation d'origine (poing fermé sur une poignée)
    for f in range(start, end + 1):
        sc.frame_set(f)
        hand_rot[f] = {s: (rig.matrix_world @ rig.pose.bones[f"hand_fk.{s}"].matrix).to_quaternion() for s in ("L", "R")}
        hp = skel.matrix_world @ skel.pose.bones["Hips"].head
        hj = skel.matrix_world @ skel.pose.bones["LeftUpperLeg"].head
        an = skel.matrix_world @ skel.pose.bones["LeftFoot"].head
        hip_pts[f] = hp
        dist[f] = (Vector((0, hj.y, hj.z)) - Vector((0, an.y, an.z))).length
    # drive.depth > 1 : descente plus profonde que l'animation d'origine (le
    # raccourcissement bassin ↔ cheville est multiplié par ce facteur)
    k = drive.get("depth", 1.0)
    if k != 1.0:
        d_top = dist[start]
        dist = {f: d_top - k * (d_top - v) for f, v in dist.items()}
    sc.frame_set(start)
    hj0 = skel.matrix_world @ skel.pose.bones["LeftUpperLeg"].head
    hj0 = Vector((0, hj0.y, hj0.z))
    if "plate" in feet:
        # plateforme mesurée : plus grande face de la pièce tournée vers le bassin
        o = sc.objects[feet["plate"]]
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mw = ev.matrix_world; nm = mw.to_3x3().inverted().transposed()
        best = None
        for poly in ev.data.polygons:
            c = mw @ poly.center; n = (nm @ poly.normal).normalized()
            if n.dot((hj0 - c).normalized()) > 0.3 and abs(n.x) < 0.3:
                if best is None or poly.area > best[0]:
                    best = (poly.area, c, n)
        _, centre, normal = best
        feet = dict(feet, normal=tuple(normal))
        v = Vector((0, -1, 0))
        toes_dir = (v - normal * v.dot(normal)).normalized()
        a = centre + normal * feet.get("lift", 0.075) - toes_dir * feet.get("back", 0.03)
        feet["ankle"] = (a.y, a.z)
        print("PLATEFORME centre", tuple(round(x, 2) for x in centre), "normale", tuple(round(x, 2) for x in normal),
              "cheville", tuple(round(x, 2) for x in a))
    ankle = Vector((0, feet["ankle"][0], feet["ankle"][1]))

    def along(f):
        """Position du chariot (m le long du rail) qui donne la bonne distance."""
        D = hj0 - ankle
        b = D.dot(rail_w); c = D.length_squared - dist[f] ** 2
        return -b - math.sqrt(max(b * b - c, 0.0))  # côté haut du rail (loin des pieds)

    d_at = {f: along(f) for f in hip_pts}

    # jambes et bras en mode cible, détachés du tronc
    for side in ("L", "R"):
        for fc in _fcurves(action):
            if any(f'"{b}.{side}"' in fc.data_path for b in ("thigh_parent", "thigh_fk", "shin_fk", "foot_fk")):
                fc.mute = True
        rig.pose.bones[f"thigh_parent.{side}"]["IK_FK"] = 0.0
        rig.pose.bones[f"thigh_parent.{side}"]["pole_vector"] = True
        for mch in (f"MCH-foot_ik.parent.{side}", f"MCH-thigh_ik_target.parent.{side}"):
            for c in rig.pose.bones[mch].constraints:
                c.mute = True
    hands = mcfg.get("hands")
    if hands:
        for side in ("L", "R"):
            for fc in _fcurves(action):
                if any(f'"{b}.{side}"' in fc.data_path for b in ("upper_arm_parent", "upper_arm_fk", "forearm_fk", "hand_fk")):
                    fc.mute = True
            rig.pose.bones[f"upper_arm_parent.{side}"]["IK_FK"] = 0.0
            for mch in (f"MCH-hand_ik.parent.{side}", f"MCH-upper_arm_ik_target.parent.{side}"):
                if mch in rig.pose.bones:
                    for c in rig.pose.bones[mch].constraints:
                        c.mute = True

    # semelles à plat sur la plateforme (plan de normale "normal", orteils vers -Y)
    n = Vector(feet.get("normal", (0, 0, 1))).normalized()
    v = Vector((0, -1, 0))
    toes = (v - n * v.dot(n)).normalized()   # direction « vers l'avant » projetée sur la plateforme
    x1 = toes.cross(-n)
    target_basis = Matrix((x1, toes, -n)).transposed()
    rest_basis = Matrix((Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((0, 0, -1)))).transposed()
    foot_rot = (target_basis @ rest_basis.inverted()).to_4x4()
    away = Vector((0, -rail_w.z, rail_w.y))  # perpendiculaire au rail, côté opposé au dossier
    if away.z < 0:
        away = -away

    # poignées : "grip": {"part": objet, "min_x": m} → centre des sommets de la pièce
    # qui dépassent sur le côté (|x| > min_x), mesuré sur le maillage, chariot à d = 0
    grip0 = {}
    if hands and isinstance(hands.get("grip"), dict):
        slide(0.0); bpy.context.view_layer.update()
        g = hands["grip"]
        for side, sx in (("L", 1), ("R", -1)):
            # une pièce par côté ("part_L"/"part_R"), ou une seule pièce ("part")
            o = sc.objects[g.get(f"part_{side}", g.get("part"))]
            ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
            pts = [ev.matrix_world @ v.co for v in ev.data.vertices]
            if "top" in g:   # extrémité haute de la pièce (bout d'une barre)
                ztop = max(p.z for p in pts)
                pts = [p for p in pts if p.z > ztop - g["top"]]
            else:            # partie qui dépasse sur le côté
                pts = [p for p in pts if p.x * sx > g["min_x"]]
            # on saisit la barre un peu vers l'intérieur, pas tout au bout
            g_pt = sum(pts, Vector()) / len(pts)
            g_pt.x -= sx * g.get("inset", 0.0)
            grip0[side] = g_pt
            print("POIGNÉE", side, tuple(round(x, 2) for x in grip0[side]), len(pts), "sommets")
    elif hands:
        gx, gy, gz = hands["grip"]
        grip0 = {"L": Vector((gx, gy, gz)), "R": Vector((-gx, gy, gz))}

    held = {}

    def per_frame(f):
        f = min(max(int(f), start), end)
        d = d_at[f]               # position du bassin le long du rail (m, positif en descendant)
        slide(d)
        # tout le corps suit le chariot : on remplace la descente du bassin du pack
        # par le glissement le long du rail
        shift = rail_w * d - (hip_pts[f] - hip_pts[start])
        rig.matrix_world = Matrix.Translation(shift) @ m0
        bpy.context.view_layer.update()
        inv = rig.matrix_world.inverted()
        hj = hj0 + rail_w * d
        for side, sx in (("L", 1), ("R", -1)):
            pb = rig.pose.bones[f"foot_ik.{side}"]
            rest = pb.bone.matrix_local.to_quaternion().to_matrix().to_4x4()
            pos = ankle + Vector((sx * feet.get("side", 0.16), 0, 0))
            pb.matrix = inv @ (Matrix.Translation(pos) @ foot_rot @ rest)  # orientation voulue dans la scène
            knee = (hj + ankle) / 2 + away * 0.8 + Vector((sx * 0.25, 0, 0))
            rig.pose.bones[f"thigh_ik_target.{side}"].matrix = Matrix.Translation(inv @ knee)
            if hands:
                grip = grip0[side] + rail_w * d   # la poignée suit le chariot
                if "axis" in hands:
                    # vraie poignée : poing refermé autour de son axe, orientation gardée
                    mir = Vector((sx, 1, 1))
                    rig.pose.bones[f"upper_arm_parent.{side}"]["pole_vector"] = True
                    g_ = _grip_hands(sc, rig, skel, {"bar_grip": tuple(Vector(hands["fingers"]) * mir), "hole": "fingers",
                                                     "bar_down": "knuckles" not in hands,
                                                     "knuckles": hands.get("knuckles")},
                                     ((side, sx),), {side: grip}, hand_rot[start], {}, {side: Vector(hands["axis"]) * mir},
                                     hands.get("elbow", (0.2, -0.3, -0.4)),
                                     fixed={side: held[side]} if side in held else None)
                    held.setdefault(side, g_[side])
                    continue
                hb = rig.pose.bones[f"hand_ik.{side}"]
                # orientation : celle de l'animation d'origine (scène), ramenée dans le squelette
                hrot = hand_rot[f][side].to_matrix().to_4x4()
                hb.matrix = inv @ (Matrix.Translation(grip) @ hrot)
                hrest = None
                if "elbow" in hands or "elbow_up" in hands:
                    rig.pose.bones[f"upper_arm_parent.{side}"]["pole_vector"] = True
                    if "elbow_up" in hands:
                        # coude décollé du dossier (au-dessus des rails latéraux) et vers l'extérieur
                        # elbow_down : coude vers le bas du rail (vers les pieds)
                        pole = (grip + away * hands["elbow_up"] + rail_w * hands.get("elbow_down", 0.0)
                                + Vector((sx * hands.get("elbow_out", 0.3), 0, 0)))
                    else:
                        ex, edy, edz = hands["elbow"]
                        pole = grip + Vector((sx * ex, edy, edz))
                    rig.pose.bones[f"upper_arm_ik_target.{side}"].matrix = Matrix.Translation(inv @ pole)
                # la cible IK est le poignet : on la décale pour que la PAUME (entre le
                # poignet et la base du majeur) tombe sur la barre (2 passes)
                hand, mid = ("LeftHand", "LeftMiddle1") if side == "L" else ("RightHand", "RightMiddle1")
                target = grip.copy()
                for _ in range(2):
                    bpy.context.view_layer.update()
                    palm = (skel.matrix_world @ skel.pose.bones[hand].head
                            + skel.matrix_world @ skel.pose.bones[mid].head) / 2
                    target += grip - palm
                    hb.matrix = inv @ (Matrix.Translation(target) @ hrot)

    if mcfg.get("debug_shoulders"):
        # écart (le long du rail) entre le haut des épaules et le dessous des épaulières
        per_frame(start); bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        up = -rail_w
        bev = sc.objects["Basemesh"].evaluated_get(dg)
        bp = [bev.matrix_world @ v.co for v in bev.data.vertices]
        sh = [p for p in bp if 0.08 < abs(p.x) < 0.25]
        top = max(sh, key=lambda p: p.dot(up))
        pev = sc.objects[mcfg["debug_shoulders"]].evaluated_get(dg)
        pp = [pev.matrix_world @ v.co for v in pev.data.vertices]
        a0 = top.dot(away)
        pad = [p for p in pp if 0.05 < abs(p.x) < 0.3 and abs(p.dot(away) - a0) < 0.06 and p.dot(up) > top.dot(up) - 0.1]
        low = min(pad, key=lambda p: p.dot(up)) if pad else None
        # profil de la pièce au-dessus des épaules : par tranche de 2 cm le long du rail,
        # étendue « hors du dossier » (away) des sommets, pour repérer les épaulières
        prof = {}
        for p in pp:
            if 0.05 < abs(p.x) < 0.3 and p.dot(up) > top.dot(up) - 0.15:
                k = round((p.dot(up) - top.dot(up)) * 50) / 50
                lo_, hi_ = prof.get(k, (9, -9)); a = p.dot(away) - a0
                prof[k] = (min(lo_, a), max(hi_, a))
        for k in sorted(prof):
            print("PROFIL rail", f"{k * 100:+.0f} cm", "hors dossier", f"{prof[k][0] * 100:+.0f} → {prof[k][1] * 100:+.0f} cm")
        print("ÉPAULES haut", tuple(round(x, 2) for x in top),
              "épaulière", tuple(round(x, 2) for x in low) if low else None,
              "écart", round((low.dot(up) - top.dot(up)) * 100, 1) if low else None, "cm")
    print("SUIT", "chariot de", round(min(d_at.values()), 2), "à", round(max(d_at.values()), 2), "m le long du rail ; distances bassin-cheville",
          round(min(dist.values()), 2), "→", round(max(dist.values()), 2), "m")
    return per_frame


def _fit_body(sc, skel, action, pads, body):
    """Calage automatique du corps sur la sellerie (body.fit = objets de la sellerie).

    Profil en coupe (plan Y-Z, sur la largeur du dossier, |x| < 0,18 m) : dessus de la sellerie et
    dessous du corps, par tranches de 1 cm. Pour chaque inclinaison et recul
    candidats (transformation rigide autour du bassin), on descend le corps
    jusqu'à toucher la sellerie (+ marge), et on garde la pose où l'écart moyen
    corps ↔ sellerie est le plus petit : le corps épouse l'assise et le dossier.
    """
    import numpy as np
    sc.frame_set(int(action.frame_range[0]))
    dg = bpy.context.evaluated_depsgraph_get()

    def verts(o):
        ev = o.evaluated_get(dg)
        n = len(ev.data.vertices)
        co = np.empty(n * 3, np.float32); ev.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        m = np.array(ev.matrix_world)
        return co @ m[:3, :3].T + m[:3, 3]

    # dessus de la sellerie : rayon vertical tous les centimètres (la sellerie a
    # peu de sommets, on ne peut pas se contenter de les relever)
    from mathutils.bvhtree import BVHTree
    trees = [BVHTree.FromObject(o, dg) for o in pads]
    mats = [o.matrix_world.copy() for o in pads]
    lo_y = min((m @ Vector(c)).y for o, m in zip(pads, mats) for c in o.bound_box)
    hi_y = max((m @ Vector(c)).y for o, m in zip(pads, mats) for c in o.bound_box)
    pad_top = {}
    for b in range(int(lo_y * 100), int(hi_y * 100) + 1):
        for tree, m in zip(trees, mats):
            inv = m.inverted()
            d_ = (inv.to_3x3() @ Vector((0, 0, -1))).normalized()
            for x in (-0.15, -0.075, 0.0, 0.075, 0.15):  # toute la largeur du dossier
                hit = tree.ray_cast(inv @ Vector((x, b / 100, 5.0)), d_)
                if hit[0] is not None:
                    pad_top[b] = max(pad_top.get(b, -9.0), (m @ hit[0]).z)
    # seulement le rembourrage, pas le pied métallique au ras du sol
    pad_top = {b: z for b, z in pad_top.items() if z > body.get("min_pad_z", 0.15)}
    body_pts = verts(sc.objects["Basemesh"])
    body_pts = body_pts[np.abs(body_pts[:, 0]) < 0.18]  # omoplates et fesses comprises
    hips = np.array(skel.matrix_world @ skel.pose.bones["Hips"].head)
    rel = body_pts - hips
    keys = np.array(sorted(pad_top)); tops = np.array([pad_top[k] for k in keys])
    clear = body.get("clearance", 0.01)
    best = None
    for rot in np.arange(*body.get("rot_range", (-35, 10, 1.0))):
        a = math.radians(rot); c, s = math.cos(a), math.sin(a)
        y = rel[:, 1] * c - rel[:, 2] * s; z = rel[:, 1] * s + rel[:, 2] * c
        for dy in np.arange(*body.get("dy_range", (-0.3, 0.8, 0.02))):
            yy = np.round((y + hips[1] + dy) * 100).astype(int)
            idx = np.searchsorted(keys, yy)
            ok = (idx < len(keys)) & (keys[np.minimum(idx, len(keys) - 1)] == yy)
            if ok.sum() < 50:
                continue
            under = {}
            for b, zz in zip(yy[ok], z[ok]):
                if zz < under.get(b, 9.0):
                    under[b] = zz
            bb = np.array(list(under)); zb = np.array(list(under.values())) + hips[2]
            gap = zb - tops[np.searchsorted(keys, bb)]
            if len(bb) < 35:          # le corps doit couvrir au moins 35 cm de sellerie
                continue
            dz = clear - gap.min()
            score = (gap + dz).mean()
            if best is None or score < best[0]:
                best = (score, float(rot), float(dy), float(dz), len(bb))
    score, rot, dy, dz, n = best
    print("FIT", f"rot_x={rot:.0f}°", f"offset=(0, {dy:.2f}, {dz:.2f})", f"écart moyen {score * 100:.1f} cm sur {n} cm")
    return {"offset": (0.0, dy, dz), "rot_x": rot}


def _attach_plates(arm, bone, n):
    """Plaques soulevées : la plaque portée par l'os `bone` + les n-1 juste en dessous
    (comme avec la goupille sous la N-ième plaque), rattachées à elle."""
    mover = next((o for o in arm.children if o.parent_type == "BONE" and o.parent_bone == bone), None)
    if not mover or n <= 1:
        return
    bpy.context.view_layer.update()
    c0 = sum((mover.matrix_world @ Vector(c) for c in mover.bound_box), Vector()) / 8
    below = []
    for o in bpy.context.scene.objects:
        if o is mover or o.type != "MESH" or not o.name.startswith("weight_") \
                or (o.parent and o.parent.name != "machine_root"):
            continue
        c = sum((o.matrix_world @ Vector(cc) for cc in o.bound_box), Vector()) / 8
        if abs(c.x - c0.x) < 0.05 and abs(c.y - c0.y) < 0.05 and c.z < c0.z:
            below.append((c0.z - c.z, o))
    for _, o in sorted(below, key=lambda p: p[0])[: n - 1]:
        mw = o.matrix_world.copy(); o.parent = mover; o.matrix_world = mw
    print("PILE", min(n, 1 + len(below)), "plaques soulevées")


def _calf_mode(sc, mcfg, col, arm, action, rig, skel):
    """Mollets assis (animation d'un exercice assis, jambes refaites) : avant des
    pieds fixé au bord du repose-pieds (drive.ball, repère d'origine, côté gauche),
    talons qui descendent puis montent (angle de cheville de drive.ankle[0] à
    drive.ankle[1] degrés, en une boucle), genoux qui suivent ; le coussin
    (drive.pad) appuie sur le haut des cuisses au-dessus des genoux (drive.thigh :
    hauteur du dessus de la cuisse au-dessus de l'articulation du genou) ; mains
    qui tiennent le bord du coussin."""
    drive = mcfg["drive"]
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    place = _seat_place(sc, mcfg, col, arm, skel, action)
    # machine gardée au sol : c'est le corps qui monte (ou descend) d'autant
    bpy.context.view_layer.update()
    floor = min((o.matrix_world @ Vector(c)).z for o in col.all_objects if o.type == "MESH" and not o.hide_render
                for c in o.bound_box)
    up = Matrix.Translation(Vector((0, 0, -floor)))
    root = sc.objects["machine_root"]
    root.matrix_world = up @ root.matrix_world
    rig.matrix_world = up @ rig.matrix_world
    place = up @ place
    print("SOL machine relevée de", round(-floor, 3), "m (corps aussi)")
    if mcfg.get("body_pitch"):
        # corps entier basculé vers l'avant (degrés) autour des hanches : buste droit
        # sans dossier (les jambes, en mode cible, se recalent sur la machine)
        sc.frame_set(int(action.frame_range[0])); bpy.context.view_layer.update()
        hips = skel.matrix_world @ skel.pose.bones["Hips"].head
        rig.matrix_world = (Matrix.Translation(hips) @ Matrix.Rotation(math.radians(mcfg["body_pitch"]), 4, "X")
                            @ Matrix.Translation(-hips)) @ rig.matrix_world
        bpy.context.view_layer.update()
    stack = _stack_driver(arm, mcfg)
    pad = sc.objects[drive["pad"]]
    if "pad_adjust" in drive:
        # hauteur du coussin réglée sur son support (os drive.pad_bone, axe local Z)
        arm.pose.bones[drive.get("pad_bone", "foot_support")].location = (0, 0, drive["pad_adjust"])
    lean = mcfg.get("lean", 0.0)
    chest_animated = any('"chest"' in fc.data_path for fc in _fcurves(action))
    chest_base = rig.pose.bones["chest"].rotation_quaternion.copy()

    def pad_box():
        bpy.context.view_layer.update()
        pts = [pad.matrix_world @ Vector(c) for c in pad.bound_box]
        return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])
    table = []
    for i in range(21):
        stack(i / 20); table.append((i / 20, pad_box()[0].z))
    if table[-1][1] < table[0][1]:
        table.reverse()
    print("COUSSIN hauteur", round(table[0][1], 2), "→", round(table[-1][1], 2))

    def t_for(z):
        for (t0, z0), (t1, z1) in zip(table, table[1:]):
            if z <= z1 or (t1, z1) == table[-1]:
                k = 0.0 if z1 == z0 else min(max((z - z0) / (z1 - z0), 0.0), 1.0)
                return t0 + (t1 - t0) * k
        return table[0][0]

    sc.frame_set(start)
    m0, toes0, hand0, foot_s0 = {}, {}, {}, {}
    for s, name in (("L", "Left"), ("R", "Right")):
        m0[s] = rig.matrix_world @ rig.pose.bones[f"foot_fk.{s}"].matrix
        foot_s0[s] = skel.matrix_world @ skel.pose.bones[f"{name}Foot"].matrix
        toes0[s] = skel.matrix_world @ skel.pose.bones[f"{name}Toes"].head
        hand0[s] = (rig.matrix_world @ rig.pose.bones[f"hand_fk.{s}"].matrix).to_quaternion()
    cx = mcfg["seat"][0]
    bx, by, bz = drive["ball"]
    ball = {s: place @ Vector((cx + sx * bx, by, bz)) for s, sx in (("L", 1), ("R", -1))}
    for s in ("L", "R"):
        for fc in _fcurves(action):
            if any(f'"{b}.{s}"' in fc.data_path for b in ("thigh_parent", "thigh_fk", "shin_fk", "foot_fk")):
                fc.mute = True
        rig.pose.bones[f"thigh_parent.{s}"]["IK_FK"] = 0.0
        rig.pose.bones[f"thigh_parent.{s}"]["pole_vector"] = True
        for mch in (f"MCH-foot_ik.parent.{s}", f"MCH-thigh_ik_target.parent.{s}"):
            for c in rig.pose.bones[mch].constraints:
                c.mute = True
    _mute_arm_fk(rig, action)
    # le contrôle IK du pied n'a pas l'orientation du contrôle FK : on mesure l'écart
    # (pied déformé obtenu en IK vs en FK) et on corrige la matrice de départ
    inv0 = rig.matrix_world.inverted()
    for s, name in (("L", "Left"), ("R", "Right")):
        rig.pose.bones[f"foot_ik.{s}"].matrix = inv0 @ m0[s]
    bpy.context.view_layer.update()
    for s, name in (("L", "Left"), ("R", "Right")):
        s1 = skel.matrix_world @ skel.pose.bones[f"{name}Foot"].matrix
        r = (foot_s0[s].to_3x3() @ s1.to_3x3().inverted() @ m0[s].to_3x3()).normalized()
        m0[s] = Matrix.Translation(m0[s].translation) @ r.to_4x4()
    lo_a, hi_a = (math.radians(a) for a in drive.get("ankle", (-15, 25)))
    thigh = drive.get("thigh", 0.08)
    gdrive = {"bar_grip": drive.get("fingers", (0, -0.7, -0.7)), "bar_depth": drive.get("bar_depth", 0.03)}
    order = (("L", 1), ("R", -1))
    locked = {}

    def per_frame(f):
        f = min(max(int(f), start), end)
        if lean:
            # buste redressé (pas de dossier) : rotation ajoutée sur le contrôle de la poitrine
            pb = rig.pose.bones["chest"]
            base = pb.rotation_quaternion.copy() if chest_animated else chest_base
            pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(lean)) @ base
        ph = (1 - math.cos(2 * math.pi * (f - start) / (end - start))) / 2   # 0 → 1 → 0
        a = lo_a + (hi_a - lo_a) * ph
        inv = rig.matrix_world.inverted()
        rx = Matrix.Rotation(a, 4, "X")
        for s, sx in order:
            m = Matrix.Translation(ball[s]) @ rx @ Matrix.Translation(-toes0[s]) @ m0[s]
            rig.pose.bones[f"foot_ik.{s}"].matrix = inv @ m
            rig.pose.bones[f"thigh_ik_target.{s}"].matrix = Matrix.Translation(
                inv @ (ball[s] + Vector((sx * 0.05, -0.6, 0.5))))
        bpy.context.view_layer.update()
        if mcfg.get("debug_feet") and f in (start, (start + end) // 2):
            print("PIEDS", f, "cible", tuple(round(x, 2) for x in ball["L"]), "orteils",
                  tuple(round(x, 2) for x in skel.matrix_world @ skel.pose.bones["LeftToes"].head),
                  "cheville", tuple(round(x, 2) for x in skel.matrix_world @ skel.pose.bones["LeftFoot"].head),
                  "genou", tuple(round(x, 2) for x in skel.matrix_world @ skel.pose.bones["LeftLowerLeg"].head),
                  "IK_FK", rig.pose.bones["thigh_parent.L"]["IK_FK"])
        knee_z = max((skel.matrix_world @ skel.pose.bones[f"{n}LowerLeg"].head).z for n in ("Left", "Right"))
        stack(t_for(knee_z + thigh))
        lo, hi = pad_box()
        # mains : poing autour du bord du coussin côté personnage
        near = drive.get("pad_near", "max")
        ey = hi.y if near == "max" else lo.y if near == "min" else (lo.y + hi.y) / 2
        gz = hi.z - drive.get("grip_dz", 0.0)
        grips = {s: Vector((sx * drive.get("hands_x", 0.17), ey, gz)) for s, sx in order}
        axes = {s: Vector((1, 0, 0)) for s in ("L", "R")}
        done = _grip_hands(sc, rig, skel, gdrive, order, grips, hand0, {}, axes,
                           drive.get("elbow", (0.3, 0.25, -0.2)), fixed=locked or None)
        if not locked:
            locked.update(done)   # poignets figés : orientation prise à la première image
    recolor(col)
    return per_frame


def press_arms(pa, action, rig, skel):
    """Développé barre au-dessus de la tête : les poignets suivent un trajet vertical
    (x = ±pa["x"], y de pa["y"][0] en bas à pa["y"][1] en haut, hauteur de pa["z"][0]
    en bas à la hauteur de l'animation en haut, selon l'avancée de l'animation) ; les
    coudes sont placés sous les poignets (avant-bras verticaux) ; la barre suit les
    mains (son animation est retirée)."""
    sc = bpy.context.scene
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    bar = next(o for o in bpy.data.collections["Gym · " + action.name].all_objects if o.type == "MESH")
    wz, bar_mw, mid, hrot, fdir = {}, {}, {}, {}, {}
    for f in range(start, end + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        w = {s: skel.matrix_world @ skel.pose.bones[f"{n}Hand"].head for s, n in (("L", "Left"), ("R", "Right"))}
        wz[f] = w["L"].z
        mid[f] = (w["L"] + w["R"]) / 2
        bar_mw[f] = bar.matrix_world.copy()
        hrot[f] = {s: (rig.matrix_world @ rig.pose.bones[f"hand_fk.{s}"].matrix).to_3x3().normalized() for s in ("L", "R")}
        fdir[f] = {s: (skel.matrix_world @ skel.pose.bones[f"{n}Hand"].head
                       - skel.matrix_world @ skel.pose.bones[f"{n}LowerArm"].head).normalized()
                   for s, n in (("L", "Left"), ("R", "Right"))}
    if bar.animation_data:
        bar.animation_data.action = None
    z0, z1 = min(wz.values()), max(wz.values())
    zb, zt = pa["z"][0], pa["z"][1] if len(pa["z"]) > 1 else z1
    _mute_arm_fk(rig, action)
    # pa["lean"] : buste et tête reculés tant que la barre passe devant le visage
    # {"chest": degrés, "head": degrés, "full": hauteur des poignets jusqu'où le
    #  recul est complet, "zero": hauteur où il est revenu à 0 (barre au-dessus
    #  de la tête, la tête repasse sous la barre)}
    lean = pa.get("lean")
    lean_q = {}
    if lean:
        for f in range(start, end + 1):
            sc.frame_set(f)
            lean_q[f] = {b: rig.pose.bones[b].rotation_quaternion.copy() for b in ("chest", "neck", "head")}
        # pistes d'animation coupées : sinon le rendu réapplique leurs valeurs par-dessus
        # les nôtres (rotation absolue posée à chaque image par apply_lean)
        for fc in _fcurves(action):
            if any(fc.data_path == f'pose.bones["{n}"].rotation_quaternion' for n in ("chest", "neck", "head")):
                fc.mute = True

    def lean_weight(z):
        lo, hi = lean.get("full", 1.75), lean.get("zero", 1.95)
        t = min(max((z - lo) / (hi - lo), 0.0), 1.0)
        return 1.0 - t * t * (3 - 2 * t)   # 1 en bas, 0 bras tendus

    # poids lissé dans le temps (les mains montent vite au milieu : sans lissage,
    # la tête bascule d'un coup) — lean["smooth"] passes de moyenne glissante
    lean_w = {}
    if lean:
        fs = list(range(start, end + 1))
        lean_w = {f: lean_weight(zb + (wz[f] - z0) / (z1 - z0) * (zt - zb)) for f in fs}
        for _ in range(lean.get("smooth", 0)):
            lean_w = {f: (lean_w[fs[max(i - 1, 0)]] + 2 * lean_w[f] + lean_w[fs[min(i + 1, len(fs) - 1)]]) / 4
                      for i, f in enumerate(fs)}

    def apply_lean(f, z):
        w = lean_w[f]
        for b in ("chest", "neck", "head"):
            rig.pose.bones[b].rotation_quaternion = lean_q[f][b]
        bpy.context.view_layer.update()
        for b in ("chest", "neck", "head"):
            pb = rig.pose.bones[b]
            # axe gauche-droite de la scène dans le repère de l'os ; angle négatif :
            # le haut de l'os part vers l'arrière (+y)
            ax = ((rig.matrix_world @ pb.matrix).to_3x3().inverted() @ Vector((1, 0, 0))).normalized()
            pb.rotation_quaternion = lean_q[f][b] @ Quaternion(ax, -math.radians(lean.get(b, 0.0)) * w)
            bpy.context.view_layer.update()

    def per_frame(f):
        f = min(max(int(f), start), end)
        p = (wz[f] - z0) / (z1 - z0)
        z = zb + p * (zt - zb)
        y = pa["y"][0] + p * (pa["y"][1] - pa["y"][0])
        if lean:
            apply_lean(f, z)
        inv = rig.matrix_world.inverted()
        # pa["bar_y"] : trajet avant/arrière de la BARRE (et non des poignets) ;
        # y_pow > 1 : elle monte d'abord droit devant le visage, recule ensuite
        by = pa.get("bar_y")
        want_y = by[0] + p ** pa.get("y_pow", 1.0) * (by[1] - by[0]) if by else None
        for _ in range(3 if by else 1):
            new_mid = place_arms(f, y, z, inv)
            if by:
                y += want_y - new_mid.y

        # barre : son axe passe au creux des DEUX poings (orientée de l'un à l'autre)
        bm = bar_mw[f]
        bb = [Vector(c) for c in bar.bound_box]
        size = [max(c[i] for c in bb) - min(c[i] for c in bb) for i in range(3)]
        cur = (bm.to_3x3() @ Vector([1.0 if j == size.index(max(size)) else 0.0 for j in range(3)])).normalized()
        want = (holes["L"] - holes["R"]).normalized()
        if cur.dot(want) < 0:
            want = -want
        rot = cur.rotation_difference(want).to_matrix().to_4x4()
        bc = sum((bm @ c for c in bb), Vector()) / 8
        bar.matrix_world = Matrix.Translation(new_mid) @ rot @ Matrix.Translation(-bc) @ bm
        if pa.get("debug_grip") and (f - start) % 6 == 0:
            # peau autour de l'axe de la barre, par secteur de 45° (main gauche)
            dg = bpy.context.evaluated_depsgraph_get()
            ev = sc.objects["Basemesh"].evaluated_get(dg)
            mw = ev.matrix_world
            h = holes["L"]
            ref = want.cross(Vector((0, 0, 1))).normalized()
            up = want.cross(ref)
            sect = [99.0] * 8
            for v in ev.data.vertices:
                q = mw @ v.co - h
                if abs(q.dot(want)) > 0.04:
                    continue
                r = q - want * q.dot(want)
                if r.length > 0.08:
                    continue
                k = int(((math.atan2(r.dot(up), r.dot(ref)) + math.pi) / (2 * math.pi) * 8)) % 8
                sect[k] = min(sect[k], r.length)
            print("PRISE", f, "peau par secteur (cm)", [round(x * 100, 1) if x < 9 else None for x in sect])
        _debug_press(f, new_mid)

    holes = {}

    def place_arms(f, y, z, inv):
        """Poignets à (±x, y, z), coudes dessous ; rend le milieu des creux des poings."""
        new_mid = Vector()
        holes.clear()
        for s, sx, n in (("L", 1, "Left"), ("R", -1, "Right")):
            target = Vector((sx * pa["x"], y, z))
            # coude sous le poignet : cible du coude loin sous la main (un peu devant, un peu dehors)
            pole = target + Vector((sx * pa.get("out", 0.05), pa.get("ahead", -0.1), pa.get("elbow_dz", -0.8)))
            if "elbow_y" in pa:
                # coudes dans le plan du corps (sur le côté) : cible à cette profondeur
                pole.y = pa["elbow_y"]
            rig.pose.bones[f"upper_arm_ik_target.{s}"].matrix = Matrix.Translation(inv @ pole)
            hb = rig.pose.bones[f"hand_ik.{s}"]
            rot = hrot[f][s]
            t = target.copy()
            for i in range(4):
                hb.matrix = inv @ (Matrix.Translation(t) @ rot.to_4x4())
                bpy.context.view_layer.update()
                if i == 1:
                    # poignet droit (main dans le prolongement de l'avant-bras), jointures
                    # le long de la barre (axe gauche-droite)
                    nd = (skel.matrix_world @ skel.pose.bones[f"{n}Hand"].head
                          - skel.matrix_world @ skel.pose.bones[f"{n}LowerArm"].head).normalized()
                    a, b = _hand_axes(skel, s)
                    A = Vector((1.0 if a.x > 0 else -1.0, 0, 0))
                    B = (nd - A * nd.dot(A)).normalized()
                    cur = Matrix((a, b, a.cross(b))).transposed()
                    new = Matrix((A, B, A.cross(B))).transposed()
                    rot = ((new @ cur.transposed()) @ rot).normalized()
                t += target - skel.matrix_world @ skel.pose.bones[f"{n}Hand"].head
            holes[s] = _fist_hole(skel, s, 0.03, "mesh")
            new_mid += holes[s]
        return new_mid / 2

    def _debug_press(f, new_mid):
        if pa.get("debug_clear") and (f - start) % 3 == 0:
            # écart barre ↔ tête/cou : distance de l'axe de la barre (gauche-droite)
            # aux points du corps au-dessus des épaules, près du milieu
            dg = bpy.context.evaluated_depsgraph_get()
            ev = sc.objects["Basemesh"].evaluated_get(dg)
            mw = ev.matrix_world
            gap = min(((mw @ v.co).yz - new_mid.yz).length for v in ev.data.vertices
                      if (mw @ v.co).z > 1.45 and abs((mw @ v.co).x) < 0.1)
            hb_ = skel.pose.bones["Head"]
            hv = skel.matrix_world.to_3x3() @ (hb_.tail - hb_.head)
            nv = skel.matrix_world.to_3x3() @ (skel.pose.bones["Neck"].tail - skel.pose.bones["Neck"].head)
            _e = skel.matrix_world @ skel.pose.bones["LeftLowerArm"].head
            _sh = skel.matrix_world @ skel.pose.bones["LeftUpperArm"].head
            _hd = skel.matrix_world @ skel.pose.bones["Head"].head
            print("COUDE", f, "coude y", round(_e.y, 3), "x", round(_e.x, 3), "z", round(_e.z, 3), "| épaule y", round(_sh.y, 3), "x", round(_sh.x, 3), "| tête y", round(_hd.y, 3))
            print("TÊTE", f, "inclinaison (+ = en arrière)", round(math.degrees(math.atan2(hv.y, hv.z)), 1), "° cou", round(math.degrees(math.atan2(nv.y, nv.z)), 1), "°")
            print("DÉGAGEMENT", f, "barre z", round(new_mid.z, 3), "y", round(new_mid.y, 3), "écart tête", round(gap * 100, 1), "cm")
        if pa.get("debug") and f in (start, (start + end) // 2, end - 45):
            bpy.context.view_layer.update()
            e = skel.matrix_world @ skel.pose.bones["LeftLowerArm"].head
            w = skel.matrix_world @ skel.pose.bones["LeftHand"].head
            d = w - e
            print("PRESSE", f, "poignet", tuple(round(x, 3) for x in w), "coude", tuple(round(x, 3) for x in e),
                  "avant-bras face", round(math.degrees(math.atan2(d.x, d.z)), 1), "profil", round(math.degrees(math.atan2(-d.y, d.z)), 1))
    if pa.get("debug_clear") or pa.get("debug_grip"):
        for f in range(start, end + 1, 3):
            sc.frame_set(f)
            per_frame(f)
    return per_frame


def prop_grip(pg, action, rig, skel, prop):
    """Barre (objet `prop`, axe = son X local) au creux des poings : les mains de
    l'animation d'origine sont décalées (sans tourner) pour amener le creux mesuré
    sur la peau sur l'axe de la barre ; bras en mode cible (IK), coudes orientés
    comme dans l'animation. pg : {"hole": mode de _fist_hole ("fingers", "knuckle",
    "mesh" ; défaut : paume + depth), "depth": m, "debug": bool}."""
    sc = bpy.context.scene
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    names = (("L", "Left"), ("R", "Right"))
    hand_m, elbow, shoulder, shift = {}, {}, {}, {}
    for f in range(start, end + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        sk = skel.matrix_world
        pm = prop.matrix_world
        o, ax = pm.translation, pm.to_3x3().col[0].normalized()
        hand_m[f], elbow[f], shoulder[f], shift[f] = {}, {}, {}, {}
        for s, n in names:
            hand_m[f][s] = rig.matrix_world @ rig.pose.bones[f"hand_fk.{s}"].matrix
            elbow[f][s] = sk @ skel.pose.bones[f"{n}LowerArm"].head
            shoulder[f][s] = sk @ skel.pose.bones[f"{n}UpperArm"].head
            hole = _fist_hole(skel, s, pg.get("depth", 0.03), pg.get("hole"))
            on_axis = o + ax * (hole - o).dot(ax)
            shift[f][s] = on_axis - hole
        if pg.get("debug") and f in (start, (start + end) // 4, (start + end) // 2):
            print("POING", f, {s: tuple(round(x, 3) for x in shift[f][s]) for s, _ in names})
    _mute_arm_fk(rig, action)
    inv = rig.matrix_world.inverted()

    def per_frame(f):
        f = min(max(int(f), start), end)
        for s, n in names:
            rig.pose.bones[f"hand_ik.{s}"].matrix = inv @ (Matrix.Translation(shift[f][s]) @ hand_m[f][s])
            mid = (shoulder[f][s] + hand_m[f][s].translation) / 2
            pole = elbow[f][s] + (elbow[f][s] - mid).normalized() * 0.4
            rig.pose.bones[f"upper_arm_ik_target.{s}"].matrix = Matrix.Translation(inv @ pole)
        bpy.context.view_layer.update()
        if pg.get("debug") and f in (start, (start + end) // 2):
            pm = prop.matrix_world
            o, ax = pm.translation, pm.to_3x3().col[0].normalized()
            for s, _ in names:
                hole = _fist_hole(skel, s, pg.get("depth", 0.03), pg.get("hole"))
                print("ÉCART", f, s, round(((hole - o) - ax * (hole - o).dot(ax)).length * 100, 1), "cm")
    return per_frame


def _box(name, center, size, material):
    """Pavé aux coins arrondis (biseau) centré en `center`, dimensions `size` (m)."""
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(size) * 0.2, segments=3, affect="EDGES")
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    mat = bpy.data.materials.get(material)
    if mat is None:
        # matériau du pack absent : couleur proche (coussin noir, métal gris)
        mat = bpy.data.materials.new(material)
        mat.use_nodes = True
        bsdf = next(n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
        dark = "Upholstery" in material
        bsdf.inputs["Base Color"].default_value = (0.06, 0.06, 0.065, 1) if dark else (0.7, 0.71, 0.72, 1)
        bsdf.inputs["Roughness"].default_value = 0.6 if dark else 0.35
        bsdf.inputs["Metallic"].default_value = 0.0 if dark else 0.6
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location = center
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    return ob


def _tube(ob, pts, radius, segs=10):
    """Remplace la géométrie de `ob` par un tube continu passant par `pts`
    (élastique, corde) ; boucle fermée si le dernier point est le premier.
    Maillage écrit d'un coup : les opérations bmesh par segment prenaient 30 s
    par image sur un élastique finement découpé."""
    pts = [Vector(q) for q in pts]
    path = [pts[0]]
    for q in pts[1:]:
        if (q - path[-1]).length > 1e-5:
            path.append(q)
    closed = len(path) > 3 and (path[0] - path[-1]).length < 1e-4
    if closed:
        path.pop()
    n = len(path)
    if n < 2:
        ob.data.clear_geometry()
        return
    tang = []
    for i in range(n):
        a = path[(i - 1) % n] if closed or i > 0 else path[i]
        b = path[(i + 1) % n] if closed or i < n - 1 else path[i]
        d = b - a
        if d.length < 1e-9:
            d = path[(i + 1) % n] - path[i]
        tang.append(d.normalized())
    # repère transporté le long du tracé (pas de torsion d'un anneau à l'autre)
    u = tang[0].orthogonal().normalized()
    frames = [u]
    for i in range(1, n):
        u = tang[i - 1].rotation_difference(tang[i]) @ u
        u = (u - tang[i] * u.dot(tang[i])).normalized()
        frames.append(u)
    twist = 0.0
    if closed:
        # torsion restante au raccord, répartie sur toute la boucle
        e = tang[-1].rotation_difference(tang[0]) @ frames[-1]
        twist = math.atan2(e.cross(frames[0]).dot(tang[0]), e.dot(frames[0]))
    verts, faces = [], []
    for i in range(n):
        t, u = tang[i], frames[i]
        v = t.cross(u)
        # aux angles, anneau élargi dans le plan du coude (section constante)
        for k in range(segs):
            a = 2 * math.pi * k / segs + twist * i / n
            verts.append(path[i] + (u * math.cos(a) + v * math.sin(a)) * radius)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for k in range(segs):
            l = (k + 1) % segs
            faces.append((i * segs + k, i * segs + l, j * segs + l, j * segs + k))
    if not closed:
        faces.append(tuple(range(segs - 1, -1, -1)))
        faces.append(tuple((n - 1) * segs + k for k in range(segs)))
    me = ob.data
    me.clear_geometry()
    me.from_pydata(verts, [], faces)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()


def _pullup_bar(bx, by, bz, half, post_x, radius=0.016):
    """Barre de traction (axe X, centre (bx, by, bz), longueur 2·half) sur deux
    montants verticaux jusqu'au sol."""
    import bmesh
    me = bpy.data.meshes.new("pullup_bar")
    bm = bmesh.new()

    def cyl(r, depth, mat):
        geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r, radius2=r, depth=depth)
        bmesh.ops.transform(bm, matrix=mat, verts=geom["verts"])
    cyl(radius, 2 * half, Matrix.Translation((bx, by, bz)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    for sx in (-1, 1):
        cyl(0.03, bz + 0.05, Matrix.Translation((bx + sx * post_x, by, (bz + 0.05) / 2)))
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    mat = bpy.data.materials.get("Gym · Brushed steel")
    if mat is None:
        mat = bpy.data.materials.new("pullup_steel")
        mat.diffuse_color = (0.75, 0.75, 0.78, 1)
    me.materials.append(mat)
    ob = bpy.data.objects.new("pullup_bar", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def hang_pull(hp, action, rig, skel):
    """Traction « archer » refaite de toutes pièces (aucune traction dans le pack) :
    pose de `action` figée à l'image hp["pose_frame"] (debout, jambes tendues),
    corps suspendu à une barre construite ici ; mains en pronation sur la barre
    (comme le tirage vertical), bras en mode cible. Une répétition de chaque côté :
    le corps monte en tournant autour de la main du bras qui reste tendu (épaule à
    hp["reach"] m du point de prise), jusqu'à ce que les épaules soient à
    hp["drop"] m sous la barre. hp : {"width": demi-écart des mains, "bar_z",
    "bar_ahead": barre devant les épaules (m), "reach", "drop", "hold": part du
    mouvement passée en haut, "elbow": pôle des coudes [dehors, arrière, haut]
    depuis la prise, "drive": réglages de prise de _grip_hands}."""
    sc = bpy.context.scene
    f0 = hp.get("pose_frame", int(action.frame_range[0]))
    if hp.get("frames"):
        # durée propre (toutes les pistes sont coupées plus bas : l'animation
        # d'origine ne sert qu'à la pose figée)
        action.use_frame_range = True
        action.frame_start, action.frame_end = 1, hp["frames"]
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    sc.frame_set(f0)
    bpy.context.view_layer.update()
    basis = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    hand_rot = {s: (rig.matrix_world @ rig.pose.bones[f"hand_fk.{s}"].matrix).to_quaternion() for s in ("L", "R")}
    for fc in _fcurves(action):
        fc.mute = True
    _mute_arm_fk(rig, action)
    # hp["kneel"] = {"knee": °, "hip": °} : à genoux (traction assistée à la
    # machine) — jambes en mode FK, genoux pliés (tibias vers l'arrière), cuisses
    # un peu avancées
    kn = hp.get("kneel")
    if kn:
        for s_, n_ in (("L", "Left"), ("R", "Right")):
            rig.pose.bones[f"thigh_parent.{s_}"]["IK_FK"] = 1.0
            for bn, deg, joint, tip in ((f"thigh_fk.{s_}", kn.get("hip", 0), f"{n_}UpperLeg", f"{n_}LowerLeg"),
                                        (f"shin_fk.{s_}", kn.get("knee", 90), f"{n_}LowerLeg", f"{n_}Foot")):
                if not deg:
                    continue
                pb = rig.pose.bones[bn]
                b0 = basis[bn]
                best = None
                for sg in (1, -1):
                    pb.matrix_basis = b0 @ Matrix.Rotation(sg * math.radians(deg), 4, "X")
                    bpy.context.view_layer.update()
                    y = (skel.matrix_world @ skel.pose.bones[tip].head).y - (skel.matrix_world @ skel.pose.bones[joint].head).y
                    # cuisse : genou vers l'avant (y plus petit) ; tibia : pied vers l'arrière
                    score = -y if bn.startswith("thigh") else y
                    if best is None or score > best[0]:
                        best = (score, pb.matrix_basis.copy())
                basis[bn] = best[1]
                pb.matrix_basis = best[1]
                bpy.context.view_layer.update()
        # jambes parallèles : genoux puis chevilles ramenés à kn["width"] (demi-écart)
        # de l'axe du corps — cuisse tournée autour de l'axe avant-arrière (hanche),
        # tibia autour de la verticale (genou)
        if "width" in kn:
            mw_ = rig.matrix_world
            for s_, n_ in (("L", "Left"), ("R", "Right")):
                sx_ = 1 if s_ == "L" else -1
                for bn, joint, tip, axis in ((f"thigh_fk.{s_}", f"{n_}UpperLeg", f"{n_}LowerLeg", "Y"),
                                             (f"shin_fk.{s_}", f"{n_}LowerLeg", f"{n_}Foot", "Z")):
                    pb = rig.pose.bones[bn]
                    h = skel.matrix_world @ skel.pose.bones[joint].head
                    q = skel.matrix_world @ skel.pose.bones[tip].head
                    v_ = q - h
                    if axis == "Y":
                        # angle dans le plan XZ pour amener x(genou) à sx·width
                        r_ = math.hypot(v_.x, v_.z)
                        want_x = max(-r_, min(r_, sx_ * kn["width"] - h.x))
                        ang = math.atan2(want_x, -math.sqrt(max(r_ * r_ - want_x * want_x, 0.0))) - math.atan2(v_.x, v_.z)
                        R_ = Matrix.Rotation(ang, 4, "Y")
                    else:
                        # tibia droit vers l'arrière : cheville à l'aplomb (en x) du genou
                        ang = math.atan2(v_.x, v_.y)
                        R_ = Matrix.Rotation(ang, 4, "Z")
                    m_ = mw_ @ pb.matrix
                    pb.matrix = mw_.inverted() @ (Matrix.Translation(h) @ R_ @ Matrix.Translation(-h) @ m_)
                    bpy.context.view_layer.update()
                    basis[bn] = pb.matrix_basis.copy()
                print("TRACTION jambes", s_, "genou", tuple(round(x, 3) for x in skel.matrix_world @ skel.pose.bones[f"{n_}LowerLeg"].head),
                      "cheville", tuple(round(x, 3) for x in skel.matrix_world @ skel.pose.bones[f"{n_}Foot"].head))
    # hp["hang"] = {"thigh", "shin", "foot"} (°) : jambes relâchées en suspension, genoux
    # à peine pliés, pointes de pied vers le bas
    hg = hp.get("hang")
    if hg is not None:
        mw_ = rig.matrix_world
        for s_, n_ in (("L", "Left"), ("R", "Right")):
            rig.pose.bones[f"thigh_parent.{s_}"]["IK_FK"] = 1.0
            for bn, joint, deg in ((f"thigh_fk.{s_}", "UpperLeg", hg.get("thigh", -4)), (f"shin_fk.{s_}", "LowerLeg", hg.get("shin", 14)),
                                   (f"foot_fk.{s_}", "Foot", hg.get("foot", 32))):
                pb = rig.pose.bones[bn]
                h = skel.matrix_world @ skel.pose.bones[n_ + joint].head
                pb.matrix = mw_.inverted() @ (Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, "X")
                                              @ Matrix.Translation(-h) @ mw_ @ pb.matrix)
                bpy.context.view_layer.update()
                basis[bn] = pb.matrix_basis.copy()
    sk = skel.matrix_world
    s0 = {"L": sk @ skel.pose.bones["LeftUpperArm"].head, "R": sk @ skel.pose.bones["RightUpperArm"].head}
    w, bz = hp.get("width", 0.55), hp.get("bar_z", 2.35)
    by = (s0["L"].y + s0["R"].y) / 2 - hp.get("bar_ahead", 0.1)
    bar = _pullup_bar(0.0, by, bz, hp.get("bar_half", 0.8), hp.get("post_x", 0.8))
    # matériel de l'animation reprise (barre du développé…) masqué
    gear = bpy.data.collections.get("Gym · " + action.name)
    if gear:
        for o in gear.all_objects:
            o.hide_render = True
    grips = {"L": Vector((w, by, bz)), "R": Vector((-w, by, bz))}
    pad = None
    if kn:
        # coussin sous les genoux, monté sur une colonne (machine de traction assistée)
        knees = [sk @ skel.pose.bones[f"{n_}LowerLeg"].head for n_ in ("Left", "Right")]
        feet = [sk @ skel.pose.bones[f"{n_}Foot"].head for n_ in ("Left", "Right")]
        ky = sum(q.y for q in knees) / 2
        fy = sum(q.y for q in feet) / 2
        # dessus du coussin : provisoire (sous l'os du genou), recalé sur la peau des
        # jambes à la première image calculée (voir pose)
        kz = max(q.z for q in knees)
        top = kz - 0.06
        pad_y = sorted((ky - 0.06, ky + 0.7 * (fy - ky)))
        # coussin des genoux jusqu'aux 2/3 des tibias : les pieds restent dans le vide
        y0, y1 = ky - 0.08, ky + hp.get("pad_len", 0.6) * (fy - ky)
        pad = _box("assist_pad", (0.0, (y0 + y1) / 2, top - 0.04), (2 * kn.get("width", 0.2) + 0.2, abs(y1 - y0), 0.08), "Gym · Upholstery")
    band_cfg = hp["band"] if "band" in hp else None   # {} = réglages par défaut
    if kn and band_cfg is not None:
        # traction à l'élastique : pas de machine ; le coussin (caché) ne sert qu'à
        # mesurer le dessous des tibias, où passe l'élastique
        pad.hide_render = True
        pad.hide_viewport = True
        me_b = bpy.data.meshes.new("band")
        band_ob = bpy.data.objects.new("band", me_b)
        mat_b = bpy.data.materials.new("band_mat")
        mat_b.use_nodes = True
        bsdf_b = next(n for n in mat_b.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
        bsdf_b.inputs["Base Color"].default_value = (*band_cfg.get("color", (0.05, 0.22, 0.12)), 1)
        bsdf_b.inputs["Roughness"].default_value = 0.6
        me_b.materials.append(mat_b)
        sc.collection.objects.link(band_ob)
        band_ky = ky
    band_pts = []
    body_bm = max((o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == skel),
                  key=lambda o: len(o.data.vertices))
    if kn and band_cfg is None:
        # colonne devant l'utilisateur (comme sur les machines) et support jusqu'au
        # coussin (suit le coussin) ; colonne fixe, du sol à la barre
        front = min(y0, y1)
        col_y = front - hp.get("column_ahead", 0.2)
        arm = _box("assist_arm", (0.0, (front + col_y) / 2, top - 0.11), (0.08, front - col_y + 0.1, 0.06), "Gym · Brushed steel")
        arm.parent = pad
        arm.matrix_parent_inverse = pad.matrix_world.inverted()
        # hauteur : un peu au-dessus du support en position haute (pas jusqu'à la barre)
        rail_h = top - 0.11 + max(bz - hp.get("drop", 0.15) - s0["L"].z, 0.0) + 0.2
        _box("assist_rail", (0.0, col_y - 0.03, rail_h / 2), (0.1, 0.1, rail_h), "Gym · Graphite frame")
    if kn:
        pad_m0 = pad.matrix_world.copy()
    pad_fit = {"done": not kn}
    reach, drop = hp.get("reach", 0.62), hp.get("drop", 0.15)
    dy = by - s0["L"].y
    # cercle (plan XZ) que décrit l'épaule du bras tendu autour de sa main
    rad = math.sqrt(max(reach ** 2 - dy ** 2, 1e-6))
    ang_bottom = math.atan2(-math.sqrt(max(rad ** 2 - (w - s0["L"].x) ** 2, 0.0)), -(w - s0["L"].x))
    ang_top = math.atan2(-drop, -math.sqrt(max(rad ** 2 - drop ** 2, 0.0)))

    # hp["both"] : traction des deux bras (pas d'archer) — le corps monte tout
    # droit, des bras tendus (épaules à `reach` des prises) jusqu'à `drop` sous la barre
    both = hp.get("both", False)
    dx_b = w - s0["L"].x
    z_low = bz - math.sqrt(max(reach ** 2 - dx_b ** 2 - dy ** 2, 0.0))

    def shift(p, side):
        """Déplacement du corps (m) à l'avancée p (0 en bas, 1 en haut) d'une
        traction vers `side` ("R" : le bras gauche reste tendu ; "B" : les deux bras)."""
        if side == "B":
            return Vector((0.0, 0.0, z_low + (bz - drop - z_low) * p - s0["L"].z))
        a = ang_bottom + (ang_top - ang_bottom) * p
        straight = "L" if side == "R" else "R"
        sx = 1 if straight == "L" else -1
        sh = Vector((sx * (w + rad * math.cos(a)), s0[straight].y, bz + rad * math.sin(a)))
        return sh - s0[straight]

    remap = {"table": None}

    def progress(f):
        """Avancée du corps. Une fois la table connue (voir plus bas), c'est l'angle
        du coude qui avance régulièrement, pas la hauteur du corps : bras presque
        tendu, 1 cm de montée plie le coude de 15°, d'où une saccade au départ."""
        side, p = progress0(f)
        tb = remap["table"]
        if not tb:
            return side, p
        want = tb[0][1] + (tb[-1][1] - tb[0][1]) * p
        for (pa, aa), (pb, ab) in zip(tb, tb[1:]):
            if ab <= want:
                return side, pa + (pb - pa) * (aa - want) / max(aa - ab, 1e-9)
        return side, tb[-1][0]

    def progress0(f):
        u = (f - start) / max(end - start, 1)
        if both:
            # traction classique : une répétition, les deux bras ensemble
            s = math.sin(math.pi * u) ** 2
            return "B", s * (2 - s)
        side = "R" if u < 0.5 else "L"
        v = (u % 0.5) * 2                                   # 0 → 1 sur une répétition
        s = math.sin(math.pi * v) ** 2
        # haut du mouvement aplati (temps d'arrêt) sans cassure : p = s·(2 − s)
        return side, s * (2 - s)

    eo, ey, ez = hp.get("elbow", (0.3, 0.1, -0.7))
    drive = hp.get("drive", {"bar_grip": [0, 0, 1]})
    axes = {s: Vector((1, 0, 0)) for s in ("L", "R")}
    root = rig.pose.bones["root"]
    inv = rig.matrix_world.inverted()
    # matrices de départ (pose figée) : tout est calculé à partir d'elles, sans
    # relire une matrice qui pourrait encore refléter l'image précédente
    root_m0 = root.matrix.copy()
    head_mw0 = {b: rig.matrix_world @ rig.pose.bones[b].matrix for b in hp.get("head_back", {})}
    chin = None
    if hp.get("debug"):
        # menton (contrôle « le menton passe la barre ») : point le plus en avant du
        # bas du visage, repéré sur la pose de départ
        body = max((o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == skel),
                   key=lambda o: len(o.data.vertices))
        ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        zh = (sk @ skel.pose.bones["Head"].head).z
        band = [(i, ev.matrix_world @ v.co) for i, v in enumerate(ev.data.vertices)]
        band = [(i, q) for i, q in band if abs(q.x) < 0.015 and zh - 0.06 < q.z < zh + 0.03]
        chin = (body, min(band, key=lambda iq: iq[1].y)[0],
                [i for i, v in enumerate(ev.data.vertices) if (ev.matrix_world @ v.co).z > zh - 0.08])
        print("TRACTION menton départ", tuple(round(x, 3) for x in band[[i for i, _ in band].index(chin[1])][1]), "tête", round(zh, 3))

    def build_band(t):
        """Élastique : enroulé autour de la barre, deux brins qui descendent devant le
        corps et passent sous les tibias, juste derrière les genoux. Là où un brin
        entrerait dans le corps (épaules, poitrine), il est repoussé juste devant la
        peau : il bute contre le corps au lieu de le traverser."""
        r_b = band_cfg.get("radius", 0.011)
        under = pad.matrix_world.translation.z + 0.04 + r_b
        yb = band_ky + band_cfg.get("behind_knee", 0.07) + t.y
        xb, xt = band_cfg.get("x_bottom", 0.17), band_cfg.get("x_top", 0.13)
        evb = body_bm.evaluated_get(bpy.context.evaluated_depsgraph_get())
        kz_ = max((sk @ skel.pose.bones[f"{n_}LowerLeg"].head).z for n_ in ("Left", "Right"))
        verts = [q for q in (evb.matrix_world @ v.co for v in evb.data.vertices) if kz_ + 0.12 < q.z < bz - 0.05]
        strands = []
        for sx_ in (-1, 1):
            a_ = Vector((sx_ * xt, by - 0.02, bz))
            b_ = Vector((sx_ * xb, yb, under))
            # élastique tendu : de la barre aux genoux, il passe devant les points du
            # corps les plus en avant (enveloppe convexe vue de profil, côté avant),
            # sans onduler sur chaque relief
            xl = lambda z: b_.x + (a_.x - b_.x) * (z - b_.z) / (a_.z - b_.z)
            cl = r_b + 0.004
            pts2 = [(b_.z, b_.y), (a_.z, a_.y)]
            for q in verts:
                if b_.z < q.z < a_.z and abs(q.x - xl(q.z)) < r_b + 0.015:
                    pts2.append((q.z, q.y - cl))
            pts2.sort()
            hull = []
            for pt in pts2:
                # chaîne « basse » (y minimal = devant) : on retire les points qui
                # font un creux
                while len(hull) >= 2 and ((hull[-1][0] - hull[-2][0]) * (pt[1] - hull[-2][1])
                                          - (hull[-1][1] - hull[-2][1]) * (pt[0] - hull[-2][0])) <= 0:
                    hull.pop()
                hull.append(pt)
            path = [Vector((xl(z), y, z)) for z, y in reversed(hull)]
            path[0], path[-1] = a_, b_
            strands.append(path)
        left, right = strands
        pts_b = ([Vector((-xt, by, bz + 0.016 + r_b))] + left + list(reversed(right))
                 + [Vector((xt, by, bz + 0.016 + r_b))])
        _tube(band_ob, pts_b, r_b)
        bpy.context.view_layer.update()
        band_pts[:] = [left, right]

    def pose(f, el_fixed=None):
        """Pose de l'image f ; el_fixed = pôles des coudes déjà calculés (lissés),
        sinon calculés ici et renvoyés."""
        for pb in rig.pose.bones:
            pb.matrix_basis = basis[pb.name]
        bpy.context.view_layer.update()
        side, p = progress(f)
        t = shift(p, side)
        m = root_m0.copy()
        m.translation = m.translation + inv.to_3x3() @ t
        root.matrix = m
        if pad and not pad_fit["done"]:
            # dessus du coussin juste sous la peau des genoux et des tibias (maillage
            # déformé, pieds exclus) : sinon les jambes s'enfoncent dans le coussin
            pad_fit["done"] = True
            bpy.context.view_layer.update()
            body_m = max((o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == skel),
                         key=lambda o: len(o.data.vertices))
            ev_m = body_m.evaluated_get(bpy.context.evaluated_depsgraph_get())
            segs = [(sk @ skel.pose.bones[f"{n_}LowerLeg"].head, sk @ skel.pose.bones[f"{n_}Foot"].head)
                    for n_ in ("Left", "Right")]

            def near_shin(q):
                for a_, b_ in segs:
                    d_ = b_ - a_
                    u_ = max(0.0, min(0.7, (q - a_).dot(d_) / d_.length_squared))
                    if (q - (a_ + d_ * u_)).length < 0.09:
                        return True
                return False
            legs = [ev_m.matrix_world @ v.co for v in ev_m.data.vertices]
            legs = [q for q in legs if near_shin(q)]
            low = min(legs, key=lambda q: q.z)
            want = low.z - t.z - hp.get("pad_gap", 0.003)
            pad_fit["m0"] = Matrix.Translation((0, 0, want - top)) @ pad_m0
            print("TRACTION coussin", round(want, 3), "au lieu de", round(top, 3), "plus bas", tuple(round(x, 3) for x in low))
        if pad:
            pad.matrix_world = Matrix.Translation(t) @ pad_fit.get("m0", pad_m0)
        bpy.context.view_layer.update()
        # hp["head_back"] = {os: degrés} : cou et tête basculés en arrière au fil de
        # la montée (le visage passe la barre) — rotation autour de l'axe gauche-droite
        for i_b, (b, deg) in enumerate(hp.get("head_back", {}).items()):
            pb = rig.pose.bones[b]
            # cou : pose de départ déplacée avec le corps ; tête : après la rotation du cou
            mw = Matrix.Translation(t) @ head_mw0[b] if i_b == 0 else rig.matrix_world @ pb.matrix
            h = mw.to_translation()
            # hp["head_pow"] < 1 : la tête bascule plus tôt dans la montée
            r = Matrix.Rotation(-math.radians(deg) * p ** hp.get("head_pow", 1.0), 4, "X")
            pb.matrix = inv @ (Matrix.Translation(h) @ r @ Matrix.Translation(-h) @ mw)
            bpy.context.view_layer.update()
        # coude du bras qui tire sur le côté, jamais devant ni derrière : sur le cercle
        # des positions possibles du coude (autour de l'axe épaule → poignet), on
        # prend le point à l'aplomb de l'épaule (même y), côté extérieur, et le pôle
        # est placé dans son prolongement
        base_el = (eo, ey, ez)
        base_sd = {"L": base_el, "R": base_el}
        if side == "B":
            # traction des deux bras : même bras tendu (en bas), le coude pointe vers
            # l'extérieur, perpendiculairement au bras — la direction que prend le
            # calcul ci-dessous dès que le bras plie (pas de bascule du bras en bas)
            for sd in "LR":
                sx_ = 1 if sd == "L" else -1
                sh_ = sk @ skel.pose.bones[("Left" if sd == "L" else "Right") + "UpperArm"].head
                ax_ = (grips[sd] - sh_).normalized()
                # hp["elbow_back"] : part de l'arrière dans la direction du coude bras
                # presque tendu (0 = sur le côté ; suspension réelle : pointe du coude
                # vers l'arrière et un peu dehors)
                o_ = Vector((sx_, hp.get("elbow_back", 0.0), 0.0))
                d_ = (o_ - ax_ * o_.dot(ax_)).normalized()
                off_ = (sh_ + grips[sd]) / 2 + d_ * 0.5 - grips[sd]
                base_sd[sd] = (sx_ * off_.x, off_.y, off_.z)
        el = dict(base_sd)                    # le bras tendu garde le pôle de base
        k = min(p / 0.15, 1.0)
        k = k * k * (3 - 2 * k)               # calcul activé en douceur au départ
        if el_fixed:
            el = el_fixed
        for _ in range(2 if el_fixed else 4):
            _grip_hands(sc, rig, skel, drive, (("L", 1), ("R", -1)), grips, hand_rot, {}, axes, el)
            bpy.context.view_layer.update()
            if el_fixed or not hp.get("elbow_side", True) or k <= 0:
                continue
            for sd in (("L", "R") if side == "B" else (side,)):
                n = "Right" if sd == "R" else "Left"
                sx = -1 if sd == "R" else 1
                sh = sk @ skel.pose.bones[f"{n}UpperArm"].head
                e = sk @ skel.pose.bones[f"{n}LowerArm"].head
                wr = sk @ skel.pose.bones[f"{n}Hand"].head
                lu, lf, d = (e - sh).length, (wr - e).length, (wr - sh).length
                nrm = (wr - sh) / d
                a = (lu * lu - lf * lf + d * d) / (2 * d)
                rad_e = math.sqrt(max(lu * lu - a * a, 1e-8))
                c = sh + nrm * a
                u = nrm.cross(Vector((0, 1, 0)))
                if u.length < 1e-6:
                    continue
                u.normalize()
                v = nrm.cross(u)
                # rad_e·(cos t·u.y + sin t·v.y) = sh.y − c.y
                A, B, C = rad_e * u.y, rad_e * v.y, sh.y - c.y
                R = math.hypot(A, B)
                if R < 1e-6:
                    continue
                base = math.atan2(B, A)
                if abs(C) > R:
                    # aplomb hors d'atteinte : point du cercle le plus proche (le plus en
                    # arrière, ou le plus en avant)
                    ts = (base if C > 0 else base + math.pi,)
                else:
                    dt = math.acos(C / R)
                    ts = (base + dt, base - dt)
                cands = [c + (u * math.cos(t) + v * math.sin(t)) * rad_e for t in ts]
                want = max(cands, key=lambda q: sx * (q.x - sh.x))
                pole = want + (want - c).normalized() * 0.5
                off = pole - grips[sd]
                sol = (sx * off.x, off.y, off.z)
                el[sd] = tuple(b * (1 - k) + v * k for b, v in zip(base_sd[sd], sol))
        if kn and band_cfg is not None:
            build_band(t)
        return el, side, p, t

    # pôles des coudes calculés pour toutes les images, puis lissés dans le temps
    # (la vidéo boucle : lissage circulaire) — sinon le coude tremble là où le
    # bras est presque tendu (petit cercle, direction instable)
    if hp.get("even_elbow"):
        # hp["even_elbow"] = angle du coude (°) au départ : relevé de l'angle du coude
        # qui tire selon l'avancée, du bras presque tendu jusqu'en haut
        rows = []
        for f in range(start, start + (end - start) // (2 if both else 4) + 1):
            _, sd, p_, _ = pose(f)
            n_ = "Left" if sd == "L" else "Right"
            a_, b_, c_ = (sk @ skel.pose.bones[n_ + k_].head for k_ in ("UpperArm", "LowerArm", "Hand"))
            rows.append((p_, math.degrees((a_ - b_).angle(c_ - b_))))
        a0 = min(hp["even_elbow"], max(a for _, a in rows) - 0.5)
        tb = []
        for (pa, aa), (pb, ab) in zip(rows, rows[1:]):
            if not tb and ab <= a0 <= aa:
                tb.append((pa + (pb - pa) * (aa - a0) / max(aa - ab, 1e-9), a0))
            if tb and ab < tb[-1][1]:
                tb.append((pb, ab))
        remap["table"] = tb
        print("TRACTION coude", [(round(a, 3), round(b)) for a, b in tb[:3]], "…", tuple(round(x, 2) for x in tb[-1]))
    raw = {f: pose(f)[0] for f in range(start, end + 1)}
    fs = list(range(start, end))              # la dernière image = la première
    win = hp.get("elbow_smooth", 4)
    smooth = {}
    for i, f in enumerate(fs):
        acc = {"L": Vector(), "R": Vector()}
        wsum = 0.0
        for j in range(-win, win + 1):
            wt = 1.0 - abs(j) / (win + 1)
            g = fs[(i + j) % len(fs)]
            for s_ in "LR":
                acc[s_] += Vector(raw[g][s_]) * wt
            wsum += wt
        smooth[f] = {s_: tuple(acc[s_] / wsum) for s_ in "LR"}
    smooth[end] = smooth[start]

    def per_frame(f):
        f = min(max(int(f), start), end)
        el, side, p, t = pose(f, smooth[f])
        if hp.get("debug") and f in hp.get("debug_frames", (start, (start + end) // 4, (start + end) // 2)) and band_pts:
            # élastique : distance au corps le long des deux brins (mains et dessous
            # des genoux exclus, ils le touchent)
            evb = chin[0].evaluated_get(bpy.context.evaluated_depsgraph_get())
            strands = [(pa, pb) for path in band_pts for pa, pb in zip(path, path[1:])]
            kz_ = max((sk @ skel.pose.bones[f"{n_}LowerLeg"].head).z for n_ in ("Left", "Right"))
            best_b = (9.0, None)
            for v in evb.data.vertices:
                q = evb.matrix_world @ v.co
                if q.z < kz_ + 0.12 or q.z > bz - 0.05:
                    continue
                for a_, b_ in strands:
                    d_ = b_ - a_
                    u_ = max(0.0, min(1.0, (q - a_).dot(d_) / d_.length_squared))
                    dd = (q - (a_ + d_ * u_)).length
                    if dd < best_b[0]:
                        best_b = (dd, q)
            print("TRACTION", f, "élastique-corps", round(best_b[0] - hp["band"].get("radius", 0.011), 3),
                  tuple(round(x, 2) for x in best_b[1]) if best_b[1] is not None else ())
        if hp.get("debug") and f in hp.get("debug_frames", (start, (start + end) // 4, (start + end) // 2)):
            ev = chin[0].evaluated_get(bpy.context.evaluated_depsgraph_get())
            q = ev.matrix_world @ ev.data.vertices[chin[1]].co
            gap = min(math.hypot((ev.matrix_world @ ev.data.vertices[i].co).y - by,
                                 (ev.matrix_world @ ev.data.vertices[i].co).z - bz) for i in chin[2])
            print("TRACTION", f, "menton-barre z", round(q.z - bz, 3), "y", round(q.y - by, 3), "tête-axe barre", round(gap, 3))
            for s, n in (("L", "Left"), ("R", "Right")):
                sh = sk @ skel.pose.bones[f"{n}UpperArm"].head
                e = sk @ skel.pose.bones[f"{n}LowerArm"].head
                wr = sk @ skel.pose.bones[f"{n}Hand"].head
                ln = (wr - sh).normalized()
                bend = e - (sh + ln * (e - sh).dot(ln))
                print("TRACTION", f, "pli", s, "dehors", round((1 if s == "L" else -1) * bend.x * 100, 1), "arrière", round(bend.y * 100, 1), "haut", round(bend.z * 100, 1), "cm")
                print("TRACTION", f, side, round(p, 2), s, "coude-épaule", tuple(round(x, 3) for x in e - sh), "épaule-prise", round((grips[s] - sh).length, 3),
                      "coude", round(math.degrees((sh - e).angle(wr - e)), 1), "°",
                      "poignet-prise", round((wr - grips[s]).length, 3), "épaule", tuple(round(x, 3) for x in sh),
                      "voulu", tuple(round(x, 3) for x in s0[s] + t))
    print("TRACTION barre z", bz, "y", round(by, 3), "rayon", round(rad, 3),
          "angles", round(math.degrees(ang_bottom), 1), round(math.degrees(ang_top), 1))
    return per_frame


def back_ext(be, action, rig, skel):
    """Extension lombaire au banc à 45° (absente du pack) : pose debout de `action`
    figée (be["pose_frame"]), jambes tendues fixées sur un banc construit ici
    (plateau sous les pieds, cale-chevilles, coussin sous le pli de la hanche),
    inclinées de be["incline"] degrés ; le corps pivote autour des hanches, dos
    droit, de l'alignement avec les jambes jusqu'à be["bend"] degrés de flexion.
    Bras croisés sur la poitrine (mode cible, cibles liées au buste).
    be : {"hip": [x, y, z] des hanches, "incline", "bend", "frames", "cross":
    réglages des bras}."""
    sc = bpy.context.scene
    f0 = be.get("pose_frame", int(action.frame_range[0]))
    if be.get("frames"):
        action.use_frame_range = True
        action.frame_start, action.frame_end = 1, be["frames"]
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    sc.frame_set(f0)
    bpy.context.view_layer.update()
    basis = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    sk = skel.matrix_world
    J = lambda b: sk @ skel.pose.bones[b].head
    names = (("L", "Left"), ("R", "Right"))
    H0 = (J("LeftUpperLeg") + J("RightUpperLeg")) / 2
    zs = (J("LeftUpperArm").z + J("RightUpperArm").z) / 2
    # repères sur la peau (pose debout) : avant de la poitrine et des cuisses
    body = max((o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == skel),
               key=lambda o: len(o.data.vertices))
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    pts = [ev.matrix_world @ v.co for v in ev.data.vertices]

    def front_y(x, z, r=0.03):
        c = [q.y for q in pts if abs(q.x - x) < r and abs(q.z - z) < r]
        return min(c) if c else None
    # matériel de l'animation reprise (barre du développé…) masqué
    gear = bpy.data.collections.get("Gym · " + action.name)
    if gear:
        for o in gear.all_objects:
            o.hide_render = True
            o.hide_viewport = True
    # les contrôles de pied FK et IK n'ont pas la même orientation au repos : sans cette
    # correction, le pied se replie le long du tibia
    foot_w0 = {s: rig.matrix_world @ rig.pose.bones[f"foot_fk.{s}"].matrix
               @ rig.data.bones[f"foot_fk.{s}"].matrix_local.inverted() @ rig.data.bones[f"foot_ik.{s}"].matrix_local
               for s, _ in names}
    knee0 = {s: J(f"{n}LowerLeg") for s, n in names}
    ankle0 = {s: J(f"{n}Foot") for s, n in names}
    root = rig.pose.bones["root"]
    root_w0 = rig.matrix_world @ root.matrix
    for fc in _fcurves(action):
        fc.mute = True
    _mute_arm_fk(rig, action)
    for s, _ in names:
        rig.pose.bones[f"thigh_parent.{s}"]["IK_FK"] = 0.0
        rig.pose.bones[f"thigh_parent.{s}"]["pole_vector"] = True
        for mch in (f"MCH-foot_ik.parent.{s}", f"MCH-thigh_ik_target.parent.{s}"):
            if mch in rig.pose.bones:
                for c in rig.pose.bones[mch].constraints:
                    c.mute = True
    Ht = Vector(be.get("hip", (0.0, 0.0, 1.0)))
    inc = math.radians(be.get("incline", 45))
    bend = math.radians(be.get("bend", 90))

    def M(theta):
        """Pose debout -> scène, corps basculé vers l'avant de theta autour des hanches."""
        return Matrix.Translation(Ht) @ Matrix.Rotation(theta, 4, "X") @ Matrix.Translation(-H0)
    ML = M(inc)                                   # jambes : fixes
    # --- bras croisés : cibles des poignets dans la pose debout (gauche = +x,
    # avant = -y) ; le bras droit passe devant le gauche
    cr = be.get("cross", {})
    tgt0, fingers0, knuck0 = {}, {}, {}
    for s, sx, dz, dy in (("L", 1, cr.get("lz", -0.08), cr.get("ly", 0.035)),
                          ("R", -1, cr.get("rz", -0.12), cr.get("ry", 0.085))):
        x = -sx * cr.get("x", 0.1)
        z = zs + dz
        fy = front_y(x, z) or (J("UpperChest").y - 0.12)
        tgt0[s] = Vector((x, fy - dy, z))
        f_ = Vector((-sx * 0.6, 0.0, 0.8)).normalized()      # doigts vers l'épaule opposée
        a_ = Vector((-sx * 0.8, 0.0, -0.6)).normalized()     # jointures index -> annulaire
        if cr.get("flip"):
            a_ = -a_
        fingers0[s], knuck0[s] = f_, a_
    eo, ey, ez = cr.get("elbow", (0.35, -0.35, -0.45))
    # --- banc (pose debout, puis basculé avec les jambes)
    thigh_z = H0.z - be.get("pad_drop", 0.14)
    tfy = min(front_y(sx * 0.1, thigh_z) or 0.0 for sx in (1, -1))
    foot_y = (foot_w0["L"].translation.y + foot_w0["R"].translation.y) / 2
    ank_y = (ankle0["L"].y + ankle0["R"].y) / 2
    ank_z = (ankle0["L"].z + ankle0["R"].z) / 2
    parts = []
    for name, c, size, mat in (
            ("bext_pad", (0.0, tfy - 0.06, thigh_z), (0.5, 0.12, 0.22), "Gym · Upholstery"),
            ("bext_plate", (0.0, foot_y - 0.05, -0.025), (0.46, 0.36, 0.05), "Gym · Rubber"),
            ("bext_roller", (0.0, ank_y + 0.11, ank_z + 0.02), (0.42, 0.09, 0.09), "Gym · Upholstery"),
            # la poutre s'arrête derrière le coussin : plus haut, le buste la traverse en bas
            ("bext_beam", (0.0, tfy - 0.155, (thigh_z - 0.07) / 2), (0.07, 0.07, thigh_z + 0.03), "Gym · Graphite frame")):
        o = _box(name, c, size, mat)
        o.matrix_world = ML @ o.matrix_world
        parts.append(o)
    bpy.context.view_layer.update()
    # pieds du banc jusqu'au sol, sous le coussin et sous le plateau
    # (le pied avant part plus bas sur la poutre : la place du buste et des bras)
    for o, q in ((parts[0], ML @ Vector((0.0, tfy - 0.155, thigh_z - be.get("leg_below", 0.3)))),
                 (parts[1], parts[1].matrix_world.translation)):
        _box(o.name + "_leg", (0.0, q.y, q.z / 2), (0.07, 0.07, q.z), "Gym · Graphite frame")
    sc.frame_set(f0)

    def progress(f):
        u = (f - start) / max(end - start, 1)
        return math.sin(math.pi * u) ** 2

    inv = rig.matrix_world.inverted()

    def per_frame(f):
        f = min(max(int(f), start), end)
        for pb in rig.pose.bones:
            pb.matrix_basis = basis[pb.name]
        p = progress(f)
        Mb = M(inc + bend * p)
        root.matrix = inv @ (Mb @ root_w0)
        for s, n in names:
            rig.pose.bones[f"foot_ik.{s}"].matrix = inv @ (ML @ foot_w0[s])
            knee = ML @ knee0[s]
            fwd = ML.to_3x3() @ Vector((0, -0.5, 0))
            rig.pose.bones[f"thigh_ik_target.{s}"].matrix = Matrix.Translation(inv @ (knee + fwd))
        bpy.context.view_layer.update()
        # bras : cibles liées au buste
        R3 = Mb.to_3x3()
        for s, sx in (("L", 1), ("R", -1)):
            t = Mb @ tgt0[s]
            rig.pose.bones[f"hand_ik.{s}"].matrix = inv @ Matrix.Translation(t)
            rig.pose.bones[f"upper_arm_ik_target.{s}"].matrix = Matrix.Translation(
                inv @ (t + R3 @ Vector((sx * eo, ey, ez))))
        for _ in range(2):
            bpy.context.view_layer.update()
            for s, sx in (("L", 1), ("R", -1)):
                hb = rig.pose.bones[f"hand_ik.{s}"]
                a, b = _hand_axes(skel, s)
                A = (R3 @ knuck0[s]).normalized()
                B = (R3 @ fingers0[s]).normalized()
                B = (B - A * B.dot(A)).normalized()
                cur = Matrix((a, b, a.cross(b))).transposed()
                new = Matrix((A, B, A.cross(B))).transposed()
                mw = rig.matrix_world @ hb.matrix
                rot = (new @ cur.transposed()) @ mw.to_3x3()
                hb.matrix = inv @ (Matrix.Translation(mw.translation) @ rot.to_4x4())
        bpy.context.view_layer.update()
        if be.get("debug") and f in be.get("debug_frames", (start, (start + end) // 2)):
            for s, n in names:
                sh, e, wr = J(f"{n}UpperArm"), J(f"{n}LowerArm"), J(f"{n}Hand")
                hip, kn, an = J(f"{n}UpperLeg"), J(f"{n}LowerLeg"), J(f"{n}Foot")
                print("LOMBAIRES", f, round(p, 2), s, "genou", round(math.degrees((hip - kn).angle(an - kn)), 1),
                      "coude", round(math.degrees((sh - e).angle(wr - e)), 1),
                      "poignet-cible", round((wr - Mb @ tgt0[s]).length, 3),
                      "cheville", tuple(round(x, 3) for x in an), "tête", tuple(round(x, 3) for x in J("Head")))
    return per_frame


def back_lever(bl, action, rig, skel):
    """Back lever (absent du pack) : pose debout de `action` figée, suspendu à une
    barre construite ici, mains en pronation. Genoux montés en boule, le corps
    tourne de 270° en arrière autour des mains (passe sur le dos, puis tête en
    bas), les jambes se tendent : horizontale ventre vers le sol, bras derrière
    le corps (bl["arm_angle"] degrés), maintien, puis retour par le même chemin.
    bl : {"bar_z", "arm_angle", "straight": angle du coude (°), "frames",
    "keys": [[part de la vidéo, rotation (°), groupé 0-1], …], "tuck": {"hip",
    "knee"} (°)}."""
    sc = bpy.context.scene
    f0 = bl.get("pose_frame", int(action.frame_range[0]))
    if bl.get("frames"):
        action.use_frame_range = True
        action.frame_start, action.frame_end = 1, bl["frames"]
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    sc.frame_set(f0)
    bpy.context.view_layer.update()
    basis = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    hand_rot = {s: (rig.matrix_world @ rig.pose.bones[f"hand_fk.{s}"].matrix).to_quaternion() for s in ("L", "R")}
    sk = skel.matrix_world
    J = lambda b: sk @ skel.pose.bones[b].head
    names = (("L", "Left"), ("R", "Right"))
    s0 = {s: J(f"{n}UpperArm") for s, n in names}
    sc0 = (s0["L"] + s0["R"]) / 2
    gear = bpy.data.collections.get("Gym · " + action.name)
    if gear:
        for o in gear.all_objects:
            o.hide_render = True
            o.hide_viewport = True
    root = rig.pose.bones["root"]
    root_w0 = rig.matrix_world @ root.matrix
    for fc in _fcurves(action):
        fc.mute = True
    _mute_arm_fk(rig, action)
    # groupé : hanches et genoux pliés dans le plan avant-arrière du corps (genoux
    # droit devant, entre les bras ; pieds sous les fesses), jambes en mode FK
    tk = bl.get("tuck", {"hip": 115, "knee": 125})
    for s_, _ in names:
        rig.pose.bones[f"thigh_parent.{s_}"]["IK_FK"] = 1.0
    mw_ = rig.matrix_world

    def tuck(k):
        """Pose groupée (k de 0 à 1), le corps encore dans la pose debout."""
        if k <= 0:
            return
        for s_, n_ in names:
            # tk["foot"] (°) : pied tendu (signe +) ou fléchi (-) pendant le groupé
            for bn, joint, ang in ((f"thigh_fk.{s_}", f"{n_}UpperLeg", -math.radians(tk["hip"]) * k),
                                   (f"shin_fk.{s_}", f"{n_}LowerLeg", math.radians(tk["knee"]) * k),
                                   (f"foot_fk.{s_}", f"{n_}Foot", math.radians(tk.get("foot", 0)) * k)):
                if not ang:
                    continue
                pb = rig.pose.bones[bn]
                h = J(joint)
                m_ = mw_ @ pb.matrix
                pb.matrix = mw_.inverted() @ (Matrix.Translation(h) @ Matrix.Rotation(ang, 4, "X") @ Matrix.Translation(-h) @ m_)
                bpy.context.view_layer.update()
    al = math.radians(bl.get("arm_angle", 20))
    seg_d = sum((J(f"{n}LowerArm") - s0[s]).length + (J(f"{n}Hand") - J(f"{n}LowerArm")).length for s, n in names) / 2
    st = {"D": seg_d + 0.09}
    bz = bl.get("bar_z", 2.3)
    _pullup_bar(0.0, 0.0, bz, bl.get("bar_half", 0.8), bl.get("post_x", 0.8))
    inv = rig.matrix_world.inverted()
    axes = {s: Vector((1, 0, 0)) for s in ("L", "R")}
    half = (s0["L"].x - s0["R"].x) / 2
    keys = bl.get("keys", [[0, 0, 0], [0.08, 0, 0], [0.2, 0, 1], [0.42, -215, 1], [0.5, -270, 0],
                           [0.64, -270, 0], [0.72, -215, 1], [0.9, 0, 1], [0.97, 0, 0], [1, 0, 0]])

    def state(f):
        """(rotation du corps en radians, groupé 0-1) à l'image f."""
        u = (f - start) / max(end - start, 1)
        ph = bl.get("phases")
        if ph:
            # un seul mouvement continu : la rotation (0 -> -270°) avance d'un trait,
            # les genoux montent dès le début et se tendent sur la fin
            (a, b), (c, d) = ph["up"], ph["down"]
            if u <= a or u >= d:
                v = 0.0
            elif u < b:
                v = (u - a) / (b - a)
            elif u <= c:
                v = 1.0
            else:
                v = 1 - (u - c) / (d - c)
            v = v * v * (3 - 2 * v)
            r1, r2 = ph.get("tuck_in", 0.22), ph.get("tuck_out", 0.25)
            k1 = min(v / r1, 1.0)
            k2 = min((1 - v) / r2, 1.0)
            k = (k1 * k1 * (3 - 2 * k1)) * (k2 * k2 * (3 - 2 * k2))
            return math.radians(-270 * v), k
        for (ua, ta, ka), (ub, tb, kb) in zip(keys, keys[1:]):
            if ua <= u <= ub:
                v = (u - ua) / max(ub - ua, 1e-6)
                v = v * v * (3 - 2 * v)
                return math.radians(ta + (tb - ta) * v), ka + (kb - ka) * v
        return math.radians(keys[-1][1]), keys[-1][2]

    def arm_beta(theta):
        """Angle des bras (rad) : suit la rotation du corps puis s'arrête derrière le
        dos. Arrêt progressif (bl["arm_soft"] rad) : net, il donnait une saccade à
        tout le corps à mi-chemin de la montée et du retour."""
        top = math.pi + al
        x = -theta * top / math.pi * bl.get("arm_lead", 1.0)
        w = bl.get("arm_soft", 0.6)
        if x <= top - w:
            return x
        if x >= top + w:
            return top
        return x - (x - top + w) ** 2 / (4 * w)

    def arm_dir(theta):
        """Direction épaule -> main dans la pose debout (bras au-dessus de la tête au
        départ, derrière le dos à la fin) : angle beta depuis la verticale, vers l'avant."""
        # bl["arm_lead"] > 1 : les bras passent derrière le dos plus tôt dans la
        # rotation (le corps s'écarte de la barre quand les jambes groupées passent)
        beta = arm_beta(theta)
        return Vector((0.0, -math.sin(beta), math.cos(beta)))

    def pose(f, extra=0.0, thk=None):
        """Pose de l'image f (ou de thk = (rotation, groupé)) ; extra = haussement
        d'épaules ajouté (m)."""
        for pb in rig.pose.bones:
            pb.matrix_basis = basis[pb.name]
        th, k = thk if thk else state(f)
        bpy.context.view_layer.update()
        tuck(k)
        Rw = Matrix.Rotation(th, 4, "X")
        a_w = (Rw.to_3x3() @ arm_dir(th)).normalized()
        # épaules haussées (omoplates vers les mains) quand la barre passe au ras des
        # fessiers (bras le long du corps) : le buste s'écarte de la barre, les bras
        # gardent leur longueur
        beta = math.degrees(arm_beta(th))
        w_ = bl.get("shrug_width", 60)
        shrug = bl.get("shrug", 0.0) * max(0.0, math.cos(math.radians(beta - 180) / w_ * 90)) if abs(beta - 180) < w_ else 0.0
        shrug += extra
        sh_w = Vector((0.0, 0.0, bz)) - a_w * (st["D"] + shrug)
        Mb = Matrix.Translation(sh_w) @ Rw @ Matrix.Translation(-sc0)
        root.matrix = inv @ (Mb @ root_w0)
        bpy.context.view_layer.update()
        if shrug > 0:
            for s_ in ("L", "R"):
                pb = rig.pose.bones[f"shoulder.{s_}"]
                m_ = rig.matrix_world @ pb.matrix
                pb.matrix = inv @ (Matrix.Translation(a_w * shrug) @ m_)
            bpy.context.view_layer.update()
        R3 = Mb.to_3x3()
        grips = {"L": Vector((half, 0.0, bz)), "R": Vector((-half, 0.0, bz))}
        drive = {"bar_grip": list(a_w), "hole": "fingers"}
        el = {}
        for s, sx in (("L", 1), ("R", -1)):
            off = R3 @ Vector((sx * 0.15, 0.45, 0.0))
            el[s] = (sx * off.x, off.y, off.z)
        _grip_hands(sc, rig, skel, drive, (("L", 1), ("R", -1)), grips, hand_rot, {}, axes, el)
        bpy.context.view_layer.update()
        return th, k, beta, Mb, shrug

    body_o = max((o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == skel),
                 key=lambda o: len(o.data.vertices))

    def bar_gap():
        """Plus petite distance (m) entre le corps (mains et avant-bras exclus, qui
        tiennent la barre) et l'axe de la barre, et le point le plus proche."""
        ev = body_o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        segs_ = []
        for _, n_ in names:
            e_, w_ = J(f"{n_}LowerArm"), J(f"{n_}Hand")
            tip_ = sk @ skel.pose.bones[f"{n_}Middle3"].tail if f"{n_}Middle3" in skel.pose.bones else w_ + (w_ - e_).normalized() * 0.18
            segs_ += [(e_, w_, 0.065), (w_, tip_, 0.075)]
            if f"{n_}Thumb1" in skel.pose.bones:
                t1 = J(f"{n_}Thumb1")
                t3 = sk @ skel.pose.bones[f"{n_}Thumb3"].tail if f"{n_}Thumb3" in skel.pose.bones else t1
                segs_.append((t1, t3, 0.04))

        def near_arm(q):
            for a_, b_, r_ in segs_:
                d_ = b_ - a_
                t_ = max(0.0, min(1.0, (q - a_).dot(d_) / d_.length_squared))
                if (q - (a_ + d_ * t_)).length < r_:
                    return True
            return False
        cands = []
        for v in ev.data.vertices:
            q = ev.matrix_world @ v.co
            if abs(q.x) < half + 0.05:
                d_ = math.hypot(q.y, q.z - bz)
                if d_ < 0.15 and not near_arm(q):
                    cands.append((d_, q))
        cands.sort(key=lambda c: c[0])
        hand_k = ("Hand", "Thumb", "Index", "Middle", "Ring", "Pinky", "Little", "Palm", "LowerArm")
        bones = [(pbn.name, sk @ pbn.head, sk @ pbn.tail) for pbn in skel.pose.bones]
        for d_, q in cands[:400]:
            # os le plus proche du point : les points de la main (qui tient la barre)
            # sont ignorés
            nb = min(bones, key=lambda b: (q - (b[1] + (b[2] - b[1]) * max(0.0, min(1.0, (q - b[1]).dot(b[2] - b[1]) / max((b[2] - b[1]).length_squared, 1e-9))))).length)
            if not any(k_ in nb[0] for k_ in hand_k):
                return (d_, q)
        return (cands[400][0], cands[400][1]) if len(cands) > 400 else (0.15, None)

    def per_frame(f):
        f = min(max(int(f), start), end)
        th, k, beta, Mb, shrug = pose(f)
        # bl["clear"] (m) : écart minimal voulu entre le corps et l'axe de la barre ;
        # là où la barre passe au ras du corps (bras entre devant et derrière), le
        # haussement d'épaules est augmenté jusqu'à l'obtenir
        if st.get("extra") and st["extra"].get(f):
            th, k, beta, Mb, shrug = pose(f, st["extra"][f])
        if bl.get("debug") and f in bl.get("debug_frames", (start,)):
            gap, q = bar_gap()
            if q is not None:
                loc = Mb.inverted() @ q
                print("LEVIER", f, "contact en pose debout", tuple(round(x, 2) for x in loc), "beta", round(beta), "haussement", round(shrug, 3))
            print("LEVIER", f, "corps-axe barre", round(gap, 3), tuple(round(x, 2) for x in q) if q is not None else ())
            for s, n in names:
                sh, e, wr = J(f"{n}UpperArm"), J(f"{n}LowerArm"), J(f"{n}Hand")
                print("LEVIER", f, round(math.degrees(th)), round(k, 2), s, "coude", round(math.degrees((sh - e).angle(wr - e)), 1),
                      "épaule", tuple(round(x, 3) for x in sh), "tête", tuple(round(x, 3) for x in J("Head")),
                      "genou", tuple(round(x, 3) for x in J(f"{n}LowerLeg")), "pied", tuple(round(x, 3) for x in J(f"{n}Foot")))

    # distance épaule-prise réglée (dichotomie) pour que le coude soit à
    # bl["straight"] degrés : bras presque tendu, jamais verrouillé
    def elbow_at(D):
        st["D"] = D
        per_frame(start)
        return sum(math.degrees((J(f"{n}UpperArm") - J(f"{n}LowerArm")).angle(J(f"{n}Hand") - J(f"{n}LowerArm")))
                   for _, n in names) / 2
    lo_d, hi_d = st["D"] - 0.15, st["D"] + 0.05
    want = bl.get("straight", 175)
    for _ in range(bl.get("calib", 14)):
        mid = (lo_d + hi_d) / 2
        if elbow_at(mid) > want:
            hi_d = mid
        else:
            lo_d = mid
    st["D"] = (lo_d + hi_d) / 2
    print("LEVIER prise à", round(st["D"], 3), "m des épaules")
    if bl.get("scan"):
        # contrôle : écart corps-barre sur toute la rotation (groupé), tous les 3°
        worst = []
        for d in range(0, -271, -3):
            _th, _k, _b, Mb_, sh_ = pose(start, 0.0, (math.radians(d), 1.0 if d > -260 else 0.0))
            gap, _q = bar_gap()
            loc = Mb_.inverted() @ _q if _q is not None else sc0
            # contact repéré par rapport aux épaules (pose debout) : distance et partie
            parts = {}
            if _q is not None:
                for pbn in skel.pose.bones:
                    a_, b_ = sk @ pbn.head, sk @ pbn.tail
                    d_ = b_ - a_
                    t_ = max(0.0, min(1.0, (_q - a_).dot(d_) / max(d_.length_squared, 1e-9)))
                    parts[pbn.name] = (_q - (a_ + d_ * t_)).length
            worst.append((round(gap, 3), d, round(_b), round(sh_, 3), round((loc - sc0).length, 3),
                          min(parts, key=parts.get) if parts else ""))
        worst.sort()
        print("LEVIER balayage pire", worst[:5])
    # bl["clear"] (m) : écart minimal voulu entre le corps et l'axe de la barre.
    # Là où la barre passe au ras du corps (bras entre devant et derrière), le
    # haussement d'épaules nécessaire est cherché image par image, puis étalé dans
    # le temps (maximum glissant puis moyenne) : pas d'à-coup d'une image à l'autre
    need = bl.get("clear", 0.0)
    if need:
        raw = {}
        for f in range(start, end + 1):
            th, k, beta, Mb, shrug = pose(f)
            extra = 0.0
            if 60 < beta < 260:
                for _ in range(8):
                    gap, _q = bar_gap()
                    if gap >= need:
                        break
                    extra += need - gap + 0.005
                    pose(f, extra)
            raw[f] = extra
        w1, w2 = bl.get("clear_hold", 3), bl.get("clear_smooth", 4)
        fs = list(range(start, end + 1))
        mx = {f: max(raw[fs[min(max(i + j, 0), len(fs) - 1)]] for j in range(-w1, w1 + 1)) for i, f in enumerate(fs)}
        sm = {}
        for i, f in enumerate(fs):
            acc = wsum = 0.0
            for j in range(-w2, w2 + 1):
                wt = 1.0 - abs(j) / (w2 + 1)
                acc += mx[fs[min(max(i + j, 0), len(fs) - 1)]] * wt
                wsum += wt
            sm[f] = acc / wsum
        st["extra"] = sm
        print("LEVIER haussement ajouté max", round(max(sm.values()), 3), "aux images",
              [f for f in fs if sm[f] > 0.001][:1], "à", [f for f in fs if sm[f] > 0.001][-1:])
    return per_frame


def _ball(name, center, radius, rgb=(0.13, 0.17, 0.24)):
    """Swiss ball (sphère lisse) centré en `center`."""
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=radius)
    bm.to_mesh(me); bm.free()
    for p_ in me.polygons:
        p_.use_smooth = True
    mat = bpy.data.materials.new(name + "_mat")
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = 0.45
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location = center
    ob["frame_me"] = True                  # cadré par render_pack
    bpy.context.scene.collection.objects.link(ob)
    return ob


def ball_pike(bp_, action, rig, skel):
    """Pike au swiss ball (absent du pack) : position haute de la pompe de
    `action` figée (mains au sol, bras tendus, épaules au-dessus des mains),
    tibias posés sur un ballon construit ici. Les hanches montent (V inversé),
    jambes tendues, le ballon roule vers les mains, puis retour en planche.
    bp_ : {"radius": rayon du ballon, "pike": angle du buste au plus haut (°,
    depuis l'horizontale), "frames", "foot": pied tendu (°)}."""
    sc = bpy.context.scene
    f0 = bp_.get("pose_frame", int(action.frame_range[0]))
    if bp_.get("frames"):
        action.use_frame_range = True
        action.frame_start, action.frame_end = 1, bp_["frames"]
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    sc.frame_set(f0)
    bpy.context.view_layer.update()
    basis = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    sk = skel.matrix_world
    J = lambda b: sk @ skel.pose.bones[b].head
    names = (("L", "Left"), ("R", "Right"))
    S0 = (J("LeftUpperArm") + J("RightUpperArm")) / 2
    H0 = (J("LeftUpperLeg") + J("RightUpperLeg")) / 2
    A0 = (J("LeftFoot") + J("RightFoot")) / 2
    hand_w = {s: rig.matrix_world @ rig.pose.bones[f"hand_fk.{s}"].matrix for s, _ in names}
    elbow0 = {s: J(f"{n}LowerArm") for s, n in names}
    root = rig.pose.bones["root"]
    root_w0 = rig.matrix_world @ root.matrix
    for fc in _fcurves(action):
        fc.mute = True
    _mute_arm_fk(rig, action)
    for s, _ in names:
        rig.pose.bones[f"thigh_parent.{s}"]["IK_FK"] = 1.0
    st = {"dz": 0.0}
    T = math.hypot(H0.y - S0.y, H0.z - S0.z)
    # jambe tendue : longueur cuisse + tibia (hanche -> cheville)
    Lc = sum((J(f"{n}LowerLeg") - J(f"{n}UpperLeg")).length + (J(f"{n}Foot") - J(f"{n}LowerLeg")).length for _, n in names) / 2
    th_rest = math.atan2(H0.z - S0.z, H0.y - S0.y)
    R = bp_.get("radius", 0.3)
    hc = 2 * R + bp_.get("shin", 0.055)            # hauteur des chevilles posées sur le ballon
    def Sz():
        return S0 + Vector((0.0, 0.0, st["dz"]))

    def th0():
        # planche : corps droit des épaules aux chevilles posées sur le ballon
        return math.asin(max(-1.0, min(1.0, (hc + st.get("off", {}).get(start, 0.0) - Sz().z) / (T + Lc))))
    th1 = math.radians(bp_.get("pike", 65))
    ball = _ball("swiss_ball", (0.0, A0.y, R), R)
    inv = rig.matrix_world.inverted()

    def progress(f):
        u = (f - start) / max(end - start, 1)
        return math.sin(math.pi * u) ** 2

    def per_frame(f):
        f = min(max(int(f), start), end)
        for pb in rig.pose.bones:
            pb.matrix_basis = basis[pb.name]
        p = progress(f)
        t0 = th0()
        th = t0 + (th1 - t0) * p
        S = Sz()
        M = Matrix.Translation(S) @ Matrix.Rotation(th - th_rest, 4, "X") @ Matrix.Translation(-S0)
        root.matrix = inv @ (M @ root_w0)
        bpy.context.view_layer.update()
        P = S + Vector((0.0, T * math.cos(th), T * math.sin(th)))
        # point d'appui sur le tibia, bp_["contact_up"] m au-dessus de la cheville
        Lp = Lc - bp_.get("contact_up", 0.0)
        hcf = hc + st.get("off", {}).get(f, 0.0)
        sl = max(-1.0, min(1.0, (P.z - hcf) / Lp))
        thl = math.asin(sl)
        ank = P + Vector((0.0, Lc * math.cos(thl), -Lc * math.sin(thl)))
        cy = P.y + Lp * math.cos(thl)
        # jambes tendues vers le ballon : cuisse tournée autour de la hanche
        mw_ = rig.matrix_world
        for s, n in names:
            # genou tendu : tibia dans le prolongement de la cuisse
            h, k_, a = J(f"{n}UpperLeg"), J(f"{n}LowerLeg"), J(f"{n}Foot")
            d_th = math.atan2(k_.z - h.z, k_.y - h.y) - math.atan2(a.z - k_.z, a.y - k_.y)
            pbs = rig.pose.bones[f"shin_fk.{s}"]
            m_ = mw_ @ pbs.matrix
            pbs.matrix = mw_.inverted() @ (Matrix.Translation(k_) @ Matrix.Rotation(d_th, 4, "X") @ Matrix.Translation(-k_) @ m_)
            bpy.context.view_layer.update()
            h = J(f"{n}UpperLeg")
            a = J(f"{n}Foot")
            cur = math.atan2(a.z - h.z, a.y - h.y)
            want = math.atan2(-math.sin(thl), math.cos(thl))
            pb = rig.pose.bones[f"thigh_fk.{s}"]
            m_ = mw_ @ pb.matrix
            pb.matrix = mw_.inverted() @ (Matrix.Translation(h) @ Matrix.Rotation(want - cur, 4, "X") @ Matrix.Translation(-h) @ m_)
            bpy.context.view_layer.update()
            # pied tendu (dessus du pied sur le ballon)
            fa = bp_.get("foot", 0)
            if fa:
                pbf = rig.pose.bones[f"foot_fk.{s}"]
                a = J(f"{n}Foot")
                m_ = mw_ @ pbf.matrix
                pbf.matrix = mw_.inverted() @ (Matrix.Translation(a) @ Matrix.Rotation(math.radians(fa), 4, "X") @ Matrix.Translation(-a) @ m_)
                bpy.context.view_layer.update()
            # bp_["ankle"] = [planche, V inversé] : angle tibia / pied (°, 90 = pied à
            # angle droit), qui évolue pendant le mouvement ; appui sur les orteils
            if bp_.get("ankle"):
                a0_, a1_ = bp_["ankle"]
                want_a = a0_ + (a1_ - a0_) * p
                pbf = rig.pose.bones[f"foot_fk.{s}"]
                for _ in range(2):
                    k_, a = J(f"{n}LowerLeg"), J(f"{n}Foot")
                    t_ = J(f"{n}Toes")
                    cur_a = math.degrees((k_ - a).angle(t_ - a))
                    m_ = mw_ @ pbf.matrix
                    best = None
                    for sg in (1, -1):
                        pbf.matrix = mw_.inverted() @ (Matrix.Translation(a) @ Matrix.Rotation(sg * math.radians(want_a - cur_a), 4, "X") @ Matrix.Translation(-a) @ m_)
                        bpy.context.view_layer.update()
                        err = abs(math.degrees((J(f"{n}LowerLeg") - a).angle(J(f"{n}Toes") - a)) - want_a)
                        if best is None or err < best[0]:
                            best = (err, pbf.matrix.copy())
                    pbf.matrix = best[1]
                    bpy.context.view_layer.update()
        # mains fixes au sol, coudes comme dans la pompe
        for s, sx in (("L", 1), ("R", -1)):
            rig.pose.bones[f"hand_ik.{s}"].matrix = inv @ hand_w[s]
            rig.pose.bones[f"upper_arm_ik_target.{s}"].matrix = Matrix.Translation(
                inv @ (elbow0[s] + Vector((sx * 0.15, 0.3, 0.0))))
        bpy.context.view_layer.update()
        # le ballon roule sous le point d'appui (rotation = distance / rayon) ;
        # appui sur les orteils : sous la plante avant des pieds
        if bp_.get("ankle"):
            cy = sum((J(f"{n_}Toes") + sk @ skel.pose.bones[f"{n_}Toes"].tail).y / 2 for _, n_ in names) / 2
            if bp_.get("no_slip"):
                # le ballon roule sans glisser sous les pieds : les pieds avancent de D
                # (vers les mains), le centre de c avec c + R·sin(c/R) = D ; les pieds
                # passent sur l'avant du ballon au lieu de rester au sommet
                if f == start or "yt0" not in st:
                    st["yt0"] = cy
                D = st["yt0"] - cy
                lo_c, hi_c = 0.0, max(D, 0.0)
                for _ in range(40):
                    mid_c = (lo_c + hi_c) / 2
                    if mid_c + R * math.sin(mid_c / R) < D:
                        lo_c = mid_c
                    else:
                        hi_c = mid_c
                c_ = (lo_c + hi_c) / 2
                ball.location = (0.0, st["yt0"] - c_, R)
                ball.rotation_euler = (c_ / R, 0.0, 0.0)
                cy = None
        if cy is not None:
            ball.location = (0.0, cy, R)
            ball.rotation_euler = (-(cy - A0.y) / R, 0.0, 0.0)
        if bp_.get("debug") and f in bp_.get("debug_frames", (start,)):
            ah = (J("LeftFoot") + J("RightFoot")) / 2
            body_o = max((o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == skel),
                         key=lambda o: len(o.data.vertices))
            evb = body_o.evaluated_get(bpy.context.evaluated_depsgraph_get())
            c_ = Vector(ball.location)
            deep = max(((R - (evb.matrix_world @ v.co - c_).length), tuple(round(x, 2) for x in evb.matrix_world @ v.co))
                       for v in evb.data.vertices)
            print("PIKE", f, "enfoncement dans le ballon", round(deep[0] * 100, 1), "cm", deep[1])
            print("PIKE", f, round(p, 2), "buste", round(math.degrees(th), 1), "chevilles", tuple(round(x, 3) for x in ah),
                  "voulu", tuple(round(x, 3) for x in ank), "hanche", round(math.degrees((J("Spine") - J("LeftUpperLeg")).angle(J("LeftFoot") - J("LeftUpperLeg"))), 1),
                  "genou", round(math.degrees((J("LeftUpperLeg") - J("LeftLowerLeg")).angle(J("LeftFoot") - J("LeftLowerLeg"))), 1),
                  "coude", round(math.degrees((J("LeftUpperArm") - J("LeftLowerArm")).angle(J("LeftHand") - J("LeftLowerArm"))), 1))
    # épaules remontées pour des bras presque tendus (bp_["straight"] degrés)
    def elbow_at(dz):
        st["dz"] = dz
        per_frame(start)
        return sum(math.degrees((J(f"{n}UpperArm") - J(f"{n}LowerArm")).angle(J(f"{n}Hand") - J(f"{n}LowerArm")))
                   for _, n in names) / 2
    lo_, hi_ = 0.0, 0.15
    for _ in range(14):
        mid = (lo_ + hi_) / 2
        if elbow_at(mid) < bp_.get("straight", 172):
            lo_ = mid
        else:
            hi_ = mid
    st["dz"] = (lo_ + hi_) / 2
    print("PIKE épaules remontées de", round(st["dz"], 3))
    body_o = max((o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == skel),
                 key=lambda o: len(o.data.vertices))

    def depth():
        evb = body_o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        c_ = Vector(ball.location)
        return max(R - (evb.matrix_world @ v.co - c_).length for v in evb.data.vertices)
    # bp_["sink"] (m) : enfoncement voulu des jambes dans le ballon (il s'écrase un
    # peu) ; la hauteur d'appui est réglée image par image, puis lissée
    want_d = bp_.get("sink", 0.015)
    if want_d is not None:
        raw = {}
        st["off"] = {}
        for f in range(start, end + 1):
            off = 0.0
            for _ in range(4):
                st["off"][f] = off
                per_frame(f)
                d = depth()
                if abs(d - want_d) < 0.002:
                    break
                off += d - want_d
            raw[f] = off
        fs = list(range(start, end + 1))
        w2 = 3
        sm = {}
        for i_, f in enumerate(fs):
            acc = wsum = 0.0
            for k_ in range(-w2, w2 + 1):
                wt = 1.0 - abs(k_) / (w2 + 1)
                acc += raw[fs[min(max(i_ + k_, 0), len(fs) - 1)]] * wt
                wsum += wt
            sm[f] = acc / wsum
        st["off"] = sm
        print("PIKE hauteur d'appui ajustée de", round(min(sm.values()) * 100, 1), "à", round(max(sm.values()) * 100, 1), "cm")
    return per_frame


def band_pull(bp_, action, rig, skel):
    """Écarté à l'élastique (band pull apart, absent du pack) : pose debout de
    `action` figée, bras presque tendus devant soi à hauteur d'épaules, mains en
    pronation qui tiennent un élastique ; les bras s'écartent à l'horizontale
    jusqu'à ce que l'élastique touche la poitrine, puis reviennent.
    bp_ : {"frames", "straight": angle des coudes (°), "start": ouverture de
    départ (°), "z": hauteur des mains sous les épaules (m), "color"}."""
    sc = bpy.context.scene
    f0 = bp_.get("pose_frame", int(action.frame_range[0]))
    if bp_.get("frames"):
        action.use_frame_range = True
        action.frame_start, action.frame_end = 1, bp_["frames"]
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    sc.frame_set(f0)
    bpy.context.view_layer.update()
    basis = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    hand_rot = {s: (rig.matrix_world @ rig.pose.bones[f"hand_fk.{s}"].matrix).to_quaternion() for s in ("L", "R")}
    sk = skel.matrix_world
    J = lambda b: sk @ skel.pose.bones[b].head
    names = (("L", "Left"), ("R", "Right"))
    s0 = {s: J(f"{n}UpperArm") for s, n in names}
    gear = bpy.data.collections.get("Gym · " + action.name)
    if gear:
        for o in gear.all_objects:
            o.hide_render = True
            o.hide_viewport = True
    # avant de la poitrine (peau) à hauteur des mains : butée de l'élastique
    body = max((o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == skel),
               key=lambda o: len(o.data.vertices))
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    zh = (s0["L"].z + s0["R"].z) / 2 + bp_.get("z", -0.04)
    chest = [ev.matrix_world @ v.co for v in ev.data.vertices]
    chest_y = min(q.y for q in chest if abs(q.x) < 0.12 and abs(q.z - zh) < 0.03)
    body_b = body
    for fc in _fcurves(action):
        fc.mute = True
    _mute_arm_fk(rig, action)
    st = {"R": sum((J(f"{n}LowerArm") - s0[s]).length + (J(f"{n}Hand") - J(f"{n}LowerArm")).length for s, n in names) / 2 + 0.08}
    r_b = bp_.get("radius", 0.008)
    me_b = bpy.data.meshes.new("pull_band")
    band_ob = bpy.data.objects.new("pull_band", me_b)
    mat_b = bpy.data.materials.new("pull_band_mat")
    mat_b.use_nodes = True
    bsdf_b = next(n for n in mat_b.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    bsdf_b.inputs["Base Color"].default_value = (*bp_.get("color", (0.05, 0.22, 0.12)), 1)
    bsdf_b.inputs["Roughness"].default_value = 0.6
    me_b.materials.append(mat_b)
    sc.collection.objects.link(band_ob)
    a0 = math.radians(bp_.get("start", 5))
    eo, ey, ez = bp_.get("elbow", (0.15, 0.25, -0.4))

    def progress(f):
        u = (f - start) / max(end - start, 1)
        return math.sin(math.pi * u) ** 2

    def a1():
        # ouverture finale (bras alignés avec le corps) : l'élastique se plaque
        # contre la poitrine (voir plus bas)
        return math.radians(bp_.get("open", 85))

    def per_frame(f):
        f = min(max(int(f), start), end)
        for pb in rig.pose.bones:
            pb.matrix_basis = basis[pb.name]
        bpy.context.view_layer.update()
        p = progress(f)
        a = a0 + (a1() - a0) * p
        grips = {}
        for s, sx in (("L", 1), ("R", -1)):
            grips[s] = s0[s] + Vector((sx * st["R"] * math.sin(a), -st["R"] * math.cos(a), bp_.get("z", -0.04)))
        # poignets droits : la main prolonge l'avant-bras ; ligne des jointures
        # horizontale, perpendiculaire au bras (pouce vers l'intérieur au départ,
        # vers l'avant bras écartés) ; l'élastique sort du poing côté pouce
        inner = {}
        el = {s: (eo, ey, ez) for s in "LR"}
        for s, sx in (("L", 1), ("R", -1)):
            d_arm = (grips[s] - s0[s])
            d_arm.z = 0.0
            d_arm.normalize()
            inner[s] = d_arm.cross(Vector((0, 0, 1))) if s == "L" else Vector((0, 0, 1)).cross(d_arm)
            drive = {"bar_grip": [0, 0, -1], "hole": "fingers", "wrist_straight": True,
                     "knuckles": list(-inner[s])}
            _grip_hands(sc, rig, skel, drive, ((s, sx),), grips, hand_rot, {}, {s: inner[s]}, el)
        bpy.context.view_layer.update()
        # élastique : tendu entre les poings, un bout dépasse de chaque main
        hl0 = _fist_hole(skel, "L", 0.03, "fingers")
        hr0 = _fist_hole(skel, "R", 0.03, "fingers")
        # sortie du poing côté pouce, bout libre côté auriculaire
        ex = bp_.get("exit", 0.05)
        hl, hr = hl0 + inner["L"] * ex, hr0 + inner["R"] * ex
        d_ = (hl - hr).normalized()
        # élastique tendu entre les poings : là où la poitrine avance plus que la
        # ligne droite, il se plaque devant la peau (enveloppe convexe, vue de dessus)
        evb = body_b.evaluated_get(bpy.context.evaluated_depsgraph_get())
        zb = (hl.z + hr.z) / 2
        cl = r_b + 0.004
        pts2 = [(hr.x, hr.y), (hl.x, hl.y)]
        for v in evb.data.vertices:
            q = evb.matrix_world @ v.co
            if hr.x + 0.12 < q.x < hl.x - 0.12 and abs(q.z - zb) < r_b + 0.01:
                pts2.append((q.x, q.y - cl))
        pts2.sort()
        hull = []
        for pt in pts2:
            while len(hull) >= 2 and ((hull[-1][0] - hull[-2][0]) * (pt[1] - hull[-2][1])
                                      - (hull[-1][1] - hull[-2][1]) * (pt[0] - hull[-2][0])) <= 0:
                hull.pop()
            hull.append(pt)
        mid = [Vector((x_, y_, zb)) for x_, y_ in hull[1:-1]]
        _tube(band_ob, [hr0 - inner["R"] * ex, hr0, hr] + mid + [hl, hl0, hl0 - inner["L"] * ex], r_b)
        bpy.context.view_layer.update()
        if bp_.get("debug") and f in bp_.get("debug_frames", (start,)):
            for s, n in names:
                sh, e, wr = J(f"{n}UpperArm"), J(f"{n}LowerArm"), J(f"{n}Hand")
                fa_ = (wr - e).normalized()
                hb_ = (sk @ skel.pose.bones[f"{n}Middle1"].head - wr).normalized()
                print("ECARTE", f, s, "poignet plié", round(math.degrees(fa_.angle(hb_)), 1), "°")
                print("ECARTE", f, round(p, 2), s, "ouverture", round(math.degrees(a), 1), "coude",
                      round(math.degrees((sh - e).angle(wr - e)), 1), "élastique y", round((hl.y + hr.y) / 2, 3),
                      "poitrine y", round(chest_y, 3), "poignet-prise", round((wr - grips[s]).length, 3))

    # distance épaule-prise réglée (dichotomie) : coudes à bp_["straight"] degrés
    def elbow_at(R):
        st["R"] = R
        per_frame(start)
        return sum(math.degrees((J(f"{n}UpperArm") - J(f"{n}LowerArm")).angle(J(f"{n}Hand") - J(f"{n}LowerArm")))
                   for _, n in names) / 2
    lo_, hi_ = st["R"] - 0.2, st["R"] + 0.05
    want = bp_.get("straight", 170)
    for _ in range(14):
        mid = (lo_ + hi_) / 2
        if elbow_at(mid) > want:
            hi_ = mid
        else:
            lo_ = mid
    st["R"] = (lo_ + hi_) / 2
    print("ECARTE prise à", round(st["R"], 3), "m des épaules, ouverture finale", round(math.degrees(a1()), 1))
    return per_frame


def _band_loop(ob, centers, axis, verts, radius, clear=0.004):
    """Élastique en boucle autour de membres (ex. les deux cuisses) : dans le plan
    perpendiculaire à `axis` passant par le milieu des `centers`, enveloppe
    convexe des points de peau proches du plan, élargie de radius + clear."""
    c = sum(centers, Vector()) / len(centers)
    n = axis.normalized()
    u = (centers[0] - centers[-1])
    u = (u - n * u.dot(n)).normalized()
    v = n.cross(u)
    pts = []
    span = max((q - c).length for q in centers) + 0.16
    for q in verts:
        d = (q - c).dot(n)
        if abs(d) < 0.012:
            w = q - c - n * d
            if w.length < span:
                pts.append((w.dot(u), w.dot(v)))
    if len(pts) < 3:
        return
    pts = sorted(set(pts))
    def half(seq):
        h = []
        for pt in seq:
            while len(h) >= 2 and ((h[-1][0] - h[-2][0]) * (pt[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (pt[0] - h[-2][0])) <= 0:
                h.pop()
            h.append(pt)
        return h
    hull = half(pts)[:-1] + half(list(reversed(pts)))[:-1]
    # élargie vers l'extérieur
    cx = sum(x for x, _ in hull) / len(hull)
    cy = sum(y for _, y in hull) / len(hull)
    ring = []
    k = len(hull)
    for i, (x, y) in enumerate(hull):
        px, py = hull[i - 1]
        nx, ny = hull[(i + 1) % k]
        tx, ty = nx - px, ny - py
        ox, oy = ty, -tx
        ln = math.hypot(ox, oy) or 1.0
        ox, oy = ox / ln, oy / ln
        if (x - cx) * ox + (y - cy) * oy < 0:
            ox, oy = -ox, -oy
        ring.append(c + u * (x + ox * (radius + clear)) + v * (y + oy * (radius + clear)))
    _tube(ob, ring + [ring[0]], radius)


def _wrap_on_skin(ring, body_eval, radius, clear=0.003, step=0.01, passes=10, skip=()):
    """Élastique plaqué sur la peau : la boucle `ring` (points 3D, fermée) est
    redécoupée tous les `step` m, puis chaque point qui entre dans le corps (ou
    le frôle à moins de radius + clear) est repoussé hors de la peau, le long de
    la normale de la surface la plus proche. Renvoie (boucle, enfoncement max
    avant correction en m)."""
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromObject(body_eval, bpy.context.evaluated_depsgraph_get())
    mw = body_eval.matrix_world
    mwi = mw.inverted()
    pts = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        n = max(1, int((b - a).length / step))
        pts += [a.lerp(b, k / n) for k in range(n)]

    def depth(q):
        # points tenus dans un poing (skip = [(centre, rayon)]) : laissés tels quels
        if any((q - c_).length < r_ for c_, r_ in skip):
            return -1.0, None, None
        loc, nrm, _, d = bvh.find_nearest(mwi @ q)
        if loc is None:
            return 0.0, None, None
        loc_w = mw @ loc
        n_w = (mw.to_3x3().inverted().transposed() @ nrm).normalized()
        inside = (q - loc_w).dot(n_w) < 0
        dist = (q - loc_w).length
        return (dist + radius if inside else radius - dist), loc_w, n_w
    worst = max(depth(q)[0] for q in pts)
    for _ in range(passes):
        moved = False
        for i, q in enumerate(pts):
            d, loc_w, n_w = depth(q)
            if loc_w is not None and d > -clear:
                pts[i] = loc_w + n_w * (radius + clear)
                moved = True
        if not moved:
            break
        # lissage léger (pas de pointes) en gardant les points hors de la peau
        pts = [(pts[i - 1] + pts[i] * 2 + pts[(i + 1) % len(pts)]) / 4 for i in range(len(pts))]
    # dernières passes sans lissage : plus aucun point dans la peau
    for _ in range(3):
        for i, q in enumerate(pts):
            d, loc_w, n_w = depth(q)
            if loc_w is not None and d > -clear:
                pts[i] = loc_w + n_w * (radius + clear)
    return pts, worst


def _band_depth(ring, body_eval, radius, skip=()):
    """Enfoncement max (m) d'un tube de rayon `radius` suivant `ring` dans le corps."""
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromObject(body_eval, bpy.context.evaluated_depsgraph_get())
    mw = body_eval.matrix_world
    mwi = mw.inverted()
    worst = -9.0
    _band_depth.where = None
    for a, b in zip(ring, ring[1:] + ring[:1]):
        n = max(1, int((b - a).length / 0.005))
        for k in range(n):
            q = a.lerp(b, k / n)
            if any((q - c_).length < r_ for c_, r_ in skip):
                continue
            loc, nrm, _, _ = bvh.find_nearest(mwi @ q)
            if loc is None:
                continue
            loc_w = mw @ loc
            n_w = (mw.to_3x3().inverted().transposed() @ nrm).normalized()
            dist = (q - loc_w).length
            d = dist + radius if (q - loc_w).dot(n_w) < 0 else radius - dist
            if d > worst:
                worst = d
                _band_depth.where = q.copy()
    return worst


def _band_two(ob, legs, verts_of, radius, clear=0.004, body_eval=None):
    """Élastique en boucle autour de deux membres qui peuvent s'écarter : pour
    chaque membre, section de peau dans le plan perpendiculaire au membre
    (enveloppe convexe 2D, élargie de radius + clear), dont on garde le côté
    extérieur (opposé à l'autre membre) ; deux brins droits relient les deux
    côtés. legs = [(centre, axe), (centre, axe)]."""
    def hull2(pts):
        pts = sorted(set(pts))
        def half(seq):
            h = []
            for pt in seq:
                while len(h) >= 2 and ((h[-1][0] - h[-2][0]) * (pt[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (pt[0] - h[-2][0])) <= 0:
                    h.pop()
                h.append(pt)
            return h
        return half(pts)[:-1] + half(list(reversed(pts)))[:-1]
    halves = []
    for i, (c, ax) in enumerate(legs):
        n = ax.normalized()
        u = legs[1 - i][0] - c
        u = (u - n * u.dot(n)).normalized()
        v = n.cross(u)
        pts = []
        for q in verts_of[i]:
            d = (q - c).dot(n)
            if abs(d) < 0.02:
                w = q - c - n * d
                if w.length < 0.2:
                    pts.append((round(w.dot(u), 4), round(w.dot(v), 4)))
        if len(pts) < 6:
            return
        hull = hull2(pts)
        # élargie : chaque point repoussé depuis le centre de la section
        cx = sum(x for x, _ in hull) / len(hull)
        cy = sum(y for _, y in hull) / len(hull)
        ring = []
        for x, y in hull:
            dx, dy = x - cx, y - cy
            ln = math.hypot(dx, dy) or 1.0
            k = (ln + radius + clear) / ln
            ring.append((cx + dx * k, cy + dy * k))
        # côté extérieur : points d'abscisse u la plus faible, en partant du point
        # le plus haut (+v) vers le plus bas (-v) par l'extérieur
        top = max(range(len(ring)), key=lambda k_: ring[k_][1])
        bot = min(range(len(ring)), key=lambda k_: ring[k_][1])
        seq, k_ = [], top
        # sens de parcours qui passe par le point le plus extérieur
        out_k = min(range(len(ring)), key=lambda q_: ring[q_][0])
        step = 1
        k2 = top
        found = False
        for _ in range(len(ring)):
            if k2 == out_k:
                found = True
            if k2 == bot:
                break
            k2 = (k2 + 1) % len(ring)
        if not found:
            step = -1
        while True:
            seq.append(ring[k_])
            if k_ == bot:
                break
            k_ = (k_ + step) % len(ring)
        halves.append([c + u * x + v * y for x, y in seq])
    if len(halves) < 2:
        return
    a_, b_ = halves
    # raccordement sans croisement : sens de b_ qui donne les brins les plus courts
    l1 = (a_[-1] - b_[0]).length + (b_[-1] - a_[0]).length
    l2 = (a_[-1] - b_[-1]).length + (b_[0] - a_[0]).length
    if l2 < l1:
        b_ = list(reversed(b_))
    loop = a_ + b_
    info = {}
    if body_eval is not None:
        loop, info["before"] = _wrap_on_skin(loop, body_eval, radius)
        info["after"] = _band_depth(loop, body_eval, radius)
    _tube(ob, loop + [loop[0]], radius)
    return info


def clamshell(cs, action, rig, skel):
    """Clamshell à l'élastique (absent du pack) : pose debout de `action` couchée
    sur le côté droit sur un tapis, hanches pliées de cs["hip"]°, genoux de
    cs["knee"]°, pieds joints ; le genou du dessus s'ouvre (rotation de la jambe
    autour de l'axe hanche-cheville) jusqu'à cs["open"]°, élastique autour des
    cuisses. Bras du dessous sous la tête, main du dessus sur la hanche."""
    sc = bpy.context.scene
    f0 = cs.get("pose_frame", int(action.frame_range[0]))
    if cs.get("frames"):
        action.use_frame_range = True
        action.frame_start, action.frame_end = 1, cs["frames"]
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    sc.frame_set(f0)
    bpy.context.view_layer.update()
    basis = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    sk = skel.matrix_world
    J = lambda b: sk @ skel.pose.bones[b].head
    names = (("L", "Left"), ("R", "Right"))
    gear = bpy.data.collections.get("Gym · " + action.name)
    if gear:
        gear.hide_render = True              # hors du cadrage aussi
        for o in gear.all_objects:
            o.hide_render = True
            o.hide_viewport = True
    root = rig.pose.bones["root"]
    root_w0 = rig.matrix_world @ root.matrix
    hand_rot = {s: (rig.matrix_world @ rig.pose.bones[f"hand_fk.{s}"].matrix) for s, _ in names}
    s0 = {s: J(f"{n}UpperArm") for s, n in names}
    hip0 = {s: J(f"{n}UpperLeg") for s, n in names}
    for fc in _fcurves(action):
        fc.mute = True
    _mute_arm_fk(rig, action)
    for s, _ in names:
        rig.pose.bones[f"thigh_parent.{s}"]["IK_FK"] = 1.0
    mw_ = rig.matrix_world
    inv = mw_.inverted()
    body = max((o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == skel),
               key=lambda o: len(o.data.vertices))

    def rot_bone(bn, joint_pt, axis, ang):
        pb = rig.pose.bones[bn]
        m_ = mw_ @ pb.matrix
        pb.matrix = inv @ (Matrix.Translation(joint_pt) @ Matrix.Rotation(ang, 4, axis) @ Matrix.Translation(-joint_pt) @ m_)
        bpy.context.view_layer.update()

    lie = Matrix.Rotation(math.radians(-90), 4, "Y")     # couché sur le côté droit
    st = {"lift": 0.0}
    mat_ob = _box("clam_mat", (0.0, 0.0, -0.01), (2.2, 0.9, 0.02), "Gym · Rubber")
    me_b = bpy.data.meshes.new("clam_band")
    band_ob = bpy.data.objects.new("clam_band", me_b)
    mat_b = bpy.data.materials.new("clam_band_mat")
    mat_b.use_nodes = True
    bsdf_b = next(n for n in mat_b.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    bsdf_b.inputs["Base Color"].default_value = (*cs.get("color", (0.05, 0.22, 0.12)), 1)
    bsdf_b.inputs["Roughness"].default_value = 0.6
    me_b.materials.append(mat_b)
    sc.collection.objects.link(band_ob)

    def progress(f):
        u = (f - start) / max(end - start, 1)
        return math.sin(math.pi * u) ** 2

    def per_frame(f):
        f = min(max(int(f), start), end)
        for pb in rig.pose.bones:
            pb.matrix_basis = basis[pb.name]
        root.matrix = inv @ root_w0
        bpy.context.view_layer.update()
        p = progress(f)
        # jambes pliées dans la pose debout (avant = -y) : cuisses vers l'avant,
        # tibias vers l'arrière, pieds joints
        for s, n in names:
            sx = 1 if s == "L" else -1
            rot_bone(f"thigh_fk.{s}", J(f"{n}UpperLeg"), "X", -math.radians(cs.get("hip", 45)))
            rot_bone(f"shin_fk.{s}", J(f"{n}LowerLeg"), "X", math.radians(cs.get("knee", 90)))
            # jambes serrées : genou puis cheville ramenés près de l'axe du corps
            # (cuisse autour de l'axe avant-arrière à la hanche, tibia à la verticale
            # du genou)
            h, k_ = J(f"{n}UpperLeg"), J(f"{n}LowerLeg")
            v_ = k_ - h
            r_ = math.hypot(v_.x, v_.z)
            want_x = sx * cs.get("knee_x", 0.075) - h.x
            ang = math.atan2(want_x, -math.sqrt(max(r_ * r_ - want_x * want_x, 0.0))) - math.atan2(v_.x, v_.z)
            rot_bone(f"thigh_fk.{s}", h, "Y", ang)
            k_, a_ = J(f"{n}LowerLeg"), J(f"{n}Foot")
            w_ = a_ - k_
            ang = math.atan2(w_.x - (sx * cs.get("ankle_x", 0.06) - k_.x), w_.y)
            rot_bone(f"shin_fk.{s}", k_, "Z", ang)
        # jambe du dessus (gauche) : rotation autour de l'axe hanche-cheville
        ax = (J("LeftFoot") - J("LeftUpperLeg")).normalized()
        rot_bone("thigh_fk.L", J("LeftUpperLeg"), ax, -math.radians(cs.get("open", 40)) * p * cs.get("open_sign", 1))
        # corps couché, posé sur le tapis
        M = Matrix.Translation((0.0, 0.0, st["lift"])) @ lie
        root.matrix = inv @ (M @ root_w0)
        bpy.context.view_layer.update()
        R3 = M.to_3x3()
        # bras du dessous (droit) le long du sol au-dessus de la tête ; main du
        # dessus (gauche) sur la hanche
        hr = M @ (s0["R"] + Vector((cs.get("arm_side", 0.0), -0.06, cs.get("arm_up", 0.55))))
        hr.z = cs.get("hand_floor", 0.045)      # poignet juste au-dessus du tapis, main posée
        rig.pose.bones["hand_ik.R"].matrix = inv @ (Matrix.Translation(hr) @ (lie @ hand_rot["R"]).to_3x3().to_4x4())
        rig.pose.bones["upper_arm_ik_target.R"].matrix = Matrix.Translation(inv @ (M @ (s0["R"] + Vector(cs.get("arm_pole", (-0.1, 0.3, 0.3))))))
        hl = M @ (hip0["L"] + Vector(cs.get("hand_at", (0.07, -0.02, 0.06))))
        rig.pose.bones["hand_ik.L"].matrix = inv @ (Matrix.Translation(hl) @ (lie @ hand_rot["L"]).to_3x3().to_4x4())
        rig.pose.bones["upper_arm_ik_target.L"].matrix = Matrix.Translation(inv @ (M @ (s0["L"] + Vector((0.3, 0.4, -0.2)))))
        bpy.context.view_layer.update()
        # mains à plat : celle du dessus sur la hanche (doigts vers l'avant et le bas,
        # paume contre la peau), celle du dessous sur le tapis (dans le prolongement
        # du bras, paume vers le sol)
        for s, b_, a_ in (("L", cs.get("hand_dir", (-0.15, -0.75, -0.6)), (0.0, 0.6, -0.8)),
                          ("R", (0.0, 0.0, 1.0), (0.0, 1.0, 0.0))):
            B = (R3 @ Vector(b_)).normalized()
            A = R3 @ Vector(a_)
            A = (A - B * A.dot(B)).normalized()
            hb = rig.pose.bones[f"hand_ik.{s}"]
            for _ in range(2):
                a, b = _hand_axes(skel, s)
                cur = Matrix((a, b, a.cross(b))).transposed()
                new = Matrix((A, B, A.cross(B))).transposed()
                m_ = mw_ @ hb.matrix
                hb.matrix = inv @ Matrix.Translation(m_.translation) @ (new @ cur.transposed() @ m_.to_3x3()).to_4x4()
                bpy.context.view_layer.update()
        # élastique autour des deux cuisses, au-dessus des genoux
        ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        verts = [ev.matrix_world @ v.co for v in ev.data.vertices]
        fr_ = cs.get("band_at", 0.8)
        cL = J("LeftUpperLeg").lerp(J("LeftLowerLeg"), fr_)
        cR = J("RightUpperLeg").lerp(J("RightLowerLeg"), fr_)
        axis = ((J("LeftLowerLeg") - J("LeftUpperLeg")).normalized() + (J("RightLowerLeg") - J("RightUpperLeg")).normalized())
        # contour pris sur la peau des cuisses seulement (le mollet, plié contre
        # l'arrière de la cuisse, n'entre pas dans la boucle)
        segs_t = [(J(f"{n_}UpperLeg"), J(f"{n_}LowerLeg")) for _, n_ in names]
        segs_s = [(J(f"{n_}LowerLeg"), J(f"{n_}Foot")) for _, n_ in names]

        def seg_d(q, a_, b_):
            d_ = b_ - a_
            u_ = max(0.0, min(1.0, (q - a_).dot(d_) / d_.length_squared))
            return (q - (a_ + d_ * u_)).length

        def on_thigh(q):
            # peau de la cuisse : plus proche d'un fémur que de tout tibia (le
            # mollet, plié contre l'arrière de la cuisse, est écarté)
            dt = min(seg_d(q, a_, b_) for a_, b_ in segs_t)
            ds = min(seg_d(q, a_, b_) for a_, b_ in segs_s)
            return dt < 0.2 and dt < ds
        thigh_v = [q for q in verts if on_thigh(q)]
        _band_loop(band_ob, [cL, cR], axis, thigh_v, cs.get("radius", 0.009))
        if cs.get("debug") and f in cs.get("debug_frames", (start,)):
            # élastique contre le reste du corps (mollets…) : distance au tube
            ring = [band_ob.matrix_world @ v.co for v in band_ob.data.vertices]
            dmin = 9.0
            for _, n_ in names:
                a_, b_ = J(f"{n_}LowerLeg"), J(f"{n_}Foot")
                d_ = b_ - a_
                for q in ring:
                    u_ = max(0.0, min(1.0, (q - a_).dot(d_) / d_.length_squared))
                    dmin = min(dmin, (q - (a_ + d_ * u_)).length)
            print("CLAM", f, "élastique-axe du tibia", round(dmin * 100, 1), "cm")
        bpy.context.view_layer.update()
        if cs.get("debug") and f in cs.get("debug_frames", (start,)):
            print("CLAM", f, round(p, 2), "genou haut", tuple(round(x, 3) for x in J("LeftLowerLeg")),
                  "genou bas", tuple(round(x, 3) for x in J("RightLowerLeg")),
                  "pieds", round((J("LeftFoot") - J("RightFoot")).length, 3), "sol", round(min(q.z for q in verts), 3))

    # posé sur le tapis : point le plus bas du corps à z = 0 (pose de départ)
    per_frame(start)
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    st["lift"] = -min((ev.matrix_world @ v.co).z for v in ev.data.vertices)
    per_frame(start)
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    pts_ = [ev.matrix_world @ v.co for v in ev.data.vertices]
    lo_ = Vector((min(q.x for q in pts_), min(q.y for q in pts_)))
    hi_ = Vector((max(q.x for q in pts_), max(q.y for q in pts_)))
    # tapis sous le corps (un peu plus grand)
    mat_ob.location = ((lo_.x + hi_.x) / 2, (lo_.y + hi_.y) / 2, -0.01)
    mat_ob.scale = ((hi_.x - lo_.x + 0.3) / 2.2, (hi_.y - lo_.y + 0.3) / 0.9, 1.0)
    print("CLAM corps remonté de", round(st["lift"], 3))
    return per_frame


def fire_hydrant(fh, action, rig, skel):
    """Fire hydrant à l'élastique (absent du pack) : position de pompe de `action`
    figée, refaite à quatre pattes sur un tapis (bras presque tendus, mains sous
    les épaules, buste horizontal, cuisses verticales, tibias et dessus des pieds
    au sol). Le genou gauche se lève sur le côté (rotation de la jambe autour de
    l'axe du corps à la hanche, genou plié) jusqu'à fh["lift"]°, hanches fixes ;
    élastique en boucle autour des cuisses."""
    sc = bpy.context.scene
    f0 = fh.get("pose_frame", int(action.frame_range[0]))
    if fh.get("frames"):
        action.use_frame_range = True
        action.frame_start, action.frame_end = 1, fh["frames"]
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    sc.frame_set(f0)
    bpy.context.view_layer.update()
    basis = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    sk = skel.matrix_world
    J = lambda b: sk @ skel.pose.bones[b].head
    names = (("L", "Left"), ("R", "Right"))
    gear = bpy.data.collections.get("Gym · " + action.name)
    if gear:
        gear.hide_render = True
        for o in gear.all_objects:
            o.hide_render = True
            o.hide_viewport = True
    S0 = (J("LeftUpperArm") + J("RightUpperArm")) / 2
    H0 = (J("LeftUpperLeg") + J("RightUpperLeg")) / 2
    hand_w = {s: rig.matrix_world @ rig.pose.bones[f"hand_fk.{s}"].matrix for s, _ in names}
    elbow0 = {s: J(f"{n}LowerArm") for s, n in names}
    thigh_len = sum((J(f"{n}LowerLeg") - J(f"{n}UpperLeg")).length for _, n in names) / 2
    root = rig.pose.bones["root"]
    root_w0 = rig.matrix_world @ root.matrix
    for fc in _fcurves(action):
        fc.mute = True
    _mute_arm_fk(rig, action)
    for s, _ in names:
        rig.pose.bones[f"thigh_parent.{s}"]["IK_FK"] = 1.0
    mw_ = rig.matrix_world
    inv = mw_.inverted()
    T = math.hypot(H0.y - S0.y, H0.z - S0.z)
    th_rest = math.atan2(H0.z - S0.z, H0.y - S0.y)
    floor_z = min(m.translation.z for m in hand_w.values()) - 0.03
    hip_z = floor_z + thigh_len + fh.get("knee_pad", 0.06)
    st = {"dz": 0.0}
    body = max((o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == skel),
               key=lambda o: len(o.data.vertices))
    me_b = bpy.data.meshes.new("fh_band")
    band_ob = bpy.data.objects.new("fh_band", me_b)
    mat_b = bpy.data.materials.new("fh_band_mat")
    mat_b.use_nodes = True
    bsdf_b = next(n for n in mat_b.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    bsdf_b.inputs["Base Color"].default_value = (*fh.get("color", (0.05, 0.22, 0.12)), 1)
    bsdf_b.inputs["Roughness"].default_value = 0.6
    me_b.materials.append(mat_b)
    sc.collection.objects.link(band_ob)

    def rot_bone(bn, joint_pt, axis, ang):
        pb = rig.pose.bones[bn]
        m_ = mw_ @ pb.matrix
        pb.matrix = inv @ (Matrix.Translation(joint_pt) @ Matrix.Rotation(ang, 4, axis) @ Matrix.Translation(-joint_pt) @ m_)
        bpy.context.view_layer.update()

    def aim(bn, joint, tip, want):
        """Tourne l'os `bn` autour de `joint` pour que joint -> tip pointe vers `want`."""
        h, t_ = J(joint), J(tip)
        cur = (t_ - h).normalized()
        q = cur.rotation_difference(want.normalized())
        pb = rig.pose.bones[bn]
        m_ = mw_ @ pb.matrix
        pb.matrix = inv @ (Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ m_)
        bpy.context.view_layer.update()

    def progress(f):
        u = (f - start) / max(end - start, 1)
        return math.sin(math.pi * u) ** 2

    def per_frame(f):
        f = min(max(int(f), start), end)
        for pb in rig.pose.bones:
            pb.matrix_basis = basis[pb.name]
        bpy.context.view_layer.update()
        p = progress(f)
        S = S0 + Vector((0.0, 0.0, st["dz"]))
        th = math.asin(max(-1.0, min(1.0, (hip_z - S.z) / T)))
        M = Matrix.Translation(S) @ Matrix.Rotation(th - th_rest, 4, "X") @ Matrix.Translation(-S0)
        root.matrix = inv @ (M @ root_w0)
        bpy.context.view_layer.update()
        hw = fh.get("knee_x", 0.11)
        for s, n in names:
            sx = 1 if s == "L" else -1
            h = J(f"{n}UpperLeg")
            # cuisse verticale (genou sous la hanche, à la largeur des hanches)
            aim(f"thigh_fk.{s}", f"{n}UpperLeg", f"{n}LowerLeg", Vector((sx * hw - h.x, 0.0, -thigh_len)))
            # tibia vers l'arrière, posé au sol ; dessus du pied au sol
            k_ = J(f"{n}LowerLeg")
            aim(f"shin_fk.{s}", f"{n}LowerLeg", f"{n}Foot", Vector((0.0, 1.0, fh.get("shin_tilt", 0.0))))
            a_ = J(f"{n}Foot")
            aim(f"foot_fk.{s}", f"{n}Foot", f"{n}Toes", Vector((0.0, 1.0, fh.get("foot_tilt", -0.2))))
        # jambe gauche levée sur le côté : rotation autour de l'axe du corps (avant-
        # arrière) passant par la hanche, genou plié (le tibia suit)
        lift = math.radians(fh.get("lift", 70)) * p
        rot_bone("thigh_fk.L", J("LeftUpperLeg"), "Y", lift * fh.get("lift_sign", 1))
        # mains au sol, sous les épaules
        for s, sx in (("L", 1), ("R", -1)):
            rig.pose.bones[f"hand_ik.{s}"].matrix = inv @ hand_w[s]
            rig.pose.bones[f"upper_arm_ik_target.{s}"].matrix = Matrix.Translation(
                inv @ (elbow0[s] + Vector((sx * 0.1, 0.3, 0.0))))
        bpy.context.view_layer.update()
        # élastique autour des cuisses, au-dessus des genoux
        ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        verts = [ev.matrix_world @ v.co for v in ev.data.vertices]
        segs_t = [(J(f"{n_}UpperLeg"), J(f"{n_}LowerLeg")) for _, n_ in names]
        segs_s = [(J(f"{n_}LowerLeg"), J(f"{n_}Foot")) for _, n_ in names]

        def seg_d(q, a_, b_):
            d_ = b_ - a_
            u_ = max(0.0, min(1.0, (q - a_).dot(d_) / d_.length_squared))
            return (q - (a_ + d_ * u_)).length

        def on_thigh(q):
            dt = min(seg_d(q, a_, b_) for a_, b_ in segs_t)
            ds = min(seg_d(q, a_, b_) for a_, b_ in segs_s)
            return dt < 0.2 and dt < ds
        fr_ = fh.get("band_at", 0.7)
        legs_b, vsets = [], []
        for k_, (_, n_) in enumerate(names):
            a_, b_ = segs_t[k_]
            legs_b.append((a_.lerp(b_, fr_), b_ - a_))
            vsets.append([q for q in verts if on_thigh(q) and seg_d(q, a_, b_) <= min(seg_d(q, *segs_t[1 - k_]), 9.0)])
        info = _band_two(band_ob, legs_b, vsets, fh.get("radius", 0.009), body_eval=ev)
        if fh.get("debug") and info:
            w_ = _band_depth.where
            near_b = min(skel.pose.bones, key=lambda b: (w_ - (sk @ b.head)).length).name if w_ is not None else ""
            print("HYDRANT", f, "élastique dans le corps avant", round(info["before"] * 100, 1), "cm, après", round(info["after"] * 100, 1), "cm", near_b,
                  tuple(round(x, 3) for x in w_) if w_ is not None else "")
        bpy.context.view_layer.update()
        if fh.get("debug") and f in fh.get("debug_frames", (start,)):
            print("HYDRANT", f, "cheville gauche", tuple(round(x, 3) for x in J("LeftFoot")), "cheville droite", tuple(round(x, 3) for x in J("RightFoot")))
            print("HYDRANT", f, round(p, 2), "genou gauche", tuple(round(x, 3) for x in J("LeftLowerLeg")),
                  "genou droit", tuple(round(x, 3) for x in J("RightLowerLeg")), "hanche z", round(J("LeftUpperLeg").z, 3),
                  "sol", round(min(q.z for q in verts), 3), "coude",
                  round(math.degrees((J("LeftUpperArm") - J("LeftLowerArm")).angle(J("LeftHand") - J("LeftLowerArm"))), 1))

    # épaules remontées pour des bras presque tendus
    def elbow_at(dz):
        st["dz"] = dz
        per_frame(start)
        return sum(math.degrees((J(f"{n}UpperArm") - J(f"{n}LowerArm")).angle(J(f"{n}Hand") - J(f"{n}LowerArm")))
                   for _, n in names) / 2
    lo_, hi_ = 0.0, 0.2
    for _ in range(14):
        mid = (lo_ + hi_) / 2
        if elbow_at(mid) < fh.get("straight", 170):
            lo_ = mid
        else:
            hi_ = mid
    st["dz"] = (lo_ + hi_) / 2
    per_frame(start)
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    pts_ = [ev.matrix_world @ v.co for v in ev.data.vertices]
    lo2 = Vector((min(q.x for q in pts_), min(q.y for q in pts_)))
    hi2 = Vector((max(q.x for q in pts_), max(q.y for q in pts_)))
    mat_ob = _box("fh_mat", ((lo2.x + hi2.x) / 2, (lo2.y + hi2.y) / 2, floor_z - 0.01),
                  (hi2.x - lo2.x + 0.5, hi2.y - lo2.y + 0.3, 0.02), "Gym · Rubber")
    print("HYDRANT épaules remontées de", round(st["dz"], 3), "sol à", round(floor_z, 3), "corps le plus bas", round(min(q.z for q in pts_), 3))
    return per_frame


def glute_bridge(gb, action, rig, skel):
    """Pont fessier au sol (absent du pack) : pose du hip thrust (`action`) figée,
    allongée sur un tapis. Épaules fixes au sol, buste rigide qui pivote autour
    des épaules ; pieds à plat, fixes (jambes en mode cible) ; les hanches
    montent jusqu'à l'alignement épaules-hanches-genoux (tibias verticaux), puis
    redescendent sans toucher le sol (gb["low"] = part de la hauteur gardée en
    bas). Tête posée (cou fléchi pour compenser), bras au sol le long du corps.
    Élastique au-dessus des genoux, plaqué sur la peau."""
    sc = bpy.context.scene
    f0 = gb.get("pose_frame", int(action.frame_range[0]))
    if gb.get("frames"):
        action.use_frame_range = True
        action.frame_start, action.frame_end = 1, gb["frames"]
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    sc.frame_set(f0)
    bpy.context.view_layer.update()
    basis = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    sk = skel.matrix_world
    J = lambda b: sk @ skel.pose.bones[b].head
    names = (("L", "Left"), ("R", "Right"))
    gear = bpy.data.collections.get("Gym · " + action.name)
    if gear:
        gear.hide_render = True
        for o in gear.all_objects:
            o.hide_render = True
            o.hide_viewport = True
    S0 = (J("LeftUpperArm") + J("RightUpperArm")) / 2
    H0 = (J("LeftUpperLeg") + J("RightUpperLeg")) / 2
    T = (H0 - S0).length
    thigh = sum((J(f"{n}LowerLeg") - J(f"{n}UpperLeg")).length for _, n in names) / 2
    shin = sum((J(f"{n}Foot") - J(f"{n}LowerLeg")).length for _, n in names) / 2
    foot_w0 = {s: rig.matrix_world @ rig.pose.bones[f"foot_fk.{s}"].matrix for s, _ in names}
    hand_x = {s: J(f"{n}Hand").x for s, n in names}
    root = rig.pose.bones["root"]
    root_w0 = rig.matrix_world @ root.matrix
    for fc in _fcurves(action):
        fc.mute = True
    _mute_arm_fk(rig, action)
    for s, _ in names:
        rig.pose.bones[f"thigh_parent.{s}"]["IK_FK"] = 0.0
        rig.pose.bones[f"thigh_parent.{s}"]["pole_vector"] = True
        for mch in (f"MCH-foot_ik.parent.{s}", f"MCH-thigh_ik_target.parent.{s}"):
            if mch in rig.pose.bones:
                for c in rig.pose.bones[mch].constraints:
                    c.mute = True
    mw_ = rig.matrix_world
    inv = mw_.inverted()
    body = max((o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == skel),
               key=lambda o: len(o.data.vertices))
    st = {"sz": gb.get("shoulder_z", 0.1), "hz_low": gb.get("hip_z_low", 0.11)}
    ank_z = gb.get("ankle_z", 0.1)
    knee_z = ank_z + shin
    # en haut : épaules, hanches et genoux alignés
    def top_angle():
        return math.asin(max(-1.0, min(1.0, (knee_z - st["sz"]) / (T + thigh))))
    me_b = bpy.data.meshes.new("gb_band")
    band_ob = bpy.data.objects.new("gb_band", me_b)
    mat_b = bpy.data.materials.new("gb_band_mat")
    mat_b.use_nodes = True
    bsdf_b = next(n for n in mat_b.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    bsdf_b.inputs["Base Color"].default_value = (*gb.get("color", (0.05, 0.22, 0.12)), 1)
    bsdf_b.inputs["Roughness"].default_value = 0.6
    me_b.materials.append(mat_b)
    sc.collection.objects.link(band_ob)
    band_ob.hide_render = band_ob.hide_viewport = not gb.get("band", True)   # "band": false : sans élastique

    def aim(bn, joint, tip, want):
        h, t_ = J(joint), J(tip)
        q = (t_ - h).normalized().rotation_difference(want.normalized())
        pb = rig.pose.bones[bn]
        m_ = mw_ @ pb.matrix
        pb.matrix = inv @ (Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ m_)
        bpy.context.view_layer.update()

    def progress(f):
        u = (f - start) / max(end - start, 1)
        s_ = math.sin(math.pi * u) ** 2
        return s_ * (2 - s_)                       # temps d'arrêt en haut

    def geometry():
        th1 = top_angle()
        th0 = math.asin(max(-1.0, min(1.0, (st["hz_low"] - st["sz"]) / T)))
        # pieds : sous les genoux de la position haute
        Sw = Vector((0.0, S0.y, st["sz"]))
        knee_top = Sw + Vector((0.0, -math.cos(th1), math.sin(th1))) * (T + thigh)
        return th0, th1, Sw, knee_top

    def per_frame(f):
        f = min(max(int(f), start), end)
        for pb in rig.pose.bones:
            pb.matrix_basis = basis[pb.name]
        bpy.context.view_layer.update()
        p = progress(f)
        th0, th1, Sw, knee_top = geometry()
        lo = gb.get("low", 0.12)
        th = th0 + (th1 - th0) * (lo + (1 - lo) * p)
        want = Vector((0.0, -math.cos(th), math.sin(th)))
        q = (H0 - S0).normalized().rotation_difference(want)
        M = Matrix.Translation(Sw) @ q.to_matrix().to_4x4() @ Matrix.Translation(-S0)
        root.matrix = inv @ (M @ root_w0)
        bpy.context.view_layer.update()
        # tête posée au sol : cou orienté vers l'arrière, à plat
        aim("neck", "Neck", "Head", Vector((0.0, 1.0, gb.get("neck_up", 0.25))))
        # pieds à plat, fixes ; genoux vers le haut
        for s, n in names:
            sx = 1 if s == "L" else -1
            fw = foot_w0[s]
            rot = fw.to_3x3()                      # pieds à plat (comme au hip thrust)
            pos = Vector((sx * gb.get("foot_x", abs(fw.translation.x)), knee_top.y + gb.get("foot_y", 0.0), ank_z))
            rig.pose.bones[f"foot_ik.{s}"].matrix = inv @ (Matrix.Translation(pos) @ rot.to_4x4())
            rig.pose.bones[f"thigh_ik_target.{s}"].matrix = Matrix.Translation(
                inv @ (Vector((sx * gb.get("knee_x", 0.15), knee_top.y, knee_z + 0.6))))
        bpy.context.view_layer.update()
        # pieds à plat : pied pivoté autour de la cheville (axe gauche-droite) jusqu'à
        # ce que les orteils soient au niveau voulu (gb["toe_drop"] sous la cheville)
        for s, n in names:
            pb = rig.pose.bones[f"foot_ik.{s}"]
            for _ in range(3):
                a_, t_ = J(f"{n}Foot"), J(f"{n}Toes")
                d_ = t_ - a_
                cur = math.atan2(d_.z, -d_.y)
                want_a = math.atan2(-gb.get("toe_drop", 0.07), math.hypot(d_.y, d_.z))
                m_ = mw_ @ pb.matrix
                piv = m_.translation
                pb.matrix = inv @ (Matrix.Translation(piv) @ Matrix.Rotation(cur - want_a, 4, "X") @ Matrix.Translation(-piv) @ m_)
                bpy.context.view_layer.update()
        # bras au sol le long du corps, paumes vers le bas, doigts vers les pieds
        # mains immobiles : posées une fois pour toutes à hauteur des hanches en bas
        if "hy" not in st or f == start:
            st["hy"] = (J("LeftUpperLeg").y + J("RightUpperLeg").y) / 2 + gb.get("hand_y", 0.1)
        hy = st["hy"]
        for s, sx in (("L", 1), ("R", -1)):
            hb = rig.pose.bones[f"hand_ik.{s}"]
            hb.matrix = inv @ Matrix.Translation(Vector((sx * gb.get("hand_x", 0.3), hy, gb.get("hand_z", 0.03))))
            rig.pose.bones[f"upper_arm_ik_target.{s}"].matrix = Matrix.Translation(
                inv @ Vector((sx * 0.6, hy + 0.2, 0.0)))
        for _ in range(2):
            bpy.context.view_layer.update()
            for s, sx in (("L", 1), ("R", -1)):
                hb = rig.pose.bones[f"hand_ik.{s}"]
                a, b = _hand_axes(skel, s)
                A = Vector((sx, 0.0, 0.0))                 # index -> annulaire vers l'extérieur
                B = Vector((0.0, -1.0, 0.0))               # doigts vers les pieds
                cur = Matrix((a, b, a.cross(b))).transposed()
                new = Matrix((A, B, A.cross(B))).transposed()
                mw = mw_ @ hb.matrix
                rot = (new @ cur.transposed()) @ mw.to_3x3()
                hb.matrix = inv @ (Matrix.Translation(mw.translation) @ rot.to_4x4())
        bpy.context.view_layer.update()
        # élastique au-dessus des genoux
        ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        verts = [ev.matrix_world @ v.co for v in ev.data.vertices]
        segs_t = [(J(f"{n_}UpperLeg"), J(f"{n_}LowerLeg")) for _, n_ in names]
        segs_s = [(J(f"{n_}LowerLeg"), J(f"{n_}Foot")) for _, n_ in names]

        def seg_d(q_, a_, b_):
            d_ = b_ - a_
            u_ = max(0.0, min(1.0, (q_ - a_).dot(d_) / d_.length_squared))
            return (q_ - (a_ + d_ * u_)).length
        fr_ = gb.get("band_at", 0.8)
        legs_b, vsets = [], []
        for k_ in range(2):
            a_, b_ = segs_t[k_]
            legs_b.append((a_.lerp(b_, fr_), b_ - a_))
            vsets.append([q_ for q_ in verts if seg_d(q_, a_, b_) < 0.2
                          and seg_d(q_, a_, b_) < min(seg_d(q_, *segs_s[0]), seg_d(q_, *segs_s[1]))
                          and seg_d(q_, a_, b_) <= seg_d(q_, *segs_t[1 - k_])])
        info = _band_two(band_ob, legs_b, vsets, gb.get("radius", 0.009), body_eval=ev)
        bpy.context.view_layer.update()
        if gb.get("debug") and f in gb.get("debug_frames", (start,)) and info and _band_depth.where is not None:
            w_ = _band_depth.where
            for k_, (c_, ax_) in enumerate(legs_b):
                n_ = ax_.normalized()
                u_ = legs_b[1 - k_][0] - c_
                u_ = (u_ - n_ * u_.dot(n_)).normalized()
                v_ = n_.cross(u_)
                d_ = w_ - c_
                print("PONT", f, "pire point / cuisse", k_, "axe", round(d_.dot(n_) * 100, 1), "vers l'autre", round(d_.dot(u_) * 100, 1),
                      "côté", round(d_.dot(v_) * 100, 1), "cm")
        if gb.get("debug") and f in gb.get("debug_frames", (start,)):
            k_ang = math.degrees((J("LeftUpperLeg") - J("LeftLowerLeg")).angle(J("LeftFoot") - J("LeftLowerLeg")))
            ev2 = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
            fz = [ev2.matrix_world @ v.co for v in ev2.data.vertices]
            print("PONT", f, "pieds : plus bas", round(min(q_.z for q_ in fz if q_.y < J("LeftFoot").y + 0.05), 3),
                  "orteils z", round(J("LeftToes").z, 3))
            print("PONT", f, round(p, 2), "buste", round(math.degrees(th), 1), "hanches z", round(H0.z, 3),
                  "hanche", tuple(round(x, 3) for x in J("Hips")), "genou", round(k_ang, 1), "°", "sol", round(min(q_.z for q_ in verts), 3),
                  "élastique dans le corps", round(info.get("after", 0) * 100, 1) if info else "", "cm",
                  min(skel.pose.bones, key=lambda b_: (_band_depth.where - (sk @ b_.head)).length).name if info and _band_depth.where is not None else "",
                  "cheville", tuple(round(x, 3) for x in J("LeftFoot")))

    # hauteur des épaules : le haut du dos touche le tapis (z = 0) en bas
    for _ in range(2):
        per_frame(start)
        ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        st["sz"] -= min((ev.matrix_world @ v.co).z for v in ev.data.vertices)
    per_frame(start)
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    pts_ = [ev.matrix_world @ v.co for v in ev.data.vertices]
    lo2 = Vector((min(q_.x for q_ in pts_), min(q_.y for q_ in pts_)))
    hi2 = Vector((max(q_.x for q_ in pts_), max(q_.y for q_ in pts_)))
    _box("gb_mat", ((lo2.x + hi2.x) / 2, (lo2.y + hi2.y) / 2, -0.01),
         (hi2.x - lo2.x + 0.4, hi2.y - lo2.y + 0.3, 0.02), "Gym · Rubber")
    print("PONT épaules à", round(st["sz"], 3))
    return per_frame


def arnold(ar, action, rig, skel):
    """Arnold press refait à partir du développé assis aux haltères du pack : en
    bas, mains devant le visage (ar["low"] = [x, y, z] du poignet gauche, en
    miroir à droite), paumes vers soi, coudes devant le corps ; en montant, les
    mains rejoignent la trajectoire du pack en tournant d'un demi-tour (paumes
    vers l'avant en haut). Avancée p = hauteur des mains dans l'animation (0 en
    bas, 1 en haut) ; la rotation et le déplacement se font ensemble, sur
    ar["blend"] (part de la montée). Haltères : suivent les poings (animation
    d'origine retirée). ar["elbow_low"] = pôle des coudes en bas [dehors, avant,
    bas] depuis le poignet."""
    sc = bpy.context.scene
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    names = (("L", "Left"), ("R", "Right"))
    gear = bpy.data.collections.get("Gym · " + action.name)
    dbs = {}
    if gear:
        for o in gear.all_objects:
            if "Left dumbbell" in o.name:
                dbs["L"] = o
            elif "Right dumbbell" in o.name:
                dbs["R"] = o
    hand_m, elbow, shoulder, db_m, thumb = {}, {}, {}, {}, {}
    for f in range(start, end + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        sk = skel.matrix_world
        hand_m[f], elbow[f], shoulder[f], db_m[f] = {}, {}, {}, {}
        for s, n in names:
            hand_m[f][s] = sk @ skel.pose.bones[f"{n}Hand"].matrix
            elbow[f][s] = sk @ skel.pose.bones[f"{n}LowerArm"].head
            shoulder[f][s] = sk @ skel.pose.bones[f"{n}UpperArm"].head
            if s in dbs:
                db_m[f][s] = dbs[s].matrix_world.copy()
            if f == start:
                thumb[s] = sk @ skel.pose.bones[f"{n}Thumb1"].tail
    # haltère dans le repère de la main (le pack la tient : position relative fixe)
    rel = {s: hand_m[start][s].inverted() @ db_m[start][s] for s in dbs}
    for o in dbs.values():
        o.animation_data_clear()
    zs = [(hand_m[f]["L"].translation.z + hand_m[f]["R"].translation.z) / 2 for f in range(start, end + 1)]
    z0, z1 = min(zs), max(zs)
    # avancée dans le temps (pas en hauteur : la hauteur accélère au milieu et la
    # rotation sautait) : 0 → 1 de linéairement entre le départ et l'arrivée en haut
    hp_ = [(z - z0) / max(z1 - z0, 1e-6) for z in zs]
    lo_, hi_ = ar.get("thresholds", (0.02, 0.98))
    prog = {}
    n_ = len(hp_)
    i = 0
    while i < n_:
        if lo_ < hp_[i] < hi_:
            a = i
            while i < n_ and lo_ < hp_[i] < hi_:
                i += 1
            b = i
            up = hp_[b - 1] > hp_[a]
            for k in range(a, b):
                t = (k - a + 1) / (b - a + 1)
                prog[start + k] = t if up else 1 - t
        else:
            prog[start + i] = 0.0 if hp_[i] <= lo_ else 1.0
            i += 1
    _mute_arm_fk(rig, action)
    inv = rig.matrix_world.inverted()
    lx, ly, lz = ar.get("low", (0.15, -0.12, 1.17))
    low = {"L": Vector((lx, ly, lz)), "R": Vector((-lx, ly, lz))}
    blend = ar.get("blend", 1.0)
    ex, ey, ez = ar.get("elbow_low", (0.05, 0.3, 0.5))
    # sens du demi-tour : à mi-chemin les paumes se font face (pouces vers l'arrière)
    turn = {}
    for s, _ in names:
        hm = hand_m[start][s]
        axis = (hm.translation - elbow[start][s]).normalized()
        t = thumb[s] - hm.translation
        turn[s] = 1 if (Matrix.Rotation(math.pi / 2, 3, axis) @ t).y > 0 else -1

    def per_frame(f):
        f = min(max(int(f), start), end)
        p = prog[f]
        w = min(p / blend, 1.0)
        w = w * w * (3 - 2 * w)
        for s, n in names:
            sx = 1 if s == "L" else -1
            hm = hand_m[f][s]
            axis = (hm.translation - elbow[f][s]).normalized()
            # demi-tour (paumes vers soi en bas) autour de l'avant-bras
            rot = Matrix.Rotation(turn[s] * math.pi * (1 - w), 3, axis) @ hm.to_3x3()
            pos = hm.translation + (low[s] - hand_m[start][s].translation) * (1 - w)
            rig.pose.bones[f"hand_ik.{s}"].matrix = inv @ (Matrix.Translation(pos) @ rot.to_4x4())
            mid = (shoulder[f][s] + hm.translation) / 2
            top = elbow[f][s] + (elbow[f][s] - mid).normalized() * 0.4 - hm.translation
            bot = Vector((sx * ex, -ey, -ez))
            pole = pos + bot * (1 - w) + top * w
            rig.pose.bones[f"upper_arm_ik_target.{s}"].matrix = Matrix.Translation(inv @ pole)
        bpy.context.view_layer.update()
        sk = skel.matrix_world
        for s, n in names:
            if s in dbs:
                dbs[s].matrix_world = (sk @ skel.pose.bones[f"{n}Hand"].matrix) @ rel[s]
        if ar.get("debug") and f in ar.get("debug_frames", (start, (start + end) // 4, (start + end) // 2)):
            from mathutils.kdtree import KDTree
            dg = bpy.context.evaluated_depsgraph_get()
            body_o = max((o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == skel),
                         key=lambda o: len(o.data.vertices))
            ev = body_o.evaluated_get(dg)
            zh = (sk @ skel.pose.bones["Head"].head).z - 0.12
            head = [ev.matrix_world @ v.co for v in ev.data.vertices]
            head = [q for q in head if q.z > zh and abs(q.x) < 0.13]
            kd = KDTree(len(head))
            for i, q in enumerate(head):
                kd.insert(q, i)
            kd.balance()
            dbv = {}
            for s in dbs:
                e2 = dbs[s].evaluated_get(dg)
                dbv[s] = [e2.matrix_world @ v.co for v in e2.data.vertices]
            gaps = {s: round(min(kd.find(q)[2] for q in dbv[s]) * 100, 1) for s in dbv}
            kd2 = KDTree(len(dbv["R"]))
            for i, q in enumerate(dbv["R"]):
                kd2.insert(q, i)
            kd2.balance()
            print("ARNOLD", f, "haltère-tête cm", gaps, "haltère-haltère cm", round(min(kd2.find(q)[2] for q in dbv["L"]) * 100, 1))
            for s, n in names:
                sh = sk @ skel.pose.bones[f"{n}UpperArm"].head
                e = sk @ skel.pose.bones[f"{n}LowerArm"].head
                wr = sk @ skel.pose.bones[f"{n}Hand"].head
                print("ARNOLD", f, round(p, 2), s, "poignet", tuple(round(x, 3) for x in wr), "coude", tuple(round(x, 3) for x in e),
                      "angle", round(math.degrees((sh - e).angle(wr - e)), 1), "pouce", tuple(round(x, 3) for x in (sk @ skel.pose.bones[f"{n}Thumb1"].tail) - wr))
    print("ARNOLD hauteurs", round(z0, 3), round(z1, 3), "sens", turn)
    return per_frame


def archer_push(ap, action, rig, skel):
    """Pompe « archer » construite à partir d'une pose de pompe figée (image
    ap["pose_frame"] de `action`, bras tendus) : mains posées au sol très écartées
    (ap["width"] = demi-écart), bras en mode cible. Le corps reste gainé (bloc
    rigide) et pivote autour des orteils : il descend de ap["lower"] degrés en se
    déportant vers un côté ; le déport est calculé pour que l'autre bras reste
    tendu (épaule à ap["reach"] × longueur du bras de sa main). Une répétition de
    chaque côté. ap["elbow"] : pôle du bras qui plie [dehors, arrière, haut] depuis
    la main ; ap["turn"] : rotation (°) vers l'extérieur de la main du bras tendu."""
    sc = bpy.context.scene
    f0 = ap.get("pose_frame", int(action.frame_range[0]))
    if ap.get("frames"):
        action.use_frame_range = True
        action.frame_start, action.frame_end = 1, ap["frames"]
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    sc.frame_set(f0)
    bpy.context.view_layer.update()
    basis = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    hand_m0 = {s: rig.matrix_world @ rig.pose.bones[f"hand_fk.{s}"].matrix for s in ("L", "R")}
    sk = skel.matrix_world
    names = {"L": "Left", "R": "Right"}
    J = lambda b: sk @ skel.pose.bones[b].head
    s0 = {s: J(f"{n}UpperArm") for s, n in names.items()}
    # longueurs du bras et de l'avant-bras (squelette au repos)
    hl = lambda b: skel.data.bones[b].head_local
    seg = {s: ((hl(f"{n}LowerArm") - hl(f"{n}UpperArm")).length, (hl(f"{n}Hand") - hl(f"{n}LowerArm")).length)
           for s, n in names.items()}
    # pivot : bout des orteils au sol (point le plus bas des pieds), pas l'os des
    # orteils (3,5 cm plus haut : les orteils s'enfonçaient en bas du mouvement)
    piv = (J("LeftToes") + J("RightToes")) / 2
    body_o = max((o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == skel),
                 key=lambda o: len(o.data.vertices))
    ev = body_o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    feet = [ev.matrix_world @ v.co for v in ev.data.vertices]
    feet = [q for q in feet if (q.y - piv.y) ** 2 + (q.z - piv.z) ** 2 < 0.15 ** 2]
    toe = min(feet, key=lambda q: q.z)
    piv = Vector((0.0, toe.y, toe.z))
    for fc in _fcurves(action):
        fc.mute = True
    _mute_arm_fk(rig, action)
    w = ap.get("width", 0.5)
    hy = (hand_m0["L"].translation.y + hand_m0["R"].translation.y) / 2 + ap.get("hand_y", 0.0)
    hz = (hand_m0["L"].translation.z + hand_m0["R"].translation.z) / 2
    hands = {"L": Vector((w, hy, hz)), "R": Vector((-w, hy, hz))}
    # bras « tendu » : coude à ap["straight"] degrés (180 = verrouillé, à éviter : à
    # 1 % de la longueur près le coude plie déjà de 20°)
    ext = math.radians(180 - ap.get("straight", 177))
    reach = {s: math.sqrt(a * a + b * b + 2 * a * b * math.cos(ext)) for s, (a, b) in seg.items()}

    def M(pitch, yaw):
        """Corps basculé (tête vers le sol) de `pitch` et tourné de `yaw` (rad)
        autour des orteils."""
        return (Matrix.Translation(piv) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(pitch, 4, "X")
                @ Matrix.Translation(-piv))

    def dist(s, pitch, yaw):
        return (M(pitch, yaw) @ s0[s] - hands[s]).length

    def solve(fn, target, lo, hi):
        # fn croissante sur [lo, hi]
        for _ in range(60):
            mid = (lo + hi) / 2
            if fn(mid) < target:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    # en haut : bras tendus (épaules à `reach` des mains)
    pitch = {}

    def set_pitch():
        pitch["top"] = solve(lambda a: -dist("L", a, 0.0), -reach["L"], -0.4, 0.6)
        pitch["bot"] = pitch["top"] + math.radians(ap.get("lower", 10))
    set_pitch()

    def progress(f):
        u = (f - start) / max(end - start, 1)
        side = "L" if u < 0.5 else "R"                     # côté qui plie
        v = (u % 0.5) * 2
        s_ = math.sin(math.pi * v) ** 2
        return side, s_ * (2 - s_)

    def body(p, side):
        pt = pitch["top"] + (pitch["bot"] - pitch["top"]) * p
        straight = "R" if side == "L" else "L"
        sgn = 1 if side == "L" else -1                      # déport vers +x pour la gauche
        # le corps tourne vers le bras qui plie jusqu'à ce que l'autre bras soit tendu
        yaw = sgn * solve(lambda y: dist(straight, pt, sgn * y), reach[straight], 0.0, 0.8)
        return M(pt, yaw), straight

    root = rig.pose.bones["root"]
    inv = rig.matrix_world.inverted()
    root_w0 = rig.matrix_world @ root.matrix
    eo, ey, ez = ap.get("elbow", (0.3, 0.3, 0.5))
    so, sy, sz = ap.get("elbow_straight", (0.3, 0.3, 0.2))

    def per_frame(f):
        f = min(max(int(f), start), end)
        for pb in rig.pose.bones:
            pb.matrix_basis = basis[pb.name]
        bpy.context.view_layer.update()
        side, p = progress(f)
        m, straight = body(p, side)
        root.matrix = inv @ (m @ root_w0)
        bpy.context.view_layer.update()
        for s in "LR":
            sx = 1 if s == "L" else -1
            rot = hand_m0[s].to_3x3()
            if s == straight and ap.get("turn"):
                # main du bras tendu tournée vers l'extérieur au fil de la descente
                rot = Matrix.Rotation(sx * math.radians(ap["turn"]) * p, 3, "Z") @ rot
            rig.pose.bones[f"hand_ik.{s}"].matrix = inv @ (Matrix.Translation(hands[s]) @ rot.to_4x4())
            o = (eo, ey, ez) if s != straight else (so, sy, sz)
            rig.pose.bones[f"upper_arm_ik_target.{s}"].matrix = Matrix.Translation(
                inv @ (hands[s] + Vector((sx * o[0], o[1], o[2]))))
        bpy.context.view_layer.update()
        if ap.get("debug") and f in ap.get("debug_frames", (start, (start + end) // 4, (start + end) // 2)):
            ev = body_o.evaluated_get(bpy.context.evaluated_depsgraph_get())
            pts = [ev.matrix_world @ v.co for v in ev.data.vertices]
            low = min((q for q in pts if q.y < -0.9 and min((q - hands[s_]).length for s_ in "LR") > 0.25),
                      key=lambda q: q.z)
            print("POMPE", f, "sol", tuple(round(x, 3) for x in min(pts, key=lambda q: q.z)), "plus bas hors mains", tuple(round(x, 3) for x in low))
            for s, n in names.items():
                sh, e, wr = J(f"{n}UpperArm"), J(f"{n}LowerArm"), J(f"{n}Hand")
                print("POMPE", f, side, round(p, 2), s, "coude", round(math.degrees((sh - e).angle(wr - e)), 1), "°",
                      "poignet-main", round((wr - hands[s]).length, 3), "épaule", tuple(round(x, 3) for x in sh),
                      "coude-épaule", tuple(round(x, 3) for x in e - sh))
    # longueurs réelles dans la pose (le bras s'allonge un peu une fois posé) :
    # mesurées en haut du mouvement, puis distances et inclinaison recalculées
    for _ in range(ap.get("calib", 10)):
        per_frame(start)
        for s, n in names.items():
            sh, e, wr = J(f"{n}UpperArm"), J(f"{n}LowerArm"), J(f"{n}Hand")
            a, b = (e - sh).length, (wr - e).length
            reach[s] = math.sqrt(a * a + b * b + 2 * a * b * math.cos(ext))
            seg[s] = (a, b)
        set_pitch()
    print("POMPE pivot", tuple(round(x, 3) for x in piv), "bras", tuple(round(x, 3) for x in seg["L"]), round(reach["L"], 3),
          "inclinaison", round(math.degrees(pitch["top"]), 1), round(math.degrees(pitch["bot"]), 1))
    return per_frame


def vertical_bar(vb, action, rig, skel):
    """Soulevé de terre : la barre monte à la verticale, sans mouvement avant /
    arrière (demande de l'utilisateur). L'animation du pack avance les mains de
    plus de 10 cm vers les genoux : à chaque image, le haut du corps (contrôle
    « torso », hanches comprises) est reculé de cet écart ; les jambes passent en
    IK, pieds fixés à leur place, genoux vers l'avant comme dans l'animation —
    les tibias se redressent. La barre suit le creux des poings (son animation est
    retirée). vb : {"y": position avant/arrière de la barre (défaut : celle du
    départ), "debug": bool}."""
    sc = bpy.context.scene
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    bar = next(o for o in bpy.data.collections["Gym · " + action.name].all_objects if o.type == "MESH")
    hy, foot, knee, bar_mw, foot_def = {}, {}, {}, {}, {}
    names = (("L", "Left"), ("R", "Right"))
    for f in range(start, end + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        hy[f] = sum((skel.matrix_world @ skel.pose.bones[f"{n}Hand"].head).y for _, n in names) / 2
        foot[f] = {s: rig.matrix_world @ rig.pose.bones[f"foot_fk.{s}"].matrix for s, _ in names}
        knee[f] = {s: skel.matrix_world @ skel.pose.bones[f"{n}LowerLeg"].head for s, n in names}
        foot_def[f] = {s: (skel.matrix_world @ skel.pose.bones[f"{n}Foot"].matrix).copy() for s, n in names}
        bar_mw[f] = bar.matrix_world.copy()
    if bar.animation_data:
        bar.animation_data.action = None
    y0 = vb.get("y", hy[start])
    # jambes en IK : pieds tenus là où l'animation les pose
    sc.frame_set(start)
    for s, _ in names:
        for fc in _fcurves(action):
            if any(f'"{b}.{s}"' in fc.data_path for b in ("thigh_parent", "thigh_fk", "shin_fk", "foot_fk")):
                fc.mute = True
        rig.pose.bones[f"thigh_parent.{s}"]["IK_FK"] = 0.0
        rig.pose.bones[f"thigh_parent.{s}"]["pole_vector"] = True
        for mch in (f"MCH-foot_ik.parent.{s}", f"MCH-thigh_ik_target.parent.{s}"):
            for c in rig.pose.bones[mch].constraints:
                c.mute = True
    torso = rig.pose.bones["torso"]
    loc0 = torso.location.copy()   # « torso » n'a que sa rotation animée

    def per_frame(f):
        f = min(max(int(f), start), end)
        inv = rig.matrix_world.inverted()
        # 1. haut du corps reculé de l'avance des mains (depuis sa position
        #    d'origine à chaque image, sans cumuler)
        back = y0 - hy[f]
        torso.location = loc0
        bpy.context.view_layer.update()
        m = torso.matrix.copy()
        m.translation = m.translation + inv.to_3x3() @ Vector((0, back, 0))
        torso.matrix = m
        bpy.context.view_layer.update()
        # 2. pieds fixes, genoux vers l'avant : le contrôle IK du pied n'a pas
        #    l'orientation du contrôle FK, on le recale (rotation et position)
        #    sur le pied déformé de l'animation, en quelques passes
        for s, n in names:
            rig.pose.bones[f"foot_ik.{s}"].matrix = inv @ foot[f][s]
            rig.pose.bones[f"thigh_ik_target.{s}"].matrix = Matrix.Translation(
                inv @ (knee[f][s] + Vector((0, -0.6, 0))))
        for _ in range(3):
            bpy.context.view_layer.update()
            for s, n in names:
                want = foot_def[f][s]
                got = skel.matrix_world @ skel.pose.bones[f"{n}Foot"].matrix
                d = (want.to_3x3() @ got.to_3x3().inverted()).to_4x4()
                pb = rig.pose.bones[f"foot_ik.{s}"]
                cur = rig.matrix_world @ pb.matrix
                # rotation autour de la cheville, puis cheville ramenée à sa place
                new = Matrix.Translation(got.translation) @ d @ Matrix.Translation(-got.translation) @ cur
                new = Matrix.Translation(want.translation - got.translation) @ new
                pb.matrix = inv @ new
        bpy.context.view_layer.update()
        # 3. barre au creux des poings, toujours orientée comme au départ :
        #    l'animation la fait pivoter, et ses disques, au bout, balayaient de
        #    côté (vu sur la vidéo, demande de l'utilisateur)
        mid = (_fist_hole(skel, "L", 0.03, "mesh") + _fist_hole(skel, "R", 0.03, "mesh")) / 2
        bc = sum((bar_mw[start] @ Vector(c) for c in bar.bound_box), Vector()) / 8
        bar.matrix_world = Matrix.Translation(mid - bc) @ bar_mw[start]
        if vb.get("debug") and (f - start) % 8 == 0:
            bpy.context.view_layer.update()
            k = skel.matrix_world @ skel.pose.bones["LeftLowerLeg"].head
            a = skel.matrix_world @ skel.pose.bones["LeftFoot"].head
            t = skel.matrix_world @ skel.pose.bones["LeftToes"].head
            print("ORTEILS", f, tuple(round(x, 3) for x in t))
            print("VERTICALE", f, "barre y", round(mid.y, 3), "z", round(mid.z, 3),
                  "| genou y", round(k.y, 3), "cheville", tuple(round(x, 3) for x in a), "| recul", round(back, 3))
    return per_frame


def _keep_box(o, lo, hi):
    """Supprime les sommets de o hors de la boîte [lo, hi] (coordonnées monde)."""
    import bmesh
    bpy.context.view_layer.update()
    bm = bmesh.new(); bm.from_mesh(o.data)
    mw = o.matrix_world
    out = [v for v in bm.verts if not all(lo[i] <= (mw @ v.co)[i] <= hi[i] for i in range(3))]
    bmesh.ops.delete(bm, geom=out, context="VERTS")
    o.data = o.data.copy(); bm.to_mesh(o.data); bm.free()


def _add_prop(sc, prop):
    """Accessoire du pack de machines (banc…) posé au sol : son dessus au point
    prop["top"] = [x, y, z] (centre en x, y ; z = hauteur voulue du dessus, atteinte
    par une mise à l'échelle uniforme), tourné de prop["rot_z"] degrés."""
    col, arm = _load(os.path.dirname(bpy.data.filepath), prop)
    # réglages de l'accessoire (ex. banc à plat : contrôles du dossier et de l'assise)
    if prop.get("pose"):
        arm.animation_data_clear()   # son animation de démonstration écraserait le réglage
    for bone, loc in prop.get("pose", {}).items():
        arm.pose.bones[bone].location = loc
    bpy.context.view_layer.update()
    # seulement ses propres pièces (la collection du pack en mélange d'autres machines)
    # (noms comparés sans le suffixe « .001 » ajouté si le fichier a déjà un objet du même nom)
    own = set(arm.children_recursive) | {o for o in col.all_objects if o.name.split(".")[0] in prop.get("with", [])}
    for o in col.all_objects:
        if o and o.type == "MESH" and o not in own:
            o.hide_render = o.hide_viewport = True
    meshes = [o for o in col.all_objects if o.type == "MESH" and o in own]
    # géométrie évaluée (les coussins ont des modificateurs Geometry Nodes : leur
    # bound_box brut ne correspond pas à la forme finale)
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        ev = o.evaluated_get(dg)
        pts += [ev.matrix_world @ v.co for v in ev.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    tx, ty, tz = prop["top"]
    top = hi.z
    if prop.get("top_of"):
        # hauteur prise sur une pièce précise (le coussin d'assise), pas sur le tout
        o = next(o for o in meshes if o.name.split(".")[0] == prop["top_of"])
        ev = o.evaluated_get(dg)
        top = max((ev.matrix_world @ v.co).z for v in ev.data.vertices)
    k = tz / (top - lo.z)
    base = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    place = (Matrix.Translation(Vector((tx, ty, 0))) @ Matrix.Rotation(math.radians(prop.get("rot_z", 0)), 4, "Z")
             @ Matrix.Scale(k, 4) @ Matrix.Translation(-base))
    root = bpy.data.objects.new(prop["collection"] + "_root", None)
    sc.collection.objects.link(root)
    for o in [arm] + [o for o in col.all_objects if o.parent is None and o is not arm]:
        o.parent = root
    root.matrix_world = place
    recolor(col)
    bpy.context.view_layer.update()
    print("ACCESSOIRE", prop["collection"], "échelle", round(k, 3), "base", tuple(round(x, 2) for x in base))


def _clip_machine(col, arm, clip_x):
    """Ne garde que la partie de la machine en deçà de x = clip_x (repère d'origine) :
    pièces au-delà masquées, maillages qui la traversent coupés (ex. l'autre tour
    d'un crossover, qui cacherait le personnage)."""
    import bmesh
    bpy.context.view_layer.update()   # matrix_world des pièces tout juste chargées
    for o in list(col.all_objects):
        if o.type != "MESH":
            continue
        xs = [(o.matrix_world @ Vector(c)).x for c in o.bound_box]
        if min(xs) > clip_x:
            o.hide_render = o.hide_viewport = True
        elif max(xs) > clip_x and o.parent is None:
            bm = bmesh.new(); bm.from_mesh(o.data)
            mw = o.matrix_world
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if (mw @ v.co).x > clip_x], context="VERTS")
            o.data = o.data.copy(); bm.to_mesh(o.data); bm.free()
        elif max(xs) > clip_x:
            print("COUPE non coupée (parent)", o.name, round(min(xs), 2), round(max(xs), 2))


def _cable_tip(cable_end, near):
    """Bout du câble de la machine (maillage déformé) le plus proche de `near`."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = cable_end.evaluated_get(dg)
    mw = ev.matrix_world
    return min((mw @ v.co for v in ev.data.vertices), key=lambda p: (p - near).length)


def _vbar_push_pose(sc, rig, skel, action, fk, start, vp):
    """Pushdown à la poignée en V : pose de départ modifiée (fk[start] réécrit, gardé
    à toutes les images par bar_hands) puis poignée construite dans les poings.
    vp : half = demi-écart voulu entre les creux des poings (bras tournés vers
    l'intérieur autour de l'humérus, coudes toujours au corps), slope = pente des
    poignées (degrés, bout intérieur plus haut : main tournée sur son axe),
    radius = rayon du tube, grip = longueur de chaque poignée, eye = hauteur de
    l'anneau d'accroche au-dessus du sommet du V. Rend l'anneau (point du câble)."""
    pb = rig.pose.bones
    for fc in _fcurves(action):
        if any(f'"{b}.{s}"' in fc.data_path for b in ("upper_arm_fk", "forearm_fk", "hand_fk") for s in ("L", "R")):
            fc.mute = True

    def apply():
        for s in ("L", "R"):
            for b in ("upper_arm_fk", "forearm_fk", "hand_fk"):
                pb[f"{b}.{s}"].rotation_quaternion = fk[start][f"{b}.{s}"]
        bpy.context.view_layer.update()
    apply()
    cx = sum((_fist_hole(skel, s, 0.03) for s in ("L", "R")), Vector()).x / 2
    ua0 = {s: fk[start][f"upper_arm_fk.{s}"].copy() for s in ("L", "R")}
    h0 = {s: fk[start][f"hand_fk.{s}"].copy() for s in ("L", "R")}
    want = -math.sin(math.radians(vp.get("slope", 30)))
    rot = {"L": 0, "R": 0}
    for _ in range(2):   # les deux réglages se influencent un peu : deux passes
        # 1. main tournée sur son axe : jointures index → annulaire descendant de
        #    `slope` vers l'extérieur (bout intérieur de la poignée plus haut)
        for s in ("L", "R"):
            best = None
            for deg in range(-80, 81, 2):
                fk[start][f"hand_fk.{s}"] = h0[s] @ Quaternion((0, 1, 0), math.radians(deg))
                apply()
                a, _ = _hand_axes(skel, s)   # index → annulaire : vers l'extérieur en prise par-dessus
                err = abs(a.z - want)
                if best is None or err < best[0]:
                    best = (err, deg)
            fk[start][f"hand_fk.{s}"] = h0[s] @ Quaternion((0, 1, 0), math.radians(best[1]))
            print("V ROTATION MAIN", s, best[1], "°")
        # 2. humérus tourné vers l'intérieur (coude toujours au corps) : creux du poing
        #    (mesuré sur la peau) à `half` du milieu
        for s in ("L", "R"):
            best = None
            for deg in range(-45, 46):
                fk[start][f"upper_arm_fk.{s}"] = ua0[s] @ Quaternion((0, 1, 0), math.radians(deg))
                apply()
                err = abs(abs(_fist_hole(skel, s, 0.03, "mesh").x - cx) - vp.get("half", 0.125))
                if best is None or err < best[0] - 1e-9:
                    best = (err, deg)
            rot[s] = best[1]
            fk[start][f"upper_arm_fk.{s}"] = ua0[s] @ Quaternion((0, 1, 0), math.radians(best[1]))
            print("V ROTATION BRAS", s, best[1], "°")
    apply()
    # 3. poignée en V : chaque poignée suit les jointures, centrée au creux du poing ;
    #    les deux se rejoignent au sommet (au-dessus du milieu), anneau au-dessus
    holes = {s: _fist_hole(skel, s, 0.03, "mesh") for s in ("L", "R")}
    axes = {}
    for s in ("L", "R"):
        a, _ = _hand_axes(skel, s)
        if (a.x > 0) != (holes[s].x > cx):
            a = -a   # vers l'extérieur
        axes[s] = a
        print("V POIGNÉE", s, "creux", tuple(round(x, 3) for x in holes[s]), "axe", tuple(round(x, 2) for x in a))
    gl = vp.get("grip", 0.13)
    # sommet : sur le plan de symétrie, prolongement des deux poignées (moyenne)
    tips = []
    for s in ("L", "R"):
        a, h = axes[s], holes[s]
        t = (h.x - cx) / a.x if abs(a.x) > 1e-6 else 0.1
        tips.append(h - a * t)
    apex = (tips[0] + tips[1]) / 2
    apex.x = cx
    outer = {s: holes[s] + axes[s] * gl * 0.55 for s in ("L", "R")}
    print("V SOMMET", tuple(round(x, 3) for x in apex), "écart poings", round((holes["L"] - holes["R"]).length * 100, 1), "cm")
    gear_col = bpy.data.collections["Gym · " + action.name]
    bar = sc.objects[f"{action.name} · Pushdown bar"]
    mat = bar.active_material
    bar.hide_render = True
    r = vp.get("radius", 0.0125)

    def tube(name, pts, radius):
        cu = bpy.data.curves.new(name, "CURVE")
        cu.dimensions = "3D"; cu.bevel_depth = radius; cu.bevel_resolution = 4
        sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts):
            p.co = (q.x, q.y, q.z, 1)
        o = bpy.data.objects.new(name, cu)
        if mat:
            cu.materials.append(mat)
        gear_col.objects.link(o)
        return o
    # tube coudé : bout gauche → sommet → bout droit (coude arrondi par un point en plus)
    k = 0.02
    path = [outer["L"], apex + (outer["L"] - apex).normalized() * k, apex + Vector((0, 0, k * 0.4)),
            apex + (outer["R"] - apex).normalized() * k, outer["R"]]
    tube(f"{action.name} · V bar", path, r)
    # manchons (prises) un peu plus épais sur la longueur des poings
    for s in ("L", "R"):
        tube(f"{action.name} · V grip {s}", [holes[s] - axes[s] * gl * 0.45, outer[s] - axes[s] * 0.005], r * 1.15)
    # pivot (anneau d'accroche) : tourne librement vers le câble — origine au sommet,
    # tube le long de son axe Z ; orienté à chaque image par _vbar_swivel
    eye_h = vp.get("eye", 0.06)
    sw = tube(f"V swivel", [Vector((0, 0, k * 0.4)), Vector((0, 0, eye_h))], r * 0.8)
    sw.location = apex
    sc.collection.objects.link(sw); gear_col.objects.unlink(sw)
    top = bpy.data.objects.new(f"{action.name} · V apex", None)   # suit la poignée
    top.location = apex
    gear_col.objects.link(top)
    eye = bpy.data.objects.new("V eye", None)
    eye.location = apex + Vector((0, 0, eye_h))
    sc.collection.objects.link(eye)
    eye["swivel"], eye["apex"], eye["length"] = sw.name, top.name, eye_h
    # axe du V : bissectrice des deux poignées, dans leur plan, vers le sommet
    bis = -(axes["L"] + axes["R"])
    eye["bisector"] = tuple(bis.normalized())
    eye["normal"] = tuple(axes["L"].cross(axes["R"]).normalized())
    print("V PLAN : axe", tuple(round(x, 2) for x in bis.normalized()))
    bpy.context.view_layer.update()
    return eye


def _vbar_swivel(sc, eye, toward):
    """Pivot de la poignée en V tourné vers `toward` (la poulie), anneau au bout."""
    bpy.context.view_layer.update()
    apex = sc.objects[eye["apex"]].matrix_world.translation.copy()
    d = (toward - apex).normalized()
    sc.objects[eye["swivel"]].matrix_world = Matrix.Translation(apex) @ Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    eye.matrix_world = Matrix.Translation(apex + d * eye["length"])
    bpy.context.view_layer.update()


def _cable_mode(sc, mcfg, col, arm, action, rig, skel):
    """Poste à poulie (crossover) : la poulie réglée en hauteur, la tour placée devant
    le personnage ; à chaque image la poignée de la machine (crochet) suit la barre de
    l'animation d'origine (que les mains tiennent déjà) ; la pile monte de la longueur
    de câble tirée, au repos au début du mouvement.
    drive : side "right"|"left", height (réglage de la poulie, repère local), gap
    [dy, dz] (poulie par rapport à la barre au départ), handle (objet tenu du pack)."""
    drive = mcfg["drive"]
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    side = drive.get("side", "right")
    pfx = "cossover_" + side
    ctrl = arm.pose.bones[pfx + "_control"]
    arm.pose.bones[pfx + "_height_control"].location = (0, drive.get("height", 0.0), 0)
    if "clip_x" in mcfg:
        _clip_machine(col, arm, mcfg["clip_x"])
    # pièces de la machine remplacées par le matériel du pack (sa poignée…)
    # (au rendu seulement : masquées dans la vue, elles ne seraient plus mises à jour)
    for name in mcfg.get("hide_parts", []):
        sc.objects[name].hide_render = True
    bpy.context.view_layer.update()
    n = "1" if side == "right" else "2"
    hook = sc.objects[drive.get("hook", "crossover_hook" if side == "right" else "crossover_hook_2")]
    cable_end = sc.objects[f"crossover_steel_cable_end_{side}"]
    case = sc.objects[drive.get("case", f"crossover_bobbin_case_{n}")]
    # poulie (repère d'origine) et décalage crochet → contrôle (le crochet suit le contrôle)
    pulley_m = _centre(case)
    hook_off_m = (arm.matrix_world @ ctrl.head) - _centre(hook)
    handle = sc.objects[f"{action.name} · {drive.get('handle', 'Pushdown bar')}"]
    attach = sc.objects.get(f"{action.name} · {drive['attach']}") if drive.get("attach") else None

    def bar_point():
        # point d'accroche : centre de la poignée, ou bout du câble du pack côté poignée
        # (là où se rejoignent les sangles des deux poignées)
        bpy.context.view_layer.update()
        if handle.type == "EMPTY":
            return handle.matrix_world.translation.copy()   # anneau de la poignée en V
        c = _centre(handle)
        if not attach:
            return c
        mw = attach.matrix_world
        ends = (mw @ Vector((0, 0, 0)), mw @ Vector((0, 0, 1)))
        return min(ends, key=lambda e: (e - c).length)
    bars = {}
    # drive.flip_hands : poings retournés dans l'animation d'origine (pouce en bas de
    # la poignée) → chaque main tournée d'un demi-tour sur son axe, poignée dans la paume
    flip = drive.get("flip_hands")
    grips_o = {s: sc.objects[f"{action.name} · {n}"] for s, n in drive.get("handles", {}).items()}
    hand_rot = {}
    # drive.bar_hands : bras (épaule → coude) figés dans leur position de départ, seul
    # l'avant-bras tourne au coude (charnière pure, sans torsion), poignet figé par
    # rapport à l'avant-bras ; la barre suit les poings (même prise qu'au départ)
    bar_hands = drive.get("bar_hands")
    fk = {}
    # matériel tenu (barre, poignées…) : positions de l'animation gardées image par image,
    # puis animation retirée — sinon le rendu la réapplique et annule nos déplacements
    gear_all = [o for o in bpy.data.collections["Gym · " + action.name].all_objects if "Station" not in o.name]
    gear_mw = {}
    for f in range(start, end + 1):
        sc.frame_set(f)
        bars[f] = bar_point()
        gear_mw[f] = {o.name: o.matrix_world.copy() for o in gear_all}
        if flip:
            hand_rot[f] = {s: (rig.matrix_world @ rig.pose.bones[f"hand_fk.{s}"].matrix).to_3x3() for s in ("L", "R")}
        if bar_hands:
            fk[f] = {f"{b}.{s}": rig.pose.bones[f"{b}.{s}"].rotation_quaternion.copy()
                     for b in ("upper_arm_fk", "forearm_fk", "hand_fk") for s in ("L", "R")}
    for o in gear_all:
        if o.animation_data:
            o.animation_data.action = None
    if bar_hands:
        sc.frame_set(start); bpy.context.view_layer.update()
        for o in gear_all:
            o.matrix_world = gear_mw[start][o.name]
        bpy.context.view_layer.update()

        def hands_frame():
            # repère des deux poings : milieu des mains, rotation de la main gauche
            # (les deux avant-bras tournent de la même façon autour du même axe)
            ml = skel.matrix_world @ skel.pose.bones["LeftHand"].matrix
            mr = skel.matrix_world @ skel.pose.bones["RightHand"].matrix
            # milieu des mains ramené dans le plan de symétrie, rotation de la main gauche
            mid = (ml.translation + mr.translation) / 2
            return Matrix.Translation(mid) @ ml.to_3x3().normalized().to_4x4()
        vp = drive.get("vbar_push")
        if vp:
            handle = _vbar_push_pose(sc, rig, skel, action, fk, start, vp)
        gear0 = [o for o in bpy.data.collections["Gym · " + action.name].all_objects if "Station" not in o.name]
        # barre recentrée dans les poings (l'animation la tient du bout des doigts) :
        # son axe passe par le creux des deux poings
        hb = sc.objects[f"{action.name} · {drive.get('handle', 'Pushdown bar')}"]
        bb = [Vector(c) for c in hb.bound_box]
        sz = [max(c[i] for c in bb) - min(c[i] for c in bb) for i in range(3)]
        bax = (hb.matrix_world.to_3x3() @ Vector([1.0 if j == sz.index(max(sz)) else 0.0 for j in range(3)])).normalized()
        bc = _centre(hb)
        hole = (_fist_hole(skel, "L", drive.get("bar_depth", 0.03)) + _fist_hole(skel, "R", drive.get("bar_depth", 0.03))) / 2
        d = hole - bc
        fix = d - bax * d.dot(bax)
        if vp:
            fix = Vector()   # la poignée en V est construite dans les poings
        print("BARRE recentrée dans les poings de", round(fix.length * 100, 1), "cm")
        for o in gear0:
            o.matrix_world = Matrix.Translation(fix) @ o.matrix_world
        bpy.context.view_layer.update()
        gear_rel = {o.name: hands_frame().inverted() @ o.matrix_world for o in gear0}
        if vp:
            # axe du V (dans le plan des deux poignées) dans le repère des poings :
            # c'est lui qui doit viser la poulie, pour que le câble soit dans le plan du V
            stem_local = (hands_frame().to_3x3().inverted() @ Vector(handle["bisector"])).normalized()
            normal_local = (hands_frame().to_3x3().inverted() @ Vector(handle["normal"])).normalized()
        for fc in _fcurves(action):
            if any(f'"{b}.{s}"' in fc.data_path for b in ("upper_arm_fk", "forearm_fk", "hand_fk") for s in ("L", "R")):
                fc.mute = True
        hinge = {}
        for s in ("L", "R"):
            q0 = fk[start][f"forearm_fk.{s}"]
            far = max(fk, key=lambda f: q0.rotation_difference(fk[f][f"forearm_fk.{s}"]).angle)
            rel = q0.inverted() @ fk[far][f"forearm_fk.{s}"]
            hinge[s] = Vector(rel.axis).normalized()
            # charnière exactement gauche-droite (axe X de la scène) : les mains restent
            # à écartement constant, sans glisser le long de la barre
            fw = (rig.matrix_world @ rig.pose.bones[f"forearm_fk.{s}"].matrix).to_3x3().normalized()
            hx = (fw.inverted() @ Vector((1, 0, 0))).normalized()
            hinge[s] = hx if hx.dot(hinge[s]) > 0 else -hx
            print("CHARNIÈRE", s, tuple(round(x, 2) for x in hinge[s]), "angle max", round(math.degrees(rel.angle)), "°")
        # angle de la charnière par image, lissé (l'animation accélère brusquement en fin
        # d'extension : saut visible dans la vidéo)
        hinge_ang = {}
        for s in ("L", "R"):
            q0, h = fk[start][f"forearm_fk.{s}"], hinge[s]
            raw = {}
            for f in fk:
                rel = q0.inverted() @ fk[f][f"forearm_fk.{s}"]
                raw[f] = 2 * math.atan2(Vector(rel[1:]).dot(h), rel[0])
            fs = sorted(raw)
            for _ in range(drive.get("smooth", 3)):
                raw = {f: (raw[fs[max(i - 1, 0)]] + 2 * raw[f] + raw[fs[min(i + 1, len(fs) - 1)]]) / 4
                       for i, f in enumerate(fs)}
            # drive.range : part de la course gardée (mains arrêtées avant les cuisses)
            hinge_ang[s] = {f: v * drive.get("range", 1.0) for f, v in raw.items()}
        gear = [o for o in bpy.data.collections["Gym · " + action.name].all_objects if "Station" not in o.name]
    if flip:
        _mute_arm_fk(rig, action)
        half = Matrix.Rotation(math.pi, 3, "Y")
        gear = [o for o in bpy.data.collections["Gym · " + action.name].all_objects if "Station" not in o.name]
    # placement : tourner (rot_z), puis la poulie en face de la barre de départ,
    # décalée de gap = [dy, dz] (dz : hauteur absolue si "pulley_z")
    rz = Matrix.Rotation(math.radians(mcfg.get("rot_z", 90)), 4, "Z")
    p_rot = rz @ pulley_m
    gdy, gdz = drive.get("gap", (-0.25, 0.0))
    b0 = bars[start]
    target = Vector((b0.x + mcfg.get("dx", 0.0), b0.y + gdy, p_rot.z + gdz))
    place = Matrix.Translation(target - p_rot) @ rz
    root = bpy.data.objects.new("machine_root", None)
    sc.collection.objects.link(root)
    for o in [arm] + [o for o in col.all_objects if o.parent is None and o is not arm]:
        o.parent = root
    root.matrix_world = place
    bpy.context.view_layer.update()
    hook_off = place.to_3x3() @ hook_off_m
    pulley = place @ pulley_m
    # pile : longueur de câble tirée, au repos au début (zone morte aux deux bouts)
    weight = arm.pose.bones["weight_1" if side == "right" else "weight_2"]
    for c in weight.constraints:
        if c.type == "ACTION":
            c.mute = True
    _attach_plates(arm, weight.name, mcfg.get("plates", 1))
    length = {f: (b - pulley).length for f, b in bars.items()}
    prog = _stack_progress(length, start, end)
    lift = (max(length.values()) - min(length.values())) * drive.get("ratio", 1.0)
    print("CÂBLE poulie", tuple(round(x, 2) for x in pulley), "course pile", round(lift, 2), "m")
    inv_arm = arm.matrix_world.inverted()

    def per_frame(f):
        f = min(max(int(f), start), end)
        for o in gear_all:
            o.matrix_world = gear_mw[f][o.name]
        bpy.context.view_layer.update()
        bar = bar_point()
        if bar_hands:
            for s in ("L", "R"):
                pb = rig.pose.bones
                pb[f"upper_arm_fk.{s}"].rotation_quaternion = fk[start][f"upper_arm_fk.{s}"]
                pb[f"hand_fk.{s}"].rotation_quaternion = fk[start][f"hand_fk.{s}"]
                q0 = fk[start][f"forearm_fk.{s}"]
                ang = hinge_ang[s][f]   # part de rotation autour de la charnière (lissée)
                pb[f"forearm_fk.{s}"].rotation_quaternion = q0 @ Quaternion(hinge[s], ang)
                if mcfg.get("debug_grips") and s == "L":
                    print("ANGLE", f, round(math.degrees(ang), 1))
            bpy.context.view_layer.update()
            if vp and vp.get("align"):
                # poignée en V dans le prolongement du câble : les poignets plient
                # (autour de l'axe gauche-droite) pour que la tige vise la poulie
                apex_rel = gear_rel[handle["apex"]]
                for it in range(3):
                    hf = hands_frame()
                    stem = hf.to_3x3() @ stem_local
                    d = pulley - (hf @ apex_rel).translation
                    err = math.atan2(d.y, d.z) - math.atan2(stem.y, stem.z)
                    turn = max(-math.radians(40), min(math.radians(40), err * vp["align"]))
                    if it == 0 and mcfg.get("debug_grips"):
                        print("ALIGNEMENT", f, "avant", round(math.degrees(err), 1), "°")
                    if abs(turn) < 1e-4:
                        break
                    for s in ("L", "R"):
                        hb_ = rig.pose.bones[f"hand_fk.{s}"]
                        ax = ((rig.matrix_world @ hb_.matrix).to_3x3().inverted() @ Vector((-1, 0, 0))).normalized()
                        hb_.rotation_quaternion = hb_.rotation_quaternion @ Quaternion(ax, turn)
                    bpy.context.view_layer.update()
                if mcfg.get("debug_grips"):
                    hf = hands_frame()
                    stem = hf.to_3x3() @ stem_local
                    d = pulley - (hf @ apex_rel).translation
                    print("ALIGNEMENT", f, "écart tige/câble", round(math.degrees(math.atan2(d.y, d.z) - math.atan2(stem.y, stem.z)), 1), "°")
                    nrm = hf.to_3x3() @ normal_local
                    print("PLAN", f, "câble hors du plan du V", round(math.degrees(math.asin(abs(nrm.normalized().dot(d.normalized())))), 1), "°")
            # barre rigidement liée aux poings (position ET orientation de la prise de départ)
            hf = hands_frame()
            for o in gear:
                o.matrix_world = hf @ gear_rel[o.name]
            if handle.type == "EMPTY":
                _vbar_swivel(sc, handle, pulley)
            bar = bar_point()
        if flip:
            fixed = {s: hand_rot[f][s] @ half for s in ("L", "R")}
            grips = {s: _centre(o) for s, o in grips_o.items()}
            if drive.get("soft_reach"):
                # drive.soft_reach = [portée, fondu] (m) : poignées hors de portée ramenées
                # vers les épaules, progressivement — sinon les bras se verrouillent à
                # 180° et les coudes cassent d'un coup au début de la traction
                far, w = drive["soft_reach"]
                back = Vector()
                for s, g in grips.items():
                    v = g - skel.matrix_world @ skel.pose.bones[("Left" if s == "L" else "Right") + "UpperArm"].head
                    near = far - w * math.log(1 + math.exp((far - v.length) / w))
                    back += v.normalized() * (near - v.length) / len(grips)
                back.x = 0.0
                for o in gear:
                    o.matrix_world = Matrix.Translation(back) @ o.matrix_world
                bpy.context.view_layer.update()
                grips = {s: _centre(o) for s, o in grips_o.items()}
                bar = bar_point()
            gdrive = {"bar_grip": True, "bar_depth": drive.get("bar_depth", 0.03)}
            elbow = drive.get("elbow", (0.25, 0.35, -0.2))
            _grip_hands(sc, rig, skel, gdrive, (("L", 1), ("R", -1)), grips, None, {}, None, elbow, fixed=fixed)
            # jointures (index → annulaire) parallèles à l'axe de la poignée : le poing
            # entoure la poignée au lieu de la croiser en biais
            bpy.context.view_layer.update()
            for s, o in grips_o.items():
                bb = [Vector(c) for c in o.bound_box]
                size = [max(c[i] for c in bb) - min(c[i] for c in bb) for i in range(3)]
                i = size.index(max(size))
                A = (o.matrix_world.to_3x3() @ Vector([1.0 if j == i else 0.0 for j in range(3)])).normalized()
                a, _ = _hand_axes(skel, s)
                if A.dot(a) < 0:
                    A = -A
                fixed[s] = a.rotation_difference(A).to_matrix() @ fixed[s]
            _grip_hands(sc, rig, skel, gdrive, (("L", 1), ("R", -1)), grips, None, {}, None, elbow, fixed=fixed)
            # bras trop courts (bras tendus) : les poignées du pack viennent dans les mains
            bpy.context.view_layer.update()
            gap = sum((_fist_hole(skel, s, drive.get("bar_depth", 0.03)) - g for s, g in grips.items()), Vector()) / len(grips)
            if gap.length > 0.005:
                for o in gear:
                    o.matrix_world = Matrix.Translation(gap) @ o.matrix_world
                bar = bar_point()
        m = ctrl.matrix.copy()
        m.translation = inv_arm @ (bar + hook_off)
        ctrl.matrix = m
        if handle.type == "EMPTY" or drive.get("tip_on_handle"):
            # (drive.tip_on_handle : même raccord pour une poignée du pack, crochet masqué)
            # poignée en V : le bout du câble (il entre dans le crochet par le côté)
            # posé exactement sur l'anneau de la poignée
            delta = Vector()
            for _ in range(3):
                bpy.context.view_layer.update()
                tip = _cable_tip(cable_end, _centre(hook))
                delta += bar - tip
                m = ctrl.matrix.copy()
                m.translation = inv_arm @ (bar + hook_off + delta)
                ctrl.matrix = m
            if mcfg.get("debug_grips"):
                print("ANNEAU", f, "écart câble", round((bar - tip).length * 100, 1), "cm")
        weight.location = (0, prog[f] * lift, 0)
        if mcfg.get("debug_grips") and bar_hands:
            bpy.context.view_layer.update()
            print("COUDE", f, "position", tuple(round(x, 3) for x in skel.matrix_world @ skel.pose.bones["LeftLowerArm"].head))
        if mcfg.get("debug_grips"):
            bpy.context.view_layer.update()
            got = arm.matrix_world @ ctrl.head
            print("CÂBLE", f, "barre", tuple(round(x, 2) for x in bar), "écart contrôle",
                  round((got - (bar + hook_off)).length * 100, 1), "cm", "crochet", tuple(round(x, 2) for x in _centre(hook)))
    if mcfg.get("debug_parts"):
        per_frame(start)
        dg = bpy.context.evaluated_depsgraph_get()
        for o in col.all_objects:
            if o.type == "MESH" and not o.hide_render:
                ev = o.evaluated_get(dg)
                pts = [ev.matrix_world @ v.co for v in ev.data.vertices]
                if pts:
                    print("PART", o.name, [round(min(p[i] for p in pts), 2) for i in range(3)],
                          [round(max(p[i] for p in pts), 2) for i in range(3)])
    recolor(col)
    return per_frame


def recolor(col, lift=(0.16, 0.85)):
    """Notre palette : la couleur des textures (sombres) est éclaircie — le métal
    gris foncé devient gris clair, la sellerie noire gris foncé. La texture
    garde ses détails (relief, usure), seule sa luminosité est remappée."""
    done = set()
    for o in col.all_objects:
        if o.type != "MESH":
            continue
        for slot in o.material_slots:
            m = slot.material
            if not m or m.name in done or not m.use_nodes:
                continue
            done.add(m.name)
            nt = m.node_tree
            bsdf = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
            if not bsdf:
                continue
            src = bsdf.inputs["Base Color"].links[0].from_socket if bsdf.inputs["Base Color"].links else None
            bw = nt.nodes.new("ShaderNodeRGBToBW")
            if src:
                nt.links.new(src, bw.inputs[0])
            else:
                bw.inputs[0].default_value = bsdf.inputs["Base Color"].default_value
            ramp = nt.nodes.new("ShaderNodeMapRange")
            ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.0, 0.25
            ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = lift
            nt.links.new(bw.outputs[0], ramp.inputs["Value"])
            nt.links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
            bsdf.inputs["Metallic"].default_value = min(bsdf.inputs["Metallic"].default_value, 0.3)
            for l in list(bsdf.inputs["Metallic"].links):
                nt.links.remove(l)


def _fcurves(act):
    if getattr(act, "layers", None):
        return [fc for layer in act.layers for strip in layer.strips for cb in strip.channelbags for fc in cb.fcurves]
    return list(act.fcurves)
