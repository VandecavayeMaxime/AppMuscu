"""Mouvements avec charge (haltères, barre, poulie, barres parallèles…).

Lift complète movekit.Kit :
  - bras calculés directement (deux os : épaule, coude, poignet), sans relire le
    squelette : pas de tremblement, poignet dans l'axe de l'avant-bras ;
      k.grip(s, point, jointures, coude)      main refermée sur un point donné
      k.limb(s, bras, avant_bras, jointures)  directions des deux segments données
  - matériel : k.gear (copie du pack), k.beam (poutre entre deux points), k.rod
    (tube), Tower (poste à poulie du pack de machines, câble et pile qui suivent) ;
  - live=True : le corps garde l'animation du pack, seuls les bras sont refaits.

Jointures = direction index → auriculaire. Bras le long du corps : prise neutre
(0, 1, 0), pronation (sx, 0, 0), supination (-sx, 0, 0), avec sx = +1 à gauche.
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

import machine
from movekit import SIDES, Kit

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
STEEL, FRAME = "Gym · Brushed steel", "Gym · Graphite frame"
PAD, RUBBER = "Gym · Upholstery", "Gym · Rubber"
DUMBBELL = "Dumbbell_Biceps_Curl · Left dumbbell"
BARBELL = "Barbell_Deadlift · Barbell"
LIFTS = {}


def lift(fn):
    LIFTS[fn.__name__] = fn
    return fn


def V(*a):
    return Vector(a)


def mix(a, b, t):
    return Vector(a).lerp(Vector(b), t)


class Lift(Kit):
    def __init__(self, o, action, rig, skel, live=False, arms=True, keep=()):
        """keep : pièces du matériel de l'animation à garder (ex. "Station")."""
        super().__init__(o, action, rig, skel)
        self.live = live
        if live:
            for fc in machine._fcurves(action):
                # (certaines animations pilotent aussi les bras en mode cible)
                fc.mute = arms and any(b in fc.data_path for b in ('"hand_ik.', '"upper_arm_ik_target.'))
            if arms:
                machine._mute_arm_fk(rig, action)
            else:
                for s, _, _ in SIDES:
                    rig.pose.bones[f"upper_arm_parent.{s}"]["IK_FK"] = 1.0
        col = bpy.data.collections.get("Gym · " + action.name)
        if keep and col:
            col.hide_render = False
            for ob in filter(None, col.all_objects):
                if any(w in ob.name for w in keep):
                    ob.hide_render = ob.hide_viewport = False
        self.len, self.palm, self.knuckles = {}, {}, {}
        for s, n, _ in SIDES:
            S, E, W = (self.rest[n + b] for b in ("UpperArm", "LowerArm", "Hand"))
            self.len[s] = ((E - S).length, (W - E).length)
            a, b = machine._hand_axes(skel, s)
            h = self.fist(s) - self.at(n + "Hand")
            self.palm[s] = (h.dot(a), h.dot(b), h.dot(a.cross(b)))

    def reset(self):
        if self.live:
            self.M = Matrix.Identity(4)
            self.update()
        else:
            super().reset()

    # --- bras ----------------------------------------------------------------
    def shoulder(self, s):
        return self.at(("Left" if s == "L" else "Right") + "UpperArm")

    def _put(self, s, S, E, W, B, A, toward):
        """Main posée, coude en E (pôle dans le prolongement du pli)."""
        line = (W - S).normalized()
        out = (E - S) - line * (E - S).dot(line)
        if out.length < 0.004:
            out = toward - line * toward.dot(line)
        self.hand(s, W, fingers=B, knuckles=A, elbow=E + out.normalized() * 0.5)

    def limb(self, s, upper, fore, knuckles, fingers=None):
        """Bras par directions (épaule → coude, coude → poignet) ; renvoie le creux
        du poing. fingers : direction de la main (défaut : dans l'axe)."""
        S = self.shoulder(s)
        u, f = Vector(upper).normalized(), Vector(fore).normalized()
        E = S + u * self.len[s][0]
        W = E + f * self.len[s][1]
        self._put(s, S, E, W, Vector(fingers) if fingers else f, Vector(knuckles), u - f)
        return self.fist(s)

    def reach_to(self, s, W, elbow, reach=0.985):
        """Coude pour un poignet en W (ramené à portée du bras)."""
        S = self.shoulder(s)
        lu, lf = self.len[s]
        v = Vector(W) - S
        d = min(v.length, (lu + lf) * reach)
        n = v.normalized()
        a = (lu * lu - lf * lf + d * d) / (2 * d)
        D = Vector(elbow)
        o = (D - n * D.dot(n)).normalized()
        return S, S + n * a + o * math.sqrt(max(lu * lu - a * a, 1e-9)), S + n * d

    def wrist_at(self, s, W, fingers, knuckles, elbow):
        """Poignet en W, main orientée librement (main à plat, paumes sous une charge)."""
        S, E, W = self.reach_to(s, W, elbow)
        self._put(s, S, E, W, Vector(fingers), Vector(knuckles), Vector(elbow))

    def grip(self, s, G, A, elbow, flex=0.0, reach=0.985, fit=False):
        """Poing refermé en G, jointures dans la direction A, coude vers `elbow`
        (direction monde), poignet droit ; flex : poignet plié (°), + = vers la paume.
        fit : les jointures se redressent d'elles-mêmes à angle droit de l'avant-bras
        (corde souple : c'est elle qui suit la main, voir self.knuckles)."""
        S = self.shoulder(s)
        A = A0 = Vector(A).normalized()
        ha, hb, hn = self.palm[s]
        B = (Vector(G) - S).normalized()
        c, w = math.cos(math.radians(flex)), math.sin(math.radians(flex)) * (1 if hn > 0 else -1)
        for _ in range(30):
            B = (B - A * B.dot(A)).normalized()
            H = B * c + A.cross(B) * w
            W = Vector(G) - (A * ha + H * hb + A.cross(H) * hn)
            S, E, W = self.reach_to(s, W, elbow, reach)
            fore = (W - E).normalized()
            if fit:
                A = (A + (A0 - fore * A0.dot(fore)).normalized()).normalized()
            B = (B + fore) / 2
        self.knuckles[s] = A
        self._put(s, S, E, W, H, A, Vector(elbow))
        return self.fist(s)

    # --- corps ---------------------------------------------------------------
    def joint(self, control, bone, deg, axis="X"):
        """Tourne un contrôle autour de l'articulation `bone` (degrés)."""
        self.turn(control, self.at(bone), axis, math.radians(deg))

    def spine(self, deg, shares=(("spine_fk.002", "Chest", 0.45), ("spine_fk.003", "UpperChest", 0.35),
                                 ("neck", "Neck", 0.2))):
        """Enroule le dos vers l'avant, bassin fixe (spine_fk.001 entraînerait les hanches)."""
        for c, b, k in shares:
            self.joint(c, b, deg * k)

    def lean(self, deg, pivot, move=(0, 0, 0)):
        """Tout le corps penché vers l'avant de `deg` autour de `pivot`, puis déplacé."""
        pivot = Vector(pivot)
        self.body(Matrix.Translation(Vector(move)) @ Matrix.Translation(pivot)
                  @ Matrix.Rotation(math.radians(deg), 4, "X") @ Matrix.Translation(-pivot))

    # --- matériel ------------------------------------------------------------
    def gear(self, src, name, scale=1.0):
        """Copie indépendante d'un objet du pack (grand axe = X local)."""
        ob = self.sc.objects[src].copy()
        ob.data = ob.data.copy()
        ob.name = name
        ob.animation_data_clear()
        ob.parent = None
        ob.constraints.clear()
        ob["frame_me"] = True
        ob["gear_scale"] = scale
        self.sc.collection.objects.link(ob)
        ob.hide_render = ob.hide_viewport = False
        ob.matrix_world = Matrix.Identity(4)
        return ob

    def put(self, ob, point, axis, up=(0, 0, 1)):
        """Place un objet : centre, direction de son grand axe, et « haut »."""
        a = Vector(axis).normalized()
        u = Vector(up) - a * Vector(up).dot(a)
        if u.length < 1e-3:
            u = V(0, -1, 0) + a * a.y
        u.normalize()
        k = ob.get("gear_scale", 1.0)
        ob.matrix_world = Matrix.Translation(Vector(point)) @ (Matrix((a, u.cross(a), u)).transposed() * k).to_4x4()

    def dumbbells(self, scale=1.0):
        self.db = {s: self.gear(DUMBBELL, f"dumbbell_{s}", scale) for s, _, _ in SIDES}
        return self.db

    def carry(self, sides="LR"):
        """Haltères dans les poings."""
        self.update()
        for s in sides:
            a, b = machine._hand_axes(self.skel, s)
            self.put(self.db[s], self.fist(s), a, up=b)
        self.update()

    def beam(self, name, a, b, w=0.06, mat=FRAME, h=None, frame=False):
        """Poutre entre deux points (w : largeur, h : épaisseur)."""
        a, b = Vector(a), Vector(b)
        ob = machine._box(name, (0, 0, 0), ((b - a).length, w, h or w), mat)
        ob["frame_me"] = frame
        self.between(ob, a, b)
        return ob

    def between(self, ob, a, b):
        self.put(ob, (Vector(a) + Vector(b)) / 2, Vector(b) - Vector(a))

    def rod(self, name, pts=None, radius=0.014, mat=STEEL, frame=False):
        """Tube passant par des points ; redessiné avec bend()."""
        ob = bpy.data.objects.new(name, bpy.data.meshes.new(name))
        m = bpy.data.materials.get(mat)
        if m:
            ob.data.materials.append(m)
        self.sc.collection.objects.link(ob)
        ob["frame_me"], ob["r"] = frame, radius
        if pts:
            self.bend(ob, pts)
        return ob

    def bend(self, ob, pts):
        machine._tube(ob, [Vector(q) for q in pts], ob["r"], 14)


