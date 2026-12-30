"""Where the main things stand in the picture (0 to 1, from the left and from the top):  frame.py t t ... [cam=..]"""
import sys
from plan import *
own = next((np.array([float(x) for x in a.split("=")[1].split(",")]) for a in sys.argv if a.startswith("cam=")), None)
for t in [float(a) for a in sys.argv[1:] if "=" not in a]:
    c = cam_of(t) if own is None else own
    v = View(c, 1600, 900)
    def bx(pts):
        q = v.to(pts)
        if q[:, 2].min() < 0.1:
            return "behind"
        a = v.px(q) / [1600, 900]
        return "x %.3f to %.3f  y %.3f to %.3f" % (a[:, 0].min(), a[:, 0].max(), a[:, 1].min(), a[:, 1].max())
    rect = lambda x0, x1, y, z0, z1: [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    out = []
    if 113 < t < 120:
        top = 3.352 - SI.tray(t)
        out += [("card", rect(-7.28, -6.56, 0.02, top, top + 0.5)), ("tray", rect(-7.48, -6.36, -0.22, top - 0.235, top)), ("For you", rect(-7.17, -6.67, -0.22, top - 0.195, top - 0.095))]
    if 120 < t < 132:
        for n, x in zip(("Booking", "Quote", "Invoice"), NL.SHEET_X):
            out.append((n, rect(x - 1.45, x + 1.45, 2.35, 3.81, 6.73)))
        x = NL.SHEET_X[1]
        out += [("  badge", rect(x - 1.2, x - 0.15, 2.33, 4.105, 4.375)), ("  price", rect(x + 0.45, x + 1.2, 2.33, 4.15, 4.33)), ("button", rect(11.62, 11.88, -0.85, 1.93, 2.03))]
        sm = np.array(NL.sam_at(t)[0], float).reshape(-1)[:3]
        out.append(("Sam's", rect(sm[0] - 0.36, sm[0] + 0.36, 0.75, 3.37, 3.87)))
    if t > 142:
        out += [("bubble", rect(-11.8, -6.2, 2.42, 3.86, 6.68)), ("clock", rect(-8.7, 8.7, 12.5, 9.5, 15.9)), ("door", rect(-4.2, 4.2, 15, 0.9, 9.5)), ("lamp", rect(0.94, 1.21, -2.095, 1.65, 1.99))]
        s = np.array([0.0399, 0.9946, 0.0958]) * 4000
        a = v.px(v.to([v.e + s]))[0] / [1600, 900]
        out.append(("sun x %.3f y %.3f" % tuple(a), None))
    P_ = P.act(t)
    L_ = [q for q in body(P_) if q[0] == "limb"]
    out.append(("person", np.concatenate([[q[1], q[2]] for q in L_]) + 0.0))
    out.append(("  head", np.array([L_[12][1] - [0, 0, 0.05], L_[12][2] + [0.09, 0, 0.09], L_[12][2] - [0.09, 0, 0]])))
    print("%.2f  " % t + "  |  ".join(n if p is None else n + " " + bx(p) for n, p in out))
