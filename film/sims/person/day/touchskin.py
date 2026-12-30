"""How the hand's own skin lies to what it touches, in the film's own pose (mm; minus: into it).   touchskin.py card|send a b step"""
from base import *
from flat import *
import byday as D
which = sys.argv[1]; a, b, st = (float(q) for q in sys.argv[2:5])
def skin(t):
    q = P.act(float(t)); G = P.globals_of(q)
    return P.carry(P.blend(P.dual(*G), mi, mw), mv)
ARM = np.where(BW[me][:, [g.i[n] for n in ("fore1_r", "fore2_r") if n in g.i]].sum(1) > 0.5)[0]
def box(p, lo, hi):
    c, h_ = (np.array(lo) + hi) / 2, (np.array(hi) - lo) / 2
    q = np.abs(p - c) - h_
    return (np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0)) * 1000
for t in np.arange(a, b + 1e-6, st):
    x = skin(t)
    if which == "card":
        up = D._rise(float(t)); z = 1.9875 + up - 0.004 * np.exp(-(((t - 118.0) / 0.10) ** 2))
        d = box(x, (-7.28, -0.008, z - 0.50), (-6.56, 0.048, z))
        top = 3.352 - NL.tray(float(t))
        e = np.minimum(box(x, (-7.48, -0.22, top - 0.026), (-6.36, 0.35, top)), box(x, (-7.48, -0.22, top - 0.235), (-6.36, -0.194, top)))
        print("%.2f  card: fingers %s  thumb %.0f  palm %.0f  arm %.0f   tray %.0f   tips at y %s x %s" % (t, " ".join("%.1f" % d[FG[n]].min() for n in (2, 3, 4, 5)), d[FG[1]].min(), d[PALM].min(), d[ARM].min(), e.min(),
              " ".join("%.3f" % x[TIP[n], 1].max() for n in (2, 3, 4, 5)), " ".join("%.2f" % x[TIP[n], 0].mean() for n in (2, 5))))
    else:
        B = NL.BTN
        press = 0.0045 * np.exp(-(((t - NL.B["send"]) / 0.10) ** 2))
        q = x - (np.asarray(B["c"]) - np.asarray(B["out"]) * press)
        p = np.stack([q @ B["right"], q @ B["up"], q @ B["out"]], 1)
        r_ = np.hypot(p[:, 0], p[:, 1]); hgt = np.where(r_ < 0.1059, 0.015 * np.maximum(1 - (r_ / 0.106) ** 2, 0) ** 0.8, np.nan)
        d = np.where(r_ < 0.1059, p[:, 2] - hgt, np.hypot(r_ - 0.106, np.maximum(p[:, 2], 0))) * 1000
        print("%.2f  glass: fingers %s  thumb %.0f  palm %.1f  arm %.0f" % (t, " ".join("%.1f" % d[FG[n]].min() for n in (2, 3, 4, 5)), d[FG[1]].min(), d[PALM].min(), d[ARM].min()))
