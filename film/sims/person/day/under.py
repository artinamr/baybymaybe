"""Where the right forearm's skin lies under the sleeve and the knitted cuff: along the forearm (0 elbow, 1 wrist)."""
import sys
sys.argv = sys.argv[:1]
from lefthand import *
RIGHT = -LEFT
F0, E0 = g.H("fore1_r"), g.H("hand_r") - g.H("fore1_r")
al = lambda v: (v - F0) @ E0 / (E0 @ E0)
rad = lambda v: np.linalg.norm(v - F0 - al(v)[:, None] * E0, axis=1)
h = fg["hands"]["V"]; m = np.sign(h[:, 0]) == RIGHT
for a in np.arange(-0.1, 1.0, 0.1):
    q = m & (al(h) >= a) & (al(h) < a + 0.1); print("skin %.1f: %d points, radius %.0f..%.0f mm" % (a, q.sum(), 1000 * rad(h[q]).min() if q.any() else 0, 1000 * rad(h[q]).max() if q.any() else 0))
c = fg["cuffs"]
for k in ("V", "V2"):
    v = c[k]; q = np.sign(v[:, 0]) == RIGHT; print("cuff", k, "along %.2f..%.2f radius %.0f..%.0f" % (al(v[q]).min(), al(v[q]).max(), 1000 * rad(v[q]).min(), 1000 * rad(v[q]).max()))
x = fg["cloth"]["V"]; q = (np.sign(x[:, 0]) == RIGHT) & (np.abs(x[:, 0]) > 0.24) & (x[:, 2] > 0.75); print("sleeve reaches down to", al(x[q]).max().round(2), "ironed points along", al(x[fo.iron["elbow"][0]]).min().round(2) if "elbow" in fo.iron else "")
for t in (144.8, 148.2, 149.0, 150.0, 151.0):
    X = P.shapes(P.act(t), fo); X = np.concatenate([X[k] for k in names]); cc = np.asarray(cam_of(t), float); qq = vw.Cam(cc[:3], cc[3:6], cc[6], (2880, 1620)); i = vw.cast(qq, X, T)[2]; i = i[i >= 0]
    v = np.unique(T[i[part[i] == names.index("hands")]]); v = v[side[v] == RIGHT]; a = np.sort(al(rest_all[v])); print("%.1f skin in sight along" % t, np.round(a[:3], 2), "...; first over 0.4:", a[a > 0.4].min().round(2))
