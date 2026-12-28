"""Does the head ever look dead still? For every moment in view: how far a point at the crown and one at the brow move within the next 2 (and 1) seconds, in mm and in pixels of the 1920 picture"""
import sys
from common import *
_C = np.load("C:/Nerodyn/story-film/person/work/cam.npz")
a, b = float(sys.argv[1]), float(sys.argv[2])
g = P.rig()
i = g.i["head"]
T = np.arange(a, b, 0.1)
X = []
for t in T:
    p = P.act(float(t))
    R, q = P.globals_of(p)
    h = g.head[i]
    X.append([R[i] @ (h + np.array([0, 0, 0.20])) + q[i], R[i] @ (h + np.array([0, 0.11, 0.10])) + q[i], R[g.i["spine5"]] @ g.head[g.i["spine5"]] + q[g.i["spine5"]], R[g.i["pelvis"]] @ g.head[g.i["pelvis"]] + q[g.i["pelvis"]]])
X = np.array(X)
for w in (1.0, 2.0):
    n = int(round(w / 0.1))
    D = np.array([[np.linalg.norm(X[k:k + n + 1, j] - X[k, j], axis=1).max() * 1000 for j in range(4)] for k in range(len(T) - n)])
    m = np.maximum(D[:, 0], D[:, 1])
    k = int(m.argmin())
    print(f"within {w:.0f} s, the least the head moves: {m[k]:.1f} mm from {T[k]:.1f} s; (crown {D[k,0]:.1f}, brow {D[k,1]:.1f}, chest {D[k,2]:.1f}, hips {D[k,3]:.1f})")
    q = np.argsort(m)[:: max(1, len(m) // 12)][:12]
    print("   ", " ".join(f"{T[z]:.1f}:{m[z]:.0f}" for z in sorted(range(0, len(m), max(1, len(m) // 24)))))
