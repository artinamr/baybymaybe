"""Between the belt and the shirt that goes into it: how wide the slit is, all round, at moments of the film."""
import sys
import numpy as np
from common import *
Z = np.load("C:/Nerodyn/story-film/person/work/final/garb.npz")
FG, F, g = P.figure(), P.Folds(), P.rig()
b = FG["belt"]["V"]
print("belt: z %.4f to %.4f" % (b[:, 2].min(), b[:, 2].max()), "rings", len(b))
bz = np.unique(np.round(b[:, 2], 4)); print("heights", bz)
c = FG["cloth"]["V"]
edge = np.unique(np.concatenate([Z["I_SF"][0], Z["I_SB"][0]]))
print("shirt's held edge: z %.4f to %.4f" % (c[edge, 2].min(), c[edge, 2].max()), len(edge))
tr = np.unique(np.concatenate([Z["I_" + n][0] for n in ("FR", "FL", "BR", "BL")]))
print("trousers' top: z %.4f to %.4f" % (c[tr, 2].min(), c[tr, 2].max()))
mid = np.array([0, 0.032])
def polar(v):
    d = v[:, :2] - mid
    return np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 360, np.hypot(*d.T)
ab, rb = polar(b)
ae, re = polar(c[edge]); at, rt = polar(c[tr])
for a in range(0, 360, 30):
    k = np.abs((ab - a + 180) % 360 - 180) < 4
    e = np.abs((ae - a + 180) % 360 - 180) < 4
    q = np.abs((at - a + 180) % 360 - 180) < 4
    print("%3d deg: belt from %.1f to %.1f mm out, shirt edge at %.1f, trousers' edge at %.1f" % (a, 1000 * rb[k].min(), 1000 * rb[k].max(), 1000 * re[e].mean(), 1000 * rt[q].mean()))
