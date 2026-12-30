"""
The desk lamp's light on its table: how strongly must the table be told to ask for it? (evening.py, "pull"; a trial of 30 December, goes again when it has answered)
    shot.py -- tool=desktest out=... deal=0/3
"""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
import bpy
import numpy as np

import camera as CAM
import comp as C
import evening as EV
import lib as L
import look
import world as WD

A = dict(a.split("=", 1) for a in L.argv() if "=" in a)
OUT = os.path.abspath(A["out"])
os.makedirs(OUT, exist_ok=True)
i, n = map(int, A.get("deal", "0/1").split("/"))
# own: as the film is; p5: so many kilowatts pull, for what stands on the table; q5: and for the person; ref: slowly, nothing cut off (pown, pref: the person in the picture too)
JOBS = ([(148.2, v) for v in ("own", "p3", "p10", "p30", "p100", "ref", "pown", "q3", "q10", "q30", "pref")],
        [(t, v) for t in (149.7, 145.7) for v in ("own", "p10", "p30", "ref", "pown", "q10", "q30", "pref")],
        [(t, v) for t in (149.99, 150.02, 150.035, 150.05, 150.065, 150.08, 150.095, 150.12) for v in ("pown", "q10")])[i % 3]
t0 = time.time()
L.reset()
w = WD.World()
sc = L.cycles((2880, 1620), 14, denoise=True, threshold=0.03)
look.passes()
st = sc.render.image_settings
st.media_type, st.file_format, st.color_depth, st.exr_codec = "MULTI_LAYER_IMAGE", "OPEN_EXR_MULTILAYER", "16", "DWAA"


def say(s):
    print(s, flush=True)
    open(os.path.join(OUT, f"log{i}.txt"), "a").write(s + "\n")


def frame(t, person):
    """The part of the picture the table's top stands in, with a hand's breadth round it (and the person)."""
    e, l, f = CAM.at(t)
    d = (l - e) / np.linalg.norm(l - e)
    r = np.cross(d, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    a = np.linspace(0, 2 * math.pi, 48)
    P = np.stack([EV.TX + 0.47 * np.cos(a), EV.TY + 0.47 * np.sin(a), np.full(48, EV.FLOOR + 0.74)], 1)
    P = np.r_[P, [(EV.LX, EV.LY, EV.FLOOR + 1.10)]]
    if person:
        dg = bpy.context.evaluated_depsgraph_get()
        for o in w.person.c.all_objects:
            if o.type == "MESH" and not o.hide_render:
                m = np.array(o.evaluated_get(dg).matrix_world)
                q = np.array([list(c) for c in o.evaluated_get(dg).bound_box])
                P = np.r_[P, q @ m[:3, :3].T + m[:3, 3]]
    c = P - e
    z = c @ d
    k = math.tan(math.radians(f) / 2)
    x, y = 0.5 * (1 + c @ r / z / k), 0.5 - 0.5 * 16 / 9 * (c @ np.cross(r, d)) / z / k
    return max(0, x.min()), max(0, y.min()), min(1, x.max()), min(1, y.max())


EV_ = w.evening
seen = [o for o in w.person.c.all_objects if o.type == "MESH"]
say(f"BUILT {time.time() - t0:.0f}s; on the table: {[o.name for o in EV_.on_table.objects][:20]}; person: {len(seen)} objects {[o.name for o in seen][:12]}")
cy, r = sc.cycles, sc.render
last = None
for t, v in JOBS:
    a = time.time()
    if t != last:
        w.pose(t)
        e, l, f = CAM.at(t)
        L.camera(tuple(e), tuple(l), f)
        bpy.context.view_layer.update()
        last = t
    person = v in ("pown", "pref") or v[0] == "q"
    for o in seen:
        if (o.name in EV_.on_table.objects) != (v[0] == "q"):
            (EV_.on_table.objects.link if v[0] == "q" else EV_.on_table.objects.unlink)(o)
    k = float(v[1:]) * EV_.lampl.data.energy / 24.0 if v[0] in "pq" and v[1:].isdigit() else 0.0       # (it goes out with the lamp)
    EV_.pull.data.energy, EV_.pull.hide_render = 1000.0 * k, not k
    ref = v in ("ref", "pref")
    x = 1440 if ref else 2880
    r.resolution_x, r.resolution_y = x, x * 9 // 16
    b = frame(t, person)
    if b[2] - b[0] < 0.01 or b[3] - b[1] < 0.01:
        say(f"NOT IN THE PICTURE {t} {b}")
        continue
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = b[0], b[2], 1 - b[3], 1 - b[1]
    cy.sample_clamp_direct = 0.0 if ref else 12.0 - 7.0 * w.grade.get("clean", 0.0)       # (as shot.py has it)
    cy.sample_clamp_indirect = 0.0 if ref else 6.0
    cy.samples, cy.adaptive_threshold = ((400, 0.003) if v == "ref" else (160, 0.004)) if ref else (14, 0.03)
    name = f"{int(round(t * 1000)):06d}_{v}"
    r.filepath = os.path.join(OUT, name + ".exr")
    bpy.ops.render.render(write_still=True)
    img = C.read(r.filepath)
    os.remove(r.filepath)
    y = img[next(q for q in img if q.lower() == "combined")][..., :3]
    np.save(os.path.join(OUT, name + ".npy"), np.asarray(y, np.float16))
    np.savetxt(os.path.join(OUT, name + ".txt"), np.array(b))
    C.write(os.path.join(OUT, name + ".jpg"), C.film(np.asarray(y, np.float32), **w.grade), quality=95)
    say(f"FRAME {name} {y.shape} {time.time() - a:.1f}s")
say(f"DONE in {time.time() - t0:.0f}s")
