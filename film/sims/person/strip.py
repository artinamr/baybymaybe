"""The acting as the film's camera sees it, the clothes only hung on it: strip.py out t0 t1 n [eye x,y,z from the person] [table]"""
import sys
import numpy as np
from common import *
_C = np.load("C:/Nerodyn/story-film/person/work/cam.npz")
cam_at = lambda t: _C["c"][np.abs(_C["t"] - t).argmin()]
fg = P.figure()
OLDF = None


class Hung:
    takes = {}

    def at(self, tags, v):
        return v


def lathe(prof, n=40):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.concatenate([np.c_[r * np.cos(a), r * np.sin(a), np.full(n, z)] for r, z in prof])
    j = np.arange(n)
    F = np.concatenate([np.stack([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j], 1) for i in range(len(prof) - 1)])
    return V, F


def table():
    T, L = np.array([1.25, -2.05, 0.9]), np.array([1.075, -2.095, 0.9])
    a = np.radians(np.linspace(90, -4, 14))
    return [(v + o, f) for (v, f), o in (
        (lathe([(1e-3, 0.74), (0.43, 0.735), (0.43, 0.715), (1e-3, 0.712)]), T), (lathe([(0.03, 0.70), (0.026, 0.1), (0.26, 0.012), (0.268, 0)]), T),
        (lathe([(1e-3, 0.756), (0.076, 0.752), (0.078, 0.741)]), L), (lathe([(0.0075, 0.755), (0.0075, 1.066)], 12), L),
        (lathe(np.stack([np.maximum(0.132 * np.cos(a), 1e-3), 0.970 + 0.098 * np.sin(a)], 1)), L), (lathe([(0.011, 1.064), (0.0145, 1.075), (0.007, 1.087), (1e-3, 1.0875)], 16), L))]


def wheel(th):
    """The ship's wheel: rim, handles, hub (th in degrees, clockwise)."""
    H = P.HUB
    n = 72
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    out = []
    V = np.concatenate([np.c_[r * np.sin(a), np.full(n, y), r * np.cos(a)] for r, y in ((0.465, -0.045), (0.605, -0.045), (0.605, 0.045), (0.465, 0.045))]) + H
    j = np.arange(n)
    F = np.concatenate([np.stack([i * n + j, i * n + (j + 1) % n, ((i + 1) % 4) * n + (j + 1) % n, ((i + 1) % 4) * n + j], 1) for i in range(4)])
    out.append((V, F))
    for k in range(8):
        b = np.radians(th + 45 * k)
        d = np.array([np.sin(b), 0, np.cos(b)])
        out.append(bar(H + d * 0.731, d, half=0.095, r=0.019, n=12))
        out.append(bar(H + d * 0.30, d, half=0.20, r=0.028, n=12))
    out.append(bar(H, np.array([0, 1.0, 0]), half=0.06, r=0.134, n=24))
    return out


def shot(t, eye=None, res=(300, 470), fov=None, up=0.93, with_=(), p=None, tall=2.15):
    p = P.act(t) if p is None else p
    s = P.shapes(p, Hung())
    c = np.array([p.root[0], p.root[1], P.FLOOR + up])
    e = cam_at(t)[:3] if eye is None else c + np.array(eye, float)
    d = np.linalg.norm(e - c)
    f = np.degrees(2 * np.arctan(tall / 2 / d)) if fov is None else fov
    pp = [(s[n], fg[n]["F"]) for n in fg]
    if "table" in with_:
        pp += table()
    if "wheel" in with_:
        import timeline as TM
        pp += wheel(np.degrees(TM.wheel(t)) if p is None or not hasattr(shot, "th") else shot.th)
    return vw.draw(vw.Cam(e, c, f, res), pp, lamp=tuple(c + np.array([-1.0, -2.2, 3.2])), lampat=tuple(c), key=1.8, shadow=1000)


if __name__ == "__main__":
    a, b, n = float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
    eye = np.array([float(x) for x in sys.argv[5].split(",")]) if len(sys.argv) > 5 and "," in sys.argv[5] else None
    w = tuple(x for x in sys.argv[5:] if "," not in x)
    print(vw.sheet([shot(float(t), eye, with_=w) for t in np.linspace(a, b, n)], min(n, 7), vw.OUT + sys.argv[1]))
