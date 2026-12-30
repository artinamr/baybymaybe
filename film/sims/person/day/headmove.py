"""How far the head moves (mm) and turns (degrees) within each window of two seconds, and which way they look.   headmove.py a b"""
from base import *
a, b = (float(q) for q in sys.argv[1:3])
g = P.rig(); i = g.i["head"]
T = np.arange(a, b + 1e-6, 0.1)
X, F = [], []
for t in T:
    R, tt = P.globals_of(P.act(float(t)))
    X.append(R[i] @ g.tail[i] + tt[i]); F.append(R[i] @ np.array([0, 1.0, 0]))
X, F = np.array(X), np.array(F)
n = 20
for k in range(0, len(T) - n, 5):
    x, f = X[k:k + n + 1], F[k:k + n + 1]
    print("%.1f to %.1f  moves %4.0f mm, turns %4.1f deg   looks %4.0f deg left of ahead, %3.0f up" % (T[k], T[k + n], 1000 * np.ptp(x, 0).max(), np.degrees(np.arccos(np.clip((f @ f.T), -1, 1))).max(), np.degrees(np.arctan2(-f[0, 0], f[0, 1])), np.degrees(np.arcsin(f[0, 2]))))
