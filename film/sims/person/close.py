"""
Close looks at full size, in the film's own light, camera and grade:

    bl.py close.py -- out=DIR w=1920 spp=64 parts=hall,board,person shots=148.4@hands,148.4@seat,150@all [door=1]

A shot is a moment and what to look at: handl, handr, hands, seat, back, head, all, or x0:y0:x1:y1 of the picture (0..1).
Only that part of the picture is rendered, at the film's own size.
"""
import ctypes
import os
import sys
import time

sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
if os.environ.get("OLDP") is None:
    sys.path.insert(0, os.environ.get("NEWP", "C:/Nerodyn/story-film/person/next"))
import person as P
if os.environ.get("OLDP") is None:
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
OUT, W, SPP = A["out"], int(A.get("w", 1920)), int(A.get("spp", 64))
H = W * 9 // 16
os.makedirs(OUT, exist_ok=True)
print("person from", P.__file__, flush=True)
s0 = time.time()
L.reset()
w = WD.World(tuple(A.get("parts", "hall,board,person").split(",")))
sys.path.append("C:/Nerodyn/story-film/person/dev")
if "mat" in A:
    import mats_try
    mats_try.apply(w.person, A["mat"])
sc = L.cycles((W, H), SPP, threshold=float(A.get("thr", 0.03)), device="CPU")
look.passes()
st = sc.render.image_settings
st.media_type = "MULTI_LAYER_IMAGE"
st.file_format = "OPEN_EXR_MULTILAYER"
st.color_depth = "16"
st.exr_codec = "DWAA"
print(f"BUILT {time.time() - s0:.1f}s", flush=True)
JOINTS = {
    "handl": (["hand_l", "f11_l", "f13_l", "f23_l", "f33_l", "f53_l"], 0.07), "handr": (["hand_r", "f11_r", "f13_r", "f23_r", "f33_r", "f53_r"], 0.07),
    "hands": (["hand_l", "f13_l", "f33_l", "f53_l", "hand_r", "f13_r", "f33_r", "f53_r"], 0.08),
    "seat": (["leg1_l", "leg1_r", "shin1_l", "shin1_r"], 0.17), "back": (["neck1", "arm1_l", "arm1_r", "leg1_l", "leg1_r"], 0.13), "head": (["head", "neck1", "arm1_l", "arm1_r"], 0.20),
    "shins": (["shin1_l", "shin1_r", "foot_l", "foot_r", "toe_l", "toe_r"], 0.16),
    "all": (["head", "hand_l", "hand_r", "foot_l", "foot_r", "f33_l", "f33_r"], 0.24),
}


def region(cam, p, what):
    if ":" in what:
        return [float(x) for x in what.split(":")]
    names, pad = JOINTS[what]
    q = []
    for n in names:
        x = P.joint(p, n, True) if n in ("head", "f13_l", "f13_r", "f23_l", "f23_r", "f33_l", "f33_r", "f53_l", "f53_r") else P.joint(p, n)
        for d in ((pad, 0), (-pad, 0), (0, pad), (0, -pad)):
            v = world_to_camera_view(sc, cam, Vector((x[0] + d[0], x[1], x[2] + d[1])))
            q.append((v.x, 1 - v.y))
    q = np.array(q)
    a, b = np.clip(q.min(0), 0, 1), np.clip(q.max(0), 0, 1)
    return [a[0], a[1], b[0], b[1]]


class Raw:
    """Clothes just as they were simulated, for one moment (raw=file: x, t)."""
    takes = {}

    def __init__(self, f):
        z = np.load(f)
        q, p = P.figure()["cloth"], P.act(float(z["t"]))
        self.u = P.uncarry(P.blend(P.dual(*P.globals_of(p)), q["I"], q["W"]), z["x"].astype(float) + p.root)

    def at(self, tags, v):
        return self.u


class Take(Raw):
    """A take as it was simulated (take=file without its ending), whatever the moment."""

    def __init__(self, f, t):
        X, T = np.load(f + ".npy", mmap_mode="r"), np.load(f + "_t.npy")
        k = int(np.argmin(np.abs(T - t)))
        q, p = P.figure()["cloth"], P.act(t)
        self.u = P.uncarry(P.blend(P.dual(*P.globals_of(p)), q["I"], q["W"]), X[k].astype(float) + p.root)


RAWS = A["raw"].split(",") if "raw" in A else [None]
MATS = A["mats"].split(",") if "mats" in A else [None]          # (several surfaces one after the other, each picture named after its own)
for s, raw, mat in [(s, r, m) for m in MATS for r in RAWS for s in A["shots"].split(",")]:
    if mat:
        import mats_try
        mats_try.apply(w.person, mat)
    if raw:
        w.person.folds = Raw(raw)
    ts, what = s.split("@")
    t = float(ts)
    if "take" in A:
        w.person.folds = Take(A["take"], t)
    a = time.time()
    w.pose(t)
    if t < 0 and "door" in A:
        import door
        door.light(w, t, float(A["door"]))
    e, l, f = CAM.at(t)
    if "cam" in A:
        c = [float(x) for x in A["cam"].split(":")]
        e, l, f = c[:3], c[3:6], c[6]
    cam = L.camera(tuple(e), tuple(l), f)
    bpy.context.view_layer.update()
    x0, y0, x1, y1 = region(cam, P.act(t), what)
    if (x1 - x0) * W < 12 or (y1 - y0) * H < 12:
        print(f"{ts}@{what}: not in the picture", flush=True)
        continue
    r = sc.render
    r.use_border, r.use_crop_to_border = True, False
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0, x1, 1 - y1, 1 - y0
    name = (os.path.basename(os.path.dirname(raw)) + "-" if raw else "") + f"{ts.replace('.', '_').replace('-', 'n')}-{what.replace(':', '_')}" + (f"-{mat.replace(':', '_')}" if mat else "")
    exr = os.path.join(OUT, name + ".exr")
    r.filepath = exr
    bpy.ops.render.render(write_still=True)
    img = C.read(exr)
    key = next(k for k in img if k.lower() == "combined")
    dk = next(k for k in img if k.lower() in ("depth", "z"))
    rgb, z = img[key][..., :3], img[dk][..., 0]
    os.remove(exr)
    cm = C.Cam(cam, rgb.shape[1], rgb.shape[0])
    z = np.where(z <= 0, 60.0, z)
    x = C.air(rgb, z, cm, look.lamps_of(w.hall), w.sun, seed=t, low=max(2, W // 240), **w.air)
    x = C.halation(x, at=2.4 + 2.6 * w.grade.get("clean", 0.0))
    y = C.film(x, **w.grade)
    i0, j0, i1, j1 = int(y0 * H) + 2, int(x0 * W) + 2, int(y1 * H) - 2, int(x1 * W) - 2
    C.write(os.path.join(OUT, name + ".png"), y[i0:i1, j0:j1], 8)
    print(f"{name}: {j1 - j0}x{i1 - i0} at {j0},{i0} of {W}x{H}, {time.time() - a:.0f}s", flush=True)
print(f"DONE {time.time() - s0:.0f}s", flush=True)
