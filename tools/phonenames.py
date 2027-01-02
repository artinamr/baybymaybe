# phonenames.py <from s> <to s> <step>: whose names the lens reads, and where across the picture each stands (the tile's edges; the name's), against the phone's window
import sys, json, math
import numpy as np
sys.argv, A = sys.argv[:1], [float(x) for x in sys.argv[1:4]]
sys.path.insert(0, "C:/Nerodyn/wt/farm/tools")
import names as N
sys.path.append(r"C:\Nerodyn\tools\pylib")
from scipy.interpolate import PchipInterpolator as Pc
seat = json.load(open("C:/Nerodyn/wt/farm/film/data/seats.json", encoding="utf8"))["id"]
M = json.load(open("C:/Nerodyn/story-film/film.meta.json")); K = np.array(M["focus"]); fx = Pc(K[:, 0], K[:, 1])
def see(P, t):
    e, l, f = N.CAM.at(t); d = (l - e) / np.linalg.norm(l - e); r = np.cross(d, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, d)
    q = P - e; z = q @ d; k = math.tan(math.radians(f) / 2)
    return 0.5 + 0.5 * (q @ r) / np.maximum(z, 1e-3) / k, 0.5 - 0.5 * (q @ u) / np.maximum(z, 1e-3) / (k * 9 / 16), z
C = np.array([(sx * .36, -.028, sz * .25) for sx in (-1, 1) for sz in (-1, 1)])
for t in np.arange(A[0], A[1] + 1e-6, A[2]):
    who = N.readable(t, least=13); p, r, s = N.tiles(t); out = []
    for w, h in sorted(who.items(), key=lambda a: -a[1])[:6]:
        if w < 0: name = "SAM"; P0 = None
        else: name = N.NAMES[seat[w]] if w < len(seat) else str(w)
        if w < 0: continue
        x, y, z = see(p[w] + N.turn(r[w], C), t)
        out.append(f"{name} {x.min():.2f}-{x.max():.2f} ({h:.0f}) y{y.mean():.2f}")
    a = N.SM.at(t); q = np.asarray(a[1], float); x, y, z = see(np.asarray(a[0], float) + N.turn(q, C), t); out.append(f"SAM {x.min():.2f}-{x.max():.2f} y{y.mean():.2f}")
    c = float(fx(t)); print(f"{t:.1f} window {c-.207:.2f}-{c+.207:.2f} |", "; ".join(out))
