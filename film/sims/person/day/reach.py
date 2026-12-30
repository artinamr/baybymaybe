from base import *
import byday as D
g = P.rig()
for t in np.arange(143, 150.01, 0.25):
    p = P.act(float(t)); f = D.six.last
    R, tt = P.globals_of(p)
    J = lambda n, e=False: R[g.i[n]] @ (g.tail if e else g.head)[g.i[n]] + tt[g.i[n]]
    a, b, c = J("arm1_r"), J("fore1_r"), J("hand_r")
    ang = np.degrees(np.arccos(np.clip(P.unit(a - b) @ P.unit(c - b), -1, 1)))
    fo = P.unit(c - b); ha = P.unit(J("f31_r") - c)
    print(f"{t:7.2f} lid {D.lid(t):5.1f}  arm {f.reach.get('r', 0):.3f}  elbow {ang:5.1f}  wrist bent {np.degrees(np.arccos(fo @ ha)):5.1f}  shoulder {np.round(a, 3)} elbow {np.round(b, 3)} wrist {np.round(c, 3)} tip {np.round(J('f23_r', True), 3)}")
