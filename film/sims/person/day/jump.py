"""The body picture by picture: pelvis, feet, how stretched the legs are.   jump.py a b [step]"""
import sys
from base import *
a, b = float(sys.argv[1]), float(sys.argv[2]); s = float(sys.argv[3]) if len(sys.argv) > 3 else 1 / 60
for t in np.arange(a, b + 1e-6, s):
    p = P.act(float(t)); g = P.rig(); R, tt = P.globals_of(p)
    J = lambda n, end=False: R[g.i[n]] @ (g.tail if end else g.head)[g.i[n]] + tt[g.i[n]]
    leg = lambda k: np.linalg.norm(J("leg1_" + k) - J("foot_" + k))
    print("%.3f  T %.3f  pelvis %7.4f %7.4f %7.4f  l foot %7.3f %7.3f %6.3f  r foot %7.3f %7.3f %6.3f  legs %.3f %.3f" % (t, t - 118 + 2.7, *p.root, *J("foot_l"), *J("foot_r"), leg("l"), leg("r")))
