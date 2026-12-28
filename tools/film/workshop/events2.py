import sys, os
sys.dont_write_bytecode = True
from unittest.mock import MagicMock
F = "C:/Nerodyn/wt/farm/film"
sys.path.insert(0, F)
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules[k] = MagicMock()
import numpy as np
import cards as K, sam as SM, newline as NL, person as PE
P = lambda t: round(K.P(float(t)), 3)
tt = np.arange(95.4, 160, 0.02)
xs = np.array([float(np.ravel(NL.sam_at(t)[0])[0]) for t in tt])
ys = np.array([float(np.ravel(NL.sam_at(t)[0])[1]) for t in tt])
for x in (-20.0, -19.0, -9.0, *NL.SHEET_X, 24.0, 26.0):
    i = np.nonzero((xs[1:] >= x) & (xs[:-1] < x) & (ys[1:] < 2))[0]
    print("sam passes x", round(x, 2), [round(float(tt[j]), 2) for j in i], [P(tt[j]) for j in i])
print("LAMP_AT", PE.LAMP_AT, "WALK_AT", PE.WALK_AT, "OFF", {k: round(float(v), 2) for k, v in PE.OFF.items()}, "LETGO", PE.LETGO_TIME)
z = [(t, SM.at(t)[0][2]) for t in np.arange(63.5, 68, 0.05)]
v = np.array([a[1] for a in z]); T = np.array([a[0] for a in z])
print("sam falls", [(round(float(a), 2), round(float(b), 2)) for a, b in zip(T[::4], v[::4])])
s = np.load(F + "/data/slide.npz")
h = s["pos"][:, :, 2]
print("slide z by tile at 0.25 s steps from", float(s["t0"]))
print(np.round(h[::15].T, 1))
c = np.load(F + "/data/crowd.npz")
hz = c["pos"][:, :, 2]
print("crowd t0", float(c["t0"]), "z range", hz.min().round(2), hz.max().round(2))
low = [(float(c["t0"]) + float(np.argmax(hz[:, k] < 1.7)) / 60) for k in range(hz.shape[1])]
print("crowd below the platform by 0.5 m", np.round(np.sort(low), 2)[[0, 1, 2, 25, 50, 51, 52]])
for a in (0.35, 17.4, 25.5, 25.9, 32.35, 33.64, 33.95, 39.3, 40.25, 42.35, 43.35, 46.75, 50.25, 53.75, 55.25, 62.05, 63.55, 81.0, 82.0, 84.5, 85.9, 87.0, 88.8, 90.9, 93.0, 97.6, 98.0):
    print(a, P(a), end=" | ")
