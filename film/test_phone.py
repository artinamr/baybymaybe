import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import hall as H, lib as L, look, lost, drive, oldline, phone, mats as M, tile as TL
a = L.argv(); out, shot, W, SPP, t = a[0], a[1], int(a[2]), int(a[3]), float(a[4])
t0 = time.time()
L.reset(); h = H.Hall(); b = H.Board(); sea = lost.Lost(); d = drive.Drive(); d.pose(t); ol = oldline.OldLine(); ol.pose(t); ph = phone.Phone(); ph.pose(t)
sam = L.obj("sam", TL.sam_mesh(M.sam_face()))
sam.location = (ph.q.x[ph.sam], ph.q.y[ph.sam], 2.47); sam.rotation_euler = (0, 0, 1.5708)
b.script([(-5, "7:38 PM", 0.0)]); b.pose(20.0)
look.night(h, b)
CAMS = {"behind": ((-35.5, -4.6, 4.4), (-20.5, 1.2, 4.9), 58), "faces": ((-20.9, -2.0, 4.3), (-28, 1.1, 2.1), 58), "side": ((-27, -13.5, 4.6), (-24.4, 0.75, 4.6), 56), "back": ((-10, -12, 4.0), (-18.5, 0.75, 5.5), 56)}
cam = L.camera(*CAMS[shot])
print(f"built {time.time()-t0:.1f}s", sum(len(m.polygons) for m in bpy.data.meshes))
look.render(out, W, SPP, cam, h, grade="night")
