"""Mouvements construits sur la base commune (movekit.Kit).

Chaque fonction enregistrée ici est utilisable dans pack_exercises.json :
  "fix": {"good_morning": {…réglages…}}
Les mouvements plus anciens, déjà validés, restent dans machine.py.
"""
import math

import bpy
from mathutils import Matrix, Vector

import machine
from movekit import SIDES, Kit

MOVES = {}
FINGERS = ("Thumb", "Index", "Middle", "Ring", "Pinky", "Little", "Palm")


def move(fn):
    MOVES[fn.__name__] = fn
    return fn


@move
def good_morning(o, action, rig, skel):
    """Good morning à l'élastique : debout sur l'élastique, boucle derrière la
    nuque ; il file droit de la nuque aux pieds, les mains le tiennent au passage. Charnière de hanche : dos
    plat, hanches qui reculent, genoux à peine fléchis, pieds fixes.
    o : {"bend": bascule du buste (°), "hip_back", "hip_drop" (m)}."""
    k = Kit(o, action, rig, skel)
    k.legs(ik=True)
    band = k.band()
    hips = k.mid("UpperLeg")
    neck0 = k.rest["Neck"]
    sole = {}
    for s, n, sx in SIDES:
        a, t = k.rest[n + "Foot"], k.rest[n + "Toes"]
        y = a.y + (t.y - a.y) * o.get("under", 0.75)
        # l'élastique passe sous les deux pieds et ressort sur leur bord extérieur
        edge = max(q[0] * sx for q in k.skin0.pts if q[2] < 0.04 and abs(q[1] - y) < 0.02 and q[0] * sx > 0)
        sole[s] = Vector((sx * (edge + band.r + 0.003), y, -band.r))

    def torso(p):
        """Buste basculé et pieds en place ; renvoie l'orientation du buste."""
        H = hips + Vector((0, o.get("hip_back", 0.14) * p, -o.get("hip_drop", 0.05) * p))
        k.body(Matrix.Translation(H) @ Matrix.Rotation(math.radians(o.get("bend", 70)) * p, 4, "X")
               @ Matrix.Translation(-hips))
        k.feet_fixed()
        return k.M.to_3x3()

    def lay_band(p):
        """Élastique tendu semelle → trapèze → nuque → trapèze → semelle, sans tenir
        compte des mains (elles le tiennent, elles ne le dévient pas)."""
        R = torso(p)
        neck = k.M @ neck0
        side = {}
        for s, n, sx in SIDES:
            sh = k.M @ k.rest[n + "UpperArm"]
            # bras le long du buste avant de tendre l'élastique
            k.hand(s, sh + R @ Vector((0, -0.2, -0.22)), elbow=sh + R @ Vector((sx * 0.2, 0.3, -0.8)))
            top = sh.lerp(neck, o.get("trap", 0.5)) + R @ Vector((0, 0, 0.16))
            side[s] = [sole[s], top + R @ Vector((0, -0.25, -0.1)), top]
        # posé sur la peau là où le corps le retient : les deux trapèzes (la nuque se
        # tend librement entre eux)
        skin = k.skin()
        for s, _, _ in SIDES:
            side[s][2] = skin.rest_on(side[s][2], band.r + 0.002)
        nape = skin.rest_on(neck + R @ Vector((0, 0.16, 0.1)), band.r + 0.002)
        path = side["L"] + [nape] + side["R"][::-1]
        return R, band.stretch(path, fixed=(0, 2, 4, 6), closed=True, without=("LowerArm", "Hand") + FINGERS)

    # Premier passage : sur chaque image, où l'élastique passe-t-il devant l'épaule ?
    # La main y est calée (point le plus proche d'un endroit fixe du buste), sinon
    # elle monte et descend comme pour traire une vache. Trajectoires relevées dans le
    # repère du buste, puis lissées dans le temps : pas de tremblement.
    paths, grip, along = {}, {"L": {}, "R": {}}, {"L": {}, "R": {}}
    for f in range(k.start, k.end + 1):
        k.reset()
        R, pts = lay_band(k.progress(f))
        paths[f] = pts
        for s, n, sx in SIDES:
            sh = k.M @ k.rest[n + "UpperArm"]
            spot = sh + R @ Vector((-sx * o.get("hand_in", 0.06), -o.get("hand_fwd", 0.15), o.get("hand_up", -0.02)))
            i = min(range(len(pts)), key=lambda i: (pts[i] - spot).length)
            a, b = pts[i - 1], pts[(i + 1) % len(pts)]
            q = a + (b - a) * max(0.0, min(1.0, (spot - a).dot(b - a) / (b - a).length_squared))
            step = -1 if s == "L" else 1
            grip[s][f] = R.transposed() @ (q - sh)
            along[s][f] = R.transposed() @ (pts[i + 3 * step] - pts[i - 3 * step]).normalized()
    grip = {s: k.smooth(v) for s, v in grip.items()}
    along = {s: k.smooth(v) for s, v in along.items()}

    def pose(p, f):
        R = torso(p)
        band.show(paths[f])
        for s, n, sx in SIDES:
            sh = k.M @ k.rest[n + "UpperArm"]
            d = o.get("hand_dir", [0.8, 0.3, 0.4])        # vers l'intérieur, l'avant, le haut
            k.hold_band(s, sh + R @ grip[s][f], R @ along[s][f],
                        fingers=R @ Vector((-sx * d[0], -d[1], d[2])),
                        elbow=sh + R @ Vector((sx * o.get("elbow_out", 1.0), o.get("elbow_back", 0.0), -0.8)))

    return k.run(pose)


