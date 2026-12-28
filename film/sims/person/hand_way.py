"""A hand's way back at the wheel, 60 a second: its speed, and that relative to the wheel, by stroke angle: hand_way.py r|l"""
import math
import sys
from common import *
s = sys.argv[1]
w = P.WHEEL_RATE
a, b = P.TAKE[s], P.ON[s]
X = []
dt = 1 / 60
n = int(round(math.pi / w / dt))
for i in range(-2, n + 3):
    th = i * dt * w
    p = P.helm(th)
    h, e = P.joint(p, "hand_" + s), P.joint(p, "fore1_" + s)
    X.append((math.degrees(th), *h, *e, *P.joint(p, "head")))
X = np.array(X)
v = np.diff(X[:, 1:4], axis=0) / dt
ve = np.diff(X[:, 4:7], axis=0) / dt
sp, se = np.linalg.norm(v, axis=1), np.linalg.norm(ve, axis=1)
ac = np.linalg.norm(np.diff(v, axis=0), axis=1) / dt
for i in range(1, len(v) - 1):
    print(f"th {X[i,0]:6.1f} hand {sp[i]:.2f} m/s  acc {ac[i-1]:5.1f}  elbow {se[i]:.2f}   {'#' * int(sp[i] * 40)}")
