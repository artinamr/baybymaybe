"""Skin through the cloth, and looks into the empty clothes, in the lamp scene: pixels of the 2880 picture, now and before."""
import sys
sys.argv = sys.argv[:1]
from lamp_steps import *


def count(X, c):
    q = vw.Cam(c[:3], c[3:6], c[6], (2880, 1620))
    _, iz, tid, _, _ = vw.cast(q, X, T)
    ok = np.where(tid >= 0)[0]
    pr, tr = part[tid[ok]], T[tid[ok]]
    nn = np.cross(X[tr[:, 1]] - X[tr[:, 0]], X[tr[:, 2]] - X[tr[:, 0]])
    bk = ((q.eye - X[tr].mean(1)) * nn).sum(1) < 0
    cl = pr == names.index("cloth")
    rh = (pr == names.index("hands")) & (side[tr[:, 0]] != LEFT)
    r = rest_all[tr[:, 0]]
    sl = cl & bk & (r[:, 0] * -LEFT > 0.24) & (r[:, 2] > 0.75)
    st = cl & bk & (np.abs(r[:, 0]) < 0.24) & (r[:, 2] < 1.0)
    return len(ok), int(rh.sum()), int(sl.sum()), int(st.sum()), int((cl & bk).sum())


if __name__ == "__main__":
    for t in (144.8, 145.6, 146.4, 147.1, 148.2, 149.0, 149.4, 149.7, 150.0, 150.4, 150.8, 151.0, 151.2, 151.4):
        c = np.asarray(cam_of(t), float)
        r = []
        for M, p, F_ in ((P, P.act(t), fo), (O, old_pose(t), fo_old)):
            x = M.shapes(p, F_)
            r.append(count(np.concatenate([x[k] for k in names]), c))
        print("%.1f  figure %d px;  right hand in sight now %d before %d;  inside of the right sleeve %d (%d), of the seat %d (%d), of all the cloth %d (%d)" % (
            t, r[0][0], r[0][1], r[1][1], r[0][2], r[1][2], r[0][3], r[1][3], r[0][4], r[1][4]), flush=True)