class Tower:
    """Poste à poulie (une tour du crossover du pack) : poulie placée où l'on veut,
    câble et pile de plaques qui suivent la main."""
    made = 0

    def __init__(self, k, height, pulley, rot=90.0, plates=3):
        """height : réglage du chariot (repère de la machine) ; pulley : [x, y] de la
        poulie ; rot : orientation de la tour (90 : devant le personnage)."""
        self.k = k
        before = set(bpy.data.objects)
        self.col, self.arm = machine._load(os.path.dirname(bpy.data.filepath),
                                           {"collection": "crossover", "armature": "cossover_armature"})
        new = [o for o in bpy.data.objects if o not in before]

        def find(n):
            return next(o for o in new if o.name.split(".")[0] == n)
        self.arm.pose.bones["cossover_right_height_control"].location = (0, height, 0)
        machine._clip_machine(self.col, self.arm, 2.0)
        for n in ("puller_1", "crossover_hook", "crossover_steel_cable_end_right"):
            find(n).hide_render = True
        k.update()
        self.cable = k.rod("cable", radius=0.004)
        case = find("crossover_bobbin_case_1")
        p0 = machine._centre(case)
        rz = Matrix.Rotation(math.radians(rot), 4, "Z")
        q = rz @ p0
        place = Matrix.Translation(V(pulley[0] - q.x, pulley[1] - q.y, 0)) @ rz
        root = bpy.data.objects.new("machine_root", None)
        k.sc.collection.objects.link(root)
        for o in [self.arm] + [o for o in self.col.all_objects if o.parent is None and o is not self.arm]:
            o.parent = root
        root.matrix_world = place
        k.update()
        self.pulley = place @ p0
        self.weight = self.arm.pose.bones["weight_1"]
        for c in self.weight.constraints:
            if c.type == "ACTION":
                c.mute = True
        machine._attach_plates(self.arm, "weight_1", plates)
        machine.recolor(self.col)
        case["frame_me"] = True
        self.zero = None
        print("POULIE", tuple(round(x, 2) for x in self.pulley))

    def pull(self, tip):
        """Bout du câble en `tip` ; la pile monte de la longueur tirée depuis la
        première image (pile posée)."""
        tip = Vector(tip)
        self.k.bend(self.cable, [self.pulley, tip])
        d = (tip - self.pulley).length
        if self.zero is None:
            self.zero = d
        self.weight.location = (0, max(d - self.zero, 0.0), 0)
        self.k.update()


