"""How straight the left arm is while it lets go, for several ways back (BACK_l): left_reach.py "far,t0,t1" ...  (before the fall only: to 81.40)"""
import sys
from common import *
import timeline as TM
from strip import cam_at
from left_try import px
def row(tag):
    out = []
    for t in np.arange(81.0, 81.401, 0.05):
        p = P.act(float(t))
        S, E, W = (P.joint(p, n + "l") for n in ("arm1_", "fore1_", "hand_"))
        out.append(np.linalg.norm(W - S) / (np.linalg.norm(E - S) + np.linalg.norm(W - E)))
    print("%-22s" % tag, " ".join("%.3f" % v for v in out))
print(" " * 22, " ".join("%5.2f" % t for t in np.arange(81.0, 81.401, 0.05)))
row("as published " + ",".join(map(str, P.BACK["l"])))
for a in sys.argv[1:]:
    P.BACK = dict(P.BACK, l=tuple(float(v) for v in a.split(",")))
    row(a)
