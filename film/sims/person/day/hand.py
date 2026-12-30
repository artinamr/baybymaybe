"""The right hand (and the left) picture by picture: place, speed, and in the body's own frame.   hand.py a b step"""
import sys
from base import *
a, b, s = (float(x) for x in sys.argv[1:4])
last = None
for t in np.arange(a, b + 1e-6, s):
    p = P.act(float(t)); g = P.rig(); R, tt = P.globals_of(p)
    J = lambda n: R[g.i[n]] @ g.head[g.i[n]] + tt[g.i[n]]
    h, l = J("hand_r"), J("hand_l")
    f = R[g.i["root"]] if "root" in g.i else R[0]
    yaw = np.degrees(np.arctan2(-f[0, 1], f[1, 1]))
    c, q = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    own = lambda v: np.array([c * (v - p.root)[0] + q * (v - p.root)[1], -q * (v - p.root)[0] + c * (v - p.root)[1], v[2]])
    v = "" if last is None else "  %.2f m/s  l %.2f m/s" % (np.linalg.norm(h - last[0]) / s, np.linalg.norm(l - last[1]) / s)
    print("%.3f T %.2f  yaw %6.1f  r hand %6.2f %6.2f %5.2f  own %5.2f %5.2f   l own %5.2f %5.2f %5.2f%s" % (t, t - 118 + 2.7, yaw, *h, *own(h)[:2], *own(l), v))
    last = (h, l)