class Rope:
    """Corde de poulie : deux brins souples avec un embout au bout."""

    def __init__(self, k):
        self.k = k
        self.ob = {s: k.rod(f"rope_{s}", radius=0.013, mat=RUBBER, frame=True) for s in "LR"}
        self.knob = {s: k.rod(f"rope_knob_{s}", radius=0.022, mat=RUBBER) for s in "LR"}

    def lay(self, tip, grips, along):
        """tip : anneau du câble ; grips : creux des poings ; along : sens de la corde
        dans la main (du câble vers l'embout)."""
        for s, _, _ in SIDES:
            g, a = Vector(grips[s]), Vector(along[s]).normalized()
            self.k.bend(self.ob[s], [tip, g - a * 0.06, g, g + a * 0.09])
            self.k.bend(self.knob[s], [g + a * 0.085, g + a * 0.12])


class Handle:
    """Poignée simple de poulie : barre dans le poing, sangles qui contournent les
    doigts jusqu'à l'anneau."""

    def __init__(self, k, s):
        self.k, self.s = k, s
        self.bar = k.rod(f"handle_{s}", radius=0.014, mat=RUBBER, frame=True)
        self.strap = k.rod(f"strap_{s}", radius=0.006, frame=True)

    def lay(self, G, toward, square=0.8):
        """Place la poignée en G, tournée vers `toward` ; renvoie l'anneau.
        square : 1 = sangles à angle droit de la barre, 0 = droit vers la poulie."""
        a, _ = machine._hand_axes(self.k.skel, self.s)
        d = Vector(toward) - G
        d = (d - a * d.dot(a) * square).normalized()
        tip = G + d * 0.18
        self.k.bend(self.bar, [G + a * 0.07, G - a * 0.07])
        self.k.bend(self.strap, [G + a * 0.064, G + a * 0.06 + d * 0.09, tip, G - a * 0.06 + d * 0.09, G - a * 0.064])
        return tip


def action_gear(action, word):
    col = bpy.data.collections.get("Gym · " + action.name)
    return [ob for ob in filter(None, col.all_objects if col else ()) if word in ob.name]


