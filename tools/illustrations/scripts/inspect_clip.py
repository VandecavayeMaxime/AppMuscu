"""Diagnostic : os animés d'un exercice du pack et amplitude de leur rotation."""
import bpy, sys
clip = sys.argv[sys.argv.index("--") + 1]
a = bpy.data.actions[clip]
fcs = [fc for layer in a.layers for strip in layer.strips for cb in strip.channelbags for fc in cb.fcurves] if getattr(a, "layers", None) else list(a.fcurves)
for fc in fcs:
    vals = [fc.evaluate(f) for f in range(1, 92, 5)]
    amp = max(vals) - min(vals)
    if amp > 0.01:
        print("CURVE", fc.data_path, fc.array_index, round(min(vals), 3), round(max(vals), 3))
