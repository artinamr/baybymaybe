"""
WHAT THE LIGHT IN THE AIR IS WORKED OUT FROM, for any moments, without drawing: camera, lamps, louvres, sun.

    python tools/bl.py film/shot.py -- tool=airdump out=<dir> times=-3.1,4,8.4        (or frames=5150:5340:3, sixtieths)

One .pkl for each; tools/aircheck.py works the air out of them in whatever way is to be compared.
"""
import os
import pickle
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "film"))
import bpy
import numpy as np

import camera as CAM
import comp as C
import lib as L
import look
import world as WD

A = dict(a.split("=", 1) for a in L.argv() if "=" in a)
OUT = os.path.abspath(A["out"])
os.makedirs(OUT, exist_ok=True)
if "times" in A:
    T = [float(x) for x in A["times"].split(",")]
else:
    a, b, s = (int(x) for x in A["frames"].split(":"))
    T = [k / 60 for k in range(a, b, s)]
L.reset()
w = WD.World()
for t in T:
    w.pose(t)
    e, l, f = CAM.at(t)
    cam = L.camera(tuple(e), tuple(l), f)
    bpy.context.view_layer.update()
    suns = [u for u in (w.sun if isinstance(w.sun, (list, tuple)) else [w.sun]) if u]
    d = dict(t=t, cam=C.Cam(cam, 2880, 1620), lamps=look.lamps_of(w.hall), air=w.air, grade=w.grade, k=w.evening.k,
             suns=[{q: v for q, v in u.items() if q != "gate"} for u in suns],
             gates=[{n: c.cell_contents for n, c in zip(u["gate"].__code__.co_freevars, u["gate"].__closure__ or ()) if isinstance(c.cell_contents, (int, float, np.ndarray, np.generic))} for u in suns],
             names=[u["gate"].__qualname__ for u in suns])
    pickle.dump(d, open(os.path.join(OUT, f"{int(round(t * 1000)):06d}".replace("-", "n") + ".pkl"), "wb"))
    print("AIR", t, len(d["lamps"]), d["names"], flush=True)