def drop_above(ob, z, x):
    """Retire d'un objet les sommets à la fois plus hauts que z et à plus de x du milieu."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    q = [(v, ob.matrix_world @ v.co) for v in bm.verts]
    bmesh.ops.delete(bm, geom=[v for v, c in q if c.z > z and abs(c.x) > x], context="VERTS")
    ob.data = ob.data.copy()
    bm.to_mesh(ob.data)
    bm.free()


def down(sx, out=0.12, fwd=0.0):
    return V(sx * out, -fwd, -1.0)


# --- sur une animation du pack ------------------------------------------------
@lift
def swap_dumbbells(o, action, rig, skel):
    """Corps de l'animation du pack, bras tendus à la verticale, haltères qui passent
    devant les cuisses (ahead : avance des mains, en haut et en bas)."""
    k = Lift(o, action, rig, skel, live=True)
    k.dumbbells(o.get("scale", 1.0))
    a0, a1 = o.get("ahead", [0.42, 0.12])

    def pose(p, f):
        a = a0 + (a1 - a0) * p
        for s, _, sx in SIDES:
            k.limb(s, down(sx, o.get("out", 0.12), a - 0.06), down(sx, o.get("fore_out", 0.06), a + 0.06),
                   V(sx, o.get("twist", 0.5), 0))
        k.carry()
    return k.run(pose)


@lift
def carry_dumbbells(o, action, rig, skel):
    """Corps de l'animation du pack, bras le long du corps, un haltère par main."""
    k = Lift(o, action, rig, skel, live=True)
    k.dumbbells(o.get("scale", 1.0))

    def pose(p, f):
        for s, _, sx in SIDES:
            k.limb(s, down(sx, o.get("out", 0.22), -0.03), down(sx, o.get("fore_out", 0.06), 0.12), (0, 1, 0.1))
        k.carry()
    return k.run(pose)


@lift
def goblet(o, action, rig, skel):
    """Squat gobelet : haltère à la verticale contre la poitrine, tenu sous sa tête."""
    k = Lift(o, action, rig, skel, live=True)
    db = k.gear(DUMBBELL, "dumbbell_goblet", o.get("scale", 1.25))

    def pose(p, f):
        c = (k.shoulder("L") + k.shoulder("R")) / 2 + V(0, -o.get("ahead", 0.27), o.get("dz", -0.13))
        k.put(db, c, (0, 0, 1), up=(0, -1, 0))
        for s, _, sx in SIDES:
            k.wrist_at(s, c + V(sx * o.get("hand_x", 0.085), 0.03, o.get("hand_z", 0.0)),
                       V(-sx * 0.1, -0.15, 1), V(0, -1, -0.15), V(sx * o.get("elbow_out", 0.25), 0, -1))
    return k.run(pose)


# --- debout, bras libres ------------------------------------------------------
@lift
def arm_curl(o, action, rig, skel):
    """Curl : coudes fixes, seul l'avant-bras tourne. grip : "neutral" (marteau),
    "ez" (barre coudée, demi-supination), "sup" ou "pron" (avec haltères, ou barre
    droite si "bar"). seat : garde le siège de l'animation reprise."""
    k = Lift(o, action, rig, skel, keep=("Station",) if o.get("seat") else ())
    grip = o.get("grip")
    ez = grip == "ez"
    bar0 = k.gear("Barbell_Bench_Press · Barbell", "curl_bar") if o.get("bar") else None
    tilt = math.radians(o.get("tilt", 22))
    if ez:
        bar = k.rod("ez_bar", radius=0.013, frame=True)
        plates = []
        for i, side in enumerate((1, -1)):
            pl = k.gear(BARBELL, f"ez_plate_{i}", 1.0)
            machine._keep_box(pl, V(0.5 if side > 0 else -9, -9, -9), V(9 if side > 0 else -0.5, 9, 9))
            c = machine._centre(pl)
            z = o.get("plate", 0.6)
            pl.data.transform(Matrix.Diagonal((1, z, z, 1)) @ Matrix.Translation(-c))
            plates.append((side, pl))
    elif not bar0:
        k.dumbbells(o.get("scale", 1.0))
    a0, a1 = o.get("from", 12), o.get("to", 132)

    def pose(p, f):
        t = math.radians(a0 + (a1 - a0) * p)
        F = V(0, -math.sin(t), -math.cos(t))            # avant-bras
        T = V(0, math.cos(t), -math.sin(t))             # vers l'auriculaire, prise neutre
        for s, _, sx in SIDES:
            u = V(sx * o.get("out", 0.1), -math.sin(math.radians(o.get("swing", 6) * p)), -1)
            if ez:
                k.limb(s, u, F + X * sx * o.get("fore_out", -0.12), X * -sx * math.cos(tilt) + T * math.sin(tilt))
            else:
                # "sup" : paumes vers le haut ; "pron" : paumes vers le bas
                # ; "turn" : neutre en bas, paumes vers le haut en montant
                A = {"sup": -X * sx, "pron": X * sx, "turn": mix(T, -X * sx, min(p * 1.6, 1) ** 2 * (3 - 2 * min(p * 1.6, 1)))}.get(grip, T)
                k.limb(s, u, F + X * sx * o.get("fore_out", 0.05), A)
        if bar0:
            c = (k.fist("L") + k.fist("R")) / 2
            k.put(bar0, c, X, up=F)
            k.update()
            return
        if not ez:
            k.carry()
            return
        gl, gr = k.fist("L"), k.fist("R")
        c, gx, w, g = (gl + gr) / 2, abs(gl.x - gr.x) / 2, 0.07, math.tan(tilt)
        # profil de la barre : prises inclinées, creux au centre
        half = [(0.0, -w * g + 0.035), (gx - w, -w * g), (gx + w, w * g), (gx + w + 0.07, 0.0), (gx + 0.36, 0.0)]
        prof = [(-x, z) for x, z in half[:0:-1]] + half
        k.bend(bar, [c + X * x - T * z for x, z in prof])
        for side, pl in plates:
            k.put(pl, c + X * side * (gx + o.get("plate_x", 0.22)), X, up=F)
        k.update()
    return k.run(pose)


