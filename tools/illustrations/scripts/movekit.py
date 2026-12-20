"""Base commune des mouvements construits (exercices absents du pack).

Un mouvement part d'une pose du pack figée, puis place le corps image par image.
Kit regroupe tout ce qui se répétait d'un exercice à l'autre (et les erreurs qui
allaient avec) : pose figée et rétablie, pieds et mains fixes, coudes orientés,
bras presque tendus sans verrouillage, peau, tapis, élastiques tendus.

    def mon_exercice(o, action, rig, skel):
        k = Kit(o, action, rig, skel)
        def pose(p, f):                  # p : avancée du mouvement, 0 → 1 → 0
            k.body(Matrix...)            # place tout le corps
            k.feet_fixed()               # pieds là où ils étaient
            k.hand("L", position, fingers=..., knuckles=...)
        return k.run(pose)

Repère : le personnage debout regarde vers -Y, sa gauche est vers +X, Z en haut.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import machine
import qa

SIDES = (("L", "Left", 1), ("R", "Right", -1))
BAND_GREEN = (0.05, 0.22, 0.12)


class Skin:
    """Peau du corps dans la pose actuelle : points et recherche de surface."""

    def __init__(self, body, without=()):
        """without : parties ignorées (noms d'os, ex. ("LowerArm", "Hand")) — un
        élastique tenu en main ne doit pas être repoussé par la main."""
        deps = bpy.context.evaluated_depsgraph_get()
        self.pts = qa.mesh_points(body, deps)
        if without:
            self.bvh = BVHTree.FromPolygons(self.pts.tolist(), self._faces(body, deps, tuple(without)))
        else:
            self.bvh = qa.mesh_bvh(body, self.pts, deps)

    _kept = {}

    @classmethod
    def _faces(cls, body, deps, without):
        if without not in cls._kept:
            me = body.evaluated_get(deps).data
            grp = {g.index for g in body.vertex_groups if any(w in g.name for w in without)}
            out = [sum(g.weight for g in v.groups if g.group in grp) > 0.5 for v in me.vertices]
            cls._kept[without] = [tuple(f.vertices) for f in me.polygons if not all(out[i] for i in f.vertices)]
        return cls._kept[without]

    def push_out(self, q, gap):
        """Point ramené à `gap` m de la peau s'il est dedans ou plus près ; sinon
        inchangé."""
        loc, nrm, _, d = self.bvh.find_nearest(q, 0.15)
        if loc is None:
            return q
        if (q - loc).dot(nrm) < 0 or d < gap:
            return loc + nrm * gap
        return q

    def rest_on(self, q, gap):
        """Point posé sur la peau, à `gap` m, au plus près de q."""
        loc, nrm, _, _ = self.bvh.find_nearest(q)
        return loc + nrm * gap

    def lowest(self):
        return float(self.pts[:, 2].min())

    def box(self):
        return Vector(self.pts.min(0).tolist()), Vector(self.pts.max(0).tolist())


class Kit:
    def __init__(self, opts, action, rig, skel):
        self.o, self.rig, self.skel = opts, rig, skel
        self.sc = bpy.context.scene
        f0 = opts.get("pose_frame", int(action.frame_range[0]))
        if opts.get("frames"):
            action.use_frame_range = True
            action.frame_start, action.frame_end = 1, opts["frames"]
        self.start, self.end = int(action.frame_range[0]), int(action.frame_range[1])
        self.sc.frame_set(f0)
        self.update()
        self.mw, self.inv = rig.matrix_world.copy(), rig.matrix_world.inverted()
        self.basis = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
        self.body_mesh = self.sc.objects["Basemesh"]
        # matériel de l'animation reprise : ni affiché, ni cadré
        gear = bpy.data.collections.get("Gym · " + action.name)
        if gear:
            gear.hide_render = True
            for ob in filter(None, gear.all_objects):
                ob.hide_render = ob.hide_viewport = True
        # repères de la pose de départ
        self.rest = {b.name: self.at(b.name) for b in skel.pose.bones}
        self.root0 = self.mw @ rig.pose.bones["root"].matrix
        self.foot0 = {}
        for s, _, _ in SIDES:
            # les contrôles de pied FK et IK n'ont pas la même orientation au repos :
            # sans cette correction, le pied part sur la pointe
            fk = rig.data.bones[f"foot_fk.{s}"].matrix_local
            ik = rig.data.bones[f"foot_ik.{s}"].matrix_local
            self.foot0[s] = self.mw @ rig.pose.bones[f"foot_fk.{s}"].matrix @ fk.inverted() @ ik
        self.hand0 = {s: self.mw @ rig.pose.bones[f"hand_fk.{s}"].matrix for s, _, _ in SIDES}
        self.skin0 = Skin(self.body_mesh)
        for fc in machine._fcurves(action):
            fc.mute = True
        machine._mute_arm_fk(rig, action)
        self.M = Matrix.Identity(4)
        self.smoothed = {}

    # --- lecture -----------------------------------------------------------
    @staticmethod
    def update():
        bpy.context.view_layer.update()

    def at(self, bone, tail=False):
        """Position (monde) d'un os du squelette."""
        b = self.skel.pose.bones[bone]
        return self.skel.matrix_world @ (b.tail if tail else b.head)

    def angle(self, a, b, c):
        """Angle (°) en b, entre trois os."""
        return math.degrees((self.at(a) - self.at(b)).angle(self.at(c) - self.at(b)))

    def elbow(self, s):
        n = "Left" if s == "L" else "Right"
        return self.angle(n + "UpperArm", n + "LowerArm", n + "Hand")

    def mid(self, bone):
        """Milieu des os gauche et droit, dans la pose de départ."""
        return (self.rest["Left" + bone] + self.rest["Right" + bone]) / 2

    def mid_now(self, bone):
        """Milieu des os gauche et droit, dans la pose actuelle."""
        return (self.at("Left" + bone) + self.at("Right" + bone)) / 2

    def skin(self, without=()):
        self.update()
        return Skin(self.body_mesh, without)

    # --- pose --------------------------------------------------------------
    def reset(self):
        for pb in self.rig.pose.bones:
            pb.matrix_basis = self.basis[pb.name]
        self.M = Matrix.Identity(4)
        self.update()

    def body(self, M):
        """Déplace tout le corps : M s'applique à la pose de départ (monde)."""
        self.M = M
        self.rig.pose.bones["root"].matrix = self.inv @ M @ self.root0
        self.update()

    def turn(self, control, pivot, axis, angle):
        """Tourne un contrôle autour d'un point et d'un axe du monde (radians)."""
        pb = self.rig.pose.bones[control]
        r = Matrix.Translation(pivot) @ Matrix.Rotation(angle, 4, axis) @ Matrix.Translation(-pivot)
        pb.matrix = self.inv @ r @ self.mw @ pb.matrix
        self.update()

    def aim(self, control, joint, tip, direction):
        """Oriente un contrôle pour que l'os joint → tip pointe vers `direction`."""
        j, t = self.at(joint), self.at(tip)
        q = (t - j).normalized().rotation_difference(Vector(direction).normalized())
        pb = self.rig.pose.bones[control]
        r = Matrix.Translation(j) @ q.to_matrix().to_4x4() @ Matrix.Translation(-j)
        pb.matrix = self.inv @ r @ self.mw @ pb.matrix
        self.update()

    def legs(self, ik):
        for s, _, _ in SIDES:
            par = self.rig.pose.bones[f"thigh_parent.{s}"]
            par["IK_FK"] = 0.0 if ik else 1.0
            par["pole_vector"] = ik
            for mch in (f"MCH-foot_ik.parent.{s}", f"MCH-thigh_ik_target.parent.{s}"):
                if ik and mch in self.rig.pose.bones:
                    for c in self.rig.pose.bones[mch].constraints:
                        c.mute = True

    def foot(self, s, matrix, knee):
        """Pied en mode cible ; `knee` : point vers lequel pointe le genou."""
        self.rig.pose.bones[f"foot_ik.{s}"].matrix = self.inv @ matrix
        self.rig.pose.bones[f"thigh_ik_target.{s}"].matrix = Matrix.Translation(self.inv @ Vector(knee))

    def feet_fixed(self, knee=(0.05, -0.6, 0.0)):
        """Pieds exactement où ils étaient au départ, genoux vers l'avant."""
        for s, n, sx in SIDES:
            self.foot(s, self.foot0[s], self.rest[n + "LowerLeg"] + Vector((sx * knee[0], knee[1], knee[2])))
        self.update()

    def hand(self, s, pos, fingers=None, knuckles=None, elbow=None):
        """Poignet en `pos`. fingers : direction poignet → jointures, ou "forearm"
        (poignet droit, dans l'axe de l'avant-bras) ; knuckles : direction index →
        auriculaire ; elbow : point vers lequel pointe le coude."""
        hb = self.rig.pose.bones[f"hand_ik.{s}"]
        hb.matrix = self.inv @ Matrix.Translation(pos) @ (self.M @ self.hand0[s]).to_3x3().to_4x4()
        if elbow is not None:
            self.rig.pose.bones[f"upper_arm_ik_target.{s}"].matrix = Matrix.Translation(self.inv @ Vector(elbow))
        self.update()
        if fingers is None:
            return
        n = "Left" if s == "L" else "Right"
        if fingers == "forearm":
            fingers = self.at(n + "Hand") - self.at(n + "LowerArm")
        B = Vector(fingers).normalized()
        A = Vector(knuckles)
        A = (A - B * A.dot(B)).normalized()
        for _ in range(2):
            a, b = machine._hand_axes(self.skel, s)
            cur = Matrix((a, b, a.cross(b))).transposed()
            new = Matrix((A, B, A.cross(B))).transposed()
            m = self.mw @ hb.matrix
            hb.matrix = self.inv @ Matrix.Translation(pos) @ (new @ cur.transposed() @ m.to_3x3()).to_4x4()
            self.update()

    def hold_band(self, s, point, along, fingers, elbow):
        """Poing refermé sur un élastique ou une corde qui passe en `point` dans la
        direction `along` (index → auriculaire) ; `fingers` : direction poignet →
        jointures. La main va à l'élastique, elle ne le dévie pas. Calcul direct,
        sans relire le coude : le bras ne tremble pas."""
        A = Vector(along).normalized()
        B = Vector(fingers)
        B = (B - A * B.dot(A)).normalized()
        self.hand(s, point, fingers=B, knuckles=A, elbow=elbow)
        pos = Vector(point) * 2 - self.fist(s)
        self.hand(s, pos, fingers=B, knuckles=A, elbow=elbow)

    def smooth(self, values, window=8):
        """Lisse dans le temps des vecteurs relevés image par image ({image:
        vecteur}) ; la vidéo boucle, la première et la dernière image se suivent."""
        fs = sorted(values)[:-1]
        n, out = len(fs), {}
        for i, f in enumerate(fs):
            acc, tot = Vector((0, 0, 0)), 0.0
            for d in range(-window, window + 1):
                w = 1 - abs(d) / (window + 1)
                acc += values[fs[(i + d) % n]] * w
                tot += w
            out[f] = acc / tot
        out[max(values)] = out[fs[0]]
        return out

    def fist(self, s):
        """Creux du poing (là où passe une barre ou un élastique)."""
        return machine._fist_hole(self.skel, s, 0.03, "fingers")

    def solve(self, fn, target, lo, hi, steps=14):
        """Réglage x tel que fn(x) = target (fn croissante) : par exemple la hauteur
        des épaules pour des coudes à 170° (jamais 180 : le bras se verrouille)."""
        for _ in range(steps):
            mid = (lo + hi) / 2
            if fn(mid) < target:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    # --- décor -------------------------------------------------------------
    def mat(self, margin=0.2, z=0.0):
        """Tapis sous le corps, dans la pose actuelle."""
        lo, hi = self.skin().box()
        return machine._box("mat", ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, z - 0.01),
                            (hi.x - lo.x + 2 * margin, hi.y - lo.y + 2 * margin, 0.02), "Gym · Rubber")

    def band(self, name="band", color=BAND_GREEN, radius=0.009):
        return Band(self, name, color, radius)

    # --- déroulé -----------------------------------------------------------
    def progress(self, f):
        """Avancée 0 → 1 → 0. "rhythm" : "sinus" (défaut) ou "pause" (court arrêt
        en bout de mouvement, sans cassure)."""
        u = (f - self.start) / max(self.end - self.start, 1)
        s = math.sin(math.pi * u) ** 2
        return s * (2 - s) if self.o.get("rhythm") == "pause" else s

    def run(self, pose):
        """Fonction à appeler à chaque image ; une image déjà demandée à l'identique
        n'est pas recalculée."""
        def per_frame(f):
            f = min(max(int(f), self.start), self.end)
            self.reset()
            pose(self.progress(f), f)
        return per_frame


