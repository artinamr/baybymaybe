"""Is any of the skin that person.slim draws in ever in sight by day? (points of the 2880 picture whose skin moved by more than half a millimetre)   slim_seen.py a b step"""
import sys
seen_args = sys.argv[1:]; sys.argv = sys.argv[:1]
from poke_all import *
MOVED = np.concatenate([np.linalg.norm(fg[k]["V"] - P.slim(k, fg[k]["V"], [("under " + k, 1.0, 0.0)]), axis=1) for k in names])
def seen(t):
    x = P.shapes(P.act(float(t)), fo); X = np.ascontiguousarray(np.concatenate([x[k] for k in names])); c = np.asarray(cam_of(float(t)), float); q = vw.Cam(c[:3], c[3:6], c[6], (2880, 1620))
    z = (X - q.eye) @ q.R.T
    if (z[:, 2] > 0.02).sum() < len(X) * 0.02: return t, 0, None
    s = q.px(X)[z[:, 2] > 0.02]; x0, x1 = int(max(s[:, 0].min() - 3, 0)), int(min(s[:, 0].max() + 4, 2880)); y0, y1 = int(max(s[:, 1].min() - 3, 0)), int(min(s[:, 1].max() + 4, 1620))
    if x1 - x0 < 8 or y1 - y0 < 8: return t, 0, None
    q = Win(c, (x0, y0, x1, y1), 1.0); _, iz, tid, _, _ = vw.cast(q, X, T); on = tid >= 0
    pt = np.where(on, part[np.maximum(tid, 0)], -1); mv = MOVED[T[np.maximum(tid, 0)]].max(1); r = {}
    for k in ("hands", "head"):
        w = (pt == B[k]) & (mv > 5e-4)
        if w.any(): n, cx, cy, wide = spots(w.reshape(q.H, q.W)); r[k] = (int(w.sum()), n, int(cx + x0), int(cy + y0), int(wide), "%.1f mm" % (1000 * mv[w].max()))
    v = T[np.maximum(tid, 0), 0]; w = (pt == B["hands"]) & (side[v] == ARM["r"][0]); low = float(ARM["r"][1][v[w]].min()) if w.any() else 9.0
    return t, int(on.sum()), r, round(low, 2)
if __name__ == "__main__":
    a, b, st = [float(v) for v in seen_args]; low = 9.0
    with Pool(4) as pool:
        for r in pool.imap(seen, [round(float(v), 3) for v in np.arange(a, b + 1e-6, st)], chunksize=4):
            if r[2]: print(r, flush=True)
            if r[2] is not None: low = min(low, r[3])
    print("the lowest skin of the right forearm in sight:", low)