@lift
def shrug(o, action, rig, skel):
    """Haussement d'épaules : bras tendus, seules les épaules montent."""
    k = Lift(o, action, rig, skel)
    k.dumbbells(o.get("scale", 1.15))

    def pose(p, f):
        for s, n, sx in SIDES:
            k.joint(f"shoulder.{s}", n + "Shoulder", -sx * o.get("lift", 22) * p, "Y")
        for s, _, sx in SIDES:
            k.limb(s, down(sx, o.get("out", 0.17), -0.02), down(sx, o.get("fore_out", 0.08), 0.1), (0, 1, 0.1))
        k.carry()
    return k.run(pose)


# --- développés ---------------------------------------------------------------
@lift
def press_dumbbells(o, action, rig, skel):
    """Développé aux haltères sur le banc de l'animation reprise : trajet des poings
    de "low" à "top" (côté gauche, en miroir à droite)."""
    k = Lift(o, action, rig, skel, keep=("Station",))
    k.dumbbells(o.get("scale", 1.0))

    def pose(p, f):
        for s, _, sx in SIDES:
            G = mix(o["low"], o["top"], p) + X * o.get("arc", 0.03) * math.sin(math.pi * p)
            k.grip(s, V(sx * G.x, G.y, G.z), V(sx, o.get("twist", 0.25), 0),
                   V(sx * o["elbow"][0], o["elbow"][1], o["elbow"][2]))
        k.carry()
    return k.run(pose)


@lift
def press_machine(o, action, rig, skel):
    """Développé épaules à la machine : siège de l'animation reprise, deux leviers
    articulés derrière le dossier."""
    k = Lift(o, action, rig, skel, keep=("Station",))
    py, pz = o.get("pivot", [0.62, 1.36])
    hx, R = o.get("hand_x", 0.4), o.get("radius", 0.6)
    ax = hx + 0.14
    lo, hi = o.get("angles", [-12, 36])
    k.beam("sp_post", (0, py, 0), (0, py, pz + 0.1), 0.09, frame=True)
    k.beam("sp_cross", (-ax, py, pz), (ax, py, pz), 0.07)
    k.beam("sp_foot", (-0.4, py + 0.05, 0.03), (0.4, py + 0.05, 0.03), 0.07)
    k.beam("sp_base", (0, py, 0.03), (0, 0.1, 0.03), 0.07)
    arms, handles = {}, {}
    for s, _, sx in SIDES:
        arms[s] = k.beam(f"sp_lever_{s}", (0, 0, 0), (R, 0, 0), 0.05, STEEL, frame=True)
        handles[s] = k.rod(f"sp_handle_{s}", radius=0.016, mat=RUBBER, frame=True)

    def pose(p, f):
        t = math.radians(lo + (hi - lo) * p)
        for s, _, sx in SIDES:
            piv = V(sx * ax, py, pz)
            end = piv + V(0, -math.cos(t), math.sin(t)) * R
            k.between(arms[s], piv, end)
            G = V(sx * hx, end.y, end.z)
            k.bend(handles[s], [end + X * sx * 0.02, G - X * sx * 0.07])
            k.grip(s, G, (sx, 0, 0), V(sx * 0.8, o.get("elbow_y", -0.2), -1))
    return k.run(pose)


