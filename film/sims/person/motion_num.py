"""Where head, hips, hands and feet are, 60 times a second through the whole film: motion_num.py [out] (NEW chooses the set)"""
import sys
import time
from common import *
FPS = 60
g = P.rig()
T = np.round(np.arange(-4 * FPS, 160 * FPS + 1) / FPS, 6)
N = [("head", True), ("spine5", True), ("pelvis", False), ("hand_l", False), ("hand_r", False), ("f33_l", True), ("f33_r", True), ("foot_l", False), ("foot_r", False), ("toe_l", True), ("toe_r", True), ("shin1_l", False), ("shin1_r", False), ("fore1_l", False), ("fore1_r", False)]
X = np.empty((len(T), len(N), 3))
t0 = time.time()
for k, t in enumerate(T):
    R, p = P.globals_of(P.act(float(t)))
    for j, (n, end) in enumerate(N):
        i = g.i[n]
        X[k, j] = R[i] @ (g.tail[i] if end else g.head[i]) + p[i]
out = sys.argv[1] if len(sys.argv) > 1 else "C:/Nerodyn/story-film/person/work/motion.npz"
np.savez(out, t=T, x=X, names=np.array([n for n, _ in N]))
print(out, X.shape, round(time.time() - t0), "s")
