"""Diagnostic : sommets d'une pièce dont |x - x_centre| > d (repère d'origine), par tranches de 5 cm en z."""
import bpy, sys
args = sys.argv[sys.argv.index("--") + 1:]
o = bpy.data.objects[args[0]]; xc = float(args[1]); dmin = float(args[2])
sl = {}
for v in o.data.vertices:
    w = o.matrix_world @ v.co
    if abs(w.x - xc) > dmin:
        k = round(w.z * 20) / 20
        lo, hi = sl.get(k, ((9, 9, 9), (-9, -9, -9)))
        sl[k] = (tuple(min(a, b) for a, b in zip(lo, w)), tuple(max(a, b) for a, b in zip(hi, w)))
for k in sorted(sl):
    print("ZS", k, [round(x - (xc if i == 0 else 0), 3) for i, x in enumerate(sl[k][0])], [round(x - (xc if i == 0 else 0), 3) for i, x in enumerate(sl[k][1])])
