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
from mathutils import Matrix, Vector

BLEND = os.path.join("machines", "Gym Equipments Blend", "Gym Equipments.blend")


def _load(model_dir, mcfg):
    """Ajoute la collection de la machine et son squelette à la scène."""
    path = os.path.join(model_dir, BLEND)
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.collections = [mcfg["collection"]]
        dst.objects = [mcfg["armature"]]
    col = dst.collections[0]
    bpy.context.scene.collection.children.link(col)
    arm = dst.objects[0]
    if arm.name not in bpy.context.scene.objects:
        col.objects.link(arm)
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
            o.hide_render = True; o.hide_viewport = True

    drive = mcfg["drive"]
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
    area, acc = max(by_plane.values(), key=lambda t: t[0])
    plate0_w = acc / area                  # centre de la plaque, pièce à d = 0
    print("PLAQUE", tuple(round(x, 2) for x in plate0_w), "surface", round(area, 3), "m²")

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
                pb.matrix = Matrix.Translation(inv @ pos) @ foot_rot @ rest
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
