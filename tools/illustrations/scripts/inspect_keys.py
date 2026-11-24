"""Liste les formes alternatives (shape keys) de Basemesh et ce qui les pilote."""
import bpy
me = bpy.data.objects["Basemesh"].data
k = me.shape_keys
print("KEYS", len(k.key_blocks), "verts", len(me.vertices))
drv = {d.data_path: d.driver.expression for d in (k.animation_data.drivers if k.animation_data else [])}
for b in k.key_blocks:
    print("KEY", b.name, round(b.value, 3), drv.get(f'key_blocks["{b.name}"].value', ""))
