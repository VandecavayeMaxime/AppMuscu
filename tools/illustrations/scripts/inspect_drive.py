"""Diagnostic : course d'une pièce mobile quand on déplace un contrôle de la machine."""
import bpy, sys
from mathutils import Vector
args = sys.argv[sys.argv.index("--") + 1:]
arm_name, control, part = args
sc = bpy.context.scene
arm = sc.objects[arm_name]; pb = arm.pose.bones[control]; obj = sc.objects[part]
for c in pb.constraints:
    print("CONS", c.type, {k: round(getattr(c, k), 3) for k in ("min_x", "max_x", "min_y", "max_y", "min_z", "max_z") if hasattr(c, k)},
          {k: getattr(c, k) for k in ("use_min_x", "use_max_x", "use_min_y", "use_max_y", "use_min_z", "use_max_z", "owner_space") if hasattr(c, k)})
for b in arm.pose.bones:
    for c in b.constraints:
        if c.type == "ACTION" and c.subtarget == control:
            print("ACTION on", b.name, "transform", c.transform_channel, "space", c.target_space, "min", round(c.min, 3), "max", round(c.max, 3),
                  "frames", c.frame_start, c.frame_end, "action", c.action.name if c.action else None)
def centre():
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return sum(pts, Vector()) / 8
for axis in range(3):
    for v in (-1.0, -0.5, 0.0, 0.5, 1.0):
        pb.location = (0, 0, 0); loc = [0, 0, 0]; loc[axis] = v; pb.location = loc
        print("MOVE axis", "XYZ"[axis], v, tuple(round(x, 3) for x in centre()))
    pb.location = (0, 0, 0)
