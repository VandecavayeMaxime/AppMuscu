"""Diagnostic : position du matériel d'un exercice du pack au fil du mouvement."""
import bpy, sys
from mathutils import Vector
clip = sys.argv[sys.argv.index("--") + 1]
sc = bpy.context.scene; rig = sc.objects["CTRL_Anatomy_Rig"]; sk = sc.objects["DEF_Game_Skeleton"]
rig.animation_data.action = bpy.data.actions[clip]
for f in (1, 23, 45, 67):
    sc.frame_set(f)
    for o in bpy.data.collections["Gym · " + clip].all_objects:
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        lo = [round(min(p[i] for p in pts), 3) for i in range(3)]; hi = [round(max(p[i] for p in pts), 3) for i in range(3)]
        print("EQ", f, o.name, lo, hi)
    print("SK", f, {n: tuple(round(x, 2) for x in sk.matrix_world @ sk.pose.bones[n].head) for n in ("Hips", "UpperChest", "Head", "LeftFoot", "RightFoot", "LeftToes", "LeftLowerLeg")})
