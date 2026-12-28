"""Look at any part of the old world: test_old.py <out> <shot> <width> <spp> <t>"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import hall as H, lib as L, look, lost, drive, oldline, phone, inbox, sam as SM, mats as M, tile as TL, timeline as TM
a = L.argv(); out, shot, W, SPP, t = a[0], a[1], int(a[2]), int(a[3]), float(a[4])
t0 = time.time()
L.reset(); h = H.Hall(); b = H.Board(); sea = lost.Lost(); d = drive.Drive(); d.pose(t); ol = oldline.OldLine(); ol.pose(t); ph = phone.Phone(); ph.pose(t); ib = inbox.Inbox(); ib.pose(t)
s = L.obj("sam", TL.sam_mesh(M.sam_face()))
p, q = SM.at(t); s.location = p; s.rotation_mode = "QUATERNION"; s.rotation_quaternion = q
b.script([(-5, "7:38 PM", 0.0)]); b.pose(20.0)
look.night(h, b)
CAMS = {
    "tower": ((-9.9, -7.6, 8.2), (-9.5, 0.75, 7.9), 46),
    "foot": ((-9.6, -5.2, 2.9), (-9.0, 0.75, 2.6), 46),
    "wide": ((-10.5, -14.5, 5.2), (-10.5, 0.75, 5.8), 58),
    "end": ((27.0, -8.5, 4.2), (27.3, 0.75, 3.2), 50),
    "heap": ((27.3, -5.6, 3.6), (27.6, 0.2, 1.7), 46),
}
cam = L.camera(*CAMS[shot])
print(f"built {time.time()-t0:.1f}s", sum(len(m.polygons) for m in bpy.data.meshes), "sam", np.round(p, 2))
look.render(out, W, SPP, cam, h, grade="night")
