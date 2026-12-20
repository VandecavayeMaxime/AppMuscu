"""Mouvements courants construits sur Lift (lifts.py) : développés à la barre, soulevés
et squats larges, fentes, bras assis ou penché, machines de hanche, abdos.

Repère : le personnage regarde vers -Y, sa gauche est +X, Z vers le haut. Les
positions [y, z] sont dans le plan du corps. Réglages dans pack_exercises.json.
"""
import math

import bpy
from mathutils import Matrix, Vector

import machine
from lifts import (BARBELL, DUMBBELL, FRAME, PAD, RUBBER, STEEL, Handle, Lift, Tower, V, X, Y, Z,
                   down, lift, mix)
from movekit import SIDES

SMALL_BAR = "Barbell_Bench_Press · Barbell"


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


class Body(Lift):
    """Lift avec le bassin et les pieds placés librement."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.H = self.mid("UpperLeg")

    def hips(self, y, z, lean=0.0):
        """Bassin en (y, z), buste penché vers l'avant de `lean` degrés."""
        self.lean(lean, self.H, V(0, y - self.H.y, z - self.H.z))

    def step(self, s, x, y, z=0.0, yaw=0.0, heel=0.0, out=0.0):
        """Pied à plat, cheville en (±x, y), semelle à la hauteur z ; yaw : pointe vers
        l'extérieur (°) ; heel : talon levé (°), l'avant du pied restant posé ; out :
        genou écarté (m)."""
        n = "Left" if s == "L" else "Right"
        sx = 1 if s == "L" else -1
        a0, ball = self.foot0[s].translation, self.rest[n + "Toes"]
        dst = V(sx * x, y, a0.z + z)
        M = (Matrix.Translation(dst) @ Matrix.Rotation(math.radians(yaw) * sx, 4, "Z")
             @ Matrix.Translation(ball - a0) @ Matrix.Rotation(math.radians(heel), 4, "X")
             @ Matrix.Translation(-ball)) @ self.foot0[s]
        hip = self.at(n + "UpperLeg")
        fwd = V(sx * math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0)
        knee = (hip + M.translation) / 2 + fwd * 0.9 + X * sx * out
        self.foot(s, M, knee)
        if abs(heel) > 0.5:
            # les orteils restent à plat pendant que le talon se lève
            self.update()
            axis = Matrix.Rotation(math.radians(yaw) * sx, 3, "Z") @ X
            self.turn(f"toe_ik.{s}", self.at(n + "Toes"), axis, math.radians(-heel * 0.9))

    def bar(self, name="barbell", small=False, scale=1.0):
        return self.gear(SMALL_BAR if small else BARBELL, name, scale)

    def smith(self, y, top=2.1):
        """Rails verticaux d'une Smith machine ; renvoie la fonction qui place les
        coulisseaux à la hauteur de la barre."""
        for s, _, sx in SIDES:
            self.beam(f"smith_rail_{s}", (sx * 0.56, y + 0.045, 0.02), (sx * 0.56, y + 0.045, top), 0.045, STEEL, frame=True)
            self.beam(f"smith_foot_{s}", (sx * 0.56, y - 0.35, 0.03), (sx * 0.56, y + 0.45, 0.03), 0.07, frame=True)
        self.beam("smith_top", (-0.59, y + 0.045, top), (0.59, y + 0.045, top), 0.05)
        cars = [machine._box(f"smith_car_{s}", (0, 0, 0), (0.085, 0.14, 0.13), FRAME) for s in "LR"]

        def follow(z):
            for ob, sx in zip(cars, (1, -1)):
                ob.matrix_world = Matrix.Translation(V(sx * 0.56, y + 0.022, z))
        return follow

    def hands_on_rails(self, hx, hy, hz):
        """Poignées de chaque côté d'un siège."""
        for s, _, sx in SIDES:
            self.rod(f"seat_grip_{s}", [(sx * hx, hy - 0.08, hz), (sx * hx, hy + 0.08, hz)], 0.015, RUBBER, True)
            self.beam(f"seat_grip_arm_{s}", (sx * hx, hy + 0.06, hz), (sx * 0.15, hy + 0.06, 0.5), 0.03, STEEL)

    def hang_arms(self, db=False):
        for s, _, sx in SIDES:
            self.limb(s, down(sx, 0.3 if db else 0.2, -0.03), down(sx, 0.06, 0.12), (0, 1, 0.1))
        if db:
            self.carry()

    def hand_on_hip(self, s):
        n, sx = ("Left", 1) if s == "L" else ("Right", -1)
        self.hand(s, self.at(n + "UpperLeg") + V(sx * 0.16, -0.02, 0.15), fingers=V(-sx * 0.3, -0.75, -0.55),
                  knuckles=V(0, 0.6, -0.8), elbow=self.shoulder(s) + V(sx * 0.8, 0.25, -0.3))


# --- développés ---------------------------------------------------------------
@lift
def press_bar(o, action, rig, skel):
    """Développé à la barre, trajet donné : low → top [y, z], mains à ±hx. smith :
    barre guidée (trajet vertical). tilt : corps basculé tête en bas, sur un banc
    décliné construit."""
    tilt = o.get("tilt", 0)
    k = Body(o, action, rig, skel, keep=() if tilt else ("Station",))
    bar = k.bar(small=True)
    low, top, hx = o["low"], o["top"], o.get("hx", 0.36)
    rails = k.smith(low[0], o.get("rail", 2.1)) if o.get("smith") else None
    if tilt:
        k.legs(ik=False)

    def body():
        if tilt:
            k.lean(-tilt, k.H, V(0, 0, o.get("raise", 0.18)))
            for s, n, _ in SIDES:
                k.joint(f"shin_fk.{s}", n + "LowerLeg", o.get("shin", 10))

    if tilt:
        body()
        H, S = k.mid_now("UpperLeg"), k.mid_now("UpperArm")
        ax = (S - H).normalized()
        nrm = V(0, ax.z, -ax.y) * (1 if ax.y > 0 else -1)
        a, b = H - ax * 0.3 + nrm * 0.155, H + ax * 0.82 + nrm * 0.155
        k.beam("bench_pad", a, b, 0.38, PAD, 0.08, frame=True)
        for q, i in ((a + ax * 0.12, 0), (b - ax * 0.2, 1)):
            k.beam(f"bench_post{i}", q, V(0, q.y, 0.03), 0.06)
            k.beam(f"bench_foot{i}", V(-0.27, q.y, 0.03), V(0.27, q.y, 0.03), 0.07, frame=True)
        an = k.mid_now("Foot")
        kn = k.mid_now("LowerLeg")
        d = (an - kn).normalized()
        c = an - d * 0.07 + V(0, d.z, -d.y) * o.get("roll", 0.095)
        k.rod("leg_roller", [c - X * 0.34, c + X * 0.34], 0.05, PAD, True)
        k.beam("leg_roller_post", c, V(0, a.y, a.z - 0.02), 0.05)

    def pose(p, f):
        body()
        c = V(0, lerp(low[0], top[0], p), lerp(low[1], top[1], p))
        k.put(bar, c, X)
        e0, e1 = o.get("elbow", [1, -0.3, -0.8]), o.get("elbow_top", o.get("elbow", [1, -0.3, -0.8]))
        e = mix(e0, e1, p)
        for s, _, sx in SIDES:
            k.grip(s, V(sx * hx, c.y, c.z), (sx, 0, 0), V(sx * e.x, e.y, e.z))
        if rails:
            rails(c.z)
    return k.run(pose)


