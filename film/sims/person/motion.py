"""
The person in motion from the film's own camera, in the film's light, every 30th of a second, only the part of the picture they are in:

    bl.py motion.py -- out=DIR from=72 to=80 spp=12 parts=hall,board,drive,person [h=360] [every=1] [rate=30] [most=2700, the tallest whole picture]

Every picture is the same window of the place round them, brought to the same size (h pixels for 2.35 m), whatever the
camera's distance; the window goes along with the walk but not with the body's own sway. <frame>.png at 30 a second.
Pictures that are there already are left alone. motion_strip.py puts them side by side.
"""
import ctypes
import math
import os
import sys
import time

sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
if os.environ.get("NEWP"):
    sys.path.insert(0, os.environ["NEWP"])
import person as P
if os.environ.get("NEWP"):
    sys.path.pop(0)
import bpy
import numpy as np
import camera as CAM
import comp as C
import lib as L
import look
import world as WD
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
A = dict(a.split("=", 1) for a in L.argv() if "=" in a)
OUT, SPP, TH, EVERY, RATE, MOST = A["out"], int(A.get("spp", 12)), int(A.get("h", 360)), int(A.get("every", 1)), int(A.get("rate", 30)), int(A.get("most", 2700))
TW = int(round(TH * 0.8 / 2)) * 2
UP, DOWN = 1.27, 1.08          # metres of the place above and below the hips' height
os.makedirs(OUT, exist_ok=True)
print("person from", P.__file__, flush=True)


class Part(C.Cam):
    """The camera's rays through a part of the picture (x0, y0, x1, y1 in its pixels)."""

    def __init__(self, cam, w, h, box):
        super().__init__(cam, w, h)
        self.box = box

    def rays(self, nx, ny):
        x0, y0, x1, y1 = self.box
        x = ((x0 + (np.arange(nx) + 0.5) / nx * (x1 - x0)) / self.w * 2 - 1) * self.tx
        y = -((y0 + (np.arange(ny) + 0.5) / ny * (y1 - y0)) / self.h * 2 - 1) * self.ty
        X, Y = np.meshgrid(x, y)
        return np.stack([X, Y, -np.ones_like(X)], -1).astype(np.float32) @ self.R.T


def middle(t):
    """What the window is round: the place at the wheel, then beside the table, then along with them."""
    a = P.soft(t, 146.0, 148.6)
    if t < P.WALK_AT:
        return Vector((0.06 + 0.24 * a, -2.25, P.FLOOR + 0.93))
    s = P.walked(t)
    k = P.soft(s, 0.0, 1.2)
    return Vector((0.30 * (1 - k) + P._way(s)[0] * k, -2.25 * (1 - k) + P._way(s)[1] * k, P.FLOOR + 0.93))


s0 = time.time()
L.reset()
w = WD.World(tuple(A.get("parts", "hall,board,person").split(",")))
sc = L.cycles((1920, 1080), SPP, threshold=0.05, device="CPU")
look.passes()
st = sc.render.image_settings
st.media_type = "MULTI_LAYER_IMAGE"
st.file_format = "OPEN_EXR_MULTILAYER"
st.color_depth = "16"
st.exr_codec = "DWAA"
r = sc.render
print(f"BUILT {time.time() - s0:.1f}s", flush=True)
f0, f1 = (int(round(float(A[k]) * RATE)) for k in ("from", "to"))
n, s1 = 0, time.time()
for f in range(f0, f1 + 1, EVERY):
    t = f / RATE
    done = os.path.join(OUT, f"{f:05d}.png")
    if os.path.exists(done):
        continue
    w.pose(t)
    e, l, fv = CAM.at(t)
    cam = L.camera(tuple(e), tuple(l), fv)
    bpy.context.view_layer.update()
    m = middle(t)
    a, b = world_to_camera_view(sc, cam, m + Vector((0, 0, UP))), world_to_camera_view(sc, cam, m - Vector((0, 0, DOWN)))
    q = world_to_camera_view(sc, cam, m + Vector((0.94, 0, 0))), world_to_camera_view(sc, cam, m - Vector((0.94, 0, 0)))
    if a.z < 0.3 or b.z < 0.3:
        print(f"{t:.2f}: behind the camera", flush=True)
        continue
    # (from above a body is short in the picture; the window is never narrower than the place's 1.88 m)
    tall = max(abs(a.y - b.y), abs(q[0].x - q[1].x) * 16 / 9 / 0.8)
    H = int(min(max(TH / max(tall, 1e-3), 200), MOST)) // 2 * 2
    W = int(round(H * 16 / 9 / 2)) * 2
    cx, cy, h = (a.x + b.x) / 2 * W, (1 - (a.y + b.y) / 2) * H, tall * H
    x0, x1, y0, y1 = cx - 0.4 * h, cx + 0.4 * h, cy - h / 2, cy + h / 2
    j0, j1, i0, i1 = (int(v) for v in (max(math.floor(x0), 0), min(math.ceil(x1), W), max(math.floor(y0), 0), min(math.ceil(y1), H)))
    if j1 - j0 < 16 or i1 - i0 < 16:
        print(f"{t:.2f}: not in the picture", flush=True)
        continue
    r.resolution_x, r.resolution_y = W, H
    r.use_border, r.use_crop_to_border = True, True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = (j0 + 0.25) / W, (j1 + 0.25) / W, (H - i1 + 0.25) / H, (H - i0 + 0.25) / H
    exr = os.path.join(OUT, f"{f:05d}.exr")
    r.filepath = exr
    bpy.ops.render.render(write_still=True)
    img = C.read(exr)
    key = next(k for k in img if k.lower() == "combined")
    dk = next(k for k in img if k.lower() in ("depth", "z"))
    rgb, z = img[key][..., :3], img[dk][..., 0]
    os.remove(exr)
    if n == 0:
        print(f"{t:.2f}: {W}x{H}, window {j1 - j0}x{i1 - i0}, got {rgb.shape[1]}x{rgb.shape[0]}", flush=True)
    z = np.where(z <= 0, 60.0, z)
    x = C.air(rgb, z, Part(cam, W, H, (j0, i0, j1, i1)), look.lamps_of(w.hall), w.sun, seed=t, low=6, **w.air)
    y = C.film(x, **w.grade)
    full = np.full((TH, TW, 3), 0.1, np.float32)       # (what is outside the film's picture stays grey)
    oy, ox = max(int(round(i0 - y0)), 0), max(int(round(j0 - x0)), 0)
    hh, ww = min(y.shape[0], TH - oy), min(y.shape[1], TW - ox)
    full[oy:oy + hh, ox:ox + ww] = y[:hh, :ww]
    C.write(done, full, 8)
    n += 1
    if n % 30 == 0:
        print(f"{t:.2f} of {f1 / RATE:.2f}, {(time.time() - s1) / n:.1f}s a picture", flush=True)
print(f"DONE {n} pictures, {time.time() - s0:.0f}s", flush=True)
