"""Do the acts meet? The largest joint shift between where one ends and the next begins (mm)."""
import numpy as np
from common import *
g = P.rig()
def J(p):
    R, t = P.globals_of(p)
    return np.array([R[j] @ g.tail[j] + t[j] for j in range(g.n)])
def gap(n, a, b):
    d = np.linalg.norm(J(a) - J(b), axis=1)
    print(f"{n:28s}", round(float(d.max() * 1000), 2), g.names[d.argmax()])
gap("stand(0) to lamp_off(0)", P.stand(0), P.lamp_off(0))
gap("lamp_off(1) to walk(0)", P.lamp_off(1), P.walk(0))
gap("let_go(1) to watch(0)", P.let_go(np.radians(42.5), 1), P.watch(0))
gap("watch(3.4) to look_up(0)", P.watch(3.4), P.look_up(0))
gap("look_down(4.6) to stand(0)", P.look_down(4.6), P.stand(0))
T = np.arange(60, 160, 1 / 60)
X = np.array([J(P.act(t)) for t in T])
V = np.diff(X, axis=0) * 60
A = np.linalg.norm(np.diff(V, axis=0), axis=2).max(1)
i = np.argsort(-np.linalg.norm(np.diff(V, axis=0), axis=2)[:, [g.i[b] for b in ("pelvis", "spine5", "head", "arm2_l", "arm2_r")]].max(1))[:6]
print("trunk: biggest change of speed between two 60ths (m/s):", [(round(float(T[k]), 2), round(float(np.linalg.norm(np.diff(V, axis=0), axis=2)[k][[g.i[b] for b in ("pelvis", "spine5", "head", "arm2_l", "arm2_r")]].max()), 3)) for k in i])
