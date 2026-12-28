"""When the person is in the picture, and how large: seen.py t0 t1 step"""
import sys
from common import *
C = np.load("C:/Nerodyn/story-film/person/work/cam.npz")
a, b, st = (float(x) for x in sys.argv[1:4])
for t in np.arange(a, b, st):
    c = C["c"][np.abs(C["t"] - t).argmin()]
    cam = vw.Cam(c[:3], c[3:6], c[6], (1920, 1080))
    q = cam.px(np.array([[x, y, z] for x in (-0.55, 0.55) for y in (-2.4, -1.6) for z in (0.9, 2.7)]))
    ok = q[:, 2] > 0
    if not ok.all():
        print(round(t, 2), "behind the lens"); continue
    lo, hi = q[:, :2].min(0), q[:, :2].max(0)
    inside = hi[0] > 0 and lo[0] < 1920 and hi[1] > 0 and lo[1] < 1080
    print(round(t, 2), "eye", np.round(c[:3], 1), "in the picture" if inside else "OUT", "x", lo[0].round(), hi[0].round(), "y", lo[1].round(), hi[1].round())
