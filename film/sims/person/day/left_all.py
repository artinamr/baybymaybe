"""The left hand, its cuff and its sleeve against the open gap between the legs, at every picture of the lamp scene, as the film has it now.   left_all.py a b"""
import sys
mine6 = sys.argv[1:]; sys.argv = sys.argv[:1]
from left_ways import *
def film_pose(t, way="film"): return P.act(float(t))
def one_(t):
    t = float(t)
    import left_ways as LW
    LW.pose = film_pose
    g_ = LW.gap_of(t)
    if g_ is None: return t, None, None, None, 0
    q, (x0, y0), far, leg = g_
    X, p = LW.arm_points(t); s = q.px(X); i, j = (s[:, 1] - y0).astype(int), (s[:, 0] - x0).astype(int)
    k = (i >= 0) & (j >= 0) & (i < far.shape[0]) & (j < far.shape[1])
    d = far[i[k], j[k]].min() if k.any() else 99.0
    h = X[hand_k]; c = np.sqrt(((h[::9, None] - leg[None]) ** 2).sum(2)).min(); r = np.hypot(h[:, 0] - TX, h[:, 1] - TY).min() - TR
    return t, d, c * 1000, r * 1000, int((far == 0).sum())
if __name__ == "__main__":
    ts = np.round(np.arange(float(mine6[0]), float(mine6[1]) + 1e-9, 1 / 60), 6); R = []
    with Pool(5) as pool:
        for r in pool.imap(one_, ts, chunksize=4):
            if r[1] is not None: R.append(r)
    R = np.array(R, float)
    print(len(R), "pictures, %.3f to %.3f" % (R[0, 0], R[-1, 0]))
    for n, k in (("nearest to the gap, px (99: more than 40)", 1), ("nearest to the trousers, mm", 2), ("nearest to the table's rim, mm", 3)):
        i = R[:, k].argmin(); print("  %s: %.1f at %.3f" % (n, R[i, k], R[i, 0]))
    for a in np.arange(144.5, 151.6, 0.5):
        q = R[(R[:, 0] >= a) & (R[:, 0] < a + 0.5)]
        if len(q): print("  %.1f  gap %.1f px   trousers %.0f mm   rim %.0f mm   (the gap itself: %d to %d px large)" % (a, q[:, 1].min(), q[:, 2].min(), q[:, 3].min(), q[:, 4].min(), q[:, 4].max()))