@lift
def chest_fly(o, action, rig, skel):
    """Écarté couché aux haltères : coudes légèrement pliés, bras en arc de cercle."""
    k = Body(o, action, rig, skel, keep=("Station",))
    k.dumbbells(o.get("scale", 1.0))
    lo, hi = o.get("angles", [84, 14])

    def pose(p, f):
        t = math.radians(lerp(lo, hi, p))
        t2 = t - math.radians(o.get("elbow", 26))
        for s, _, sx in SIDES:
            k.limb(s, V(sx * math.sin(t), o.get("feet", -0.15), math.cos(t)),
                   V(sx * math.sin(t2), o.get("feet", -0.15) * 0.3, math.cos(t2)), (0, -1, 0))
        k.carry()
    return k.run(pose)


@lift
def pullover(o, action, rig, skel):
    """Pullover : un haltère tenu à deux mains, paumes à plat sous la tête du haut,
    bras presque tendus, du dessus de la poitrine jusque derrière la tête. Les
    poignets se redressent en descendant : l'haltère pend et tourne moins que les bras."""
    k = Body(o, action, rig, skel, keep=("Station",))
    sc = o.get("scale", 1.3)
    db = k.gear(DUMBBELL, "dumbbell_pullover", sc)
    a0, a1 = o.get("angles", [4, 84])
    e0, e1 = o.get("wrist", [68, 48])           # extension du poignet (°)

    def pose(p, f):
        t, e = math.radians(lerp(a0, a1, p)), math.radians(lerp(e0, e1, p))
        d, h = V(0, math.sin(t), math.cos(t)), V(0, math.cos(t), -math.sin(t))
        B = d * math.cos(e) + h * math.sin(e)           # doigts
        N = d * math.sin(e) - h * math.cos(e)           # normale de la paume, axe de l'haltère
        w = (k.shoulder("L") + k.shoulder("R")) / 2 + d * o.get("reach", 0.5)
        for s, _, sx in SIDES:
            k.wrist_at(s, w + X * sx * o.get("hand_x", 0.07), B - X * sx * o.get("toe", 0.1),
                       X * sx + B * o.get("toe", 0.1), V(sx, 0, 0) - h * o.get("elbow", 0.3))
        # l'haltère se pose sur les paumes réellement atteintes
        k.update()
        w = (k.at("LeftHand") + k.at("RightHand")) / 2
        palm = w + B * o.get("palm", 0.085) + N * o.get("thick", 0.03)
        k.put(db, palm - N * o.get("head", 0.089) * sc, N, up=B)
    return k.run(pose)


@lift
def bar_hold(o, action, rig, skel):
    """Barre tenue debout devant les cuisses. mode "shrug" : épaules qui montent ;
    "upright" : rowing menton, la barre monte le long du corps, coudes au-dessus."""
    k = Body(o, action, rig, skel)
    bar = k.bar(small=o.get("small", False), scale=o.get("scale", 1.0))
    up, hx, y = o.get("mode") == "upright", o.get("hx", 0.3), o.get("y", -0.19)

    def pose(p, f):
        for s, n, sx in SIDES:
            k.joint(f"shoulder.{s}", n + "Shoulder", -sx * o.get("lift", 20) * p, "Y")
        S = k.shoulder("L")
        z0 = S.z - math.sqrt(o.get("reach", 0.585) ** 2 - (S.x - hx) ** 2 - (S.y - y) ** 2)
        z = lerp(z0, o.get("top", 1.4), p) if up else z0
        yy = y - o.get("belly", 0.03) * math.sin(math.pi * p) if up else y
        for s, _, sx in SIDES:
            # coudes toujours sur les côtés, ils montent sans pivoter
            e = Vector(o.get("elbow", [1, 0.2, 0.3])) if up else V(0.5, 1, 0)
            k.grip(s, V(sx * hx, yy, z), (sx, 0, 0), V(sx * e.x, e.y, e.z), fit=o.get("straight", False))
        k.put(bar, V(0, yy, z), X)
    return k.run(pose)


@lift
def cable_curl(o, action, rig, skel):
    """Curl à la poulie basse, barre droite, coudes fixes."""
    k = Body(o, action, rig, skel)
    tw = Tower(k, o.get("height", -1.1), [0, -o.get("far", 0.85)], 90)
    bar = k.rod("curl_bar", radius=0.014, frame=True)
    a0, a1 = o.get("angles", [22, 130])

    def pose(p, f):
        t = math.radians(lerp(a0, a1, p))
        F = V(0, -math.sin(t), -math.cos(t))
        for s, _, sx in SIDES:
            k.limb(s, V(sx * 0.08, -math.sin(math.radians(6 * p)), -1), F, (-sx, 0, 0))
        g = k.fist("L")
        c = V(0, g.y, g.z)
        k.bend(bar, [c - X * (g.x + 0.1), c + X * (g.x + 0.1)])
        d = (tw.pulley - c).normalized()
        tw.pull(c + d * 0.015)
    return k.run(pose)


@lift
def pushdown_one(o, action, rig, skel):
    """Extension triceps à un bras, poulie haute, coude fixé au corps."""
    k = Body(o, action, rig, skel)
    tw = Tower(k, o.get("height", 0.9), [o.get("x", 0.2), -o.get("far", 0.8)], 90)
    h = Handle(k, "L")
    a0, a1 = o.get("angles", [100, 10])
    k.legs(ik=True)

    def pose(p, f):
        k.lean(o.get("lean", 8), k.H)
        k.feet_fixed()
        t = math.radians(lerp(a0, a1, p))
        G = k.limb("L", V(0.1, 0.02, -1), V(0, -math.sin(t), -math.cos(t)), (1, 0, 0))
        k.hand_on_hip("R")
        tw.pull(h.lay(G, tw.pulley, o.get("square", 1.0)))
    return k.run(pose)


