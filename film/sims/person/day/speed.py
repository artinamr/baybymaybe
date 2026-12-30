"""How fast the picture runs: widths a second at the look-at distance, sideways and in all, and the lens's own speed.   speed.py a b step"""
import sys
from base import *
a, b, st = (float(x) for x in sys.argv[1:4])
def basis(e, l):
    f = P.unit(l - e); r = P.unit(np.cross(f, [0, 0, 1.0])); return r, np.cross(r, f), f
def proj(X, c):
    e, l, fov = c; r, u, f = basis(e, l); v = X - e; z = v @ f; k = 0.5 / np.tan(np.radians(fov / 2))
    return np.stack([v @ r / z * k, v @ u / z * k], -1)
h = 1 / 60
for t in np.arange(a, b + 1e-6, st):
    c0, c1 = CAM.at(t - h), CAM.at(t + h)
    e, l, fov = CAM.at(t); r, u, f = basis(e, l); d = np.linalg.norm(l - e); k = np.tan(np.radians(fov / 2))
    X = np.array([e + f * d + r * d * k * x + u * d * k * 0.56 * y for x in (-.6, 0, .6) for y in (-.6, 0, .6)])
    m = (proj(X, c1) - proj(X, c0)) / (2 * h)
    v = np.linalg.norm(c1[0] - c0[0]) / (2 * h)
    s = abs(m[:, 0]).mean(); n = np.linalg.norm(m, axis=1)
    print(f"{t:7.2f}  sideways {s:4.2f}  all {n.mean():4.2f} max {n.max():4.2f}  lens {v:4.1f} m/s  far {d:4.1f}  {'#' * int(s * 30)}")
