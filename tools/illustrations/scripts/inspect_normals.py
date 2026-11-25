"""Diagnostic : volume signé d'un maillage (négatif = faces retournées) et échelle de l'objet."""
import bpy, sys
for name in sys.argv[sys.argv.index("--") + 1:]:
    o = bpy.data.objects[name]; me = o.data
    vol = 0.0
    for p in me.polygons:
        vs = [me.vertices[i].co for i in p.vertices]
        for i in range(1, len(vs) - 1):
            vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6
    print("NORM", name, "volume signé", round(vol, 5), "échelle", tuple(round(x, 3) for x in o.matrix_world.to_scale()), "det", round(o.matrix_world.determinant(), 3))
