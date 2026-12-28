import json, os, sys
import numpy as np
sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
if os.environ.get("NEW"):
    # the version being made (publish.py takes it to the film), or a copy somewhere else to try things in
    sys.path.insert(0, os.environ["NEW"] if "/" in os.environ["NEW"] else "C:/Nerodyn/story-film/person/next")
import person as P
import view as vw
if hasattr(P, "starts"):
    import wheel_start
WORK = os.environ.get("WORKDIR", "C:/Nerodyn/story-film/person/work/")
_b = np.load(WORK + "body.npz")
BV, BF, BW = _b["v"], _b["f"], _b["w"]


def top(w, k=6):
    i = np.argsort(-w, 1)[:, :k]
    a = np.take_along_axis(w, i, 1)
    return i, a / a.sum(1, keepdims=True)


BI, BT = top(BW)


def skin(pose, v=None, idx=None, wt=None):
    D = P.dual(*P.globals_of(pose))
    return P.carry(P.blend(D, BI if idx is None else idx, BT if wt is None else wt), BV if v is None else v)


def bar(c, d, half=0.085, r=0.019, n=28):
    """A turned grip: a cylinder with rounded ends."""
    d = P.unit(d)
    u = P.unit(np.cross(d, [0.3, 1, 0.2]))
    w = np.cross(d, u)
    prof = [(-half, 0.001), (-half, r * 0.7), (-half + 0.006, r), (half - 0.006, r), (half, r * 0.7), (half, 0.001)]
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.concatenate([c + d * h + q * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) for h, q in prof])
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]
    return V, np.array(F)
