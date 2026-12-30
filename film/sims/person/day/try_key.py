"""How fast the picture runs with other keys.   try_key.py t0 t1 "119.8:x,y,z,x,y,z,fov" ... (each argument is one try; several keys in one try with /)"""
import sys
from base import *
import camera as C
def basis(e, l):
    f = P.unit(l - e); r = P.unit(np.cross(f, [0, 0, 1.0])); return r, np.cross(r, f), f
def proj(X, c):
    e, l, fov = c; r, u, f = basis(e, l); v = X - e; z = v @ f; k = 0.5 / np.tan(np.radians(fov / 2))
    return np.stack([v @ r / z * k, v @ u / z * k], -1)
def run(t):
    h = 1 / 60
    c0, c1 = C.at(t - h), C.at(t + h); e, l, fov = C.at(t); r, u, f = basis(e, l); d = np.linalg.norm(l - e); k = np.tan(np.radians(fov / 2))
    X = np.array([e + f * d + r * d * k * x + u * d * k * 0.56 * y for x in (-.6, 0, .6) for y in (-.6, 0, .6)])
    m = (proj(X, c1) - proj(X, c0)) / (2 * h)
    return abs(m[:, 0]).mean(), np.linalg.norm(c1[0] - c0[0]) / (2 * h)
L = C.K
import copy
keep = copy.deepcopy(L)
a, b = float(sys.argv[1]), float(sys.argv[2])
for q in sys.argv[3:]:
    L[:] = copy.deepcopy(keep)
    if q != "-":
        for one in q.split("/"):
            t, v = one.split(":")
            t = float(t); v = [float(x) for x in v.split(",")]
            L[:] = [k for k in L if abs(k[0] - t) > 0.21]
            L.append((t, *v) if not isinstance(keep[0][1], (tuple, list)) else (t, tuple(v[:3]), tuple(v[3:6]), v[6]))
            L.sort(key=lambda k: k[0])
    C.T_, C.V_, C.M_ = C.build()
    r = [(round(float(t), 2), *run(float(t))) for t in np.arange(a, b + 1e-6, 0.1)]
    print(q)
    print("   sideways", " ".join("%.2f" % x[1] for x in r), "  most", "%.2f at %.1f" % max((x[1], x[0]) for x in r), "  lens at most %.1f m/s" % max(x[2] for x in r))
