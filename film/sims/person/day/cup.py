"""The hand's skin against the cup's lip, and the body against the button's stalk and foot (mm).   cup.py a b step"""
from base import *
from flat import *
from plan import body
a, b, st = (float(q) for q in sys.argv[1:4])
B = NL.BTN
prof = np.array([(0.1060, -0.003), (0.1104, -0.002), (0.1116, 0.0020), (0.1140, 0.0038), (0.1172, 0.0040), (0.1190, 0.0022), (0.1184, -0.0010)])
ph = np.linspace(0, 2 * np.pi, 180, endpoint=False)
dense = np.concatenate([p0 + (p1 - p0) * np.linspace(0, 1, 5)[:, None] for p0, p1 in zip(prof[:-1], prof[1:])])
ring = np.concatenate([np.stack([q[0] * np.cos(ph), q[0] * np.sin(ph), np.full(len(ph), q[1])], 1) for q in dense])
LIP = np.asarray(B["c"]) + ring @ np.stack([B["right"], B["up"], B["out"]])
path = np.asarray(B["path"])
for t in np.arange(a, b + 1e-6, st):
    q = P.act(float(t)); G = P.globals_of(q)
    x = P.carry(P.blend(P.dual(*G), mi, mw), mv)
    rel = (x - B["c"]) @ np.stack([B["right"], B["up"], B["out"]], 1)
    r_ = np.hypot(rel[:, 0], rel[:, 1])
    over = (r_ > 0.1060) & (r_ < 0.1190)
    d = np.sqrt(((x[:, None, :] - LIP[None, ::3, :]) ** 2).sum(-1)).min(1)
    low = rel[over, 2].min() * 1000 if over.any() else np.nan
    best = []
    for l in body(q):
        if l[0] != "limb": continue
        u = np.linspace(0, 1, 15)[:, None]
        p = l[1] * (1 - u) + l[2] * u
        rr = l[3] * (1 - u[:, 0]) + l[4] * u[:, 0]
        dd = np.sqrt(((p[:, None, :] - path[None]) ** 2).sum(-1)) - rr[:, None] - 0.0165
        best.append(dd.min())
    print("%.2f  over the lip: lowest skin %.1f mm above its plane (lip 4.0), nearest %.1f   body to stalk %.0f mm" % (t, low, d.min() * 1000, np.sort(best)[0] * 1000), " all but the hand", round(float(np.sort(np.array(best)[:14])[0] * 1000)))