# --- à la barre fixe, aux barres parallèles -----------------------------------
@lift
def dip(o, action, rig, skel):
    """Dips : barres parallèles construites, corps entre les deux. lean : buste
    penché (°) — pectoraux si penché, triceps si droit."""
    k = Lift(o, action, rig, skel)
    bx, bz = o.get("width", 0.3), o.get("bar_z", 1.25)
    for s, _, sx in SIDES:
        k.rod(f"dip_bar_{s}", [(sx * bx, -0.35, bz), (sx * bx, 0.5, bz)], 0.018, frame=True)
        for i, y in enumerate((-0.3, 0.45)):
            k.beam(f"dip_post_{s}{i}", (sx * bx, y, 0), (sx * bx, y, bz - 0.01), 0.05)
        k.beam(f"dip_foot_{s}", (sx * bx, -0.5, 0.03), (sx * bx, 0.65, 0.03), 0.07, frame=True)
    k.beam("dip_back", (-bx, 0.45, 0.4), (bx, 0.45, 0.4), 0.05)
    k.legs(ik=False)
    sh = k.mid("UpperArm")
    top, low = o.get("top", 0.585), o.get("low", 0.3)

    def pose(p, f):
        z = bz + top + (low - top) * p
        y = o.get("back", 0.0) + (o.get("forward", -0.08) - o.get("back", 0.0)) * p
        k.lean(o.get("lean", 25) * (0.6 + 0.4 * p), sh, V(0, y, z) - V(0, sh.y, sh.z))
        for s, n, _ in SIDES:
            k.joint(f"thigh_fk.{s}", n + "UpperLeg", o.get("thigh", 10))
            k.joint(f"shin_fk.{s}", n + "LowerLeg", o.get("shin", 85))
            k.joint(f"foot_fk.{s}", n + "Foot", o.get("foot", 25))
        for s, _, sx in SIDES:
            k.grip(s, V(sx * bx, 0, bz), (0, 1, 0), V(sx * o.get("elbow_out", 0.5), 1, 0.15), flex=o.get("flex", 0))
    return k.run(pose)


@lift
def hang_legs(o, action, rig, skel):
    """Relevé de jambes suspendu : bras tendus, jambes presque tendues jusqu'à
    l'horizontale ou au-dessus, bassin qui s'enroule en fin de course."""
    k = Lift(o, action, rig, skel)
    w, bz = o.get("width", 0.32), o.get("bar_z", 2.55)
    k.legs(ik=False)
    sh = k.mid("UpperArm")
    machine._pullup_bar(0.0, sh.y, bz, 0.8, 0.8)

    def pose(p, f):
        k.lean(-o.get("tilt", 14) * p, sh, V(0, o.get("sway", 0.05) * p, bz - o.get("reach", 0.575) - sh.z))
        for s, n, _ in SIDES:
            k.joint(f"thigh_fk.{s}", n + "UpperLeg", o.get("start", 4) - o.get("raise", 92) * p)
            k.joint(f"shin_fk.{s}", n + "LowerLeg", o.get("knee", 12))
            k.joint(f"foot_fk.{s}", n + "Foot", o.get("foot", 30))
        for s, _, sx in SIDES:
            k.grip(s, V(sx * w, sh.y, bz), (sx, 0, 0), V(sx, 0.4, 0))
    return k.run(pose)


# --- tirage -------------------------------------------------------------------
@lift
def tbar(o, action, rig, skel):
    """Rowing T-bar : barre articulée au sol derrière le pratiquant, qui passe entre
    les jambes ; poignée en V serrée, disque devant."""
    k = Lift(o, action, rig, skel)
    base, L = Vector(o.get("pivot", [0, 1.35, 0.06])), o.get("hand_at", 1.72)
    k.beam("tb_foot", base - X * 0.2, base + X * 0.2, 0.09, frame=True)
    bar = k.rod("tb_bar", radius=0.016, frame=True)
    plate = k.gear(BARBELL, "tb_plate", o.get("plate", 0.75))
    machine._keep_box(plate, V(0.5, -9, -9), V(9, 9, 9))
    plate.data.transform(Matrix.Translation(-machine._centre(plate)))
    vh = k.rod("tb_handle", radius=0.013, frame=True)
    lo, hi = o.get("angles", [17, 30])

    H = k.mid("UpperLeg")
    k.legs(ik=True)

    def pose(p, f):
        k.lean(-o.get("upright", 16), H)
        k.feet_fixed()
        t = math.radians(lo + (hi - lo) * p)
        d, up = V(0, -math.cos(t), math.sin(t)), V(0, math.sin(t), math.cos(t))
        c = base + d * L
        k.bend(bar, [base, base + d * (L + o.get("nose", 0.55))])
        k.put(plate, base + d * (L + o.get("plate_at", 0.42)), d)
        gx, gz = o.get("grip", [0.085, 0.07])
        hl, hr = (c + X * sx * gx + up * gz for sx in (1, -1))
        under = c - up * 0.02 + d * 0.07
        k.bend(vh, [hl - d * 0.07, hl + d * 0.07, under, hr + d * 0.07, hr - d * 0.07])
        for s, _, sx in SIDES:
            k.grip(s, hl if s == "L" else hr, -d, V(sx * o.get("elbow_out", 0.25), 1, 0.6))
    return k.run(pose)


