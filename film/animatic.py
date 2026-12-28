"""A quick grey run of the film, to judge the camera: animatic.py <outdir> <t0> <t1> <fps> <width>"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import camera as CAM, lib as L, world as WD
a = L.argv(); out, t0, t1, fps, W = a[0], float(a[1]), float(a[2]), float(a[3]), int(a[4])
os.makedirs(out, exist_ok=True)
L.reset(); w = WD.World()
sc = L.workbench((W, W * 9 // 16))
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 88
n = int((t1 - t0) * fps)
s0 = time.time()
for i in range(n):
    t = t0 + i / fps
    w.pose(t)
    e, l, f = CAM.at(t)
    L.camera(tuple(e), tuple(l), f)
    sc.render.filepath = os.path.join(out, f"{int(round(t * 1000)):06d}.jpg")
    bpy.ops.render.render(write_still=True)
print(f"ANIM {n} frames {time.time() - s0:.1f}s", flush=True)
