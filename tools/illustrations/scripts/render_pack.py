"""Rend un exercice du pack, en image fixe ou en séquence (D66).

Usage : blender -b model/Anatomy_Skeletal_Exercises.blend --python render_pack.py -- '<json>'
json : {"clip": "Barbell_Bench_Press", "frame": 45 | "frames": [1, 3, …],
        "angle": 130, "elev": 30, "out": "…/f_#.png",
        "primary": ["Chest"], "secondary": ["Shoulders", "Triceps"]}
Les réglages de style par défaut viennent de ../style.json ; toute clé du
JSON passé en argument les remplace. Groupes possibles : noms des fichiers de
model/masks/ (voir extract_masks.py).
"""
import bpy, json, math, os, sys
from mathutils import Matrix, Vector

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "style.json"), encoding="utf8") as f:
    cfg = {k: v for k, v in json.load(f).items() if not k.startswith("_")}
cfg.update(json.loads(sys.argv[sys.argv.index("--") + 1]))
sc = bpy.context.scene
rig = sc.objects["CTRL_Anatomy_Rig"]
body = sc.objects["Basemesh"]
FRAME_HOOKS = []  # réglages à refaire à chaque image (machine du pack de matériel)
def goto(f):
    """Va à l'image f et applique les réglages qui dépendent de l'image."""
    sc.frame_set(f)
    for hook in FRAME_HOOKS:
        hook(f)
    if FRAME_HOOKS:
        bpy.context.view_layer.update()

# --- choisir l'exercice (même logique que l'extension du pack)
# "action" : animation du pack à reprendre sous un autre nom (exercice absent du pack)
action = bpy.data.actions[cfg.get("action", cfg["clip"])]
rig.animation_data_create(); rig.animation_data.action = None
for bone in rig.pose.bones:
    bone.matrix_basis = Matrix.Identity(4)
    if "IK_FK" in bone: bone["IK_FK"] = 1.0
    if "pole_vector" in bone: bone["pole_vector"] = False
rig.animation_data.action = action
group = cfg.get("group", action.get("highlight_group", "Original"))
node = body.data.materials[0].node_tree.nodes["Highlight Base Color"]
node.image = bpy.data.images.get("Highlight_" + group) or bpy.data.images["Highlight_Original"]
for c in bpy.data.collections["Exercise Equipment"].children:
    hidden = c.get("exercise_name") != action.name
    c.hide_viewport = hidden; c.hide_render = hidden

# --- corrections d'une animation du pack (pack_exercises.json → "fix")
# "move" : décale un objet de matériel ({"Station": [dx, dy, dz]}, en mètres)
# "ik_legs" : repose une jambe en mode cible (IK) — pied fixe à "target" (cheville,
#   en mètres), tourné de "pitch" degrés autour de l'axe gauche-droite (156 :
#   dessus du pied posé derrière soi, orteils vers l'arrière)
fix = cfg.get("fix", {})
for suffix, (dx, dy, dz) in fix.get("move", {}).items():
    o = bpy.data.objects[f"{action.name} · {suffix}"]
    o.location = (o.location.x + dx, o.location.y + dy, o.location.z + dz)
# "swap_prop" : remplace un objet de matériel par une copie d'un autre (variante
#   d'un exercice du pack) — {"hide": suffixe de l'objet remplacé, "from": nom de
#   l'objet copié, "plate_radius": m}. La copie est rattachée à l'objet caché et
#   suit donc son trajet et sa rotation (ex. barre chargée qui roule à la place
#   de la roue abdominale) ; les sommets éloignés de l'axe (disques) sont ramenés
#   à plate_radius, celui de la roue : la barre roule à la même hauteur.
if fix.get("swap_prop"):
    sp = fix["swap_prop"]
    old = bpy.data.objects[f"{action.name} · {sp['hide']}"]
    new = bpy.data.objects[sp["from"]].copy()
    new.name = f"{action.name} · swap"
    new.data = new.data.copy()
    new.animation_data_clear()
    sc.collection.objects.link(new)
    if sp.get("plate_radius"):
        rmax = max((v.co.y ** 2 + v.co.z ** 2) ** 0.5 for v in new.data.vertices)
        k = sp["plate_radius"] / rmax
        for v in new.data.vertices:
            if (v.co.y ** 2 + v.co.z ** 2) ** 0.5 > 0.1:
                v.co.y *= k; v.co.z *= k
    new.parent = old
    new.matrix_parent_inverse = Matrix.Identity(4)
    new.location = (0, 0, 0); new.rotation_mode = "QUATERNION"; new.rotation_quaternion = (1, 0, 0, 0)
    new.hide_viewport = new.hide_render = False
    old.hide_render = True   # caché au rendu seulement : il reste évalué (trajet suivi)
# "hide_gear" : pièces du matériel de l'animation masquées (["Station"])
for suffix in fix.get("hide_gear", []):
    for o in bpy.data.collections["Gym · " + action.name].all_objects:
        if o.name.endswith("· " + suffix):
            o.hide_render = o.hide_viewport = True
def action_fcurves(act):
    """Courbes d'une action (format Blender 4.4+ en calques, ou ancien format)."""
    if getattr(act, "layers", None):
        return [fc for layer in act.layers for strip in layer.strips for cb in strip.channelbags for fc in cb.fcurves]
    return list(act.fcurves)
