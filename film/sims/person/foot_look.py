"""One foot, step by step: python foot_look.py l|r t0 t1 [rate] : what it is told, and where the boot really is (lowest point, heel's edge, toe's tip)"""
import sys
import numpy as np
from common import *
fg = P.figure()
b = fg["boots"]
g = P.rig()
s = sys.argv[1]
j = [i for i, n in enumerate(g.names) if n.endswith("_" + s)]
ix = np.where((np.isin(b["I"], j) * b["W"]).sum(1) > 0.6)[0]
V = b["V"][ix]
A = g.H(f"foot_{s}")
print("boot at rest, from the ankle: y %.3f..%.3f, bottom z %.4f (told %.4f)" % (V[:, 1].min() - A[1], V[:, 1].max() - A[1], V[:, 2].min() - A[2], -P.ANKLE - g.sole))
sole = V[:, 2] < V[:, 2].min() + 0.004
print("flat part of the sole: y %.3f..%.3f" % (V[sole, 1].min() - A[1], V[sole, 1].max() - A[1]))
back = ix[V[:, 1] < V[:, 1].min() + 0.03]
a, e = float(sys.argv[2]), float(sys.argv[3])
rate = float(sys.argv[4]) if len(sys.argv) > 4 else 60
last = None
print("   t      up     roll | lowest z  at y(of the boot) | its forward speed m/s | sole points down")
for k in range(int(round(a * rate)), int(round(e * rate)) + 1):
    t = k / rate
    p = P.act(t)
    D = P.dual(*P.globals_of(p))
    x = P.carry(P.blend(D, b["I"][ix], b["W"][ix]), b["V"][ix])
    f = P.walk.last.now["f" + s] if t >= P.WALK_AT else None
    i = x[:, 2].argmin()
    v = np.linalg.norm(x[i, :2] - last[i, :2]) * rate if last is not None else 0
    print("%8.3f %6.1f %6.1f | %6.1f  %6.1f | %5.2f | %d" % (t, f[2] * 1e3 if f is not None else 0, f[4] if f is not None else 0, 1e3 * (x[i, 2] - P.FLOOR), 1e3 * (V[i, 1] - A[1]), v, (x[:, 2] < P.FLOOR + 0.002).sum()))
    last = x
