"""The film's camera at a moment, turned to one joint and closer: prints cam=... for close.py. python zoom_at.py 157.0 foot_r 6 [dx,dz]"""
import os, sys
sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
sys.path.insert(0, os.environ.get("NEW", "C:/Nerodyn/story-film/person/lab"))
import numpy as np
import person as P
t, j, k = float(sys.argv[1]), sys.argv[2], float(sys.argv[3])
d = np.load("C:/Nerodyn/story-film/person/work/cam.npz")
c = np.array([np.interp(t, d["t"], d["c"][:, i]) for i in range(7)])
x = np.array(P.joint(P.act(t), j), float)
if len(sys.argv) > 4:
    dx, dz = (float(q) for q in sys.argv[4].split(","))
    x += (dx, 0, dz)
print("cam=" + ":".join("%.4f" % q for q in (*c[:3], *x, c[6] / k)))
