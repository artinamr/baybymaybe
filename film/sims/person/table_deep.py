"""How far any part of the figure (hands, clothes and all) comes into the table's top or the lamp: table_deep.py t0 t1 step"""
import sys
import numpy as np
from t_person import *
a, b, st = (float(v) for v in sys.argv[1:4])
TX, TY, R, Z0, Z1 = 1.25, -2.05, 0.43, 0.712, 0.740
for t in np.arange(a, b + 1e-9, st):
    x = P.shapes(P.act(float(t)), fo)
    s = []
    for n in ("hands", "cuffs", "cloth", "belt"):
        v = x[n]
        r = R - np.hypot(v[:, 0] - TX, v[:, 1] - TY)
        z = v[:, 2] - P.FLOOR
        k = (z > Z0) & (z < Z1)
        d = r[k].max() if k.any() else -9
        s.append("%s %.0f" % (n, d * 1000))
    print("%.2f into the edge, mm (minus: clear of it): " % t + ", ".join(s))
