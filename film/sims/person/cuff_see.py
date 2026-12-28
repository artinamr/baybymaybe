"""How much of each knitted cuff shows below the sleeve's blouse, along the forearm in mm, and how far it is from there to the wrist. cuff_see.py t ..."""
import sys
import numpy as np
from common import *
Z = np.load("C:/Nerodyn/story-film/person/work/final/garb.npz")
FG, F, g = P.figure(), P.Folds(), P.rig()
T = [float(a) for a in sys.argv[1:]] or [80.8, 82.0, 82.3, 82.5, 82.7, 83.0, 83.4, 84.5, 88.2, 93.2, 97.8, 148.4, 149.4, 149.9, 150.6, 151.2, 152.3, 152.8, 153.2, 153.7, 156.0, 159.5]
q = len(FG["cuffs"]["V"]) // 2
K = 240
for t in T:
    p = P.act(t)
    X = P.shapes(p, F)
    R, S = P.globals_of(p)
    row = ["%7.2f  down %.2f %.2f " % (t, *P.cuffs_down(p.cloth))]
    for s, sd in enumerate("RL"):
        c = X["cuffs"][s * q:(s + 1) * q].reshape(-1, K, 3)
        i = g.i["hand_" + sd.lower()]
        wr = R[i] @ g.head[i] + S[i]
        a = c[0].mean(0)
        ax = P.unit(wr - a)
        v = X["cloth"][np.unique(Z["I_A" + sd])]
        h, r = (v - a) @ ax, np.linalg.norm((v - a) - ((v - a) @ ax)[:, None] * ax, axis=1)
        end = ((c[9] - a) @ ax).mean()
        m = r < 0.12
        row.append("%s blouse to %3.0f, cuff to %3.0f, wrist at %3.0f" % (sd, 1000 * np.percentile(h[m], 99.5), 1000 * end, 1000 * ((wr - a) @ ax)))
    print("   ".join(row), flush=True)
