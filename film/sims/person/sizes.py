"""How large the person is in the film's picture (1920 wide) and how much of them is in it: sizes.py [t0 t1 step]"""
import sys
import math
import numpy as np
from common import *
C = np.load("C:/Nerodyn/story-film/person/work/cam.npz")
a, b, st = (float(x) for x in sys.argv[1:4]) if len(sys.argv) > 3 else (-4, 160, 0.5)
now, rows = None, []
for t in np.arange(a, b + 1e-6, st):
    c = C["c"][np.abs(C["t"] - t).argmin()]
    p = P.act(float(t))
    e, l = c[:3], c[3:6]
    F = P.unit(l - e); r = P.unit(np.cross(F, [0, 0, 1.0])); u = np.cross(r, F)
    k = 960 / math.tan(math.radians(c[6]) / 2)
    f = np.array([p.root[0], p.root[1], P.FLOOR])
    q = np.array([f + [0, 0, h] for h in (0, 0.45, 0.9, 1.35, 1.75)]) - e
    z = q @ F
    if (z < 0.2).any():
        rows.append((t, None)); continue
    x, y = 960 + q @ r / z * k, 540 - q @ u / z * k
    inside = (x > -60) & (x < 1980) & (y > 0) & (y < 1080)
    rows.append((t, 1.75 * k / z.mean(), x[2], y[4], y[0], int(inside.sum())))
for q in rows:
    if q[1] is not None and q[5]:
        print("%7.2f  %5.0f px  x %5.0f  head at y %5.0f feet at y %5.0f  %d of 5 parts in the picture" % q)
