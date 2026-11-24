"""Diagnostic d'une machine du pack de matériel : os (position, contraintes) et pièces."""
import bpy, sys
from mathutils import Vector
name = sys.argv[sys.argv.index("--") + 1]
col = bpy.data.collections[name]
meshes = set(col.all_objects)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE" and set(o.children_recursive) & meshes)
print("ARMATURE", arm.name, "loc", tuple(round(x, 3) for x in arm.location), "rot", tuple(round(x, 3) for x in arm.rotation_euler), "scale", tuple(round(x, 3) for x in arm.scale))
for pb in arm.pose.bones:
    h = arm.matrix_world @ pb.bone.head_local; t = arm.matrix_world @ pb.bone.tail_local
    cons = [(c.type, getattr(c, "subtarget", ""), [k for k in ("use_x", "use_y", "use_z") if getattr(c, k, False)]) for c in pb.constraints]
    print("BONE", pb.name, "parent", pb.parent.name if pb.parent else None, "head", tuple(round(x, 3) for x in h), "tail", tuple(round(x, 3) for x in t), cons, "lock_loc", tuple(pb.lock_location))
for o in meshes | set(arm.children_recursive):
    if o.type == "MESH":
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        lo = [round(min(p[i] for p in pts), 3) for i in range(3)]; hi = [round(max(p[i] for p in pts), 3) for i in range(3)]
        print("MESH", o.name, "parent", o.parent.name if o.parent else None, o.parent_type, o.parent_bone, "bbox", lo, hi)
