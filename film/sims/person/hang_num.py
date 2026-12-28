"""How steeply each forearm points down (1 = straight down), and each upper arm, over the film. hang_num.py t0 t1 step"""
import sys
import numpy as np
from common import *
g = P.rig()
a, b, st = (float(x) for x in sys.argv[1:4])
for t in np.arange(a, b + 1e-6, st):
    R, T = P.globals_of(P.act(float(t)))
    row = []
    for s in "rl":
        J = [R[g.i[n]] @ g.head[g.i[n]] + T[g.i[n]] for n in (f"arm1_{s}", f"fore1_{s}", f"hand_{s}")]
        up, fo = P.unit(J[1] - J[0]), P.unit(J[2] - J[1])
        row.append("%s fore %5.2f upper %5.2f" % (s, -fo[2], -up[2]))
    print("%7.2f  " % t + "   ".join(row))
