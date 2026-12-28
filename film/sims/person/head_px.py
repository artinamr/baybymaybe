"""
How still the head LOOKS: in the film's own picture (1920 wide), with the camera held where it is in the middle of each
window, how far the head (and the shoulders, hands) travels in the picture within two seconds, and the longest time it stays
within one and a half pixels.   python head_px.py t0 t1 [seconds 2]
"""
import sys
import math
import numpy as np
from common import *
C = np.load("C:/Nerodyn/story-film/person/work/cam.npz")
a, b = float(sys.argv[1]), float(sys.argv[2])
win = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
R = 15
T = np.arange(int(round((a - win) * R)), int(round((b + win) * R)) + 1) / R
N = ["head", "spine5", "hand_l", "hand_r", "pelvis"]
X = np.array([[P.joint(P.act(float(t)), n, True) for n in N] for t in T])


def cam(t):
    c = C["c"][np.abs(C["t"] - t).argmin()]
    e, l, f = c[:3], c[3:6], c[6]
    F = P.unit(l - e)
    r = P.unit(np.cross(F, [0, 0, 1.0]))
    u = np.cross(r, F)
    k = 960 / math.tan(math.radians(f) / 2)
    return e, F, r, u, k


def put(c, x):
    e, F, r, u, k = c
    d = x - e
    z = d @ F
    return np.stack([d @ r / z * k, d @ u / z * k], -1), z


print("   t    size px | head goes, px in %.1f s: across  up | shoulders | hands l, r | hips" % win)
low = []
for t in np.arange(a, b + 1e-6, 0.5):
    m = (T >= t - win / 2 - 1e-6) & (T <= t + win / 2 + 1e-6)
    c = cam(t)
    p, z = put(c, X[m])
    size = 1.75 * c[4] / z[:, 0].mean()
    g = np.ptp(p, axis=0)
    # the longest stretch round here in which the head stays within 1.5 px
    q, _ = put(c, X[:, 0])
    i = int(np.argmin(abs(T - t)))
    j = i
    while j + 1 < len(T) and np.ptp(q[i:j + 2], axis=0).max() < 1.5:
        j += 1
    low.append((T[j] - T[i], t))
    print("%7.2f %6.0f | %5.1f %5.1f | %5.1f %5.1f | %5.1f %5.1f, %5.1f %5.1f | %5.1f %5.1f | head within 1.5 px for %.1f s" % (t, size, *g[0], *g[1], *g[2], *g[3], *g[4], T[j] - T[i]))
print("longest within 1.5 px:", [(round(float(x), 1), round(float(t), 1)) for x, t in sorted(low, reverse=True)[:5]])