@lift
def straight_pulldown(o, action, rig, skel):
    """Tirage bras tendus : buste penché fixe, la barre descend en arc vers les cuisses."""
    k = Body(o, action, rig, skel)
    tw = Tower(k, o.get("height", 1.0), [0, -o.get("far", 1.0)], 90)
    bar = k.rod("pull_bar", radius=0.014, frame=True)
    a0, a1 = o.get("angles", [112, 14])
    k.legs(ik=True)

    def pose(p, f):
        k.hips(o.get("hip_y", 0.08), k.H.z - 0.01, o.get("lean", 22))
        k.feet_fixed()
        t = math.radians(lerp(a0, a1, p))
        t2 = t + math.radians(o.get("elbow", 12))
        for s, _, sx in SIDES:
            k.limb(s, V(sx * o.get("out", 0.06), -math.sin(t), -math.cos(t)), V(0, -math.sin(t2), -math.cos(t2)), (sx, 0, 0))
        g = k.fist("L")
        c = V(0, g.y, g.z)
        k.bend(bar, [c - X * (g.x + 0.12), c + X * (g.x + 0.12)])
        tw.pull(c + (tw.pulley - c).normalized() * 0.015)
    return k.run(pose)


# --- buste penché -------------------------------------------------------------
@lift
def bent_arms(o, action, rig, skel):
    """Buste penché et fixe, un haltère par main. mode "fly" : oiseau ; "kickback" :
    extension triceps, bras le long du buste ; "row" : tirage, buste sur un banc."""
    k = Body(o, action, rig, skel)
    k.dumbbells(o.get("scale", 0.9))
    k.legs(ik=True)
    mode, lean = o["mode"], o.get("lean", 72)
    hy, hz = o.get("hip", [0.22, 0.93])
    lo, hi = o["angles"]

    def body():
        k.hips(hy, hz, lean)
        for s, n, sx in SIDES:
            k.step(s, o.get("foot_x", 0.18), o.get("foot_y", 0.0), heel=o.get("heel", 0))
        if o.get("head"):
            k.joint("neck", "Neck", -o["head"])

    if o.get("bench"):
        body()
        k.update()
        H, S = k.mid_now("UpperLeg"), k.mid_now("UpperArm")
        ax = (S - H).normalized()
        n = V(0, -abs(ax.z), ax.y) if ax.y > 0 else V(0, -ax.z, ax.y)
        gap = o.get("pad", 0.2)
        a, b = H + ax * 0.08 + n * gap, S - ax * 0.02 + n * gap
        k.beam("row_pad", a, b, 0.3, PAD, 0.07, frame=True)
        c = (a + b) / 2
        k.beam("row_post", c + n * 0.03, V(0, c.y - 0.05, 0.03), 0.06)
        k.beam("row_foot", V(0, c.y - 0.45, 0.03), V(0, c.y + 0.35, 0.03), 0.07, frame=True)
        for i, y in enumerate((c.y - 0.42, c.y + 0.3)):
            k.beam(f"row_foot{i}", V(-0.2, y, 0.03), V(0.2, y, 0.03), 0.06)

    def pose(p, f):
        body()
        t = math.radians(lerp(lo, hi, p))
        for s, n, sx in SIDES:
            S = k.shoulder(s)
            if mode == "fly":
                t2 = t - math.radians(o.get("elbow", 16))
                # l'omoplate se serre et l'épaule monte avec le bras
                k.joint(f"shoulder.{s}", n + "Shoulder", -sx * o.get("lift", 14) * p, "Y")
                k.limb(s, V(sx * math.sin(t), -0.12, -math.cos(t)), V(sx * math.sin(t2), -0.2, -math.cos(t2)), (0, 1, 0))
            elif mode == "kickback":
                d = (k.at(n + "UpperLeg") - S)
                u = V(sx * o.get("out", 0.16), d.y, d.z + o.get("up", 0.06)).normalized()
                k.limb(s, u, V(0, math.sin(t), -math.cos(t)), (0, math.cos(t), math.sin(t)))
            else:
                # bras et avant-bras restent dans un même plan vertical : le coude
                # pointe toujours vers l'arrière, il ne tourne pas sur lui-même
                a = math.radians(o.get("plane", 22))
                h = V(sx * math.sin(a), math.cos(a), 0)
                k.limb(s, h * math.sin(t) - Z * math.cos(t), -Z - h * o.get("fore", 0.1),
                       h)
        k.carry()
    return k.run(pose)


# --- assis --------------------------------------------------------------------
def flat_bench(k, y0=0.13):
    machine._box("seat", (0, y0, 0.49), (0.32, 0.42, 0.08), PAD)["frame_me"] = True
    for i, y in enumerate((y0 - 0.13, y0 + 0.14)):
        k.beam(f"seat_post{i}", (0, y, 0.45), (0, y, 0.03), 0.06)
        k.beam(f"seat_foot{i}", (-0.25, y, 0.03), (0.25, y, 0.03), 0.07)


@lift
def concentration(o, action, rig, skel):
    """Curl concentré : assis, buste penché, coude calé contre l'intérieur de la cuisse."""
    k = Body(o, action, rig, skel)
    flat_bench(k)
    k.db = {"L": k.gear(DUMBBELL, "dumbbell_L", o.get("scale", 1.0))}
    k.legs(ik=True)
    a0, a1 = o.get("angles", [4, 128])

    def pose(p, f):
        k.hips(k.H.y, k.H.z, o.get("lean", 40))
        for s, n, sx in SIDES:
            k.step(s, o.get("foot_x", 0.34), -0.45, yaw=o.get("yaw", 22), out=0.25)
        k.update()
        k.spine(o.get("round", 18))
        K, R = k.at("LeftLowerLeg"), k.at("RightLowerLeg")
        E = K + Vector(o.get("elbow", [-0.13, 0.09, 0.06]))
        t = math.radians(lerp(a0, a1, p))
        k.limb("L", E - k.shoulder("L"), V(lerp(o.get("in", -0.12), o.get("in_top", 0.1), p), -math.sin(t) * 0.8, -math.cos(t)),
               mix(o.get("low", [-0.5, 0.85, 0]), [-1, 0.15, 0], ease(p * 1.6)))
        k.wrist_at("R", R + Vector(o.get("rest", [0.02, 0.13, 0.1])), Vector(o.get("rest_dir", [0.1, -0.85, -0.5])), V(-1, 0, -0.2), V(-1, 0.4, 0.2))
        k.carry("L")
    return k.run(pose)


@lift
def wrist_curl(o, action, rig, skel):
    """Curl des poignets : avant-bras posés sur les cuisses, seules les mains bougent."""
    k = Body(o, action, rig, skel)
    flat_bench(k)
    k.dumbbells(o.get("scale", 0.9))
    k.legs(ik=True)
    a0, a1 = o.get("angles", [-55, 35])

    def pose(p, f):
        k.hips(k.H.y, k.H.z, o.get("lean", 34))
        for s, n, sx in SIDES:
            k.step(s, 0.2, -0.45)
        k.update()
        k.spine(o.get("round", 16))
        t = math.radians(lerp(a0, a1, p))
        for s, n, sx in SIDES:
            K = k.at(n + "LowerLeg")
            k.wrist_at(s, K + V(sx * o.get("x", 0.0), o.get("y", -0.1), o.get("z", 0.115)), V(0, -math.cos(t), math.sin(t)),
                       (-sx, 0, 0), V(sx * o.get("out", 0.15), 1, -0.4))
        k.carry()
    return k.run(pose)


