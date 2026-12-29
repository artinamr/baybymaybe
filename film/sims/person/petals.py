"""Do the petals (film/data/breeze.npz) go through the person? First the way they really take beside the one sims/breeze.py has for them (its table, or what stands for it), then every petal that
comes nearer than 6 cm to any part of them: hips, hands, head, clothes, boots as they are in that sixtieth. Minus = inside. petals.py  (uses the person.py in NEW, else the film's own)"""
import os
import re
import sys
import time
sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
if os.environ.get("NEW"):
    sys.path.insert(0, os.environ["NEW"])
import numpy as np
import person as P
print("person from", P.__file__)
s = open("C:/Nerodyn/wt/farm/film/sims/breeze.py", encoding="utf8").read()
m = [re.search(r"%s = np\.array\(\[([^\]]+)\]\)" % k, s) for k in ("path_t", "path_y")]
if all(m):
    pt, py = (np.array([float(v) for v in q[1].split(",")]) for q in m)
    print("t      table y   the person's hips (x, y)   ahead by")
    for t in (151.0, 151.5, 152.0, 152.5, 153.0, 154.0, 155.0, 156.0, 157.0, 158.0, 159.0, 160.0):
        x = P.joint(P.act(t), "pelvis")
        y = float(np.interp(t, pt, py))
        print("%.1f  %6.2f      %5.2f %6.2f      %5.2f m" % (t, y, x[0], x[1], y - x[1]))
else:
    print("no table path_t / path_y in sims/breeze.py any more (good, if it reads P.act)")
z = np.load("C:/Nerodyn/wt/farm/film/data/breeze.npz")
B, t0, fps = z["P"], float(z["t0"]), float(z["fps"])
F, fg = P.Folds(), P.figure()
hits, looked, began = [], 0, time.time()
for i in range(B.shape[0]):
    t = t0 + i / fps
    if t > 160.0:
        break
    p = P.act(t)
    h = P.joint(p, "pelvis")
    q = B[i]
    near = np.nonzero((np.hypot(q[:, 0] - h[0], q[:, 1] - h[1]) < 0.75) & (q[:, 2] < h[2] + 1.0))[0]
    if not len(near):
        continue
    looked += 1
    X = P.shapes(p, F)
    for part in ("cloth", "boots", "hands", "head"):
        V, f = X[part], fg[part]["F"]
        for j in near:
            d = V - q[j]
            r = np.sqrt((d * d).sum(1))
            k = int(r.argmin())
            if r[k] < 0.12:
                # which side: the normal of the faces round the nearest point
                fs = f[(f == k).any(1)]
                n = np.cross(V[fs[:, 2]] - V[fs[:, 0]], V[fs[:, 3 if f.shape[1] > 3 else 1]] - V[fs[:, 1]]).sum(0)
                e = float((q[j] - V[k]) @ n) / (np.linalg.norm(n) + 1e-12)
                hits.append((r[k] if e >= 0 else -r[k], t, part, int(j)))
print(looked, "sixtieths with a petal near them,", round(time.time() - began), "s")
inside = [h for h in hits if h[0] < 0 and h[0] > -0.10]
print("frames with one inside:", len({h[1] for h in inside}), " petals:", sorted({h[3] for h in inside}))
best = {}
for h in hits:
    k = (h[3], h[2])
    if k not in best or h[0] < best[k][0]:
        best[k] = h
print("the nearest each of them comes (m from the nearest point, moment, part, petal):")
for h in sorted(best.values())[:20]:
    print("  %.3f  %.2f  %s  %d" % h)
