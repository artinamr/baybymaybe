"""Trembling, old takes (v1) against the new: how far each point leaves the smooth way it is on, in the rest pose, by frequency (over 3 a second = trembling)."""
import sys
import os
import numpy as np
from common import *
import timeline as TM
q = P.figure()["cloth"]
pose = {"off": lambda t: P.act(TM.LET_GO + t), "stand": lambda t: P.stand(t % P.STAND_CYCLE), "end": P.act, "helm": P.helm}
pick = np.arange(0, len(q["V"]), 9)
def run(d, name, a, b):
    f = WORK + d + f"take_{name}"
    if not os.path.exists(f + ".npy"):
        return
    X, T = np.load(f + ".npy", mmap_mode="r"), np.load(f + "_t.npy")
    i = np.where((T >= a) & (T <= b))[0]
    if not len(i):
        a, b = a + P.STAND_CYCLE, b + P.STAND_CYCLE
        i = np.where((T >= a) & (T <= b))[0]
    U = []
    for k in i:
        p = pose[name](T[k])
        U.append(P.uncarry(P.blend(P.dual(*P.globals_of(p)), q["I"][pick], q["W"][pick]), X[k][pick].astype(float) + p.root))
    U = np.array(U)
    n = len(U)
    dt = np.median(np.diff(T[i])) if name != "helm" else np.median(np.diff(T[i])) / P.WHEEL_RATE
    x = np.linspace(-1, 1, n)
    U = U - np.einsum("nk,kpc->npc", np.polynomial.polynomial.polyvander(x, 3), np.linalg.lstsq(np.polynomial.polynomial.polyvander(x, 3), U.reshape(n, -1), rcond=None)[0].reshape(4, -1, 3))
    S = np.fft.rfft(U * np.hanning(n)[:, None, None], axis=0)
    fr = np.fft.rfftfreq(n, dt)
    amp = lambda lo, hi: np.sqrt((np.abs(S[(fr >= lo) & (fr < hi)]) ** 2).sum((0, 2)) * 2 / (np.hanning(n) ** 2).sum() / n) * 1000
    slow, fast, vfast = amp(0, 3), amp(3, 6), amp(6, 99)
    print(f"{d or 'new':4s} {name:6s} {a:6.1f}-{b:6.1f}  under 3 Hz: half {np.median(slow):.2f} 99% {np.quantile(slow, .99):.1f} | 3-6 Hz: half {np.median(fast):.2f} 99% {np.quantile(fast, .99):.1f} | over 6 Hz: half {np.median(vfast):.2f} 99% {np.quantile(vfast, .99):.1f} mm")
J = [("end", 146.0, 147.9), ("end", 150.7, 152.0), ("end", 155.0, 157.2), ("end", 157.6, 160.2), ("off", 3.0, 5.6), ("off", 9.0, 12.0), ("stand", 4.0, 7.0), ("helm", 6.5, 9.7)]
for name, a, b in J:
    if len(sys.argv) > 1 and name not in sys.argv[1:]:
        continue
    for d in ("v1/", ""):
        run(d, name, a, b)
