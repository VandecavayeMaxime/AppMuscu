"""Diagnostic : positions des épaules, coudes, mains et du matériel au fil d'un exercice."""
import bpy, sys
clip = sys.argv[sys.argv.index("--") + 1]
sc = bpy.context.scene; rig = sc.objects["CTRL_Anatomy_Rig"]; sk = sc.objects["DEF_Game_Skeleton"]
rig.animation_data.action = bpy.data.actions[clip]
for f in (1, 23, 45):
    sc.frame_set(f)
    print("SK", f, {n: tuple(round(x, 2) for x in sk.matrix_world @ sk.pose.bones[n].head)
                    for n in ("Hips", "UpperChest", "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightHand")})
