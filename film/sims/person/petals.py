"""Do the petals (film/data/breeze.npz) go through the person? The way that sims/breeze.py takes for them against their real one, and the petals nearest to the legs."""
import os
import sys
sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
sys.path.insert(0, os.environ.get("NEW", "C:/Nerodyn/story-film/person/lab"))
import numpy as np
import person as P
pt = np.array([150.0, 151.5, 153.0, 155.0, 157.0, 158.5, 160.0, 161.0])
py = np.array([-2.3, -2.2, -0.6, 2.2, 5.4, 8.2, 11.6, 13.4])
print("t      table (x, y)   the person's hips (x, y)   off by")
for t in (151.0, 151.5, 152.0, 152.5, 153.0, 154.0, 155.0, 156.0, 157.0, 158.0, 159.0, 160.0):
    x = P.joint(P.act(t), "pelvis")
    y = float(np.interp(t, pt, py))
    print("%.1f   0.02 %6.2f      %5.2f %6.2f      %5.2f m" % (t, y, x[0], x[1], np.hypot(x[0] - 0.02, x[1] - y)))
z = np.load("C:/Nerodyn/wt/farm/film/data/breeze.npz")
B, t0, fps = z["P"], float(z["t0"]), float(z["fps"])
SEG = [("leg1", "leg2", 0.10), ("shin1", "shin2", 0.085), ("foot", "toe", 0.06)]
hits = []
for i in range(0, B.shape[0]):
    t = t0 + i / fps
    if t > 160:
        break
    p = P.act(t)
    q = B[i]
    if np.hypot(q[:, 0] - 0.05, q[:, 1] - float(np.interp(t, pt, py))).min() > 2.5:
        continue
    for s in "lr":
        for a, b, r in SEG:
            u, v = np.array(P.joint(p, f"{a}_{s}")), np.array(P.joint(p, f"{b}_{s}", True))
            k = np.clip(((q - u) @ (v - u)) / ((v - u) @ (v - u)), 0, 1)
            d = np.linalg.norm(q - u - k[:, None] * (v - u), axis=1) - r
            j = int(d.argmin())
            hits.append((d[j], t, f"{a}_{s}", j))
hits.sort()
print("nearest petals to the legs (metres from the surface, moment, where, which):")
for h in hits[:12]:
    print("%.3f  %.2f  %s  %d" % h)
print("frames with one inside:", len({h[1] for h in hits if h[0] < 0}), "petals:", sorted({h[3] for h in hits if h[0] < 0}))
