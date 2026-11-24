"""Inventaire du pack de machines : objets racines, armatures, os, dimensions."""
import bpy, collections
from mathutils import Vector
sc = bpy.context.scene
print("SCENES", [s.name for s in bpy.data.scenes], "TYPES", collections.Counter(o.type for o in sc.objects))
print("COLLS", [(c.name, len(c.all_objects)) for c in bpy.data.collections])
def bbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    if not pts: return None
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi
for o in sc.objects:
    if o.parent is None:
        kids = [o] + list(o.children_recursive)
        bb = bbox(kids)
        info = ""
        if bb: lo, hi = bb; info = f"centre=({(lo.x+hi.x)/2:.2f},{(lo.y+hi.y)/2:.2f}) taille=({hi.x-lo.x:.2f},{hi.y-lo.y:.2f},{hi.z-lo.z:.2f})"
        print("ROOT", o.type, o.name, "enfants", len(kids)-1, info)
for o in sc.objects:
    if o.type == 'ARMATURE':
        print("ARM", o.name, [b.name for b in o.data.bones][:25], "mods-users", [c.name for c in o.children][:6])
