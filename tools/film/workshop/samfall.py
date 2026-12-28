"""When does Sam's tile strike the heap? (reads the farm's simulation, writes nothing)"""
import numpy as np
DROP = 63.55
z = np.load("C:/Nerodyn/wt/farm/film/data/end.npz")
print({k: z[k].shape for k in z.files}, "t0", float(z["t0"]))
i = int(round((DROP - float(z["t0"])) * 60))
p = z["pos"][i:, -1].astype(float)
s = lambda u: np.clip(u, 0, 1) ** 2 * (3 - 2 * np.clip(u, 0, 1))
rate = lambda w: 1 - 0.70 * s(w / 0.30) + 0.70 * s((w - 1.55) / 0.35)
w = np.linspace(0, 8, 1601); r = rate(w)
c = np.concatenate([[0], np.cumsum((r[1:] + r[:-1]) / 2 * np.diff(w))])
film = lambda sim: DROP + np.interp(sim, c, w)
v = np.diff(p, axis=0) * 60
a = np.linalg.norm(np.diff(v, axis=0), axis=1)
for k in range(0, 150, 1):
    if a[k] > 1.2: print(f"sim {k / 60:.3f} s = film {film((k + 1) / 60):.2f} s: height {p[k + 1, 2]:.2f} m, change of speed {a[k]:.1f} m/s, going {np.linalg.norm(v[k]):.1f} -> {np.linalg.norm(v[k + 1]):.1f} m/s")
still = next((k for k in range(20, len(v)) if np.linalg.norm(v[k:], axis=1).max() < 0.05), None)
print("lies still from film", None if still is None else round(float(film(still / 60)), 2))
