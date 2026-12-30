"""Where more of the right hand's skin is in sight than before."""
import sys
sys.argv = sys.argv[:1]
from lamp_steps import *
if __name__ == "__main__":
    for t in (144.8, 145.6, 147.1, 148.2, 149.0):
        c = np.asarray(cam_of(t), float); q = vw.Cam(c[:3], c[3:6], c[6], (2880, 1620)); r = []
        for M, p, F_ in ((P, P.act(t), fo), (O, old_pose(t), fo_old)):
            x = M.shapes(p, F_); X = np.concatenate([x[k] for k in names]); r.append((X, vw.cast(q, X, T)))
        (Xa, a), (Xb, b) = r
        ia, ib = a[2], b[2]; H = names.index("hands")
        ha = (ia >= 0) & (part[np.maximum(ia, 0)] == H) & (side[T[np.maximum(ia, 0), 0]] != LEFT)
        hb = (ib >= 0) & (part[np.maximum(ib, 0)] == H) & (side[T[np.maximum(ib, 0), 0]] != LEFT)
        new = np.where(ha & ~hb)[0]; what = np.where(ib[new] >= 0, part[np.maximum(ib[new], 0)], -1)
        u, k = np.unique(what, return_counts=True)
        v = T[ia[new], 0]; rr = rest_all[v]
        fw = (rr - g.H("fore1_r")) @ (g.H("hand_r") - g.H("fore1_r")) / np.dot(g.H("hand_r") - g.H("fore1_r"), g.H("hand_r") - g.H("fore1_r"))
        print("%.1f  %d px new; before it was: %s;  on the picture x %d..%d y %d..%d;  along the forearm %.2f..%.2f (0 elbow, 1 wrist), median %.2f; before in sight along %.2f.." % (
            t, len(new), ", ".join("%s %d" % (names[i] if i >= 0 else "nothing", n) for i, n in zip(u, k)), (new % 2880).min(), (new % 2880).max(), (new // 2880).min(), (new // 2880).max(), fw.min(), fw.max(), np.median(fw),
            np.min((rest_all[T[ib[hb], 0]] - g.H("fore1_r")) @ (g.H("hand_r") - g.H("fore1_r")) / np.dot(g.H("hand_r") - g.H("fore1_r"), g.H("hand_r") - g.H("fore1_r")))))
    V_ = fg["hands"]["V"]; m = np.sign(V_[:, 0]) != LEFT
    f = (V_[m] - g.H("fore1_r")) @ (g.H("hand_r") - g.H("fore1_r")) / np.dot(g.H("hand_r") - g.H("fore1_r"), g.H("hand_r") - g.H("fore1_r")); print("the hand's skin reaches up the forearm to", f.min().round(2))