@lift
def machine_preacher(o, action, rig, skel):
    """Curl au pupitre à la machine : bras posés sur un pupitre placé devant le buste,
    deux leviers articulés à hauteur des coudes, pile de poids qui monte sur le côté."""
    k = Body(o, action, rig, skel)
    flat_bench(k, 0.06)
    k.legs(ik=True)
    a0, a1 = o.get("angles", [64, 150])
    arm = math.radians(o.get("arm", 55))
    u = V(0, -math.sin(arm), -math.cos(arm))        # bras, le long du pupitre
    n = V(0, -math.cos(arm), math.sin(arm))         # vers le dessus du pupitre
    n = n if n.z > 0 else -n
    x, xs = o.get("x", 0.43), o.get("stack_x", -0.72)

    def body():
        k.hips(k.H.y, k.H.z, o.get("lean", 14))
        for s, _, sx in SIDES:
            k.step(s, o.get("foot_x", 0.2), -0.45, yaw=8)
        k.joint("neck", "Neck", -o.get("head", 8))
        for s, nm, sx in SIDES:
            k.joint(f"shoulder.{s}", nm + "Shoulder", -sx * o.get("protract", 12), "Z")
        k.update()

    body()
    E = k.shoulder("L") + u * k.len["L"][0]
    E = V(0, E.y, E.z)                              # axe des coudes = axe des leviers
    top = E - n * o.get("under", 0.05)
    a, b = top - u * o.get("pad_up", 0.07), top + u * o.get("pad_down", 0.16)
    k.beam("mp_pad", a - n * 0.035, b - n * 0.035, 0.72, PAD, 0.07, frame=True)
    m = (a + b) / 2 - n * 0.07
    k.beam("mp_post", m, V(0, m.y - 0.04, 0.03), 0.06)
    k.beam("mp_foot", V(0, m.y - 0.3, 0.03), V(0, 0.3, 0.03), 0.07)
    k.beam("mp_foot2", V(-0.3, m.y - 0.28, 0.03), V(0.3, m.y - 0.28, 0.03), 0.06, frame=True)
    if o.get("barbell"):
        # même pupitre, avec une barre libre
        bar = k.bar(small=True)

        def curl(p, f):
            body()
            t = math.radians(lerp(a0, a1, p))
            for s, _, sx in SIDES:
                k.limb(s, u + X * sx * 0.06, V(0, -math.sin(t), -math.cos(t)), X * -sx)
            k.update()
            k.put(bar, (k.fist("L") + k.fist("R")) / 2, X)
        return k.run(curl)
    k.beam("mp_side", V(0, -0.14, 0.03), V(xs, -0.14, 0.03), 0.06)
    # axe : du pupitre aux leviers, prolongé à droite jusqu'au tambour de la pile
    for s, _, sx in SIDES:
        k.beam(f"mp_bracket_{s}", V(sx * 0.33, m.y, m.z), V(sx * 0.4, E.y, E.z), 0.04)
    ax = k.rod("mp_axle", radius=0.016, frame=True)
    k.bend(ax, [V(-0.39, E.y, E.z), V(xs - 0.1, E.y, E.z)])
    hub = k.rod("mp_hub", radius=0.03, frame=True)
    k.bend(hub, [V(0.39, E.y, E.z), V(x + 0.035, E.y, E.z)])
    r = 0.1
    drum = k.rod("mp_drum", radius=r, mat=RUBBER, frame=True)
    k.bend(drum, [V(xs - 0.018, E.y, E.z), V(xs + 0.018, E.y, E.z)])
    ys = E.y + r
    for i, dx in enumerate((-0.1, 0.1)):
        k.beam(f"mp_stack_post{i}", V(xs + dx * 1.5, E.y, 0.03), V(xs + dx * 1.5, E.y, E.z + 0.03), 0.05, frame=True)
        g = k.rod(f"mp_guide{i}", radius=0.009, mat=STEEL)
        k.bend(g, [V(xs + dx * 0.7, ys, 0.05), V(xs + dx * 0.7, ys, E.z - 0.05)])
        k.beam(f"mp_guide_top{i}", V(xs + dx * 1.5, E.y, E.z - 0.05), V(xs + dx * 0.7, ys, E.z - 0.05), 0.03)
    k.beam("mp_stack_foot", V(xs, ys - 0.25, 0.03), V(xs, -0.1, 0.03), 0.3, FRAME, 0.05, frame=True)
    hp, nb, up = 0.042, o.get("plates", 10), o.get("lifted", 5)
    for i in range(nb - up):
        machine._box(f"mp_plate_{i}", (xs, ys, 0.085 + hp * i), (0.2, 0.13, hp - 0.007), RUBBER)
    moving = [machine._box(f"mp_lift_{i}", (0, 0, 0), (0.2, 0.13, hp - 0.007), RUBBER) for i in range(up)]
    z0 = 0.085 + hp * (nb - up)
    span = k.len["L"][1] + 0.11                     # axe du coude → poignée
    cable = k.rod("mp_cable", radius=0.005)
    lev = {s: k.beam(f"mp_lever_{s}", (0, 0, 0), (0, 0, span), 0.035, STEEL) for s in "LR"}
    hold = {s: k.rod(f"mp_handle_{s}", radius=0.016, mat=RUBBER, frame=True) for s in "LR"}

    def pose(p, f):
        body()
        t = math.radians(lerp(a0, a1, p))
        F = V(0, -math.sin(t), -math.cos(t))
        for s, _, sx in SIDES:
            k.limb(s, u + X * sx * 0.06, F, X * -sx)
        k.update()
        for s, _, sx in SIDES:
            g = k.fist(s)
            k.between(lev[s], V(sx * x, E.y, E.z), V(sx * x, g.y, g.z))
            k.bend(hold[s], [V(g.x - sx * 0.06, g.y, g.z), V(sx * (x + 0.012), g.y, g.z)])
        dz = r * math.radians(a1 - a0) * p
        for i, ob in enumerate(moving):
            ob.matrix_world = Matrix.Translation(V(xs, ys, z0 + hp * i + dz))
        k.bend(cable, [V(xs, ys, z0 + hp * (up - 0.5) + dz), V(xs, ys, E.z)])
        k.update()
    return k.run(pose)


