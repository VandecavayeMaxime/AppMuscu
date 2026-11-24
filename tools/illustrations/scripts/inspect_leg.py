"""Diagnostic : réglages du contrôle de pied IK droit et de son parent."""
import bpy
rig = bpy.context.scene.objects["CTRL_Anatomy_Rig"]
for n in ("foot_ik.R", "MCH-foot_ik.parent.R", "thigh_ik_target.R", "MCH-thigh_ik_target.parent.R"):
    pb = rig.pose.bones[n]
    print("BONE", n, "parent=", pb.parent.name if pb.parent else None, {k: pb[k] for k in pb.keys() if not k.startswith("_")},
          [(c.type, getattr(c, "subtarget", "")) for c in pb.constraints])
