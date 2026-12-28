"""
What shows that never should, as the film's camera sees it: skin of the forearm above the cuff, neck below the collar,
boots far up inside the trousers, shirt that is tucked in, cloth from its inside. In pixels of the 1920 picture.
through.py t0 t1 step [least 8]
"""
import sys
import time
import numpy as np
from common import *
import view as vw

C = np.load("C:/Nerodyn/story-film/person/work/cam.npz")
t0, t1, st = (float(v) for v in sys.argv[1:4])
least = int(sys.argv[4]) if len(sys.argv) > 4 else 8
fg, fo = P.figure(), P.Folds()
g = P.rig()
names = [n for n in fg]
off, T, part, n = {}, [], [], 0
for k in names:
    f = vw.tris(fg[k]["F"])
    off[k] = n
    T.append(f + n)
    part.append(np.full(len(f), names.index(k)))
    n += len(fg[k]["V"])
T = np.ascontiguousarray(np.concatenate(T).astype(np.int32))
part = np.concatenate(part)
bad = np.zeros(n, np.uint8)
kinds = ["", "forearm in the sleeve", "neck in the collar", "boot in the trousers", "shirt tucked in"]


def mark(k, m, what):
    bad[off[k]:off[k] + len(m)][m] = what


V = fg["hands"]["V"]
cu = fg["cuffs"]["V"]
for s in "rl":
    e, w = g.H("fore1_" + s), g.H("hand_" + s)
    d = w - e
    along = lambda x: (x - e) @ d / (d @ d)
    side = (V[:, 0] > 0) == (e[0] > 0)
    cs = along(cu[(cu[:, 0] > 0) == (e[0] > 0)])
    mark("hands", side & (along(V) < (cs.min() + cs.max()) / 2), 1)
    print(s, "cuff from %.2f to %.2f of the forearm" % (cs.min(), cs.max()))
co = fg["collar"]["V"]
mark("head", fg["head"]["V"][:, 2] < co[:, 2].min() + 0.004, 2)
c, H = fg["cloth"]["V"], fg["cloth"]["H"]
hem = c[(H < 0.002) & (c[:, 2] < 0.3), 2]
print("hem at %.3f to %.3f" % (hem.min(), hem.max()), "boots to %.3f" % fg["boots"]["V"][:, 2].max(), "collar from %.3f" % co[:, 2].min())
mark("boots", fg["boots"]["V"][:, 2] > hem.max() + 0.07, 3)
belt = fg["belt"]["V"][:, 2]
z = np.load("C:/Nerodyn/story-film/person/work/final/garb.npz")
shirt = np.zeros(len(c), bool)
for nm in ("SF", "SB", "AR", "AL"):
    shirt[np.unique(z["I_" + nm])] = True
mark("cloth", shirt & (c[:, 2] < belt.min() - 0.004), 4)
print("points that should stay hidden:", [int((bad == i).sum()) for i in range(1, 5)])


def cam(t):
    x = (t - C["t"][0]) * 30
    i = min(max(int(np.floor(x)), 1), len(C["t"]) - 3)
    u = x - i
    p = C["c"]
    return p[i] + 0.5 * u * (p[i + 1] - p[i - 1] + u * (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2] + u * (3 * (p[i] - p[i + 1]) + p[i + 2] - p[i - 1])))


s0 = time.time()
found = 0
for t in np.arange(t0, t1 + 1e-9, st):
    c = cam(float(t))
    q = vw.Cam(c[:3], c[3:6], c[6], (1920, 1080))
    x = P.shapes(P.act(float(t)), fo)
    X = np.concatenate([x[k] for k in names])
    p, iz, tid, b0, b1 = vw.cast(q, X, T)
    ok = np.where(tid >= 0)[0]
    if len(ok) < 40:
        continue
    tr = T[tid[ok]]
    b = bad[tr].min(1)                      # (all three corners)
    cnt = np.bincount(b, minlength=5)[1:]
    # cloth from its inside
    m = part[tid[ok]] == names.index("cloth")
    a = tr[m]
    nn = np.cross(X[a[:, 1]] - X[a[:, 0]], X[a[:, 2]] - X[a[:, 0]])
    mid = X[a].mean(1)
    back = int((((q.eye - mid) * nn).sum(1) < 0).sum())
    if cnt.max() >= least:
        found += 1
        k = int(cnt.argmax())
        w = ok[b == k + 1]
        print("%.3f  %6d px of the figure | " % (t, len(ok)) + ", ".join("%s %d" % (kinds[i + 1], cnt[i]) for i in range(4) if cnt[i]) + " | round %d,%d | cloth from inside %d" % (np.median(w % 1920), np.median(w // 1920), back), flush=True)
print(f"{found} moments of {len(np.arange(t0, t1 + 1e-9, st))}, {time.time() - s0:.0f} s")