# Doigts figés (toujours, choix de l'utilisateur) : leur animation dans le pack
# est un mouvement parasite. On les garde dans leur pose du milieu du mouvement
# (celle de l'image fixe) pour que la prise sur la barre ou l'haltère reste juste.
FINGERS = ("f_index", "f_middle", "f_ring", "f_pinky", "thumb", "palm")
_mid = (action.frame_range[0] + action.frame_range[1]) / 2
# "fingers_from" : pose des doigts reprise d'une autre animation (poing mieux formé)
#   (une seule main : "fingers_from_L" / "fingers_from_R")
def _finger_source(key):
    act = bpy.data.actions[fix[key]] if fix.get(key) else None
    if not act:
        return {}, 0
    return {(f.data_path, f.array_index): f for f in action_fcurves(act)}, (act.frame_range[0] + act.frame_range[1]) / 2
_srcs = {s: _finger_source(f"fingers_from_{s}" if fix.get(f"fingers_from_{s}") else "fingers_from") for s in "LR"}
for fc in action_fcurves(action):
    bone = fc.data_path.split('"')[1] if fc.data_path.startswith("pose.bones[") else ""
    if bone.startswith(FINGERS):
        _src_fc, _src_mid = _srcs["R" if ".R" in bone else "L"]
        other = _src_fc.get((fc.data_path, fc.array_index))
        v = other.evaluate(_src_mid) if other else fc.evaluate(_mid)
        for kp in fc.keyframe_points:
            kp.co.y = kp.handle_left.y = kp.handle_right.y = v
        fc.update()
# "curl" : doigts (index → auriculaire) refermés de plus, en degrés par articulation
#   (main qui serre mieux la poignée) ; s'ajoute à la pose figée ci-dessus
if fix.get("curl"):
    # par les contrôles « master » de chaque doigt (le doigt entier plie à la jointure ;
    # les os des phalanges suivent les positions des contrôles, pas leur rotation)
    from mathutils import Quaternion
    _rig = bpy.data.objects["CTRL_Anatomy_Rig"]
    _extra = Quaternion((1, 0, 0), math.radians(fix["curl"]))
    for pb in _rig.pose.bones:
        if pb.name.startswith(FINGERS[:4]) and "_master" in pb.name:
            fcs = {fc.array_index: fc for fc in action_fcurves(action)
                   if fc.data_path == f'pose.bones["{pb.name}"].rotation_quaternion'}
            q = Quaternion([fcs[i].evaluate(_mid) if i in fcs else pb.rotation_quaternion[i] for i in range(4)])
            q = q @ _extra
            for i in range(4):
                if i in fcs:
                    for kp in fcs[i].keyframe_points:
                        kp.co.y = kp.handle_left.y = kp.handle_right.y = q[i]
                    fcs[i].update()
            pb.rotation_quaternion = q
# "smooth" : lisse dans le temps toutes les rotations du pack (demi-fenêtre en images) :
#   certaines animations d'origine saccadent ; la vidéo boucle, le lissage aussi
if fix.get("smooth"):
    _a0, _a1 = int(action.frame_range[0]), int(action.frame_range[1])
    _n, _w = _a1 - _a0, fix["smooth"]
    _ws = [1 - abs(k) / (_w + 1) for k in range(-_w, _w + 1)]
    _only = fix.get("smooth_bones")
    for fc in action_fcurves(action):
        if not fc.data_path.startswith("pose.bones[") or '["' in fc.data_path.split("]", 1)[1]:
            continue
        if _only and not any(b in fc.data_path for b in _only):
            continue
        _v = [fc.evaluate(_a0 + i) for i in range(_n)]
        _new = [sum(w * _v[(i + k) % _n] for k, w in zip(range(-_w, _w + 1), _ws)) / sum(_ws) for i in range(_n)]
        _new.append(_new[0])
        while len(fc.keyframe_points) > _n + 1:
            fc.keyframe_points.remove(fc.keyframe_points[-1], fast=True)
        if len(fc.keyframe_points) < _n + 1:
            fc.keyframe_points.add(_n + 1 - len(fc.keyframe_points))
        for i, kp in enumerate(fc.keyframe_points):
            kp.co = (_a0 + i, _new[i]); kp.interpolation = "LINEAR"
        fc.update()
# "shoulder" : [x, z] degrés ajoutés à la rotation des épaules (moignon) : avancer
#   (x > 0) et abaisser (z < 0) les épaules pour que les mains atteignent des poignées
#   basses ; symétrique à droite (z de signe opposé)
if fix.get("shoulder"):
    _sx, _sz = (math.radians(v) for v in fix["shoulder"])
    for _side, _sgn in (("L", 1), ("R", -1)):
        for _fc in action_fcurves(action):
            if _fc.data_path == f'pose.bones["shoulder.{_side}"].rotation_euler' and _fc.array_index in (0, 2):
                _add = _sx if _fc.array_index == 0 else _sgn * _sz
                for _kp in _fc.keyframe_points:
                    _kp.co.y += _add; _kp.handle_left.y += _add; _kp.handle_right.y += _add
                _fc.update()
# "amplify" : multiplie l'amplitude de rotation d'os animés ({"chest": 1.8}) quand
#   le mouvement du pack est trop timide (crunch…) ; quaternions : on agrandit la
#   partie axe (x, y, z), Blender renormalise, ce qui agrandit l'angle
for bone, k in fix.get("amplify", {}).items():
    for fc in action_fcurves(action):
        if fc.data_path == f'pose.bones["{bone}"].rotation_quaternion' and fc.array_index > 0 \
                or fc.data_path == f'pose.bones["{bone}"].rotation_euler':
            for kp in fc.keyframe_points:
                kp.co.y *= k; kp.handle_left.y *= k; kp.handle_right.y *= k
            fc.update()