@lift
def hip_machine(o, action, rig, skel):
    """Machine à abducteurs / adducteurs : assis, les cuisses s'ouvrent ou se ferment
    contre deux coussins portés par des leviers. inside : coussins à l'intérieur."""
    k = Body(o, action, rig, skel, keep=("Station",))
    k.legs(ik=False)
    hx, hy, hz = o.get("hands", [0.33, 0.04, 0.6])
    crossed = o.get("crossed")                      # bras croisés : laisse voir les fessiers
    if not crossed:
        k.hands_on_rails(hx, hy, hz)
    sg = -1 if o.get("inside") else 1
    for ob in bpy.data.objects:
        if ob.name == f"{action.name} · Station":
            ob["frame_me"] = True
    shaft = {}
    a0, a1 = o["angles"]
    pads, lev, rest, plate = {}, {}, {}, {}
    for s, _, sx in SIDES:
        plate[s] = machine._box(f"hip_foot_{s}", (0, 0, 0), (0.12, 0.28, 0.025), RUBBER)
        plate[s]["frame_me"] = True
        pads[s] = machine._box(f"hip_pad_{s}", (0, 0, 0), (0.2, 0.06, 0.15), PAD)
        pads[s]["frame_me"] = True
        lev[s] = k.beam(f"hip_lever_{s}", (0, 0, 0), (0.3, 0, 0), 0.045, STEEL)
        rest[s] = k.beam(f"hip_shin_{s}", (0, 0, 0), (0.3, 0, 0), 0.035, STEEL)
        shaft[s] = k.beam(f"hip_shaft_{s}", (0, 0, 0), (0.3, 0, 0), 0.03, STEEL)

    def pose(p, f):
        if o.get("bend"):
            k.spine(o["bend"])
        for s, n, sx in SIDES:
            k.joint(f"thigh_fk.{s}", n + "UpperLeg", sx * lerp(a0, a1, p), "Z")
            # pieds sur des repose-pieds qui suivent les jambes
            a = math.radians(sx * lerp(a0, a1, p))
            k.turn(f"shin_fk.{s}", k.at(n + "LowerLeg"), Matrix.Rotation(a, 3, "Z") @ X, math.radians(-o.get("feet", 14)))
            k.turn(f"foot_fk.{s}", k.at(n + "Foot"), Matrix.Rotation(a, 3, "Z") @ X, math.radians(o.get("feet", 14)))
            ft = k.at(n + "Foot")
            R = Matrix.Rotation(a + math.radians(8 * sx), 4, "Z")
            plate[s].matrix_world = Matrix.Translation(V(ft.x, ft.y, ft.z - 0.125)) @ R @ Matrix.Translation(V(0, -0.06, 0))
            if crossed:
                S = (k.shoulder("L") + k.shoulder("R")) / 2
                x_, y_, z_ = o.get("cross", [0.07, -0.21, -0.1])
                k.wrist_at(s, S + V(-sx * x_, y_ - (0.05 if s == "L" else 0), z_), V(-sx, 0.35, 0.45),
                           V(-sx * 0.45, 0, -1), (lambda e: V(sx * e[0], e[1], e[2]))(o.get("cross_elbow", [0.5, -0.3, -1])))
            else:
                k.grip(s, V(sx * hx, hy, hz), (0, 1, 0.1), V(sx * 0.5, 1, 0))
            h, kn, an = k.at(n + "UpperLeg"), k.at(n + "LowerLeg"), k.at(n + "Foot")
            d = (kn - h).normalized()
            side = V(-d.y, d.x, 0).normalized() * sx * sg
            if side.x * sx * sg < 0:
                side = -side
            c = h + d * o.get("along", 0.36) + side * o.get("pad", 0.135)
            k.put(pads[s], c, V(d.x, d.y, 0), up=(0, 0, 1))
            piv = V(sx * 0.1, -0.1, 0.42)
            q = c + side * 0.03 - Z * 0.06
            low = V(q.x, q.y, 0.42)
            k.between(lev[s], piv, low)
            k.between(rest[s], low, q)
            k.between(shaft[s], low, plate[s].matrix_world.translation - Z * 0.01)
    return k.run(pose)


# --- soulevés, squats larges, charnière de hanche -------------------------------
@lift
def hinge(o, action, rig, skel):
    """Du départ (a) à l'arrivée (b) : bassin [y, z] et buste penché (°), pieds fixes.
    load : "floor" (barre tenue bras tendus, trajet vertical), "back" (barre sur les
    trapèzes), "dumbbell" (un haltère à deux mains entre les jambes), "kettlebell"."""
    k = Body(o, action, rig, skel)
    k.legs(ik=True)
    load, hx = o["load"], o.get("hx", 0.3)
    a, b = o["a"], o["b"]               # [y, z, lean]
    if load in ("floor", "back"):
        bar = k.bar(small=o.get("small", False))
    elif load == "dumbbell":
        db = k.gear(DUMBBELL, "dumbbell_center", o.get("scale", 1.3))
    else:
        r = o.get("radius", 0.095)
        ball = machine._ball("kettlebell", V(0, 0, 0), r, (0.03, 0.03, 0.035))
        ball["frame_me"] = True
        horn = k.rod("kettlebell_handle", radius=0.016, mat=RUBBER, frame=True)
        ball0 = ball.matrix_world.copy()
    sh0 = k.mid("UpperArm")

    def pose(p, f):
        q = p
        k.hips(lerp(a[0], b[0], q), lerp(a[1], b[1], q) - o.get("dip", 0.0) * math.sin(math.pi * q), lerp(a[2], b[2], q))
        for s, n, sx in SIDES:
            k.step(s, o.get("foot_x", 0.18), o.get("foot_y", 0.0), yaw=o.get("yaw", 0), out=o.get("out", 0))
        if o.get("head"):
            k.joint("neck", "Neck", -o["head"] * (lerp(a[2], b[2], q) / 70))
        k.update()
        if load == "back":
            c = k.M @ V(0, sh0.y + o.get("bar", [0.1, 0.06])[0], sh0.z + o.get("bar", [0.1, 0.06])[1])
            k.put(bar, c, X)
            for s, _, sx in SIDES:
                k.grip(s, c + X * sx * hx, (sx, 0, 0), k.M.to_3x3() @ V(sx * 0.5, 0.25, -1))
            return
        S = k.shoulder("L")
        if load == "floor":
            y = o.get("bar_y", -0.12)
            z = S.z - math.sqrt(o.get("reach", 0.65) ** 2 - (S.x - hx) ** 2 - (S.y - y) ** 2)
            for s, _, sx in SIDES:
                k.grip(s, V(sx * hx, y, z), (sx, 0, 0), V(sx * 0.6, 1, 0), reach=0.995)
            k.put(bar, V(0, y, z), X)
        elif load == "dumbbell":
            y = o.get("bar_y", -0.1)
            c = V(0, y, S.z - o.get("reach", 0.66))
            k.put(db, c - Z * 0.03, Z, up=(0, -1, 0))
            for s, _, sx in SIDES:
                k.wrist_at(s, c + V(sx * o.get("hand_x", 0.1), 0.0, o.get("hand_z", 0.18)), V(-sx * 0.1, -0.1, -1), V(0, 1, -0.1), V(sx, 0.5, 0))
        else:
            t = math.radians(lerp(*o["swing"], p))
            d = V(0, -math.sin(t), -math.cos(t))
            Sc = (k.shoulder("L") + k.shoulder("R")) / 2
            g = Sc + d * o.get("reach", 0.53)
            if "bar_y" in o:
                R = o.get("reach", 0.63)
                g = V(0, o["bar_y"], Sc.z - math.sqrt(R * R - (o["bar_y"] - Sc.y) ** 2 - (k.shoulder("L").x - 0.045) ** 2))
            for s, _, sx in SIDES:
                k.grip(s, g + X * sx * 0.045, (sx, 0, 0), V(sx, 0.3, 0.2))
            g = (k.fist("L") + k.fist("R")) / 2
            t3 = math.radians(lerp(*o.get("bell", o["swing"]), p))
            e = V(0, -math.sin(t3), -math.cos(t3))
            c = g + e * (r + 0.075)
            ball.matrix_world = Matrix.Translation(c) @ ball0
            k.bend(horn, [c - X * 0.06 - e * (r * 0.7), g - X * 0.085 + e * 0.03, g - X * 0.07, g + X * 0.07,
                          g + X * 0.085 + e * 0.03, c + X * 0.06 - e * (r * 0.7)])
    return k.run(pose)


