"""Which parts of the person are in the picture, moment by moment.   enter.py a b step   (h head, n neck, s shoulders, c chest, p hips, k knees, f feet; '.' = outside, capital = one of the two; and where the middle of the body is)"""
import sys
from plan import *
def row(t, P_=None):
    p = P.act(t) if P_ is None else P_
    c = cam_of(t)
    v = View(c, 1600, 900)
    g = P.rig(); R, tt = P.globals_of(p)
    J = lambda n, end=False: R[g.i[n]] @ (g.tail if end else g.head)[g.i[n]] + tt[g.i[n]]
    kn = "shin1" if "shin1_l" in g.i else "leg2"
    pts = dict(h=[J("head", True)], n=[J("head")], s=[J("arm1_l"), J("arm1_r")], c=[J("spine4")], p=[J("leg1_l"), J("leg1_r")], k=[J(kn + "_l"), J(kn + "_r")], f=[J("foot_l"), J("foot_r")])
    out = ""
    for k, q in pts.items():
        a = v.to(np.array(q))
        z = a[:, 2] > 0.1
        u = v.px(a) / [1600, 900]
        ins = z & (u[:, 0] > 0) & (u[:, 0] < 1) & (u[:, 1] > 0) & (u[:, 1] < 1)
        out += k if ins.all() else (k.upper() if ins.any() else ".")
    m = v.px(v.to(np.array([J("spine4"), J("head", True)]))) / [1600, 900]
    return out, m, p
if __name__ == "__main__":
    a, b, s = (float(x) for x in sys.argv[1:4])
    for t in np.arange(a, b + 1e-6, s):
        o, m, p = row(float(t))
        print(f"{t:7.2f}  {o}   chest at x {m[0, 0]:.2f} y {m[0, 1]:.2f}   head top y {m[1, 1]:.2f}   pelvis {p.root[0]:.2f} {p.root[1]:.2f}")
