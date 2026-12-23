# Sucht in jeder Mixamo-FBX die besten Schleifen: Startbild s und Laenge p, bei denen Pose(s) ~ Pose(s+p).
#   blender -b --factory-startup -P art/tools/diag/loops.py
import bpy, os
import numpy as np

ART = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MIX = os.path.join(ART, "mixamo")
BONES = ("Hips", "Spine", "Spine1", "Spine2", "Neck", "Head", "LeftArm", "LeftForeArm", "RightArm", "RightForeArm",
         "LeftUpLeg", "LeftLeg", "LeftFoot", "RightUpLeg", "RightLeg", "RightFoot")

for fn in sorted(os.listdir(MIX)):
    if not fn.endswith(".fbx"):
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(MIX, fn))
    sc = bpy.context.scene
    arm = next(o for o in sc.objects if o.type == "ARMATURE")
    fs, fe = (int(round(v)) for v in arm.animation_data.action.frame_range)
    pbs = [pb for pb in arm.pose.bones if pb.name.split(":")[-1] in BONES]
    hips = next(pb for pb in arm.pose.bones if pb.name.endswith("Hips"))
    P = []
    for f in range(fs, fe + 1):
        sc.frame_set(f)
        v = []
        for pb in pbs:
            q = pb.matrix_basis.to_quaternion()
            if q.w < 0:
                q.negate()
            v.extend(q)
        hz = (arm.matrix_world @ hips.head).z
        v.append(hz * 3)                       # Hoehe der Huefte (Wippen) mitzaehlen
        P.append(v)
    P = np.array(P)
    n = len(P)
    print("LOOP|%s Bilder %d (%d-%d)" % (fn, n, fs, fe))
    res = []
    for p in range(12, n):
        for s in range(0, n - p):
            e = np.linalg.norm(P[s] - P[s + p])
            if s + p + 1 < n and s + 1 < n:      # auch die Geschwindigkeit soll passen
                e += 0.5 * np.linalg.norm((P[s + 1] - P[s]) - (P[s + p + 1] - P[s + p]))
            res.append((e, p, s))
    res.sort()
    gezeigt = []
    for e, p, s in res:
        if any(abs(p - q) < 4 for q in gezeigt):
            continue
        gezeigt.append(p)
        print("LOOP|   Laenge %3d  Start %3d  Fehler %.3f" % (p, s + 1, e))
        if len(gezeigt) >= 6:
            break
