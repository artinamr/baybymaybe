"""A tape measure: girths of the rest body, square to the limb."""
import numpy as np
from common import *
g = P.rig()
T = vw.tris(BF)


def section(c, n, near=0.4):
    """Where the plane through c square to n cuts the skin, near c."""
    c, n = np.asarray(c, float), P.unit(n)
    d = (BV - c) @ n
    pts = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        x, y = d[T[:, i]], d[T[:, j]]
        k = (x * y) < 0
        t = (x[k] / (x[k] - y[k]))[:, None]
        pts.append(BV[T[k, i]] * (1 - t) + BV[T[k, j]] * t)
    p = np.concatenate(pts)
    return p[np.linalg.norm(p - c, axis=1) < near]


def girth(c, n, near=0.4):
    c, n = np.asarray(c, float), P.unit(n)
    a = P.unit(np.cross(n, [0.123, 0.94, 0.31]))
    b = np.cross(n, a)
    p = section(c, n, near) - c
    q = np.stack([p @ a, p @ b], 1)
    q = q[np.lexsort((q[:, 1], q[:, 0]))]
    def half(q):
        h = []
        for r in q:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (r[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (r[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(r)
        return h
    h = np.array(half(q)[:-1] + half(q[::-1])[:-1])
    return np.linalg.norm(h - np.roll(h, 1, 0), axis=1).sum()


if __name__ == "__main__":
    print("joints")
    for b in ("pelvis", "spine1", "spine2", "spine3", "spine4", "spine5", "neck1", "neck2", "neck3", "head", "clav_r", "scap_r", "arm1_r", "arm2_r", "fore1_r", "fore2_r", "hand_r", "f31_r", "leg1_r", "leg2_r", "shin1_r", "shin2_r", "foot_r", "toe_r"):
        print(f"{b:8s}", np.round(g.H(b), 3), np.round(g.tail[g.i[b]], 3))
    print("trunk girths by height")
    for z in np.arange(0.76, 1.44, 0.04):
        G = girth((0, -0.0, z), (0, 0, 1), 0.17 if z > 1.2 else 0.3)
        k = (np.abs(BV[:, 2] - z) < 0.012) & (np.abs(BV[:, 0]) < (0.2 if z > 1.1 else 0.3))
        print(round(float(z), 2), "girth", round(float(G), 3), "x", np.round([BV[k, 0].min(), BV[k, 0].max()], 3), "y", np.round([BV[k, 1].min(), BV[k, 1].max()], 3))
    a, e, w = g.H("arm1_r"), g.H("fore1_r"), g.H("hand_r")
    print("upper arm", [(t, round(float(girth(a + (e - a) * t, e - a, 0.10)), 3)) for t in (0.15, 0.3, 0.5, 0.7, 0.9, 1.0)])
    print("forearm", [(t, round(float(girth(e + (w - e) * t, w - e, 0.09)), 3)) for t in (0.05, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 0.95)])
    h, k, f = g.H("leg1_r"), g.H("shin1_r"), g.H("foot_r")
    print("thigh", [(t, np.round(h + (k - h) * t, 3).tolist(), round(float(girth(h + (k - h) * t, k - h, 0.13)), 3)) for t in (0.2, 0.3, 0.45, 0.6, 0.8, 1.0)])
    print("shin", [(t, np.round(k + (f - k) * t, 3).tolist(), round(float(girth(k + (f - k) * t, f - k, 0.10)), 3)) for t in (0.1, 0.3, 0.5, 0.8, 1.0)])
    print("neck", [(z, round(float(girth((0, g.H("neck2")[1], z), (0, 0.25, 1), 0.11)), 3)) for z in (1.36, 1.39, 1.42, 1.45, 1.48)])
    print("crotch z:", BV[(np.abs(BV[:, 0]) < 0.004) & (BV[:, 2] < 1.0)][:, 2].min(), "top", BV[:, 2].max())
