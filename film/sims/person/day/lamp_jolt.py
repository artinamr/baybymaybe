"""How suddenly the places drawn even move, now and before (points of the 2880 picture, change of the step from one picture to the next, 60 a second).   lamp_jolt.py a b"""
import sys
mine5 = sys.argv[1:]; sys.argv = sys.argv[:1]
from lamp_steps import *
def cloth_at(t):
    t = float(t); c = np.asarray(cam_of(t), float); q = vw.Cam(c[:3], c[3:6], c[6], (2880, 1620))
    pa, pb = P.act(t), old_pose(t)
    f = fg["cloth"]; out = []
    for M, p, F_ in ((P, pa, fo), (O, pb, fo_old)):
        d = M.dual(*M.globals_of(p)); x = M.carry(M.blend(d, f["I"], f["W"]), F_.at(p.cloth, f["V"]))
        k = sum(v for n, v, _ in p.cloth if n == "seat")
        if k > 1e-4 and M is P: x = F_.seat(x, k)
        out.append((x, q.px(x)[:, :2]))
    return t, out
if __name__ == "__main__":
    a, b = float(mine5[0]), float(mine5[1]); ts = np.round(np.arange(a, b + 1e-9, 1 / 60), 6)
    P.shapes(P.act(148.2), fo); seat, elb = fo.sat[0], fo.iron["crook"][0]
    L = []; W_ = []
    with Pool(5) as pool:
        for r in pool.imap(cloth_at, ts, chunksize=4):
            L.append(r); L = L[-3:]
            if len(L) < 3: continue
            row = [L[1][0]]
            for k in (seat, elb):
                for w in (0, 1):
                    s = np.linalg.norm(L[2][1][w][1][k] - 2 * L[1][1][w][1][k] + L[0][1][w][1][k], axis=1); row += [s.max(), np.sort(s)[-max(len(s) // 50, 1)]]
            W_.append(row)
    W_ = np.array(W_)
    for i in range(0, len(W_), 6):
        r = W_[i:i + 6].max(0); print("%.2f  seat: now %.3f (two in a hundred over %.3f), before %.3f (%.3f)    elbow: now %.3f (%.3f), before %.3f (%.3f)" % (W_[i, 0], *r[1:]))
    print("most: ", " ".join("%.3f" % v for v in W_[:, 1:].max(0)))
