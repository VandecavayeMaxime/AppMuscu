"""Diagnostic : sommets latéraux (|x| > 0,3 m) d'une pièce de machine, par tranches de 2 cm en x."""
import bpy, sys
from mathutils import Vector
name = sys.argv[sys.argv.index("--") + 1]
o = bpy.data.objects[name]
sl = {}
for v in o.data.vertices:
    w = o.matrix_world @ v.co
    if w.x > 0.3:
        k = round(w.x * 50) / 50
        lo, hi = sl.get(k, ((9, 9, 9), (-9, -9, -9)))
        sl[k] = (tuple(min(a, b) for a, b in zip(lo, w)), tuple(max(a, b) for a, b in zip(hi, w)))
for k in sorted(sl):
    print("GRIP", k, [round(x, 3) for x in sl[k][0]], [round(x, 3) for x in sl[k][1]])
