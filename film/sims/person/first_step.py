"""The first steps again from 151.2, one thing changed: first_step.py name mu until [bend [press]] (into work/final/try_NAME)"""
import sys
import time
import numpy as np
from sim import *
import timeline as TM
name, mu, until = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
bend = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
ct.windll.kernel32.SetPriorityClass(ct.windll.kernel32.GetCurrentProcess(), 0x4000)
exec(open("chain.py", encoding="utf-8").read().split("def sea(t):")[1].join(["def sea(t):", ""]).split('if what == "B":')[0])
S = Sim(sub=24, every=5)
S.s.mu = mu
if bend != 1.0:
    z = S.z
    leg = np.zeros(S.n, bool)
    for nm in ("FR", "BR", "FL", "BL"):
        leg[np.unique(z["I_" + nm])] = True
    leg &= S.rest[:, 2] < 0.62
    S.keep["bk"][...] *= np.where(leg[z["BE"][:, 1]], bend, 1.0)
Z, zt = np.load(WORK + "take_end.npy", mmap_mode="r"), np.load(WORK + "take_end_t.npy")
k = int(np.argmin(np.abs(zt - 151.2)))
pa, pb = P.act(float(zt[k - 1])), P.act(float(zt[k]))
S.x[...] = Z[k].astype(float) + pb.root
S.keep["v"][...] = ((Z[k].astype(float) + pb.root) - (Z[k - 1].astype(float) + pa.root)) * 30
S.last = S.lastd = None
x0, v0 = S.x.copy(), S.keep["v"].copy()
S.frame(pb, sub=1)
S.x[...], S.keep["v"][...] = x0, v0
X, T = [], []
t0 = time.time()
for i in range(1, int(round((until - zt[k]) * 30)) + 1):
    t = float(zt[k]) + i / 30
    S.breeze = sea(t)
    S.frame(P.act(t))
    X.append((S.x - S.last[3]).astype(np.float32)); T.append(t)
np.save(WORK + f"try_{name}.npy", np.array(X)); np.save(WORK + f"try_{name}_t.npy", np.array(T))
print("done", name, len(X), round(time.time() - t0), "s")
