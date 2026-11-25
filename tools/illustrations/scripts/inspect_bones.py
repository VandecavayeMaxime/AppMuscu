import bpy
sk = bpy.data.objects["DEF_Game_Skeleton"]
print("BONES", [b.name for b in sk.data.bones if "Left" in b.name and ("Hand" in b.name or "Middle" in b.name or "Foot" in b.name or "Toes" in b.name)])