for side, leg in fix.get("ik_legs", {}).items():
    # l'animation force le mode FK de cette jambe : on coupe ses courbes (en mémoire seulement)
    for fc in action_fcurves(action):
        if f'"thigh_parent.{side}"' in fc.data_path or f'"thigh_fk.{side}"' in fc.data_path \
                or f'"shin_fk.{side}"' in fc.data_path or f'"foot_fk.{side}"' in fc.data_path:
            fc.mute = True
    rig.pose.bones[f"thigh_parent.{side}"]["IK_FK"] = 0.0
    # pied et genou rattachés au tronc (qui bouge) : on les détache pour qu'ils restent fixes
    for mch in (f"MCH-foot_ik.parent.{side}", f"MCH-thigh_ik_target.parent.{side}"):
        for c in rig.pose.bones[mch].constraints:
            c.mute = True
    if "knee" in leg:
        # point vers lequel le genou plie (en mètres)
        rig.pose.bones[f"thigh_parent.{side}"]["pole_vector"] = True
        pole = rig.pose.bones[f"thigh_ik_target.{side}"]
        pole.matrix = Matrix.Translation(rig.matrix_world.inverted() @ Vector(leg["knee"]))
    pb = rig.pose.bones[f"foot_ik.{side}"]
    rest = pb.bone.matrix_local
    rot = Matrix.Rotation(math.radians(leg.get("pitch", 0)), 4, "X") @ rest.to_quaternion().to_matrix().to_4x4()
    pb.matrix = Matrix.Translation(rig.matrix_world.inverted() @ Vector(leg["target"])) @ rot

# --- notre style : corps gris clair, muscles principaux rouges, secondaires orange
MODEL = os.path.dirname(bpy.data.filepath)
def height_image():
    im = bpy.data.images.load(os.path.join(MODEL, "masks", "Height.png"), check_existing=True)
    im.colorspace_settings.name = "Non-Color"; return im
