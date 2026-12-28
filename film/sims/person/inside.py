"""
Where the film's camera looks into the empty clothes: cloth seen from its inside (it is black in there), in pixels of the 1920 picture.
inside.py t0 t1 step [least 3] [x4: four times as close]
"""
import sys
import numpy as np
from common import *
import view as vw
C = np.load("C:/Nerodyn/story-film/person/work/cam.npz")
t0, t1, st = (float(v) for v in sys.argv[1:4])
least = int(sys.argv[4]) if len(sys.argv) > 4 else 3
near = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
fg, fo = P.figure(), P.Folds()
names = list(fg)
T, part, n, off = [], [], 0, {}
for k in names:
    f = vw.tris(fg[k]["F"])
    T.append(f + n); part.append(np.full(len(f), names.index(k))); off[k] = n; n += len(fg[k]["V"])
T, part = np.ascontiguousarray(np.concatenate(T).astype(np.int32)), np.concatenate(part)
z = np.load("C:/Nerodyn/story-film/person/work/final/garb.npz")
where = {}
rest = fg["cloth"]["V"]
def cam(t):
    x = (t - C["t"][0]) * 30
    i = min(max(int(np.floor(x)), 0), len(C["t"]) - 2)
    u = min(max(x - i, 0), 1)
    return C["c"][i] * (1 - u) + C["c"][i + 1] * u
tot = 0
for t in np.arange(t0, t1 + 1e-9, st):
    c = cam(float(t))
    X = P.shapes(P.act(float(t)), fo)
    X = np.concatenate([X[k] for k in names])
    e, at, fov = c[:3], c[3:6], c[6]
    if near != 1.0:
        # (the same way of looking, only closer)
        at = X[off["belt"]:off["belt"] + 200].mean(0) + np.array([0, 0, 0.1]); fov = np.degrees(np.arctan(1.25 / np.linalg.norm(at - e))) * 2
    q = vw.Cam(e, at, fov, (1080, 1080) if near != 1.0 else (1920, 1080))
    p, iz, tid, b0, b1 = vw.cast(q, X, T)
    ok = np.where(tid >= 0)[0]
    if len(ok) < 40:
        continue
    m = part[tid[ok]] == names.index("cloth")
    a = T[tid[ok[m]]]
    nn = np.cross(X[a[:, 1]] - X[a[:, 0]], X[a[:, 2]] - X[a[:, 0]])
    bk = ((q.eye - X[a].mean(1)) * nn).sum(1) < 0
    if bk.sum() >= least:
        r = rest[a[bk] - off["cloth"]].mean(1)
        h = np.where(np.abs(r[:, 0]) > 0.24, "sleeve", np.where(r[:, 2] > 1.12, "chest", np.where(r[:, 2] > 0.99, "waist", np.where(r[:, 2] < 0.3, "hem", "leg"))))
        u, k = np.unique(h, return_counts=True)
        w = ok[m][bk]
        tot += 1
        print("%7.2f  %5d of %6d px  %s  round %d,%d" % (t, bk.sum(), len(ok), "  ".join("%s %d" % (a_, b_) for a_, b_ in zip(u, k)), np.median(w % q.W), np.median(w // q.W)), flush=True)
print(tot, "moments")
