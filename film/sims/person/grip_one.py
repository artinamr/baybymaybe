"""One way of holding, fitted with care and looked at large; kept in work/grip_new.npz. grip_one.py out"""
import sys
from grip_fit import *
ims = []
best = None
for at, cup, goal, prior in (((76, 39.5), 14, (3, 0.75), (0, 30, 35, 55, -5)), ((72, 39.5), 14, (3, 0.75), (0, 30, 35, 55, -5)), ((76, 41), 16, (3, 0.9), (0, 30, 35, 55, -10))):
    K, H = Hold(60, at, 0.0, 0.692), Hand()
    H.curl, H.swing, H.cup = PRIOR.copy(), SWING.copy(), cup
    y = {}
    for q in range(2):
        y[3] = fit_finger(H, K, 1, [] if q == 0 else [2, 4])
        y[2] = fit_finger(H, K, 0, [3])
        y[4] = fit_finger(H, K, 2, [3])
        y[5] = fit_finger(H, K, 3, [4])
    y[1] = fit_thumb(H, K, goal, prior)
    report(H, K)
    print("cost", {k: round(float(v), 1) for k, v in y.items()}, "all", round(float(sum(y.values())), 1), flush=True)
    ims += [views(H, K, "a", 560, 8.0)[i] for i in (0, 2, 4, 5)]
    if best is None or sum(y.values()) < best[0]:
        best = (sum(y.values()), H.curl.copy(), H.swing.copy(), H.thumb.copy(), H.cup, at)
np.savez("../work/grip_new.npz", curl=best[1], swing=best[2], thumb=best[3], cup=best[4], at=best[5], slant=60, radius=0.692)
print(vw.sheet(ims, 4, vw.OUT + sys.argv[1]))
