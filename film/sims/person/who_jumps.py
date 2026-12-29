"""Which points of the cloth change their speed most at a moment, and does the camera see them? NEW=set who_jumps.py t [more t ..]"""
import sys, math
import numpy as np
from common import *
import view as vw
C = np.load("C:/Nerodyn/story-film/person/work/cam.npz")
folds = P.Folds(); fg = P.figure(); g = P.rig()
names = [str(n) for n in g.names]
def cam(t):
    x = (t - C["t"][0]) * 30
    i = min(max(int(np.floor(x)), 1), len(C["t"]) - 3); u = x - i; p = C["c"]
    return p[i] + 0.5 * u * (p[i + 1] - p[i - 1] + u * (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2] + u * (3 * (p[i] - p[i + 1]) + p[i + 2] - p[i - 1])))
def proj(t):
    c = cam(t); e, l = c[:3], c[3:6]
    s = P.shapes(P.act(t), folds)
    k = vw.Cam(e, l, fov=float(c[6]), res=(1920, 1080))
    return k, s
print("bones of the cloth's weights:", [k for k in fg["cloth"]][:12])
for t in map(float, sys.argv[1:]):
    d = 1 / 60
    k0, a = proj(t - d); k1, b = proj(t); k2, c = proj(t + d)
    x = [k.px(s["cloth"])[:, :2] for k, s in ((k0, a), (k1, b), (k2, c))]
    v = np.linalg.norm(x[2] - 2 * x[1] + x[0], axis=1)
    # depth of the whole figure
    V, T, n0 = [], [], 0
    for n in ("cloth", "hands", "head", "boots"):
        f = vw.tris(fg[n]["F"]); V.append(b[n]); T.append(f + n0); n0 += len(b[n])
    V = np.concatenate(V); T = np.concatenate(T).astype(np.int32)
    p, iz, tid, _, _ = vw.cast(k1, V, T)
    iz = iz.reshape(k1.H, k1.W)
    q = k1.px(b["cloth"])
    ix, iy = np.round(q[:, 0]).astype(int), np.round(q[:, 1]).astype(int)
    ok = (ix > 0) & (ix < 1919) & (iy > 0) & (iy < 1079)
    seen = np.zeros(len(q), bool)
    seen[ok] = q[ok, 2] >= iz[iy[ok], ix[ok]] * 0.997
    print(f"t={t}: most {v.max():.2f} px, most among those seen {v[seen].max():.2f}, 98% {np.quantile(v, .98):.2f}, 98% of those seen {np.quantile(v[seen], .98):.2f}")
    for j in np.argsort(-v)[:6]:
        print("    ", j, f"{v[j]:.2f} px at {q[j, 0]:.0f},{q[j, 1]:.0f}", "seen" if seen[j] else "hidden", "rest", np.round(fg["cloth"]["V"][j], 3))
    for j in [i for i in np.argsort(-np.where(seen, v, 0))[:4]]:
        print("   seen:", j, f"{v[j]:.2f} px at {q[j, 0]:.0f},{q[j, 1]:.0f}", "rest", np.round(fg["cloth"]["V"][j], 3))