@lift
def front_squat(o, action, rig, skel):
    """Squat avant : jambes de l'animation du pack, barre sur les deltoïdes avant,
    bras croisés par-dessus, coudes hauts."""
    k = Body(o, action, rig, skel, live=True)
    bar = k.bar()
    by, bz = o.get("bar", [-0.09, 0.09])

    def pose(p, f):
        c = (k.shoulder("L") + k.shoulder("R")) / 2 + V(0, by, bz)
        k.put(bar, c, X)
        for s, _, sx in SIDES:
            k.wrist_at(s, c + V(-sx * o.get("cross", 0.06), o.get("hand_y", -0.02), o.get("hand_z", 0.045) + (o.get("over", 0.045) if s == "L" else 0)),
                       V(-sx, 0.15, -0.1), V(0, -1, -0.3), V(sx * 0.25, -1, o.get("elbow_z", 0.1)))
    return k.run(pose)


# --- fentes -------------------------------------------------------------------
@lift
def lunges(o, action, rig, skel):
    """Fentes. mode "split" : pieds fixes ; "reverse" : un pied recule, en alternant ;
    "walk" : fentes marchées (le décor défile : le corps reste au centre) ; "step" :
    montée sur un caisson."""
    k = Body(o, action, rig, skel)
    k.legs(ik=True)
    db = o.get("load") == "dumbbells"
    if db:
        k.dumbbells(o.get("scale", 1.0))
    mode, w = o["mode"], o.get("foot_x", 0.14)
    n_f = max(k.end - k.start, 1)
    if mode == "step":
        h = o.get("box", 0.36)
        machine._box("box", (0, o.get("box_y", -0.5), h / 2), (0.6, 0.45, h), RUBBER)["frame_me"] = True

    def pose(p, f):
        u = (f - k.start) / n_f
        if mode == "split":
            k.hips(0.0, lerp(*o.get("z", [0.86, 0.54]), p), o.get("lean", 6))
            k.step("L", w, -o.get("front", 0.4))
            k.step("R", w, o.get("back", 0.42), heel=lerp(*o.get("heel", [42, 60]), p))
        elif mode == "reverse":
            first = u < 0.5
            q = math.sin(math.pi * (u * 2 % 1.0)) ** 2
            fixed, moving = ("L", "R") if first else ("R", "L")
            k.hips(lerp(0.0, o.get("hip_back", 0.36), q), lerp(k.H.z - 0.01, o.get("low", 0.55), ease(q)), lerp(2, o.get("lean", 8), q))
            k.step(fixed, w, 0.0)
            e = ease(q)
            k.step(moving, w, e * o.get("back", 0.78), z=o.get("lift", 0.07) * math.sin(math.pi * min(q * 1.15, 1.0)) ** 2 * (1 - e * 0.3),
                   heel=o.get("heel", 58) * ease(q * 1.6))
        elif mode == "walk":
            b = 2 * u - o.get("stop", 0.75) * math.sin(4 * math.pi * u) / (2 * math.pi)
            c = math.cos(2 * math.pi * b)
            lo, hi = o.get("z", [0.56, 0.97])
            k.hips(0.0, (lo + hi) / 2 - c * (hi - lo) / 2, o.get("lean", 5))
            S = o.get("stride", 0.8)
            for s, phase in (("L", 0.0), ("R", 1.0)):
                v = (b + phase) % 2.0
                if v < 1.0:                                  # pied posé : il recule sous le corps
                    k.step(s, w, (v - 0.5) * S, heel=o.get("heel", 56) * ease((v - 0.45) / 0.55))
                else:                                        # pied levé : il repasse devant
                    q = v - 1.0
                    k.step(s, w, (0.5 - ease(q)) * S, z=o.get("lift", 0.16) * math.sin(math.pi * q) ** 2,
                           heel=o.get("heel", 56) * (1 - ease(q / 0.75)))
        else:
            e = ease(p)
            k.hips(lerp(0.02, o.get("box_y", -0.5) + 0.1, e), lerp(o.get("start_z", 0.9), k.H.z + h - 0.02, e), lerp(o.get("lean", 24), 4, e))
            k.step("L", w, o.get("box_y", -0.5) + 0.1, z=h)
            up, fw = ease(p * 1.5), ease((p - 0.3) / 0.7)
            k.step("R", w, lerp(0.12, o.get("box_y", -0.5) + 0.1, fw), z=h * up + 0.07 * math.sin(math.pi * up) ** 2 * (1 - fw),
                   heel=40 * math.sin(math.pi * ease(p * 1.1)) ** 2)
        k.update()
        k.hang_arms(db)
    return k.run(pose)


