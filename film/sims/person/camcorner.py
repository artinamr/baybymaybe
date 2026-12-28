"""Corners in the film's camera (work/cam.npz, thirty a second): where its speed or its turn changes from one picture to the next. camcorner.py t0 t1"""
import sys
import numpy as np
C = np.load("C:/Nerodyn/story-film/person/work/cam.npz")
t, c = C["t"], C["c"]
a, b = float(sys.argv[1]), float(sys.argv[2])
F = c[:, 3:6] - c[:, :3]
F = F / np.linalg.norm(F, axis=1, keepdims=True)
f = 960 / np.tan(np.radians(c[:, 6]) / 2)
# how far a far point goes over the picture (px a 60th), and how much that changes (px a 60th squared)
yaw, pitch = np.arctan2(F[:, 0], F[:, 1]), np.arcsin(F[:, 2])
v = np.stack([np.gradient(np.unwrap(yaw)), np.gradient(pitch)], 1) * f[:, None] / 2
d = np.linalg.norm(np.diff(v, axis=0), axis=1) / 2
w = np.linalg.norm(np.gradient(c[:, :3], axis=0), axis=1) * 30
q = np.linalg.norm(np.diff(np.gradient(c[:, :3], axis=0), axis=0), axis=1) * 900
m = (t[:-1] >= a) & (t[:-1] <= b)
for name, y, u in (("turning, px a 60th squared", d, ""), ("moving, m/s2", q, "")):
    i = np.where(m)[0]
    k = i[np.argsort(-y[i])][:12]
    print(name, "middle %.3f:" % np.median(y[i]), ", ".join("%.2f at %.2f" % (y[j], t[j]) for j in sorted(k)))
