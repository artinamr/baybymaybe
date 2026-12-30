"""How far the sleeve stands off the forearm's skin at the elbow, in the film's pose: as simulated, and ironed (mm)."""
import sys
sys.argv = sys.argv[:1]
from lefthand import *
RIGHT = -LEFT
H_, C_ = fg["hands"], fg["cloth"]
F0, E0 = g.H("fore1_r"), g.H("hand_r") - g.H("fore1_r")
al = (H_["V"] - F0) @ E0 / (E0 @ E0)
sk = np.where((np.sign(H_["V"][:, 0]) == RIGHT) & (al < 0.75))[0]
ft = vw.tris(H_["F"])
def dist(X, S, N, r=0.012):
    d = np.sqrt(((X[:, None] - S[None]) ** 2).sum(2)); j = d.argmin(1)
    w = np.exp(-((d - d.min(1)[:, None]) / r) ** 2 * 4) * (d < d.min(1)[:, None] + 0.02); w /= w.sum(1, keepdims=True)
    p, n = w @ S, w @ N; n /= np.linalg.norm(n, axis=1, keepdims=True)
    return ((X - p) * n).sum(1), d.min(1), n
if __name__ == "__main__":
    print("skin points", len(sk), "spacing %.1f mm" % (1000 * np.median(np.sort(np.sqrt(((H_["V"][sk][:, None] - H_["V"][sk][None]) ** 2).sum(2)), 1)[:, 1])))
    P.shapes(pose(148.2, "both"), fo); ir = fo.iron["elbow"][0]; print("ironed points", len(ir))
    for t in (118.0, 118.3, 144.8, 146.0, 147.1, 148.2, 149.0, 149.5, 150.0, 150.5, 151.0):
        r = []
        for w in ("asis", "both"):
            x = P.shapes(pose(t, w), fo); N = vw.normals(x["hands"], ft)
            s, d, _ = dist(x["cloth"][ir], x["hands"][sk], N[sk]); q = d < 0.05
            r.append("%s: least %5.1f, one in a hundred under %5.1f, half under %5.1f, inside the skin %d of %d near it" % (w, s[q].min() * 1000, np.percentile(s[q], 1) * 1000, np.percentile(s[q], 50) * 1000, (s[q] < 0).sum(), q.sum()))
        print("%.1f  " % t, "   ".join(r))
