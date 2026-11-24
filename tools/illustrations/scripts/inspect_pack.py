"""Affiche le contenu d'un fichier .blend du pack (objets, matériau, exercices)."""
import bpy, collections
sc = bpy.context.scene
print("SCENES", [s.name for s in bpy.data.scenes], "PACK", sc.get("muscle_exercise_pack_v1"))
print("TYPES", collections.Counter(o.type for o in sc.objects))
for o in sc.objects:
    if o.type in ('MESH','ARMATURE'):
        extra = f"verts={len(o.data.vertices)} mods={[m.type for m in o.modifiers]} mats={[m.name for m in o.data.materials if m]}" if o.type=='MESH' else f"bones={len(o.data.bones)}"
        print("OBJ", o.type, o.name, extra, "coll=", [c.name for c in o.users_collection])
b = sc.objects.get("Basemesh")
if b:
    m = b.data.materials[0]
    for n in m.node_tree.nodes:
        print("NODE", n.bl_idname, n.name, getattr(getattr(n,'image',None),'name',''))
    for l in m.node_tree.links: print("LINK", l.from_node.name, l.from_socket.name, "->", l.to_node.name, l.to_socket.name)
acts = sorted((a for a in bpy.data.actions if a.get("production_clip")), key=lambda a: a.name)
print("ACTIONS", len(acts))
for a in acts: print("ACT", a.name, a.get("highlight_group"), a.get("end_frame"), a.frame_range[:])
eq = bpy.data.collections.get("Exercise Equipment")
if eq:
    for c in eq.children: print("EQ", c.name, c.get("exercise_name"), [o.name for o in c.all_objects][:5])
print("IMAGES", sorted(i.name for i in bpy.data.images))
print("RENDER", sc.render.engine, sc.render.resolution_x, sc.render.resolution_y, [o.name for o in sc.objects if o.type in ('CAMERA','LIGHT')])
