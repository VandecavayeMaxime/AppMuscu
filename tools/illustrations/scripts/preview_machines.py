"""Aperçu de chaque machine du pack de matériel (une image par collection).

Usage : blender -b "model/machines/Gym Equipments Blend/Gym Equipments.blend"
          --python preview_machines.py -- <dossier_sortie>
"""
import bpy, math, os, sys
from mathutils import Vector

# Chemin absolu : un chemin relatif serait résolu par Blender depuis la racine
# du disque (C:\…), pas depuis le dossier courant.
out = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
SKIP = {"Gym Equipments", "WGTS Bones Shapes"}

cam = bpy.data.objects.new("cam_preview", bpy.data.cameras.new("cam_preview"))
sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 60
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 4; sun.rotation_euler = (math.radians(50), 0, math.radians(-40)); sc.collection.objects.link(sun)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
sc.render.engine = "BLENDER_EEVEE"; sc.render.film_transparent = False
sc.render.resolution_x = sc.render.resolution_y = 400
sc.eevee.taa_render_samples = 16

for col in bpy.data.collections:
    if col.name in SKIP:
        continue
    keep = set(col.all_objects)
    for o in sc.objects:
        if o.type in ("MESH",):
            o.hide_render = o not in keep
    pts = [o.matrix_world @ Vector(c) for o in keep if o.type == "MESH" for c in o.bound_box]
    if not pts:
        continue
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    ctr = (lo + hi) / 2
    view = Vector((0.75, -1.0, 0.55)).normalized()
    cam.location = ctr + view * 10
    cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    cam.location = cam.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), [c for p in pts for c in p])[0]
    cam.location += view * (cam.location - ctr).length * 0.1
    sc.render.filepath = os.path.join(out, col.name + ".png")
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", col.name)
