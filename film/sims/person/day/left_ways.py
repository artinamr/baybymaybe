"""
Ways of the left arm while they lean to the laptop and turn to the lamp (byday.LEFT, nine numbers added to how it hangs): which keep the
hand out of the gap between the legs, at every moment from 144.4 to 149.5 s.
left_ways.py                 a table over arm forward, arm out, elbow
left_ways.py f,o,e[,t] ...   these ways, moment by moment
For every way: the least distance (points of the 2880 picture; minus: in it) of hand, cuff and sleeve from the open gap; how near the hand
comes to the trousers and to the table's rim (mm).
"""
import sys
mine2 = sys.argv[1:]
sys.argv = sys.argv[:1]
from lefthand import *
from scipy_free import edt

TX, TY, TR = 1.25, -2.05, 0.43
TS = np.round(np.arange(144.4, 149.55, 0.1), 3)
keep = np.where(ishand | isarm)[0]
hand_k = ishand[keep]


def gap_of(t):
    """The gap between the legs without the left arm: how far every pixel of a window is from it."""
    p = pose(t, "both")
    X = P.shapes(p, fo)
    X = np.concatenate([X[k] for k in names])
    c = np.asarray(cam_of(float(t)), float)
    q = vw.Cam(c[:3], c[3:6], c[6], (2880, 1620))
    L = q.px(X[isleg])
    x0, x1 = int(max(L[:, 0].min() - 60, 0)), int(min(L[:, 0].max() + 60, 2880))
    y0, y1 = int(max(L[:, 1].min() - 60, 0)), int(min(L[:, 1].max() + 60, 1620))
    if x1 - x0 < 20 or y1 - y0 < 20:
        return None
    w = Win(c, (x0, y0, x1, y1), 1.0)
    noarm = ~(ishand | isarm)
    tt = np.ascontiguousarray(T[noarm[T].all(1)])
    _, _, tid, _, _ = vw.cast(w, X, tt)
    tid = tid.reshape(w.H, w.W)
    v = tt[np.maximum(tid, 0), 0]
    on = tid >= 0
    leg = on & isleg[v]
    btw = (np.cumsum(leg, 1) > 0) & (np.cumsum(leg[:, ::-1], 1)[:, ::-1] > 0) & ~on & (np.cumsum(leg, 0) > 0)
    return q, (x0, y0), edt(btw, 40), X[isleg][::3]


def arm_points(t):
    """Only the points of the left hand, cuff and sleeve."""
    p = pose(t, "both")
    X = P.shapes(p, fo)
    return np.concatenate([X[k] for k in names])[keep], p


def fast_points(t):
    """The left hand and its cuff alone (no cloth to work out)."""
    p = pose(t, "asis")
    d = P.dual(*P.globals_of(p))
    out = []
    for n in ("hands", "cuffs"):
        q = fg[n]
        m = np.sign(q["V"][:, 0]) == LEFT
        out.append(P.carry(P.blend(d, q["I2"][m], q["W2"][m]), q["V2"][m]) if n == "cuffs" else P.carry(P.blend(d, q["I"][m], q["W"][m]), q["V"][m]))
    return np.concatenate(out), len(out[0])


_gap = {}


def measure(way, ts=TS, tell=False, fast=False):
    D.LEFT = np.array([0, 0, way[0], way[1], way[3] if len(way) > 3 else 0.0, way[2], 0, 0, 0], float)
    worst, cloth, rim, at = 99.0, 9.0, 9.0, None
    for t in ts:
        if t not in _gap:
            old = D.LEFT
            D.LEFT = old * 0
            _gap[t] = gap_of(t)
            D.LEFT = old
        if _gap[t] is None:
            continue
        q, (x0, y0), far, leg = _gap[t]
        if fast:
            X, nh = fast_points(t)
        else:
            X, p = arm_points(t)
        s = q.px(X)
        i, j = (s[:, 1] - y0).astype(int), (s[:, 0] - x0).astype(int)
        k = (i >= 0) & (j >= 0) & (i < far.shape[0]) & (j < far.shape[1])
        d = far[i[k], j[k]].min() if k.any() else 99.0
        h = X[:nh] if fast else X[hand_k]
        c = np.sqrt(((h[::9, None] - leg[None]) ** 2).sum(2)).min()
        r = np.hypot(h[:, 0] - TX, h[:, 1] - TY).min() - TR
        if tell:
            print("   %.1f  %5.1f px from the gap,  %3.0f mm from the trousers, %3.0f from the rim" % (t, d, c * 1000, r * 1000))
        if d < worst:
            worst, at = d, t
        cloth, rim = min(cloth, c), min(rim, r)
    return worst, at, cloth * 1000, rim * 1000


def job(way):
    return way, measure(way, ts=[145.6, 146.0, 146.6, 147.2, 147.6, 148.2, 148.6, 148.8, 148.9, 149.0, 149.1, 149.2], fast=True)


if __name__ == "__main__":
    if mine2:
        for a in mine2:
            w = tuple(float(v) for v in a.split(","))
            print(a, "->", measure(w, tell=True), flush=True)
    else:
        ways = [(f, o, e) for f in (-10, -12, -14, -16) for o in (3, 5, 7) for e in (0, 4, 8, 12)]
        with Pool(5) as pool:
            for w, m in pool.imap(job, ways):
                print("forward %+3d out %+3d elbow %+3d   least %5.1f px at %s   trousers %3.0f mm   rim %3.0f mm" % (*w, m[0], m[1], m[2], m[3]), flush=True)
