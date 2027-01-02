"""
Do the storm's tiles cut through each other where one would see it? Counts the
pairs of flying tiles near the lens that really overlap (as boxes) at a number
of moments, and how deep.

    python tools/stormcuts.py [from=87.9] [to=90.4] [step=0.1] [far=9] [room=<jostle.npz>]

(Needs C:/Nerodyn/story-film/out/storm_in.npz: python tools/bl.py tools/stormdump.py -- <that file>)
"""
import math
import os
import sys
from unittest.mock import MagicMock

for m in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules.setdefault(m, MagicMock())
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))

import numpy as np

import camera as CAM
import storm as ST
import tile as TL

A = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
T0, T1, DT, FAR = float(A.get("from", 87.9)), float(A.get("to", 90.4)), float(A.get("step", 0.1)), float(A.get("far", 9))
HALF = np.array([TL.W, TL.D, TL.H]) / 2


def depth(pa, Ra, pb, Rb):
    """How far each pair of boxes is inside one another (the least way out), 0 if they stand clear."""
    d = pb - pa
    ax = [Ra[:, i] for i in range(3)] + [Rb[:, i] for i in range(3)]
    for i in range(3):
        for j in range(3):
            c = np.cross(Ra[:, i], Rb[:, j])
            ax.append(c)
    best = np.full(len(d), 9.0)
    for c in ax:
        l = np.linalg.norm(c, axis=1)
        ok = l > 1e-3
        u = c / np.maximum(l, 1e-3)[:, None]
        ra = sum(HALF[i] * np.abs((Ra[:, i] * u).sum(1)) for i in range(3))
        rb = sum(HALF[i] * np.abs((Rb[:, i] * u).sum(1)) for i in range(3))
        pen = ra + rb - np.abs((d * u).sum(1))
        best = np.where(ok, np.minimum(best, pen), best)
    return np.maximum(best, 0)


def main():
    z = np.load(A.get("in", "C:/Nerodyn/story-film/out/storm_in.npz"))
    import timeline as TM

    s = ST.Storm(z["p0"], z["q0"], z["id"], z["tone"])
    if "room" in A:                        # (the elbow room of another file than the film's own)
        J = dict(np.load(A["room"]).items())
        s.room = dict(ids=J["ids"], off=J["off"], t0=float(J["t0"]), fps=float(J["fps"]))
    tot = np.zeros(4)
    print("   t   near  cut  deep(>3cm)  worst cm   | nearest tile m")
    for t in np.arange(T0, T1 + 1e-6, DT):
        eye, look, fov = CAM.at(t)
        p, q = s.at(t)
        d = p - eye
        k = np.linalg.norm(d, axis=1)
        f = look - eye
        f = f / np.linalg.norm(f)
        inview = (d @ f) > k * math.cos(math.radians(fov * 0.62))
        m = np.flatnonzero((k < FAR) & inview & (t > s.a) & (t < s.b - 0.05))
        if len(m) < 2:
            print(f"{t:6.2f} {len(m):5d}")
            continue
        P, R = p[m], ST.axes(q[m])
        i, j = ST.near(P, 0.88)
        g = depth(P[i], R[i], P[j], R[j])
        c = g > 0.004
        tot += [len(m), c.sum(), (g > 0.03).sum(), 0]
        print(f"{t:6.2f} {len(m):5d} {c.sum():5d} {(g > 0.03).sum():5d}   {100 * g.max() if len(g) else 0:6.1f}      | {k[m].min():.2f}")
    print("all", tot[:3].astype(int))


if __name__ == "__main__":
    main()