class Band:
    """Élastique : tendu entre des points d'attache, il prend le chemin le plus
    court qui contourne le corps. Il appuie sur la peau sans jamais la traverser."""

    def __init__(self, kit, name, color, radius):
        self.k, self.r = kit, radius
        me = bpy.data.meshes.new(name)
        self.ob = bpy.data.objects.new(name, me)
        m = bpy.data.materials.new(name + "_mat")
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
        b.inputs["Base Color"].default_value = (*color, 1)
        b.inputs["Roughness"].default_value = 0.6
        me.materials.append(m)
        kit.sc.collection.objects.link(self.ob)

    def stretch(self, path, fixed=(), closed=False, hold=None, step=0.012, rounds=150, without=()):
        """path : points de passage, hors du corps si possible ; fixed : indices de
        ceux qui ne bougent pas (main, pied, barre). hold : fonction qui ramène un
        point sur son support (ex. garder une boucle à la même hauteur de cuisse)."""
        skin = self.k.skin(without)
        gap = self.r + 0.002
        src = [Vector(q) for q in path]
        ends = {len(src) - 1 if f == -1 else f for f in fixed} | (set() if closed else {0, len(src) - 1})
        # du grossier au fin : un long brin découpé finement met des milliers de
        # passes à se tendre ; découpé gros, quelques dizaines (il resterait courbe)
        for coarse in (step * 6, step * 3, step):
            pts, lock, marks = [], [], []
            m = len(src)
            for i in range(m if closed else m - 1):
                a, b = src[i], src[(i + 1) % m]
                n = max(1, int(round((b - a).length / coarse)))
                for j in range(n):
                    if j == 0 and i in ends:
                        marks.append(len(pts))
                    pts.append(a.lerp(b, j / n))
                    lock.append(j == 0 and i in ends)
            if not closed:
                marks.append(len(pts))
                pts.append(src[-1])
                lock.append(True)
            n = len(pts)
            order = [i for i in range(n) if not lock[i]]
            # chaque point va vers le milieu de ses voisins puis ressort de la peau, en
            # place, dans un sens puis dans l'autre (sinon le tracé oscille en zigzag)
            push = 1.8 if coarse > step else 1.0
            for r in range(rounds):
                moved = 0.0
                for i in (order if r % 2 == 0 else reversed(order)):
                    old = pts[i]
                    q = old + ((pts[i - 1] + pts[(i + 1) % n]) / 2 - old) * (push if r < rounds - 10 else 1.0)
                    if hold:
                        q = hold(q)
                    pts[i] = skin.push_out(q, gap)
                    moved = max(moved, (pts[i] - old).length)
                if moved < 2e-5:
                    break
            src, ends = pts, set(marks)
        self.show(pts, closed)
        return pts

    def show(self, pts, closed=True):
        """Dessine l'élastique le long d'un tracé déjà calculé."""
        machine._tube(self.ob, pts + (pts[:1] if closed else []), self.r)
        self.k.update()