@move
def arms(o, action, rig, skel):
    """Bras d'une animation du pack retouchés sans la refaire : la main suit son
    trajet d'origine, décalé ; le coude garde sa direction, décalée elle aussi.
    o : {"L": {...}, "R": {...}} avec "hand": [dehors, arrière, haut] (m), "elbow":
    même repère (pôle du coude), "yaw": rotation (°) de la main autour de la verticale, "pitch" : bascule avant/arrière (°),
    "flat": [dehors, arrière, haut] : main posée à plat sur le sol, doigts dans cette
    direction, paume en bas ; "flat_z" : hauteur du poignet (m),
    "prop": objet tenu (« · Left dumbbell »…), qui suit la main."""
    sc = bpy.context.scene
    start, end = int(action.frame_range[0]), int(action.frame_range[1])
    inv = rig.matrix_world.inverted()
    track, props = {}, {}
    for s in o:
        name = o[s].get("prop")
        if name:
            ob = sc.objects[f"{action.name} · {name}"]
            # objet et pièces qui lui sont rattachées
            props[s] = [x for x in sc.objects if x == ob or x.name.startswith(ob.name + " ")]
    for f in range(start, end + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        track[f] = {}
        for s in o:
            n = "Left" if s == "L" else "Right"
            a, e, w = (skel.matrix_world @ skel.pose.bones[n + b].head for b in ("UpperArm", "LowerArm", "Hand"))
            line = (w - a).normalized()
            bend = (e - a) - line * (e - a).dot(line)
            track[f][s] = (rig.matrix_world @ rig.pose.bones[f"hand_fk.{s}"].matrix, e + bend.normalized() * 0.4,
                           {x.name: x.matrix_world.copy() for x in props.get(s, [])})
    for s in o:
        for fc in machine._fcurves(action):
            if any(f'"{b}.{s}"' in fc.data_path for b in ("upper_arm_parent", "upper_arm_fk", "forearm_fk", "hand_fk")):
                fc.mute = True
        par = rig.pose.bones[f"upper_arm_parent.{s}"]
        par["IK_FK"], par["pole_vector"] = 0.0, True
        for mch in (f"MCH-hand_ik.parent.{s}", f"MCH-upper_arm_ik_target.parent.{s}"):
            if mch in rig.pose.bones:
                for c in rig.pose.bones[mch].constraints:
                    c.mute = True
        for x in props.get(s, []):
            x.animation_data_clear()

    def per_frame(f):
        f = min(max(int(f), start), end)
        for s, cfg in o.items():
            sx = Vector((1 if s == "L" else -1, 1, 1))
            m, pole, objs = track[f][s]
            p = m.translation
            R = (Matrix.Translation(p + Vector(cfg.get("hand", (0, 0, 0))) * sx)
                 @ Matrix.Rotation(math.radians(cfg.get("yaw", 0)) * sx.x, 4, "Z")
                 @ Matrix.Rotation(math.radians(cfg.get("pitch", 0)), 4, "X") @ Matrix.Translation(-p))
            hb = rig.pose.bones[f"hand_ik.{s}"]
            hb.matrix = inv @ R @ m
            if cfg.get("flat"):
                B = (Vector(cfg["flat"]) * sx).normalized()
                A = B.cross(Vector((0, 0, 1))) * -sx.x          # jointures index → annulaire, paume en bas
                A = (A - B * A.dot(B)).normalized()
                for _ in range(3):
                    bpy.context.view_layer.update()
                    a, b = machine._hand_axes(skel, s)
                    cur = Matrix((a, b, a.cross(b))).transposed()
                    new = Matrix((A, B, A.cross(B))).transposed()
                    q = rig.matrix_world @ hb.matrix
                    t = q.translation.copy()
                    t.z = cfg.get("flat_z", 0.03)
                    hb.matrix = inv @ Matrix.Translation(t) @ (new @ cur.transposed() @ q.to_3x3()).to_4x4()
            rig.pose.bones[f"upper_arm_ik_target.{s}"].matrix = Matrix.Translation(
                inv @ (pole + Vector(cfg.get("elbow", (0, 0, 0))) * sx))
            for x in props.get(s, []):
                x.matrix_world = R @ objs[x.name]
        bpy.context.view_layer.update()
    return per_frame


# mouvements avec charge (lifts.py), utilisables de la même façon
import classics  # noqa: E402,F401  (s'ajoute à lifts.LIFTS)
import lifts  # noqa: E402

MOVES.update(lifts.LIFTS)
