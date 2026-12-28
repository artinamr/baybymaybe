"""How near the falling hands and forearms come to the shirt and trousers and to the wheel (mm, minus: inside): fall_near.py t0 t1 step"""
import sys
from way_check import *
from t_person import parts
import timeline as TM
t0, t1, dt = (float(v) for v in sys.argv[1:4])
q, c = FG["hands"], FG["cloth"]
arm = [i for i, n in enumerate(g.names) if n[:-2] in ("arm1", "arm2", "fore1", "fore2", "hand", "clav", "scap") or n.startswith(("f1", "f2", "f3", "f4", "f5", "meta"))]
trunk = np.where((np.isin(c["I"], arm) * c["W"]).sum(1) < 0.05)[0]
sel = {}
for s in "rl":
    b = [i for i, n in enumerate(g.names) if n.endswith("_" + s) and (n.startswith(("hand", "meta", "fore")) or (n[0] == "f" and n[1].isdigit()))]
    sel[s] = np.where((np.isin(q["I"], b) * q["W"]).sum(1) > 0.5)[0][::3]
F = c["F"]
for t in np.arange(t0, t1 + 1e-6, dt):
    p = P.act(float(t))
    pp = P.shapes(p, P.Folds()) if not hasattr(P, "_ff") else P.shapes(p, P._ff)
    V = pp["cloth"]
    n = np.zeros_like(V)
    k = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    for i in range(4):
        np.add.at(n, F[:, i], k)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    X = pp["hands"]
    line = []
    for s in "rl":
        x, v = X[sel[s]], V[trunk]
        d = np.sqrt(np.maximum((x * x).sum(1)[:, None] + (v * v).sum(1)[None] - 2 * x @ v.T, 0))
        j = d.argmin(1)
        side = np.einsum("ij,ij->i", x - v[j], n[trunk][j])
        m = np.where(side < 0, -d[np.arange(len(x)), j], d[np.arange(len(x)), j])
        i = m.argmin()
        w = min(float(a.min()) for a in wheel_gap(x, float(np.degrees(TM.wheel(t)))).values())
        line.append("%s to the clothes %5.0f (at z %.2f) to the wheel %5.0f" % (s, 1000 * m[i], x[i, 2], w))
    print("%.2f" % t, " | ".join(line))
