"""Diagnostic : centre des deux leviers du chest press selon la valeur du contrôle."""
import bpy
from mathutils import Vector
arm = bpy.data.objects["chest_press_armature"]; pb = arm.pose.bones["chest_press_control"]
lim = next(c for c in pb.constraints if c.type == "LIMIT_LOCATION")
print("LIM", [(a, round(getattr(lim, f"min_{a}"), 3), round(getattr(lim, f"max_{a}"), 3)) for a in "xyz"])
for b in ("left_chest", "right_chest"):
    for c in arm.pose.bones[b].constraints:
        print("ACT", b, c.transform_channel, c.target_space, round(c.min, 3), round(c.max, 3), c.frame_start, c.frame_end, c.action.name, c.mix_mode)
for axis in range(3):
    for v in (-0.3, 0.0, 0.3):
        loc = [0, 0, 0]; loc[axis] = v; pb.location = loc
        bpy.context.view_layer.update()
        out = []
        for n in ("chest_press_machine_left_arm", "chest_press_machine_right_arm"):
            o = bpy.data.objects[n]; c = sum((o.matrix_world @ Vector(k) for k in o.bound_box), Vector()) / 8
            out.append(f"{n[-9:]} {tuple(round(x, 2) for x in c)}")
        print("MOVE", "xyz"[axis], v, " | ".join(out))
