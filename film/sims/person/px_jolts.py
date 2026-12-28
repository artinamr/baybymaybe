"""
What jumps, as the film shows it: every point of the figure in the film's own picture (1920 wide), sixty a second. For
each part the change of speed from one picture to the next (px); a moment stands out when it is well above the moments
round it. px_jolts.py t0 t1 [rate 60] [save=out.npz]
"""
import sys
import math
import numpy as np
from common import *

C = np.load("C:/Nerodyn/story-film/person/work/cam.npz")
a = [x for x in sys.argv[1:] if "=" not in x]
o = dict(x.split("=") for x in sys.argv[1:] if "=" in x)
t0, t1, rate = float(a[0]), float(a[1]), float(a[2]) if len(a) > 2 else 60.0
folds = P.Folds()
fg = P.figure()
V = fg["cloth"]["V"]
g = P.rig()


def cam(t):
    """The camera between its 30ths, smoothly."""
    x = (t - C["t"][0]) * 30
    i = min(max(int(np.floor(x)), 1), len(C["t"]) - 3)
    u = x - i
    p = C["c"]
    return p[i] + 0.5 * u * (p[i + 1] - p[i - 1] + u * (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2] + u * (3 * (p[i] - p[i + 1]) + p[i + 2] - p[i - 1])))


def shown(t):
    c = cam(t)
    e, l = c[:3], c[3:6]
    F = P.unit(l - e); r = P.unit(np.cross(F, [0, 0, 1.0])); u = np.cross(r, F)
    k = 960 / math.tan(math.radians(c[6]) / 2)
    s = P.shapes(P.act(t), folds)
    out = {}
    for n in ("cloth", "hands", "head", "boots"):
        q = s[n][::3] - e
        z = np.maximum(q @ F, 0.2)
        out[n] = np.stack([960 + q @ r / z * k, 540 - q @ u / z * k], 1)
    return out


leg = V[::3, 2] < 1.02 if V[:, 2].min() > -0.5 else None
top = V[:, 2].max()
leg = V[::3, 2] < top - 0.55
T = np.arange(t0, t1 + 1e-9, 1 / rate)
A, B = None, None
rows = []
for t in T:
    x = shown(float(t))
    if A is not None:
        r = [t - 1 / rate]
        for n in ("cloth", "hands", "head", "boots"):
            v = np.linalg.norm(x[n] - 2 * B[n] + A[n], axis=1)
            seen = (B[n][:, 0] > 0) & (B[n][:, 0] < 1920) & (B[n][:, 1] > 0) & (B[n][:, 1] < 1080)
            for m in ((~leg, leg) if n == "cloth" else (np.ones(len(v), bool),)):
                q = v[m & seen]
                r += [float(np.quantile(q, 0.98)), float(q.max())] if len(q) > 20 else [0.0, 0.0]
        rows.append(r)
    A, B = B, x
R = np.array(rows)
if "save" in o:
    np.savez(o["save"], r=R)
names = ("shirt", "trousers", "hands", "head", "boots")
print("change of speed from one picture to the next, px (98 % of the part, most): middle and largest; moments that stand out from those round them")
for i, n in enumerate(names):
    for j, w in ((0, "98%"), (1, "most")):
        y = R[:, 1 + 2 * i + j]
        k = np.ones(9)
        around = np.array([np.median(np.r_[y[max(p - 8, 0):max(p - 1, 0)], y[p + 2:p + 9]]) if len(y) > 12 else 0 for p in range(len(y))])
        over = y - around
        s = np.argsort(-over)
        pick = []
        for p in s:
            if over[p] < max(0.6, 0.9 * around[p]) or len(pick) == 6:
                break
            if all(abs(p - z) > 3 for z in pick):
                pick.append(p)
        print("%-9s %-4s middle %5.2f most %6.2f at %.3f | " % (n, w, np.median(y), y.max(), R[y.argmax(), 0]) + ", ".join("%.3f: %.1f (round it %.1f)" % (R[p, 0], y[p], around[p]) for p in pick))
