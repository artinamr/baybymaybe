"""Is every moment outside the lamp scene the same to the last bit as in the film before (person_before2.py, byday_before2.py), and what moved inside it?"""
import sys
sys.argv = sys.argv[:1]
from lamp_steps import *
if __name__ == "__main__":
    n = 0; worst = 0
    for t in list(np.arange(0.3, 113, 4.7)) + list(np.arange(81.3, 83.2, 0.16)) + list(np.arange(113.6, 131.2, 0.55)) + [118.0, 118.3, 125.55, 129.783] + list(np.arange(151.6, 153.0, 0.1)) + list(np.arange(153.0, 160.01, 0.7)):
        t = float(t); a = P.shapes(P.act(t), fo); b = O.shapes(old_pose(t), fo_old); d = max(np.abs(a[k] - b[k]).max() for k in a) * 1000; n += 1; worst = max(worst, d)
        if d > 0: print("%.3f changed by %.9f mm" % (t, d))
    print(n, "moments compared outside the lamp scene; the most any point moved: %.9f mm" % worst)
    zone = lambda k: None
    for t in (144.6, 147.1, 148.2, 149.4, 150.0, 151.0, 151.3):
        a = P.shapes(P.act(t), fo); b = O.shapes(old_pose(t), fo_old); r = []
        for k in a:
            d = np.linalg.norm(a[k] - b[k], axis=1) * 1000; V_ = fg[k]["V"]; L_ = (np.sign(V_[:, 0]) == LEFT) & (np.abs(V_[:, 0]) > 0.13) & (V_[:, 2] > 0.75) if k in ("hands", "cuffs", "cloth") else np.zeros(len(V_), bool)
            if d.max() > 1e-6: r.append("%s %.1f (left arm %.1f)" % (k, d[~L_].max() if (~L_).any() else 0, d[L_].max() if L_.any() else 0))
        print("%.1f  mm:" % t, "  ".join(r))
