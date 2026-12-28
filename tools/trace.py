"""
What is that? Follows the copies nearest to a place in the picture, sixty times a second.

    python tools/bl.py tools/trace.py -- group=riders@9.70:9.86@913,804[@n=3] [group2=...]
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
import bpy  # noqa: F401
import numpy as np

import lib as L

ALL = []
_i, _s = L.Copies.__init__, L.Copies.set


def init(self, *a, **k):
    _i(self, *a, **k)
    self.now = {}
    ALL.append(self)


def put(self, pos=None, rot=None, size=None, id=None, tone=None, glow=None):
    for k, v in dict(pos=pos, rot=rot, size=size, id=id).items():
        if v is not None:
            self.now[k] = np.array(v, float)
    _s(self, pos=pos, rot=rot, size=size, id=id, tone=tone, glow=glow)


L.Copies.__init__, L.Copies.set = init, put
import camera as CAM
import world as WD

L.reset()
w = WD.World()
for a in L.argv():
    if "=" not in a or not a.startswith("group"):
        continue
    q = a.split("=", 1)[1].split("@")
    G = [c for c in ALL if q[0] == "*" or c.ob.name == q[0] or c.ob.name.startswith(q[0])]        # (group=*@...: whichever they belong to)
    t0, t1 = map(float, q[1].split(":"))
    X, Y = map(float, q[2].split(","))
    n = int(q[3].split("=")[1]) if len(q) > 3 else 3
    print(f"== {q[0]} {q[1]} near {X:.0f},{Y:.0f}")
    for f in range(int(round(t0 * 60)), int(round(t1 * 60)) + 1):
        t = f / 60
        w.pose(t)
        e, l, fov = CAM.at(t)
        e, l = np.asarray(e, float), np.asarray(l, float)
        d = (l - e) / np.linalg.norm(l - e)
        r = np.cross(d, [0, 0, 1.0])
        r /= np.linalg.norm(r)
        u = np.cross(r, d)
        P, S, N, R = [], [], [], []
        for g in G:
            if "pos" not in g.now or g.ob.hide_render:
                continue
            p_ = g.now["pos"].reshape(-1, 3)
            m = len(p_)
            z_ = g.now.get("size")
            P.append(p_)
            S.append(np.abs(z_.reshape(-1, 3)).max(1) if z_ is not None and np.size(z_) == 3 * m else np.ones(m))
            q_ = g.now.get("rot")
            R.append(q_.reshape(-1, 4) if q_ is not None and np.size(q_) == 4 * m else np.tile([1.0, 0, 0, 0], (m, 1)))
            N += [f"{g.ob.name}#{i}" for i in range(m)]
        P, S, R = np.concatenate(P), np.concatenate(S), np.concatenate(R)
        z = (P - e) @ d
        k = 960 / math.tan(math.radians(fov) / 2)
        x, y = 960 + (P - e) @ r / np.maximum(z, 1e-3) * k, 540 - (P - e) @ u / np.maximum(z, 1e-3) * k
        dist = np.where((z > 0.3) & (S > 0.02), np.hypot(x - X, y - Y), 1e9)
        near = np.argsort(dist)[:n]
        print(f"{t:.3f}", " | ".join(f"{N[i]} ({x[i]:.0f},{y[i]:.0f}) p{np.round(P[i], 3).tolist()} q{np.round(R[i], 2).tolist()}" + (f" s{S[i]:.2f}" if abs(S[i] - 1) > 0.01 else "") for i in near))
