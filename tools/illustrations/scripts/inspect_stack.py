"""Diagnostic : hauteur des plaques de la pile selon la valeur du contrôle de la machine."""
import bpy, sys
from mathutils import Vector
arm_name, ctrl_name, axis = sys.argv[sys.argv.index("--") + 1:]
axis = int(axis)
arm = bpy.data.objects[arm_name]; pb = arm.pose.bones[ctrl_name]
lim = next(c for c in pb.constraints if c.type == "LIMIT_LOCATION")
span = [getattr(lim, f"max_{a}") or getattr(lim, f"min_{a}") for a in "xyz"][axis]
plates = sorted([o for o in bpy.data.objects if o.name.startswith(("weight_", "weight.")) and
                 (o.parent == arm or (o.parent and o.parent.parent == arm) or
                  (abs((o.matrix_world.translation - arm.matrix_world.translation).length) < 3))], key=lambda o: o.name)
for i in range(11):
    loc = [0, 0, 0]; loc[axis] = span * i / 10; pb.location = loc
    bpy.context.view_layer.update()
    zs = []
    for o in plates:
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        zs.append(f"{o.name}:{min(p.z for p in pts):.2f}")
    print("STACK", f"{i * 10:3d}%", " ".join(zs))
