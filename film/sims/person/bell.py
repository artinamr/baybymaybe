"""How far the blouse of each sleeve hangs down over its own cuff, along the forearm (mm past the cuff's beginning), at moments of the film.
bell.py [t ...]    the knitted band itself is 32 mm long: more than that and none of it shows from there."""
import sys
import numpy as np
from common import *
Z = np.load("C:/Nerodyn/story-film/person/work/final/garb.npz")
FG = P.figure()
F = P.Folds()
n = len(FG["cloth"]["V"])
print("cloth", n, "garb", len(Z["X"]))
T = [float(a) for a in sys.argv[1:]] or [73.6, 81.4, 82.2, 82.8, 83.4, 84.5, 86.8, 88.2, 93.2, 97.8, 146.5, 148.4, 149.9, 151.2, 152.3, 152.8, 153.2, 153.7, 154.4, 156.0, 158.0, 159.5]
q = len(FG["cuffs"]["V"]) // 2
K = 240
print("cuff points a side", q, "rings", q / K)
for t in T:
    X = P.shapes(P.act(t), F)
    row = ["%7.2f" % t]
    for s, sd in enumerate("RL"):
        c = X["cuffs"][s * q:(s + 1) * q].reshape(-1, K, 3)
        a, b = c[0].mean(0), c[6].mean(0)
        ax = (b - a) / np.linalg.norm(b - a)
        v = X["cloth"][np.unique(Z["I_A" + sd])]
        d = v - a
        h = d @ ax
        r = np.linalg.norm(d - h[:, None] * ax, axis=1)
        near = r < 0.12
        # round the arm in eight pieces: how far the cloth comes down in each
        e1 = P.unit(c[0][0] - a - ((c[0][0] - a) @ ax) * ax)
        e2 = np.cross(ax, e1)
        an = np.degrees(np.arctan2(d @ e2, d @ e1)) % 360
        w = [h[near & (an >= k * 45) & (an < k * 45 + 45)] for k in range(8)]
        row.append(sd + " " + " ".join("%4.0f" % (1000 * x.max()) if len(x) else "   -" for x in w))
    print("   ".join(row), flush=True)
