"""Look for ways in that enter over the side of the picture, not from below.   scan_way.py card|quote"""
import sys, itertools
from plan import *
import byday as BD
which = sys.argv[1]
if which == "card":
    TO, sg, ts = BD.CARD, -1, np.arange(116.30, 117.60, 0.05)
    G = itertools.product((1.12, 1.2, 1.3, 1.4), (1.85, 2.0, 2.15), (0.75, 0.85), (-58, -70, -80, -90, -100), (1.1, 1.4, 1.75))
    END = (0.390, -2.325)
else:
    TO, sg, ts = BD.SEND, 1, np.arange(122.80, 124.40, 0.05)
    G = itertools.product((1.12, 1.2), (1.05, 1.25, 1.4, 1.55), (0.8,), (30, 45, 62, 75, 90), (1.1, 1.4, 1.75))
    END = (0.385, -2.330)
views = [View(cam_of(float(t)), 1600, 900) for t in ts]
Z = dict(h=(2.66, 0.0), s=(2.32, 0.21), c=(2.20, 0.0), p=(1.85, 0.12), k=(1.40, 0.12))
R = []
for v, t0, w, turn, b in G:
    W = BD.Way(v, t0 + 0.02, t0 + 0.52, (t0, t0 + w), END, turn=float(turn), a=0.05, b=b)
    seen = None
    log = []
    for t, V in zip(ts, views):
        T = float(t) - TO.at + BD.PRESS
        x, y, yaw = W.at(W.before(T))
        r = np.radians(yaw)
        o = ""
        inside = {}
        for k, (z, side) in Z.items():
            pts = np.array([TO.there(np.array([x + s * side * np.cos(r), y + s * side * np.sin(r), z])) for s in (-1, 1)])
            u = V.px(V.to(pts)) / [1600, 900]
            inside[k] = (u, (u[:, 0] > 0) & (u[:, 0] < 1), u[:, 1] < 1)
        # the parts that are in the picture by height, and those that are by the side
        low = [k for k in Z if inside[k][2].any()]
        side = [k for k in Z if inside[k][1].any()]
        vis = [k for k in Z if (inside[k][1] & inside[k][2]).any()]
        log.append((float(t), "".join(vis), "".join(low), float(inside["h"][0][0, 0]), float(inside["h"][0][0, 1])))
    first = next((q for q in log if q[1]), None)
    if first is None:
        continue
    # how long the head (and nothing else) is in it
    alone = sum(0.05 for q in log if q[1] in ("h",))
    R.append((len(first[1]), -alone, first, (v, t0, w, turn, b)))
R.sort(key=lambda q: (-(len(q[2][2])), q[3][0]))
for q in R[:14]:
    print(q[3], "first seen %.2f as %s (by height %s) at x %.2f y %.2f" % q[2][:1] if False else (q[3], "first %.2f sees %-5s by height %-5s head at x %.2f y %.2f" % (q[2][0], q[2][1], q[2][2], q[2][3], q[2][4]), "head alone %.2f s" % -q[1]))
