"""take_end = what was there up to 151.2, then a try that went on from there: splice.py try_NAME"""
import os
import sys
from common import *
A, At = np.load(WORK + "take_end.npy"), np.load(WORK + "take_end_t.npy")
B, Bt = np.load(WORK + sys.argv[1] + ".npy"), np.load(WORK + sys.argv[1] + "_t.npy")
k = int(np.argmin(np.abs(At - Bt[0])))
assert abs(At[k] - Bt[0]) < 1e-6 and len(A) - k == len(B), (At[k], Bt[0], len(A) - k, len(B))
if not os.path.exists(WORK + "take_end_before.npy"):
    np.save(WORK + "take_end_before.npy", A)
    np.save(WORK + "take_end_before_t.npy", At)
X, T = np.concatenate([A[:k], B]), np.concatenate([At[:k], Bt])
np.save(WORK + "new_end.npy", X); np.save(WORK + "new_end_t.npy", T)
os.replace(WORK + "new_end.npy", WORK + "take_end.npy"); os.replace(WORK + "new_end_t.npy", WORK + "take_end_t.npy")
q = P.figure()["cloth"]
last = None
for i in range(k - 4, k + 12):
    p = P.act(float(T[i]))
    u = P.uncarry(P.blend(P.dual(*P.globals_of(p)), q["I"], q["W"]), X[i].astype(float) + p.root)
    if last is not None:
        d = np.linalg.norm(u - last, axis=1) * 1000
        print(round(float(T[i]), 3), "moved in a frame, mm: half", round(float(np.median(d)), 2), "99%", round(float(np.quantile(d, 0.99)), 2), "most", round(float(d.max()), 2))
    last = u
print(len(X), T[0], T[-1])