# --- poulie -------------------------------------------------------------------
@lift
def cable_lateral(o, action, rig, skel):
    """Élévation latérale à la poulie basse, un bras ; le câble croise devant le corps."""
    k = Lift(o, action, rig, skel)
    tw = Tower(k, o.get("height", 0.0), o.get("pulley", [-0.95, -0.28]), o.get("rot", 0))
    ring = Handle(k, "L")
    lo, hi = o.get("angles", [4, 88])

    def pose(p, f):
        t = math.radians(lo + (hi - lo) * p)
        t2 = t - math.radians(o.get("elbow", 4))
        # l'épaule monte avec le bras ; coude vers l'arrière, avant-bras vers l'avant
        k.joint("shoulder.L", "LeftShoulder", -o.get("lift", 16) * p, "Y")
        y = o.get("ahead", 0.3) + (o.get("forward", 0.25) - o.get("ahead", 0.3)) * p
        u = V(math.sin(t), -y, -math.cos(t))
        fo = V(math.sin(t2), -y - o.get("bend", 0.25), -math.cos(t2))
        G = k.limb("L", u, fo, V(o.get("twist", 0.2), 1, 0))
        # main droite à plat sur la hanche
        k.hand("R", k.at("RightUpperLeg") + Vector(o.get("rest_hand", [-0.13, -0.02, 0.14])), fingers=V(0.3, -0.75, -0.55),
               knuckles=V(0, 0.6, -0.8), elbow=k.shoulder("R") + V(-0.8, 0.25, -0.3))
        tw.pull(ring.lay(G, tw.pulley))
    return k.run(pose)


@lift
def cable_fly(o, action, rig, skel):
    """Écarté à la poulie, debout entre deux tours ; mains qui se rejoignent devant."""
    k = Lift(o, action, rig, skel)
    px, py = o.get("pulley", [1.15, 0.3])
    h, rot = o.get("height", 0.9), o.get("rot", 0)
    tw = {"R": Tower(k, h, [-px, py], rot), "L": Tower(k, h, [px, py], rot + 180)}
    rings = {s: Handle(k, s) for s in "LR"}
    H = k.mid("UpperLeg")
    a0, a1 = o.get("open", 84), o.get("close", -14)
    z0, z1 = o.get("dz", [-0.12, -0.4])
    k.legs(ik=True)

    def pose(p, f):
        k.lean(o.get("lean", 8), H)
        k.feet_fixed()
        t, z = math.radians(a0 + (a1 - a0) * p), z0 + (z1 - z0) * p
        t2 = t - math.radians(o.get("elbow", 24))
        for s, _, sx in SIDES:
            G = k.limb(s, V(sx * math.sin(t), -math.cos(t), z), V(sx * math.sin(t2), -math.cos(t2), z + 0.05), V(0, 0, -1))
            tw[s].pull(rings[s].lay(G, tw[s].pulley, o.get("square", 0.0)))
    return k.run(pose)


@lift
def face_pull(o, action, rig, skel):
    """Face pull : corde à hauteur du visage, tirée vers les oreilles, coudes hauts."""
    k = Lift(o, action, rig, skel)
    tw = Tower(k, o.get("height", 0.6), [0, -o.get("far", 1.35)], o.get("rot", 90))
    rope = Rope(k)
    sh = k.mid("UpperArm")
    u0, u1 = o.get("open", [3, 88])

    def pose(p, f):
        G, al = {}, {}
        # le bras s'ouvre vers le côté pendant que l'avant-bras se redresse
        t = math.radians(u0 + (u1 - u0) * p)
        F = mix(V(-0.45, -1, 0.05), o.get("fore_end", [-0.25, -0.45, 0.85]), p).normalized()
        for s, _, sx in SIDES:
            f_ = V(sx * F.x, F.y, F.z)
            A = mix(V(sx, 0, o.get("knuckle_z", -0.5)), V(sx * 0.85, 0.4, 0), p)
            al[s] = (A - f_ * A.dot(f_)).normalized()
            G[s] = k.limb(s, V(sx * math.sin(t), -math.cos(t), o.get("dz", 0.0) * p), f_, al[s])
        c = (G["L"] + G["R"]) / 2
        # corde de longueur constante : l'anneau recule quand les mains s'écartent
        tip = c + (tw.pulley - c).normalized() * math.sqrt(max(o.get("rope", 0.44) ** 2 - G["L"].x ** 2, 0.01))
        tip.x = 0
        rope.lay(tip, G, al)
        tw.pull(tip)
    return k.run(pose)


