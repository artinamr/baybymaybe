"""
Does the left hand (its cuff, its sleeve) show between the legs? Every part of the person drawn through the film's own lens at
2880 x 1620, and in every row of the picture: is there leg on both sides of it.   lefthand.py a b step [way]
Prints: pixels of the left hand in all, of these between the legs; how wide the gap is there; and how far the hand is from being seen
(the least number of picture points between a point of the hand that lies behind a leg and the open gap).
"""
import sys
mine = sys.argv[1:]; sys.argv = sys.argv[:1]
from lampfold import *
from multiprocessing import Pool

V = fg["cloth"]["V"]
rest_all = np.concatenate([fg[k]["V"] for k in names])
partv = np.concatenate([np.full(len(fg[k]["V"]), names.index(k)) for k in names])
side = np.sign(rest_all[:, 0])
LEFT = -1 if g.H("hand_l")[0] < 0 else 1
isleg = (partv == names.index("cloth")) & (rest_all[:, 2] < 0.96) & ((np.abs(rest_all[:, 0]) < 0.24) | (rest_all[:, 2] < 0.75)) | (partv == names.index("pockets")) | (partv == names.index("boots"))
ishand = (side == LEFT) & (partv == names.index("hands"))
isarm = (side == LEFT) & ((partv == names.index("cuffs")) | (partv == names.index("cloth")) & (np.abs(rest_all[:, 0]) > 0.24) & (rest_all[:, 2] > 0.75))


def one(t, way="film", p=None):
    p = p or pose(t, way); X = P.shapes(p, fo); X = np.concatenate([X[k] for k in names])
    c = np.asarray(cam_of(float(t)), float)
    q = vw.Cam(c[:3], c[3:6], c[6], (2880, 1620))
    s = q.px(X); x0, x1 = int(max(s[:, 0].min() - 4, 0)), int(min(s[:, 0].max() + 5, 2880)); y0, y1 = int(max(s[:, 1].min() - 4, 0)), int(min(s[:, 1].max() + 5, 1620))
    if x1 - x0 < 10 or y1 - y0 < 10: return t, 0, 0, 0, 0, None
    w = Win(c, (x0, y0, x1, y1), 1.0)
    _, iz, tid, _, _ = vw.cast(w, X, T); tid = tid.reshape(w.H, w.W)
    v = T[np.maximum(tid, 0), 0]; on = tid >= 0
    leg, hand, arm = on & isleg[v], on & ishand[v], on & isarm[v]
    lft = np.cumsum(leg, 1) > 0; rgt = np.cumsum(leg[:, ::-1], 1)[:, ::-1] > 0
    btw = lft & rgt & ~leg
    # (under the crotch only: a leg's pixel somewhere above in the same column)
    btw &= np.cumsum(leg, 0) > 0
    h, a = (hand & btw), (arm & btw)
    where = None
    if (h | a).any():
        yy, xx = np.where(h | a); where = (xx.min() + x0, xx.max() + x0, yy.min() + y0, yy.max() + y0)
    # the gap: every pixel between the legs that is not a leg; the hand's points nearest to it, seen or hidden
    ph = s[ishand][:, :2] - [x0, y0]
    ii = np.clip(ph[:, 1].astype(int), 0, w.H - 1); jj = np.clip(ph[:, 0].astype(int), 0, w.W - 1)
    # distance (along the row) of each hand point to the open gap
    best = 1e9
    gap = btw & ~hand & ~arm | h | a
    yy, xx = np.where(gap)
    if len(yy):
        k = np.unique((ii // 2) * 100000 + jj // 2, return_index=True)[1]
        pts_ = np.stack([jj[k], ii[k]], 1).astype(float); G_ = np.stack([xx, yy], 1).astype(float)[:: max(1, len(xx) // 6000)]
        d = np.sqrt(((pts_[:, None] - G_[None]) ** 2).sum(2)).min()
        best = d
    return t, int(hand.sum()), int(h.sum()), int(a.sum()), best, where


def job(a): return one(*a)


if __name__ == "__main__":
    a, b, st = (float(v) for v in mine[:3]); way = mine[3] if len(mine) > 3 else "film"
    with Pool(5) as pool:
        for t, n, h, s_, d, w in pool.imap(job, [(float(t), way) for t in np.arange(a, b + 1e-9, st)]):
            print("%7.3f  hand in sight %5d px, between the legs %4d (sleeve and cuff %4d)  nearest %5.1f px  %s" % (t, n, h, s_, d, "" if w is None else "at x %d..%d y %d..%d" % w), flush=True)
