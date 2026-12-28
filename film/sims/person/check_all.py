"""Before anything goes to the film: moments from the whole part, out of order. Finite, no spikes, how far the cloth is from the hung shape, how long it takes."""
import sys
import time
import numpy as np
from common import *
fg, fo = P.figure(), P.Folds()
q = fg["cloth"]
E = np.unique(np.sort(np.concatenate([q["F"][:, [i, (i + 1) % 4]] for i in range(4)]), 1), axis=0)
E = E[E[:, 0] != E[:, 1]]
L0 = np.linalg.norm(q["V"][E[:, 0]] - q["V"][E[:, 1]], axis=1)
rng = np.random.default_rng(3)
ts = np.concatenate([np.linspace(-4, 0.3, 18), np.linspace(1, 80, 24), np.linspace(81.05, 98.9, 24), np.linspace(100, 145, 8), np.linspace(146, 160, 40)])
rng.shuffle(ts)
bad, slow, worst = 0, 0, (0, 0)
for t in ts:
    t0 = time.time()
    p = P.act(float(t))
    s = P.shapes(p, fo)
    slow = max(slow, time.time() - t0)
    ok = all(np.isfinite(v).all() for v in s.values())
    u = fo.at(p.cloth, q["V"])
    far = np.abs(u - q["V"]).max()
    x = s["cloth"]
    st = np.linalg.norm(x[E[:, 0]] - x[E[:, 1]], axis=1) - L0 * 1.0
    if st.max() > worst[0]:
        worst = (float(st.max()), float(t))
    low = min(v[:, 2].min() for v in s.values()) - P.FLOOR
    if not ok or far > 0.25 or st.max() > 0.03 or low < -0.02:
        bad += 1
        print("LOOK AT", round(float(t), 2), "finite", ok, "far", round(float(far), 3), "longest stretch", round(float(st.max()), 4), "lowest", round(float(low), 4))
print(len(ts), "moments,", bad, "to look at; slowest", round(slow, 2), "s; most stretched thread", round(worst[0] * 1000, 1), "mm at", round(worst[1], 2))
sys.exit(1 if bad else 0)
