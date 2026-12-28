"""The lamp and the first steps in numbers: lamp_num.py t0 t1 every"""
import sys
from common import *
a = [float(v) for v in sys.argv[1:]] or [148.2, 153.2, 2]
g = P.rig()
T = np.arange(int(round(a[0] * 60)) - 1, int(round(a[1] * 60)) + 2) / 60
N = ["pelvis", "head", "hand_r", "hand_l", "foot_l", "foot_r"]
X = np.empty((len(T), len(N), 3))
for k, t in enumerate(T):
    R, q = P.globals_of(P.act(float(t)))
    for j, n in enumerate(N):
        X[k, j] = R[g.i[n]] @ g.head[g.i[n]] + q[g.i[n]]
S = np.linalg.norm(np.gradient(X, 1 / 60, axis=0), axis=2)
A = np.linalg.norm(np.gradient(np.gradient(X, 1 / 60, axis=0), 1 / 60, axis=0), axis=2)
print("   t    | " + " | ".join(f"{n:7s} x     y     z   m/s m/s2" for n in N))
for k in range(1, len(T) - 1, int(a[2])):
    print(f"{T[k]:7.3f} | " + " | ".join(f"{X[k,j,0]:6.3f} {X[k,j,1]:6.3f} {X[k,j,2]:6.3f} {S[k,j]:5.2f} {A[k,j]:4.0f}" for j in range(len(N))))
