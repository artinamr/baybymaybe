"""The path of an ankle through one swing as it is now: v, forward, height over flat, roll, lowest point of the boot (mm)"""
import sys
import math
import numpy as np
from common import *
g, fg = P.rig(), P.figure()
b = fg["boots"]
s = sys.argv[1]
land, lift = float(sys.argv[2]), float(sys.argv[3])      # metres walked at which it lifts, and lands again
j = [i for i, n in enumerate(g.names) if n.endswith("_" + s)]
ix = np.where((np.isin(b["I"], j) * b["W"]).sum(1) > 0.6)[0]
for v in np.linspace(-0.2, 1.2, int(sys.argv[4]) if len(sys.argv) > 4 else 36):
    m = land + (lift - land) * v
    p = P.walk(m)
    D = P.dual(*P.globals_of(p))
    x = P.carry(P.blend(D, b["I"][ix], b["W"][ix]), b["V"][ix])
    f = P.walk.last
    a = f.ankle[s]
    print("%6.2f  s %.3f  y %.4f  z %6.1f  roll %6.1f up %5.1f  low %6.1f reach %.3f" % (v, m, a[1] - p.root[1], 1e3 * (a[2] - P.FLOOR - g.sole - P.ANKLE), f.now["f" + s][4], 1e3 * f.now["f" + s][2], 1e3 * (x[:, 2].min() - P.FLOOR), f.reach["leg_" + s]))
