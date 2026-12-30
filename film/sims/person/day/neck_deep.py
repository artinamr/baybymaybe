"""How deep the cloth lies under the neck's skin where it came through (mm), and where at rest these points are."""
import sys
deep_args = sys.argv[1:]; sys.argv = sys.argv[:1]
from poke_all import *
co = fg["collar"]["V"]; az = lambda v: np.degrees(np.arctan2(v[:, 0], v[:, 1] - 0.028))
bins = np.arange(-180, 181, 15); top = np.array([co[(az(co) >= a - 8) & (az(co) < a + 8) | (az(co) >= a + 352) | (az(co) < a - 352)][:, 2].max() for a in bins]); bot = np.array([co[(az(co) >= a - 8) & (az(co) < a + 8) | (az(co) >= a + 352) | (az(co) < a - 352)][:, 2].min() for a in bins])
if __name__ == "__main__":
    print("collar top  by azimuth (0 = front):", dict(zip(bins[::2].tolist(), np.round(top[::2], 3).tolist()))); print("collar foot by azimuth:", dict(zip(bins[::2].tolist(), np.round(bot[::2], 3).tolist())))
    for t in [float(v) for v in deep_args[0].split(",")]:
        p = P.act(t); x = P.shapes(p, fo); X = np.ascontiguousarray(np.concatenate([x[k] for k in names])); c = np.asarray(cam_of(t), float); q = vw.Cam(c[:3], c[3:6], c[6], (2880, 1620))
        _, iz, tid, _, _ = vw.cast(q, X, T); _, iz2, tid2, _, _ = vw.cast(q, X, Tc); on = (tid >= 0) & (tid2 >= 0)
        i = np.where(on & (part[np.maximum(tid, 0)] == B["head"]) & (rest_all[T[np.maximum(tid, 0), 0], 2] < 1.53))[0]
        tr = Tc[tid2[i]]; nn = np.cross(X[tr[:, 1]] - X[tr[:, 0]], X[tr[:, 2]] - X[tr[:, 0]]); f = ((q.eye - X[tr[:, 0]]) * nn).sum(1) > 0
        d = (1 / iz2[i] - 1 / iz[i]) * 1000; h = (d < 60) & f
        r = rest_all[T[tid[i[h]], 0]]; dz = r[:, 2] - np.interp(az(r), bins, top); u, k = np.unique(partc[tid2[i[h]]], return_counts=True)
        print("%.2f  %d px with cloth facing us within 60 mm behind: depth mm" % (t, h.sum()), np.round(np.percentile(d[h], [5, 25, 50, 75, 95, 100]), 1) if h.any() else "", " below the collar's top edge mm", np.round(1000 * np.percentile(dz, [0, 5, 50, 95, 100])) if h.any() else "", [(names[a], int(b)) for a, b in zip(u, k)], "under 20 mm:", int((d[h] < 20).sum()), flush=True)
