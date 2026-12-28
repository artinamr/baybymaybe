"""How tall the person is in the 1920 x 1080 picture, and where. tall.py t0 t1 step"""
import sys
import numpy as np
from common import *
import view as vw
C = np.load("C:/Nerodyn/story-film/person/work/cam.npz")
a, b, st = (float(x) for x in sys.argv[1:4])
F, fg = P.Folds(), P.figure()
def cam(t):
    x = (t - C["t"][0]) * 30
    i = min(max(int(np.floor(x)), 0), len(C["t"]) - 2)
    u = min(max(x - i, 0), 1)
    return C["c"][i] * (1 - u) + C["c"][i + 1] * u
for t in np.arange(a, b + 1e-9, st):
    c = cam(float(t))
    e, at, fov = c[:3], c[3:6], c[6]
    q = vw.Cam(e, at, fov, (1920, 1080))
    X = P.shapes(P.act(float(t)), F)
    v = np.concatenate([X["head"], X["boots"], X["hands"]])
    o = q.px(v)
    p, ok = o[:, :2], o[:, 2] > 0
    if not ok.any():
        print("%7.2f behind the camera" % t); continue
    lo, hi = p[ok].min(0), p[ok].max(0)
    print("%7.2f  %5.0f tall, x %5.0f to %5.0f, y %5.0f to %5.0f" % (t, hi[1] - lo[1], lo[0], hi[0], lo[1], hi[1]))