@lift
def kickback_leg(o, action, rig, skel):
    """Extension de hanche à la poulie basse : buste penché, mains sur un appui, la
    jambe gauche part vers l'arrière, cheville attachée au câble."""
    k = Body(o, action, rig, skel)
    tw = Tower(k, o.get("height", -1.1), [0.1, -o.get("far", 0.85)], 90)
    k.legs(ik=True)
    strap = k.rod("ankle_strap", radius=0.012, mat=RUBBER)
    sy, sz = o.get("support", [-0.6, 1.12])
    k.rod("support", [(-0.33, sy, sz), (0.33, sy, sz)], 0.016, STEEL, True)
    for s, _, sx in SIDES:
        k.beam(f"support_{s}", (sx * 0.33, sy, sz), (sx * 0.33, -o.get("far", 0.85) - 0.15, sz), 0.035, STEEL)
    a0, a1 = o.get("angles", [-12, 34])

    def pose(p, f):
        k.hips(o.get("hip_y", 0.12), k.H.z - 0.015, o.get("lean", 26))
        k.step("R", 0.1, 0.06)
        t = math.radians(lerp(a0, a1, p))
        h = k.at("LeftUpperLeg")
        L = o.get("leg", 0.87) - 0.045 * max(0.0, math.cos(3 * t))     # genou un peu plié au passage du sol
        an = h + V(0.02, math.sin(t) * L, -math.cos(t) * L)
        a0_ = k.foot0["L"].translation
        turn = Matrix.Rotation(t + math.radians(o.get("toe", 12) * p), 4, "X")
        M = Matrix.Translation(an) @ turn @ Matrix.Translation(-a0_) @ k.foot0["L"]
        fw = V(0, -math.cos(t), -math.sin(t))
        k.foot("L", M, (h + an) / 2 + fw * 0.8)
        k.update()
        for s, _, sx in SIDES:
            k.grip(s, V(sx * 0.22, sy, sz), (sx, 0, 0), V(sx * 0.7, 0.2, -1))
        A, K = k.at("LeftFoot"), k.at("LeftLowerLeg")
        d = (K - A).normalized()
        c = A + d * 0.07
        e1, e2 = X, d.cross(X).normalized()
        R = o.get("strap", 0.058)
        k.bend(strap, [c + (e1 * math.cos(i * math.pi / 8) + e2 * math.sin(i * math.pi / 8)) * R for i in range(17)])
        dd = tw.pulley - c
        dd = (dd - d * dd.dot(d)).normalized()
        tw.pull(c + dd * (R + 0.01))
    return k.run(pose)


# --- suspension ---------------------------------------------------------------
@lift
def neutral_pullup(o, action, rig, skel):
    """Traction prise neutre : deux poignées parallèles, jambes relâchées."""
    k = Body(o, action, rig, skel)
    k.legs(ik=False)
    sh, bz, x = k.mid("UpperArm"), o.get("bar_z", 2.55), o.get("width", 0.25)
    y = sh.y - o.get("ahead", 0.1)
    machine._pullup_bar(0.0, y - 0.18, bz, 0.8, 0.8)
    for s, _, sx in SIDES:
        k.rod(f"np_handle_{s}", [(sx * x, y - 0.18, bz), (sx * x, y + 0.13, bz)], 0.016, STEEL, True)

    def pose(p, f):
        z = bz - lerp(o.get("reach", 0.575), o.get("top", 0.17), p)
        k.lean(-o.get("tilt", 8) * p, sh, V(0, o.get("sway", 0.03) * p, z - sh.z))
        for s, n, _ in SIDES:
            k.joint(f"thigh_fk.{s}", n + "UpperLeg", -4)
            k.joint(f"shin_fk.{s}", n + "LowerLeg", 14)
            k.joint(f"foot_fk.{s}", n + "Foot", 32)
        for s, _, sx in SIDES:
            k.grip(s, V(sx * x, y, bz), (0, -1, 0), V(sx * 0.5, -0.35, -0.6))
    return k.run(pose)


# --- abdos --------------------------------------------------------------------
@lift
def russian_twist(o, action, rig, skel):
    """Assis au sol, buste incliné vers l'arrière, rotation d'un côté puis de l'autre
    avec un ballon lesté tenu à deux mains."""
    k = Body(o, action, rig, skel)
    k.legs(ik=True)
    r = o.get("radius", 0.1)
    ball = machine._ball("medicine_ball", V(0, 0, 0), r)
    ball["frame_me"] = True
    b0 = ball.matrix_world.copy()
    n_f = max(k.end - k.start, 1)

    def body(ang):
        k.lean(o.get("sit", 52), k.H)
        for s, n, sx in SIDES:
            k.foot(s, Matrix.Translation(Vector(o.get("feet", [0, 0.05, 0.0])) * 1) @ k.foot0[s],
                   k.rest[n + "LowerLeg"] + V(sx * 0.05, -0.1, 0.7))
        k.update()
        k.spine(o.get("round", 16))
        for c, b, w in (("spine_fk.002", "Chest", 0.5), ("spine_fk.003", "UpperChest", 0.4), ("neck", "Neck", 0.1)):
            ax = (k.at("Neck") - k.mid_now("UpperLeg")).normalized()
            k.turn(c, k.at(b), ax, math.radians(ang * w))

    def pose(p, f):
        u = (f - k.start) / n_f
        w = math.sin(2 * math.pi * u)
        body(o.get("twist", 52) * w)
        L, R = k.shoulder("L"), k.shoulder("R")
        side = (L - R).normalized()
        up = (k.at("Neck") - k.at("Chest")).normalized()
        fw = side.cross(up).normalized()
        if fw.z < -0.2 or (abs(w) < 0.3 and fw.y > 0):
            fw = -fw
        c = (L + R) / 2 + fw * o.get("ahead", 0.34) - up * o.get("drop", 0.2)
        ball.matrix_world = Matrix.Translation(c) @ b0
        for s, _, sx in SIDES:
            k.wrist_at(s, c + side * sx * (r + o.get("gap", 0.034)) - fw * 0.07, fw - side * sx * 0.12, -up, side * sx * 0.9 - up)
    body(0.0)
    k.mat()
    return k.run(pose)


@lift
def bicycle(o, action, rig, skel):
    """Crunch bicyclette : coude vers le genou opposé, l'autre jambe se tend."""
    k = Body(o, action, rig, skel)
    k.legs(ik=False)
    n_f = max(k.end - k.start, 1)
    z0 = {"z": 0.0}

    def body(w):
        k.lean(0, k.H, V(0, 0, z0["z"]))
        for s, n, sx in SIDES:
            q = (1 + sx * w) / 2                              # 1 : genou ramené
            k.aim(f"thigh_fk.{s}", n + "UpperLeg", n + "LowerLeg",
                  mix(o.get("out_thigh", [0, -1, 0.34]), o.get("in_thigh", [0, -0.12, 1]), q) + X * sx * 0.06)
            k.aim(f"shin_fk.{s}", n + "LowerLeg", n + "Foot", mix(o.get("out_shin", [0, -1, 0.2]), o.get("in_shin", [0, -1, -0.15]), q))
        k.spine(o.get("crunch", 34))
        for c, b, share in (("spine_fk.002", "Chest", 0.5), ("spine_fk.003", "UpperChest", 0.5)):
            ax = (k.at("Neck") - k.mid_now("UpperLeg")).normalized()
            k.turn(c, k.at(b), ax, math.radians(o.get("twist", 34) * w * share))

    def pose(p, f):
        w = math.sin(2 * math.pi * (f - k.start) / n_f)
        body(w)
        hd, top = k.at("Head"), k.at("Head", True)
        up = (top - hd).normalized()
        side = (k.shoulder("L") - k.shoulder("R")).normalized()
        side = (side - up * side.dot(up)).normalized()
        fw = side.cross(up).normalized()
        if fw.z < 0:
            fw = -fw
        for s, _, sx in SIDES:
            g = hd + up * o.get("hand_up", 0.07) + side * sx * o.get("hand_x", 0.13) - fw * o.get("hand_back", 0.02)
            k.wrist_at(s, g, -side * sx * 0.45 - fw * 0.7 + up * 0.4, up + fw * 0.2, side * sx + fw * o.get("elbow_fwd", 0.35) + up * 0.2)
    body(0.0)
    z0["z"] = -k.skin().lowest()
    k.reset()
    body(0.0)
    k.mat()
    return k.run(pose)


