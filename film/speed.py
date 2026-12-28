import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import camera as CAM, lib as L, world as WD
L.reset(); t0 = time.time(); w = WD.World(); print("BUILD", round(time.time() - t0, 1))
def P(t):
    s = time.time(); w.pose(t); e, l, f = CAM.at(t); L.camera(tuple(e), tuple(l), f); a = time.time(); bpy.context.view_layer.update(); print("POSE", round(a - s, 2), "UPDATE", round(time.time() - a, 2), flush=True)
sc = L.cycles((480, 270), 3, threshold=0.2)
sc.render.image_settings.file_format = "JPEG"
for t in (30.0, 30.1, 30.2, 31.0):
    P(t); s = time.time(); sc.render.filepath = f"C:/Nerodyn/story-film/out/an/c{t}.jpg"; bpy.ops.render.render(write_still=True); print("CYCLES", round(time.time() - s, 1), flush=True)