@lift
def cable_crunch(o, action, rig, skel):
    """Crunch à la poulie haute, à genoux : hanches fixes, le dos s'enroule, les
    mains tiennent la corde près de la tête."""
    k = Lift(o, action, rig, skel)
    tw = Tower(k, o.get("height", 1.0), [0, -o.get("far", 0.75)], o.get("rot", 90))
    rope = Rope(k)
    k.legs(ik=False)
    H, thigh = k.mid("UpperLeg"), o.get("thigh", 6)
    h0, h1 = o.get("hips", [14, 38])
    st = {"z": 0.0}
    b0, b1 = o.get("bend", [0, 70])

    def body(p):
        hip = h0 + (h1 - h0) * p
        k.lean(hip, H, V(0, 0, st["z"]))
        for s, n, _ in SIDES:
            k.joint(f"thigh_fk.{s}", n + "UpperLeg", thigh - hip)
            k.joint(f"shin_fk.{s}", n + "LowerLeg", 92 - thigh)
            k.joint(f"foot_fk.{s}", n + "Foot", o.get("foot", 55))
        k.spine(b0 + (b1 - b0) * p)

    def pose(p, f):
        body(p)
        head = k.at("Head")
        up = (k.at("Head", True) - head).normalized()
        fw = V(0, up.z, -up.y)                              # perpendiculaire, vers le visage
        fw = -fw if up.z > 0 and fw.y > 0 else fw
        G, al = {}, {}
        for s, _, sx in SIDES:
            g = head + up * o.get("hand_up", 0.1) + fw * o.get("hand_fwd", 0.13) + X * sx * o.get("hand_x", 0.1)
            # paumes vers le visage : la corde entre côté auriculaire, l'embout sort côté
            # pouce ; la prise reste la même quand le corps bascule
            e = o.get("elbow", [0.3, 1.0, -0.4])
            G[s] = k.grip(s, g, -X * sx + fw * o.get("turn", 0.3), X * sx * e[0] + fw * e[1] + up * e[2], fit=True)
            al[s] = -k.knuckles[s]
        c = (G["L"] + G["R"]) / 2
        tip = c + (tw.pulley - c).normalized() * 0.22
        rope.lay(tip, G, al)
        tw.pull(tip)

    body(0.0)
    st["z"] = -k.skin().lowest()
    k.reset()
    body(0.0)
    k.mat()
    return k.run(pose)


# --- jambes -------------------------------------------------------------------
@lift
def seated_leg_curl(o, action, rig, skel):
    """Leg curl assis : jambes tendues devant, le boudin derrière les chevilles
    descend ; cale au-dessus des cuisses."""
    k = Lift(o, action, rig, skel, keep=("Station",))
    k.legs(ik=False)
    roller = k.rod("lc_roller", radius=0.055, mat=PAD, frame=True)
    ty, tz = o.get("thigh_pad", [-0.28, 0.76])
    hx, hy, hz = o.get("hands", [0.33, 0.02, 0.6])
    k.rod("lc_thigh_pad", [(-0.27, ty, tz), (0.27, ty, tz)], 0.05, PAD, True)
    levers = {}
    for s, _, sx in SIDES:
        # montant du cale-cuisses, puis longeron vers l'arrière : la traverse passe sous
        # l'assise, pas dans les mollets quand les jambes sont pliées
        k.beam(f"lc_side_{s}", (sx * 0.3, ty, tz), (sx * 0.3, ty, 0.43), 0.04, STEEL)
        k.beam(f"lc_rail_{s}", (sx * 0.3, ty, 0.45), (sx * 0.3, 0.12, 0.45), 0.04, STEEL)
        levers[s] = k.beam(f"lc_lever_{s}", (0, 0, 0), (o.get("shin", 0.4), 0, 0), 0.04, STEEL)
        # poignées de chaque côté de l'assise
        k.rod(f"lc_grip_{s}", [(sx * hx, hy - 0.08, hz), (sx * hx, hy + 0.08, hz)], 0.015, RUBBER, True)
        k.beam(f"lc_grip_arm_{s}", (sx * hx, hy + 0.06, hz), (sx * 0.15, hy + 0.06, 0.5), 0.03, STEEL)
    k.rod("lc_side_low", [(-0.3, 0.1, 0.45), (0.3, 0.1, 0.45)], 0.02)
    for ob in action_gear(action, "Station"):
        machine._keep_box(ob, V(-0.28, -9, -9), V(0.28, 9, 9))
        drop_above(ob, 0.55, 0.2)            # poignées d'origine : elles entraient dans les cuisses
    # bras fixe du bâti jusqu'à l'axe des leviers, à hauteur du genou
    knee = k.at("LeftLowerLeg")
    for s, _, sx in SIDES:
        k.beam(f"lc_arm_{s}", (sx * 0.31, ty, knee.z), (sx * 0.31, knee.y, knee.z), 0.035, STEEL)
        k.rod(f"lc_axis_{s}", [(sx * 0.295, knee.y, knee.z), (sx * 0.385, knee.y, knee.z)], 0.028, RUBBER)
    a0, a1 = o.get("flex", [0, 100])

    def pose(p, f):
        for s, n, sx in SIDES:
            k.joint(f"shin_fk.{s}", n + "LowerLeg", a0 + (a1 - a0) * p)
            k.grip(s, V(sx * hx, hy, hz), (0, 1, 0.1), V(sx * 0.5, 1, 0))
        K, F = k.at("LeftLowerLeg"), k.at("LeftFoot")
        K, F = V(0, K.y, K.z), V(0, F.y, F.z)
        d = (F - K).normalized()
        c = K + d * ((F - K).length - 0.05) + V(0, -d.z, d.y) * o.get("roll", 0.1)
        k.bend(roller, [c - X * 0.32, c + X * 0.32])
        for s, _, sx in SIDES:
            k.between(levers[s], K + X * sx * 0.35, c + X * sx * 0.35)
    return k.run(pose)