@lift
def side_plank(o, action, rig, skel):
    """Gainage latéral : corps droit sur l'avant-bras gauche, main droite sur la hanche."""
    k = Body(o, action, rig, skel)
    k.legs(ik=False)
    st = {"z": 0.0}

    def body(p):
        a = math.radians(o.get("angle", 79) + o.get("dip", 1.0) * p)
        M = Matrix.Translation(V(0, 0, st["z"])) @ Matrix.Rotation(a, 4, "Y") @ Matrix.Translation(-k.H)
        k.body(M)
        for s, n, sx in SIDES:
            fwd = M.to_3x3() @ V(sx * o.get("leg_in", -0.075), -0.02, -1)
            k.aim(f"thigh_fk.{s}", n + "UpperLeg", n + "LowerLeg", fwd)
            k.aim(f"shin_fk.{s}", n + "LowerLeg", n + "Foot", M.to_3x3() @ V(sx * o.get("shin_in", -0.08), 0.03, -1))

    def pose(p, f):
        body(p)
        S = k.shoulder("L")
        lu = k.len["L"][0]
        dz = max(S.z - o.get("elbow_z", 0.045), 0.05)
        c = min(dz / lu, 1.0)
        u = V(math.sqrt(max(1 - c * c, 0)) * 0.6, -math.sqrt(max(1 - c * c, 0)) * 0.8, -c)
        k.limb("L", u, V(0, -1, o.get("fore_dz", -0.01)), V(1, 0, 0) if o.get("palm") == "down" else V(0, 0, -1))
        R = k.M.to_3x3()
        k.hand("R", k.at("RightUpperLeg") + R @ V(-0.16, -0.02, 0.15), fingers=R @ V(0.3, -0.75, -0.55),
               knuckles=R @ V(0, 0.6, -0.8), elbow=k.shoulder("R") + R @ V(-0.8, 0.25, -0.3))

    body(0.0)
    # le pied du dessous touche le sol ; l'épaule est juste au-dessus du coude
    q = k.skin()
    foot = min(v[2] for v in q.pts.tolist() if v[0] < k.at("LeftLowerLeg").x)
    st["z"] = -foot
    k.reset()
    body(0.0)
    print("GAINAGE épaule z", round(k.shoulder("L").z, 3), "bras", round(k.len["L"][0], 3))
    k.mat()
    return k.run(pose)


@lift
def smith_hip_thrust(o, action, rig, skel):
    """Hip thrust guidé : corps de l'animation du pack, barre posée sur le pli des
    hanches (mesuré sur la peau), qui monte à la verticale entre les rails."""
    k = Body(o, action, rig, skel, live=True, keep=("Station",))
    bar = k.bar(small=True)
    bpy.context.scene.frame_set(int(round((k.start + k.end) / 2)))
    k.update()
    y0 = y = k.mid_now("UpperLeg").y + o.get("y", -0.07)
    free = o.get("free")                            # barre libre : elle suit les hanches
    follow = None if free else k.smith(y, o.get("top", 1.7))
    r, hx = 0.015, o.get("hx", 0.36)
    bpy.context.scene.frame_set(k.start)

    def pose(p, f):
        k.update()
        y = k.mid_now("UpperLeg").y + o.get("y", -0.07) if free else y0
        z = max(v[2] for v in k.skin().pts.tolist() if abs(v[1] - y) < 0.02 and abs(v[0]) < 0.2) + r - o.get("press", 0.008)
        k.put(bar, V(0, y, z), X)
        for s, _, sx in SIDES:
            k.grip(s, V(sx * hx, y, z), (sx, 0, 0), V(sx * 0.8, 0.6, -0.3))
        if follow:
            follow(z)
    return k.run(pose)


@lift
def back_bar(o, action, rig, skel):
    """Corps de l'animation du pack, barre posée sur le haut des trapèzes."""
    k = Body(o, action, rig, skel, live=True)
    bar = k.bar()
    dy, dz = o.get("bar", [0.1, 0.06])

    def pose(p, f):
        k.update()
        c = k.mid_now("UpperArm") + V(0, dy, dz)
        k.put(bar, c, X)
        for s, _, sx in SIDES:
            k.grip(s, c + X * sx * o.get("hx", 0.42), (sx, 0, 0), V(sx * 0.5, 0.25, -1))
    return k.run(pose)


@lift
def bent_row(o, action, rig, skel):
    """Rowing barre : buste penché et immobile, la barre monte de sous les épaules
    jusqu'au bas du ventre, devant les cuisses, coudes près du corps."""
    k = Body(o, action, rig, skel)
    k.legs(ik=True)
    bar = k.bar(small=o.get("small", False))
    hy, hz = o.get("hip", [0.2, 0.9])
    hx = o.get("hx", 0.32)

    def pose(p, f):
        k.hips(hy, hz, o.get("lean", 58))
        for s, _, _sx in SIDES:
            k.step(s, o.get("foot_x", 0.17), 0.0, yaw=8)
        k.joint("neck", "Neck", -o.get("head", 18))
        k.update()
        S, H = k.mid_now("UpperArm"), k.mid_now("UpperLeg")
        ax = (S - H).normalized()
        n = V(0, ax.z, -ax.y)
        n = n if n.z < 0 else -n                    # vers l'avant du buste (vers le bas)
        dy = o.get("hang", -0.02)
        sxw = k.shoulder("L").x
        low = V(0, S.y + dy, S.z - math.sqrt(o.get("reach", 0.645) ** 2 - dy * dy - (sxw - hx) ** 2))
        top = H + ax * o.get("along", 0.24) + n * o.get("off", 0.2)
        c = low.lerp(top, p)
        for s, _, sx in SIDES:
            k.grip(s, V(sx * hx, c.y, c.z), (sx, 0, 0), V(sx * 0.35, 1, 0.6), fit=True)
        k.put(bar, c, X)
    return k.run(pose)
