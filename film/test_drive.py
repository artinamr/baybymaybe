import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import hall as H, lib as L, look, lost, drive, oldline
a = L.argv(); out, shot, W, SPP = a[0], a[1], int(a[2]), int(a[3])
t0 = time.time()
L.reset(); h = H.Hall(); b = H.Board(); sea = lost.Lost(); d = drive.Drive(); d.pose(70.0); ol = oldline.OldLine(); ol.pose(70.0)
b.script([(-5, "THE QUIET LEAK", 0.0)] if shot == "master" else [(-5, "11:47 PM", 0.0)]); b.pose(20.0)
look.night(h, b)
CAMS = {"master": ((0, -25, 4.2), (0, 6, 6.6), 52), "helm": ((-3.4, -7.4, 2.5), (0.3, -0.8, 3.9), 46), "line": ((-6.5, -4.6, 3.3), (-2.0, 0.75, 2.35), 42), "ramp": ((21.5, -7.5, 3.4), (26.5, 0.75, 3.6), 46), "climb": ((-15, -10.5, 4.4), (-13, 0.75, 5.4), 50), "hands": ((-1.9, -3.7, 3.0), (0.15, -1.5, 2.35), 40)}
cam = L.camera(*CAMS[shot])
print(f"built {time.time()-t0:.1f}s", sum(len(m.polygons) for m in bpy.data.meshes))
look.render(out, W, SPP, cam, h, grade="night")
