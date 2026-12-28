"""
Do the boots slide? The boots' own surface, not the bones: every point of a sole that is on the floor (within 2 mm)
at two moments one after the other, and how far it went sideways between them.
   python feet_slide.py t0 t1 [rate 60]
"""
import sys
import numpy as np
from common import *
fg = P.figure()
b = fg["boots"]
g = P.rig()
side = {}
for s in "lr":
    j = [i for i, n in enumerate(g.names) if n.endswith("_" + s)]
    side[s] = np.where((np.isin(b["I"], j) * b["W"]).sum(1) > 0.6)[0]
low = {s: side[s][b["V"][side[s], 2] < b["V"][:, 2].min() + 0.035] for s in "lr"}
print({s: len(v) for s, v in low.items()}, "points of the soles")


def soles(t):
    p = P.act(t)
    d = P.dual(*P.globals_of(p))
    return {s: P.carry(P.blend(d, b["I"][low[s]], b["W"][low[s]]), b["V"][low[s]]) for s in "lr"}


a, e = float(sys.argv[1]), float(sys.argv[2])
rate = float(sys.argv[3]) if len(sys.argv) > 3 else 60
T = np.arange(int(round(a * rate)), int(round(e * rate)) + 1) / rate
was, rows, run = None, [], {"l": None, "r": None}
total = {"l": [], "r": []}
for t in T:
    now = soles(float(t))
    if was is not None:
        for s in "lr":
            on = (now[s][:, 2] < P.FLOOR + 0.002) & (was[s][:, 2] < P.FLOOR + 0.002)
            n = int(on.sum())
            if n < 3:
                rows.append((t, s, n, 0.0, 0.0, 1e3 * (now[s][:, 2].min() - P.FLOOR)))
                if run[s] is not None:
                    total[s].append(run[s])
                run[s] = None
                continue
            d = now[s][on, :2] - was[s][on, :2]
            m = np.median(np.linalg.norm(d, axis=1)) * 1e3
            rows.append((t, s, n, m, np.quantile(np.linalg.norm(d, axis=1), 0.95) * 1e3, 1e3 * (now[s][:, 2].min() - P.FLOOR)))
            q = run[s] or [t, t, 0.0]
            run[s] = [q[0], t, q[2] + m]
    was = now
for s in "lr":
    if run[s] is not None:
        total[s].append(run[s])
    print({"l": "left", "r": "right"}[s], "on the floor from .. to, slid in all (mm):", [(round(float(x), 2), round(float(y), 2), round(z, 1)) for x, y, z in total[s]])
r = sorted(rows, key=lambda q: -q[3])[:12]
print("most in one step of time (t, foot, points down, middle mm, most mm, lowest point over the floor mm):")
for q in r:
    print("  %.3f %s %4d  %.2f  %.2f  %.1f" % q)
print("deepest in the floor (mm):", round(min(q[5] for q in rows), 1), "at", [round(float(q[0]), 2) for q in sorted(rows, key=lambda q: q[5])[:3]])