def build_material(primary, secondary):
    m = bpy.data.materials.new("AppMuscu_Style"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = cfg.get("rough", 0.55)
    orig = N("ShaderNodeTexImage")
    orig.image = bpy.data.images.load(os.path.join(MODEL, "textures", "Textures", "Anatomy_Original_4K.jpg"), check_existing=True)
    lum = N("ShaderNodeRGBToBW"); L(orig.outputs[0], lum.inputs[0])
    lv = N("ShaderNodeMapRange"); L(lum.outputs[0], lv.inputs["Value"])
    lv.inputs["From Min"].default_value, lv.inputs["From Max"].default_value = cfg.get("lum_in", (0.02, 0.35))
    def ramp(stops):
        r = N("ShaderNodeValToRGB"); e = r.color_ramp.elements
        e[0].position, e[0].color = stops[0][0], (*stops[0][1], 1)
        e[1].position, e[1].color = stops[-1][0], (*stops[-1][1], 1)
        for pos, col in stops[1:-1]:
            x = e.new(pos); x.color = (*col, 1)
        L(lv.outputs[0], r.inputs[0]); return r
    grey = ramp(cfg.get("grey", [(0, (0.10, 0.10, 0.11)), (0.5, (0.42, 0.42, 0.43)), (1, (0.85, 0.85, 0.86))]))
    red = ramp(cfg.get("red", [(0, (0.12, 0.005, 0.0)), (0.5, (0.60, 0.04, 0.005)), (1, (1.0, 0.25, 0.05))]))
    orange = ramp(cfg.get("orange", [(0, (0.18, 0.05, 0.0)), (0.5, (0.85, 0.30, 0.05)), (1, (1.0, 0.65, 0.30))]))
    def mask(groups):
        out = None
        for g in groups:
            t = N("ShaderNodeTexImage")
            base = "Trapezius" if g.startswith("Trapezius_") else g
            t.image = bpy.data.images.load(os.path.join(MODEL, "masks", base + ".png"), check_existing=True)
            t.image.colorspace_settings.name = "Non-Color"
            sock = t.outputs[0]
            if base != g:
                # trapèze haut / milieu-bas : masque du pack × zone au-dessus / en dessous des épaules
                at = N("ShaderNodeAttribute"); at.attribute_type = "GEOMETRY"; at.attribute_name = "trap_upper"
                fac = at.outputs["Fac"]
                if g == "Trapezius_Lower":
                    inv = N("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
                    L(fac, inv.inputs[1]); fac = inv.outputs[0]
                mul = N("ShaderNodeMath"); mul.operation = "MULTIPLY"; L(sock, mul.inputs[0]); L(fac, mul.inputs[1]); sock = mul.outputs[0]
            if out is None: out = sock
            else:
                mx = N("ShaderNodeMath"); mx.operation = "MAXIMUM"; L(out, mx.inputs[0]); L(sock, mx.inputs[1]); out = mx.outputs[0]
        return out
    col = grey.outputs[0]
    for groups, colour in ((secondary, orange), (primary, red)):
        mk = mask(groups)
        if mk is None: continue
        if colour is orange and cfg.get("secondary_strength") is not None:
            # muscles secondaires plus clairs quand le principal fait presque tout
            # le travail (ex. extension lombaire) : orange mélangé au gris
            sm = N("ShaderNodeMath"); sm.operation = "MULTIPLY"
            L(mk, sm.inputs[0]); sm.inputs[1].default_value = cfg["secondary_strength"]; mk = sm.outputs[0]
        mix = N("ShaderNodeMix"); mix.data_type = "RGBA"
        L(mk, mix.inputs["Factor"]); L(col, mix.inputs[6]); L(colour.outputs[0], mix.inputs[7]); col = mix.outputs[2]
    L(col, bsdf.inputs["Base Color"])
    if cfg.get("bump"):
        ht = N("ShaderNodeTexImage"); ht.image = height_image()
        bump = N("ShaderNodeBump"); bump.inputs["Strength"].default_value = cfg["bump"]
        bump.inputs["Distance"].default_value = cfg.get("bump_dist", 0.01)
        L(ht.outputs[0], bump.inputs["Height"]); L(bump.outputs[0], bsdf.inputs["Normal"])
    return m
skel = sc.objects["DEF_Game_Skeleton"]
def trap_upper_attribute():
    """Poids 1 au-dessus de la ligne des épaules (au repos), 0 en dessous."""
    z_sh = (skel.matrix_world @ skel.data.bones["LeftUpperArm"].head_local).z
    at = body.data.attributes.get("trap_upper") or body.data.attributes.new("trap_upper", "FLOAT", "POINT")
    mw = body.matrix_world
    for v in body.data.vertices:
        t = min(max(((mw @ v.co).z - (z_sh - 0.02)) / 0.04, 0.0), 1.0)
        at.data[v.index].value = t * t * (3 - 2 * t)
if "primary" in cfg:
    if any(g.startswith("Trapezius_") for g in cfg["primary"] + cfg.get("secondary", [])):
        trap_upper_attribute()
    body.data.materials[0] = build_material(cfg["primary"], cfg.get("secondary", []))
    for name, rgb, metal, rough in (("Gym · Graphite frame", (0.70, 0.71, 0.72), 0.3, 0.4), ("Gym · Brushed steel", (0.80, 0.80, 0.82), 1.0, 0.3),
                                    ("Gym · Rubber", (0.04, 0.04, 0.04), 0.0, 0.7), ("Gym · Upholstery", (0.06, 0.06, 0.065), 0.0, 0.6),
                                    ("Gym · Collars", (0.15, 0.15, 0.16), 0.5, 0.4)):
        gm = bpy.data.materials.get(name)
        if gm and gm.use_nodes:
            b = next((n for n in gm.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
            if b:
                for l in list(b.inputs["Base Color"].links): gm.node_tree.links.remove(l)
                b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
# --- volume musculaire : formes alternatives fournies par le pack
# (Muscle_Bulk, Flex_<Groupe>_L/R…), valeurs pouvant dépasser 1
for name, value in cfg.get("keys", {}).items():
    for kb in body.data.shape_keys.key_blocks:
        if kb.name == name or (name.endswith("*") and kb.name.startswith(name[:-1])):
            kb.slider_max = max(kb.slider_max, value); kb.value = value
if cfg.get("subdiv"):
    sub = body.modifiers.new("Smooth", "SUBSURF"); sub.levels = sub.render_levels = cfg["subdiv"]
if cfg.get("displace"):
    # relief réel : les muscles bombent, les séparations se creusent
    t = bpy.data.textures.new("MuscleHeight", "IMAGE"); t.image = height_image()
    dsp = body.modifiers.new("MuscleRelief", "DISPLACE")
    dsp.texture = t; dsp.texture_coords = "UV"; dsp.strength = cfg["displace"]
    dsp.mid_level = cfg.get("mid_level", 0.6)
    # pas de relief sur la tête, les mains et les pieds (visage déformé sinon)
    EXCLUDE = ("Head", "NeckUpper", "Hand", "Index", "Thumb", "Palm", "Middle", "Ring", "Little", "Foot", "Toes")
    excl = [g.index for g in body.vertex_groups if any(k in g.name for k in EXCLUDE)]
    vg = body.vertex_groups.new(name="MuscleReliefWeight")
    for v in body.data.vertices:
        w = sum(g.weight for g in v.groups if g.group in excl)
        vg.add([v.index], max(0.0, 1.0 - min(1.0, 1.5 * w)), "REPLACE")
    dsp.vertex_group = vg.name
# --- machine du pack de matériel à la place de la machine simplifiée (machine.py) — après le
# volume musculaire et la subdivision : le corps est calé tel qu'il sera rendu
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import machine
import moves
skel = sc.objects["DEF_Game_Skeleton"]
if cfg.get("machine"):
    FRAME_HOOKS.append(machine.setup(cfg, action, rig, skel))
# mouvements construits ou corrigés : la clé de "fix" est le nom de la fonction, dans
# moves.py (nouveaux, sur la base commune movekit) ou machine.py
for name, opts in fix.items():
    if name == "prop_grip":
        # barre de remplacement (swap_prop) au creux des poings
        FRAME_HOOKS.append(machine.prop_grip(opts, action, rig, skel, bpy.data.objects[f"{action.name} · swap"]))
    elif name in moves.MOVES:
        FRAME_HOOKS.append(moves.MOVES[name](opts, action, rig, skel))
    elif name in ("press_arms", "hang_pull", "back_ext", "back_lever", "ball_pike", "band_pull", "clamshell",
                  "fire_hydrant", "glute_bridge", "arnold", "archer_push", "vertical_bar"):
        FRAME_HOOKS.append(getattr(machine, name)(opts, action, rig, skel))

if cfg.get("check_motion"):
    # continuité du mouvement : plus grande rotation / déplacement des mains et des
    # pieds d'une image à la suivante, sur tout le mouvement (repère les demi-tours)
    sk = sc.objects["DEF_Game_Skeleton"]
    s_, e_ = int(action.frame_range[0]), int(action.frame_range[1])
    prev, worst = None, {}
    for f in list(range(s_, e_ + 1)) + [s_]:
        goto(f)
        cur = {b: sk.matrix_world @ sk.pose.bones[b].matrix for b in ("LeftHand", "RightHand", "LeftFoot", "RightFoot")}
        if prev:
            for b, m in cur.items():
                ang = math.degrees(prev[b].to_quaternion().rotation_difference(m.to_quaternion()).angle)
                ang = min(ang, 360 - ang)  # 357° = 3° dans l'autre sens
                dist = (m.translation - prev[b].translation).length * 100
                w = worst.get(b, (0, 0, 0))
                if ang > w[0]:
                    worst[b] = (ang, dist, f)
        prev = cur
    for b, (ang, dist, f) in worst.items():
        print(f"MOTION {b} : rotation max {ang:.0f}° (image {f}, déplacement {dist:.1f} cm)")
    # rotation totale de chaque main par rapport au début (et d'un éventuel levier)
    goto(s_)
    ref = {b: (sk.matrix_world @ sk.pose.bones[b].matrix).to_quaternion() for b in ("LeftHand", "RightHand")}
    lev = cfg.get("motion_ref")
    lref = bpy.data.objects[lev].matrix_world.to_3x3().normalized().to_quaternion() if lev else None
    tot = {b: 0.0 for b in ref}; ltot = 0.0
    for f in range(s_, e_ + 1, 3):
        goto(f)
        for b in ref:
            a = math.degrees(ref[b].rotation_difference((sk.matrix_world @ sk.pose.bones[b].matrix).to_quaternion()).angle)
            tot[b] = max(tot[b], min(a, 360 - a))
        if lev:
            a = math.degrees(lref.rotation_difference(bpy.data.objects[lev].matrix_world.to_3x3().normalized().to_quaternion()).angle)
            ltot = max(ltot, min(a, 360 - a))
    print("MOTION total :", ", ".join(f"{b} {v:.0f}°" for b, v in tot.items()), f"| levier {ltot:.0f}°" if lev else "")
    sys.exit(0)
if cfg.get("check") and cfg.get("machine"):
    # vérification chiffrée (collisions, écarts aux cibles), sans rendu
    import check_contacts
    s_, e_ = int(action.frame_range[0]), int(action.frame_range[1])
    check_contacts.run(sc, body, rig, bpy.data.collections[cfg["machine"]["collection"]],
                       [s_, (s_ + e_) // 4, (s_ + e_) // 2], goto)
    sys.exit(0)
if cfg.get("hide_body"):  # diagnostic : la machine seule
    body.hide_render = True
    for o in sc.objects:
        if o.name.startswith("Eyes"):
            o.hide_render = True
start, end = int(action.frame_range[0]), int(action.frame_range[1])
if cfg.get("frames") == "all":
    # tout le mouvement, une image sur deux ; la dernière (= la première) est omise pour boucler sans à-coup
    cfg["frames"] = list(range(start, end, 2))
if not cfg.get("frames") and "frame" not in cfg:
    cfg["frame"] = (start + end) // 2  # image fixe : milieu du mouvement
goto(cfg.get("frame", 1))
bpy.context.view_layer.update()
if cfg.get("debug_joints"):
    for f in (1, 23, 45, 67):
        goto(f)
        sk = sc.objects["DEF_Game_Skeleton"]
        print("JOINTS", f, {n: tuple(round(x, 2) for x in sk.matrix_world @ sk.pose.bones[n].head)
                            for n in ("RightUpperLeg", "RightLowerLeg", "RightFoot", "Hips")})
    goto(cfg.get("frame", 1))

# diagnostic : sommets de la machine à moins de r m d'un os ("debug_near": [os, r]),
# regroupés par tranches de 2 cm (repérer une poignée fondue dans le maillage)
if cfg.get("debug_near"):
    goto(cfg.get("frame", 1))
    _bn, _r = cfg["debug_near"]
    _sk = sc.objects["DEF_Game_Skeleton"]
    _c = Vector(_bn) if isinstance(_bn, list) else _sk.matrix_world @ _sk.pose.bones[_bn].head
    print("PRES centre", tuple(round(x, 3) for x in _c))
    _dg = bpy.context.evaluated_depsgraph_get()
    for _o in bpy.data.collections[cfg["machine"]["collection"]].all_objects:
        if _o.type != "MESH" or _o.hide_render:
            continue
        _ev = _o.evaluated_get(_dg)
        _cells = {}
        for _v in _ev.data.vertices:
            _p = _ev.matrix_world @ _v.co
            if (_p - _c).length < _r:
                _k = tuple(round(x * 50) / 50 for x in _p)
                _cells[_k] = _cells.get(_k, 0) + 1
        for _k in sorted(_cells):
            print("PRES", _o.name, _k, _cells[_k])

# diagnostic : la barre suit-elle la main ? distance barre ↔ main (os) et barre ↔ sommet
# de la main (maillage déformé) image par image, en enchaînant les images comme au rendu
if cfg.get("debug_follow"):
    import numpy as np
    _sk = sc.objects["DEF_Game_Skeleton"]
    _bar = bpy.data.objects[f"{action.name} · {cfg['debug_follow']}"]
    _vi = None
    for _f in range(int(action.frame_range[0]), int(action.frame_range[0]) + 50, 2):
        goto(_f)
        _dg = bpy.context.evaluated_depsgraph_get()
        _ev = body.evaluated_get(_dg)
        _c = sum((_bar.matrix_world @ Vector(c) for c in _bar.bound_box), Vector()) / 8
        _h = _sk.matrix_world @ _sk.pose.bones["LeftHand"].head
        if _vi is None:
            _vi = min(range(len(_ev.data.vertices)), key=lambda i: ((_ev.matrix_world @ _ev.data.vertices[i].co) - _h).length)
        _v = _ev.matrix_world @ _ev.data.vertices[_vi].co
        import machine as _mach
        _bb = [Vector(c) for c in _bar.bound_box]
        _sz = [max(c[i] for c in _bb) - min(c[i] for c in _bb) for i in range(3)]
        _ax = (_bar.matrix_world.to_3x3() @ Vector([1.0 if j == _sz.index(max(_sz)) else 0.0 for j in range(3)])).normalized()
        def _dline(p):
            d = p - _c
            return (d - _ax * d.dot(_ax)).length * 100
        print("POING", _f, {s: round(_dline(_mach._fist_hole(_sk, s, 0.03)), 1) for s in ("L", "R")},
              "paume", {s: round(_dline(_mach._palm(_sk, s)), 1) for s in ("L", "R")})
        _r = _sk.matrix_world @ _sk.pose.bones["RightHand"].head
        _m3 = (_sk.matrix_world @ _sk.pose.bones["LeftHand"].matrix).to_3x3().normalized()
        print("SUIVI", _f, "barre-os", round((_c - _h).length * 100, 2), "barre-peau", round((_c - _v).length * 100, 2),
              "écart mains", tuple(round(x * 100, 1) for x in (_h - _r)), "barre loc main", tuple(round(x * 100, 1) for x in _m3.inverted() @ (_c - (_h + _r) / 2)))

# diagnostic : poignée de la machine dans chaque poing, image par image (comme au rendu) :
# sommets de la machine à moins de 7 cm du creux du poing → axe principal (la poignée),
# distance creux ↔ axe, angle jointures ↔ axe, sommet le plus proche
if cfg.get("debug_grip"):
    # surface de la machine la plus proche (BVH : une poignée cylindrique n'a de sommets
    # qu'à ses bouts) depuis le creux du poing et depuis 5 points le long des jointures
    # (±4 cm) : poignée dans le poing et dans l'axe → toutes ces distances ≈ son rayon
    from mathutils.bvhtree import BVHTree
    import machine as _mach
    _sk = sc.objects["DEF_Game_Skeleton"]
    _objs = [o for o in bpy.data.collections[cfg["machine"]["collection"]].all_objects if o.type == "MESH" and not o.hide_render]
    _a0, _a1 = int(action.frame_range[0]), int(action.frame_range[1])
    for _f in range(_a0, _a1 + 1, cfg.get("debug_step", 6)):
        goto(_f)
        _dg = bpy.context.evaluated_depsgraph_get()
        _trees = []
        for _o in _objs:
            _ev = _o.evaluated_get(_dg)
            _me = _ev.to_mesh()
            _mw = _ev.matrix_world
            _trees.append((BVHTree.FromPolygons([_mw @ v.co for v in _me.vertices], [p.vertices[:] for p in _me.polygons]), _o.name))
            _ev.to_mesh_clear()
        def _near(p):
            best = (9.0, "")
            for t, n in _trees:
                r = t.find_nearest(p)
                if r[0] is not None and r[3] < best[0]:
                    best = (r[3], n)
            return best
        _out = []
        for _s in ("L", "R"):
            _h = _mach._fist_hole(_sk, _s, 0.03, cfg["machine"]["drive"].get("hole"))
            _k, _ = _mach._hand_axes(_sk, _s)
            ds = [_near(_h + _k * (t * 0.02))[0] * 100 for t in (-2, -1, 0, 1, 2)]
            _pa = _mach._palm(_sk, _s); _, _pt = _mach._hand_pts(_sk, _s)
            _cu = (_pt("Middle2") + _pt("Middle3") + _pt("Middle3", True)) / 3
            _kk, _bb = _mach._hand_axes(_sk, _s)
            _nn = _cu - _pa; _nn = (_nn - _kk * _nn.dot(_kk) - _bb * _nn.dot(_bb)).normalized()
            _ar = (_sk.matrix_world @ _sk.pose.bones[("Left" if _s == "L" else "Right") + "Hand"].head - _sk.matrix_world @ _sk.pose.bones[("Left" if _s == "L" else "Right") + "LowerArm"].head).normalized()
            print("MAIN", _f, _s, "paume vers", tuple(round(x, 2) for x in _nn), "doigts", tuple(round(x, 2) for x in _bb), "jointures", tuple(round(x, 2) for x in _kk), "avant-bras", tuple(round(x, 2) for x in _ar))
            _out.append(f"{_s}: " + " ".join(f"{d:.1f}" for d in ds) + f" cm ({_near(_h)[1]}) creux " + str(tuple(round(x, 3) for x in _h)))
        print("PRISE", _f, " | ".join(_out))

# --- cadrage sur le corps déformé + le matériel visible
frames = cfg.get("frames") or [cfg.get("frame", 1)]
pts = []
for f in range(int(action.frame_range[0]), int(action.frame_range[1]) + 1, 10):
    goto(f)
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    pts += [ev.matrix_world @ v.co for i, v in enumerate(ev.data.vertices) if i % 7 == 0]
    # le matériel tenu ou déplacé (barres, haltères…) suit le mouvement : on le cadre aussi ;
    # la structure fixe des machines (« Station ») peut sortir du cadre
    for c in bpy.data.collections["Exercise Equipment"].children:
        if not c.hide_render:
            for o in c.all_objects:
                if "Station" not in o.name:
                    pts += [o.matrix_world @ Vector(b) for b in o.bound_box]
    # objets construits par machine.py (ballon, barre, banc…) : cadrés aussi
    for o in sc.objects:
        if o.get("frame_me") and not o.hide_render:
            pts += [o.matrix_world @ Vector(b) for b in o.bound_box]
    if cfg.get("machine") and cfg["machine"].get("frame_machine", True):
        # nouvelle machine : cadrée elle aussi (pièces mobiles comprises)
        # frame_machine = [noms] : seulement ces pièces (machine très large)
        only = cfg["machine"]["frame_machine"] if isinstance(cfg["machine"].get("frame_machine"), list) else None
        for o in bpy.data.collections[cfg["machine"]["collection"]].all_objects:
            if o.type == "MESH" and not o.hide_render and (only is None or o.name in only):
                pts += [o.matrix_world @ Vector(b) for b in o.bound_box]
goto(frames[0])
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
ctr = (lo + hi) / 2 + Vector((0, 0, cfg.get("dz", 0)))
size = max((hi - lo).length, 0.5)
print("BBOX", lo, hi)

for o in [o for o in sc.objects if o.type in ("CAMERA", "LIGHT")]:
    o.hide_render = True
cam = bpy.data.objects.new("cam_render", bpy.data.cameras.new("cam_render"))
sc.collection.objects.link(cam)
cam.data.lens = 70
d = size * 3  # provisoire : la distance exacte est calculée après l'orientation
# Muscles vus de dos : la caméra passe derrière le personnage.
BACK_GROUPS = {"Lats", "Lower_Back", "Trapezius_Lower", "Glutes", "Hamstrings", "Calves", "Triceps"}
if "angle" in cfg:
    # angle manuel autour de l'axe vertical (0 = face au personnage au repos, qui regarde -Y)
    ang = math.radians(cfg["angle"]); elev = math.radians(cfg.get("elev", 8))
    view = Vector((math.sin(ang) * math.cos(elev), -math.cos(ang) * math.cos(elev), math.sin(elev)))
else:
    # angle automatique : trois-quarts face (ou dos) du personnage tel qu'il est posé
    goto(cfg.get("frame") or frames[len(frames) // 2])
    pose = {b.name: skel.matrix_world @ b.head for b in skel.pose.bones}
    left = (pose["LeftUpperArm"] - pose["RightUpperArm"]).normalized()
    up = (pose["UpperChest"] - pose["Hips"]).normalized()
    front = left.cross(up).normalized()
    side = cfg.get("side") or ("back" if (cfg.get("primary") or [""])[0] in BACK_GROUPS else "front")
    # corps face au sol ou au plafond (allongé, penché) : vue de côté plutôt que de dessus
    lying = abs(front.z) > 0.6
    PRESETS = {
        # développés allongés et exercices du même genre : de côté, plongeant,
        # un peu depuis les pieds (choix de l'utilisateur, D66)
        "bench": {"azimuth": -75, "elev": 35, "head": -0.35},
        # profil à hauteur des hanches (hip thrust)
        "profile": {"azimuth": 90, "elev": 3, "head": 0, "min_elev": -5},
    }
    defaults = {"azimuth": 70, "elev": 20} if lying else {"azimuth": 35, "elev": 15}
    defaults.update(PRESETS.get(cfg.get("preset"), {}))
    for k, v in defaults.items():
        cfg.setdefault(k, v)
    az = math.radians(cfg["azimuth"]); el = math.radians(cfg["elev"])
    view = (front * (1 if side == "front" else -1)) * math.cos(az) - left * math.sin(az)
    # "head" > 0 : décale la vue vers la tête (utile quand une barre cache le buste)
    view = view.normalized() + up * cfg.get("head", 0)
    view = (view.normalized() * math.cos(el) + Vector((0, 0, math.sin(el)))).normalized()
    min_el = math.sin(math.radians(cfg.get("min_elev", 12)))
    if view.z < min_el:  # pas par en dessous (sauf réglage contraire)
        view.z = min_el; view.normalize()
    print("VIEW", side, tuple(round(x, 2) for x in view))
    goto(frames[0])
cam.location = ctr + view * d
cam_azimuth = math.degrees(math.atan2(view.x, -view.y))
direction = ctr - cam.location
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
sc.camera = cam
sc.render.resolution_x = sc.render.resolution_y = cfg.get("size", 800)
# distance exacte : Blender place la caméra (dans cette orientation) pour que tous
# les points tiennent dans l'image, puis on recule un peu pour laisser une marge
bpy.context.view_layer.update()
flat = [c for p in pts for c in p]
fit_loc, _ = cam.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), flat)
cam.location = fit_loc
if cfg.get("fit_aspect"):
    # format adapté au mouvement (vidéos) : largeur fixe, hauteur selon la place
    # prise à l'écran, entre le carré (debout) et le 16:9 (allongé)
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    uv = [world_to_camera_view(sc, cam, p) for p in pts]
    w = max(p.x for p in uv) - min(p.x for p in uv)
    h = max(p.y for p in uv) - min(p.y for p in uv)
    aspect = min(max(w / max(h, 1e-6), cfg.get("min_aspect", 1.0)), cfg.get("max_aspect", 16 / 9))
    sc.render.resolution_y = int(round(cfg.get("size", 800) / aspect / 2)) * 2
    bpy.context.view_layer.update()
    cam.location = cam.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), flat)[0]
    print("ASPECT", round(aspect, 2), sc.render.resolution_x, sc.render.resolution_y)
cam.location = cam.location - direction.normalized() * ((cam.location - ctr).length * (cfg.get("margin", 1.12) - 1))
if cfg.get("ortho"):
    # diagnostic (side_grid.py) : profil sans perspective, vu depuis +X,
    # +Y vers la droite, +Z vers le haut ; ortho = [y_min, z_min, largeur]
    y_min, z_min, width = cfg["ortho"]
    cam.data.type = "ORTHO"; cam.data.ortho_scale = width
    sc.render.resolution_x = sc.render.resolution_y = cfg.get("size", 800)
    cam.location = (5, y_min + width / 2, z_min + width / 2)
    cam.rotation_euler = (math.radians(90), 0, math.radians(90))
    direction = Vector((-1, 0, 0)); cam_azimuth = 90
    if "cut_x" in cfg:  # coupe : on ne voit que ce qui est en deçà du plan x = cut_x
        cam.data.clip_start = 5 - cfg["cut_x"]
if cfg.get("ortho_top"):
    # diagnostic : vue de dessus sans perspective, +X vers la droite, +Y vers le haut ;
    # ortho_top = [x_min, y_min, largeur]
    x_min, y_min, width = cfg["ortho_top"]
    cam.data.type = "ORTHO"; cam.data.ortho_scale = width
    sc.render.resolution_x = sc.render.resolution_y = cfg.get("size", 800)
    cam.location = (x_min + width / 2, y_min + width / 2, 6)
    cam.rotation_euler = (0, 0, 0)
    direction = Vector((0, 0, -1)); cam_azimuth = 0
if cfg.get("focus"):
    # diagnostic : gros plan sur un os (ex. la main sur la poignée) ;
    # focus = [os, rayon, [direction de vue x, y, z]]
    bone, radius, fview = cfg["focus"][:3]
    goto(cfg.get("frame") or frames[0])
    target = Vector(bone) if isinstance(bone, list) else skel.matrix_world @ skel.pose.bones[bone].head
    fview = Vector(fview).normalized()
    cam.location = target + fview * (radius / math.tan(cam.data.angle / 2))
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x = sc.render.resolution_y = cfg.get("size", 800)
    cam_azimuth = math.degrees(math.atan2(fview.x, -fview.y))
    if len(cfg["focus"]) > 3:
        # coupe : on ne voit que ce qui est au-delà d'un plan à focus[3] m avant la cible
        cam.data.clip_start = (cam.location - target).length - cfg["focus"][3]

if not cfg.get("keep_lights"):
    def light(name, rot, e, s):
        l = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        l.data.energy = e; l.data.angle = math.radians(s)
        # les lumières suivent la caméra (réglées pour une caméra à 25° de la face)
        l.rotation_euler = [math.radians(rot[0]), math.radians(rot[1]), math.radians(rot[2] + cam_azimuth - 25)]
        sc.collection.objects.link(l)
    for i, (rot, e, size) in enumerate(cfg.get("lights", [[(50, 0, -40), 3.0, 6], [(70, 0, 60), 1.0, 30], [(100, 0, 170), 2.0, 6]])):
        light(f"l{i}", rot, e, size)
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = cfg.get("world", 0.4)

sc.render.engine = "BLENDER_EEVEE"
sc.render.film_transparent = True
sc.render.resolution_percentage = 100
sc.eevee.taa_render_samples = cfg.get("samples", 64)  # lissage des contours (moins = plus rapide)
sc.view_settings.view_transform = cfg.get("view", "AgX")
def shoot(f):
    sc.render.filepath = cfg["out"].replace("#", f"{f:03d}")
    bpy.ops.render.render(write_still=True)
video = bool(cfg.get("frames")) and not cfg.get("sheet") and cfg.get("qa_run") != "only"
if cfg.get("qa_run"):
    # contrôle automatique sur toutes les images de la vidéo (voir qa.py), rendues au
    # passage : chaque pose n'est calculée qu'une fois
    import qa
    qa.run(sc, body, skel, frames if video else list(range(start, end, cfg.get("qa_step", 2))), goto, cam,
           cfg.get("qa"), after=shoot if video else None)
    if cfg["qa_run"] == "only":
        sys.exit(0)
if cfg.get("sheet"):
    # planche de contrôle : plusieurs vues × plusieurs images en un seul lancement ;
    # sheet = [["final"] ou [angle, élévation], …] ; images : début, quart, milieu
    import itertools
    suns = [o for o in sc.objects if o.type == "LIGHT" and not o.hide_render]
    base_cam = (cam.location.copy(), cam.rotation_euler.copy(), sc.render.resolution_x, sc.render.resolution_y)
    sun_z = [o.rotation_euler.z for o in suns]
    sheet_frames = cfg.get("sheet_frames") or [start, start + (end - start) // 4, (start + end) // 2]
    for (vi, v), f in itertools.product(enumerate(cfg["sheet"]), sheet_frames):
        if v == ["final"]:
            cam.location, cam.rotation_euler = base_cam[0], base_cam[1]
            sc.render.resolution_x, sc.render.resolution_y = base_cam[2:]
            az_ = cam_azimuth
        else:
            a_, e_ = (math.radians(x) for x in v)
            vw = Vector((math.sin(a_) * math.cos(e_), -math.cos(a_) * math.cos(e_), math.sin(e_)))
            cam.rotation_euler = (-vw).to_track_quat("-Z", "Y").to_euler()
            sc.render.resolution_x = sc.render.resolution_y = base_cam[2]
            bpy.context.view_layer.update()
            cam.location = cam.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), flat)[0] + vw * 0.15
            az_ = v[0]
        for o, z0 in zip(suns, sun_z):
            o.rotation_euler.z = z0 + math.radians(az_ - cam_azimuth)
        goto(f)
        sc.render.filepath = cfg["out"].replace("#", f"{vi}_{f:03d}")
        bpy.ops.render.render(write_still=True)
    print("SAVED sheet")
elif cfg.get("frames"):
    if not cfg.get("qa_run"):
        for f in frames:
            goto(f)
            shoot(f)
    print("SAVED", len(frames), "frames")
else:
    sc.render.filepath = cfg["out"]
    bpy.ops.render.render(write_still=True)
    print("SAVED", cfg["out"])
