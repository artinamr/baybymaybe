"""
Skin through cloth, for any stretch of the film, seen through the film's own lens (2880 x 1620, the person alone: what stands before them is not in it).
poke_all.py a b step [a b step ...]
  arm r, arm l   points where the skin of a forearm is in sight that sleeve or cuff should cover (3.6 cm and more from the cuff's edge towards the elbow, or
                 up to the edge itself with cloth just behind)
  neck, shoe     points of neck or shoe with the outer side of cloth, belt or collar less than 2 cm behind them: it came through
For each the number of points, how large the largest single spot is, where it is, how fast it moves over the picture (points a second).
"""
import sys
args_all = sys.argv[1:]; sys.argv = sys.argv[:1]
from lefthand import *

NAMES = names
B = {n: names.index(n) for n in names}
SOFT = [B[n] for n in ("cloth", "collar", "cuffs", "pockets")]
Tc = np.ascontiguousarray(T[np.isin(part, SOFT)]); partc = part[np.isin(part, SOFT)]
ARM = {}
for s_, n_ in ((-1, "r" if g.H("hand_r")[0] < 0 else "l"), (1, "r" if g.H("hand_r")[0] > 0 else "l")):
    a_, e_ = g.H("fore1_" + n_), g.H("hand_" + n_) - g.H("fore1_" + n_)
    ARM[n_] = (s_, (rest_all - a_) @ e_ / (e_ @ e_), np.linalg.norm(e_))


def spots(m):
    """The largest connected piece of a mask, and its middle."""
    ys, xs = np.where(m)
    if not len(ys): return 0, 0, 0, 0
    left = {(y, x) for y, x in zip(ys.tolist(), xs.tolist())}; best = []
    while left:
        st = [left.pop()]; q = []
        while st:
            y, x = st.pop(); q.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if (y + dy, x + dx) in left: left.discard((y + dy, x + dx)); st.append((y + dy, x + dx))
        if len(q) > len(best): best = q
    q = np.array(best); return len(best), q[:, 1].mean(), q[:, 0].mean(), max(np.ptp(q[:, 0]), np.ptp(q[:, 1])) + 1


def look(t, p=None):
    p = p or P.act(float(t))
    x = P.shapes(p, fo); X = np.ascontiguousarray(np.concatenate([x[k] for k in names])); c = np.asarray(cam_of(float(t)), float); q = vw.Cam(c[:3], c[3:6], c[6], (2880, 1620))
    z = (X - q.eye) @ q.R.T
    if (z[:, 2] > 0.02).sum() < len(X) * 0.02: return t, 0, {}
    s = q.px(X)[z[:, 2] > 0.02]; x0, x1 = int(max(s[:, 0].min() - 3, 0)), int(min(s[:, 0].max() + 4, 2880)); y0, y1 = int(max(s[:, 1].min() - 3, 0)), int(min(s[:, 1].max() + 4, 1620))
    if x1 - x0 < 8 or y1 - y0 < 8: return t, 0, {}
    q = Win(c, (x0, y0, x1, y1), 1.0)
    _, iz, tid, _, _ = vw.cast(q, X, T); on = tid >= 0
    if on.sum() < 50: return t, int(on.sum()), {}
    pt = np.where(on, part[np.maximum(tid, 0)], -1); v = T[np.maximum(tid, 0), 0]
    _, iz2, tid2, _, _ = vw.cast(q, X, Tc); on2 = tid2 >= 0
    tr = Tc[np.maximum(tid2, 0)]; nn = np.cross(X[tr[:, 1]] - X[tr[:, 0]], X[tr[:, 2]] - X[tr[:, 0]]); face = ((q.eye - X[tr[:, 0]]) * nn).sum(1) > 0
    with np.errstate(divide="ignore", invalid="ignore"): behind = np.where(on & on2, 1 / np.maximum(iz2, 1e-6) - 1 / np.maximum(iz, 1e-6), 9.0)
    near = on2 & face & (behind < 0.02) & (behind > 0)
    dn = P.cuffs_down(p.cloth); m = {}
    for n_, (s_, along, L) in ARM.items():
        d = dn[0 if n_ == "r" else 1]; rim = 0.48 + (0.67 - 0.48) * d
        m["arm " + n_] = (pt == B["hands"]) & (side[v] == s_) & ((along[v] < rim - 0.14) | (along[v] < rim) & near)
    m["neck"] = (pt == B["head"]) & (rest_all[v, 2] < 1.53) & near
    m["shoe"] = (pt == B["boots"]) & near
    out = {}
    for k, w in m.items():
        if w.any():
            n, cx, cy, wide = spots(w.reshape(q.H, q.W)); out[k] = (int(w.sum()), n, cx + x0, cy + y0, int(wide), int((w & near).sum()))
    return t, int(on.sum()), out


def job(t): return look(t)


if __name__ == "__main__":
    ts = []
    for a, b, st in zip(*[iter(float(v) for v in args_all)] * 3): ts += list(np.arange(a, b + 1e-6, st))
    ts = sorted({round(float(t), 3) for t in ts}); seen = 0      # (rounded, so that the same moment is not counted twice)
    with Pool(4) as pool:
        for t, n, r in pool.imap(job, ts, chunksize=4):
            seen += n > 0
            if r: print("%7.2f  figure %7d   %s" % (t, n, "   ".join("%s %d (largest %d, %d wide, at %d,%d; cloth just behind %d)" % (k, a, b, w, cx, cy, h) for k, (a, b, cx, cy, w, h) in r.items())), flush=True)
    print("%d moments, the person in sight in %d" % (len(ts), seen))
