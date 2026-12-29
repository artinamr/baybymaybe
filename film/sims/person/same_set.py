"""How far a set made again is from the set in the film's folder: same_set.py FOLDER (with person.py and data/person in it)"""
import importlib.util
import os
import sys
import numpy as np
sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
def load(name, folder):
    sp = importlib.util.spec_from_file_location(name, folder + "/person.py")
    m = importlib.util.module_from_spec(sp)
    sys.modules[name] = m
    sp.loader.exec_module(m)
    return m
A, B = load("p_film", "C:/Nerodyn/wt/farm/film"), load("p_again", sys.argv[1])
for n in ("rig", "moves", "figure"):
    a, b = np.load(A.DATA + f"/{n}.npz"), np.load(B.DATA + f"/{n}.npz")
    d = {k: float(np.abs(a[k].astype(float) - b[k].astype(float)).max()) if a[k].dtype.kind in "fiu" and a[k].shape == b[k].shape else (0.0 if a[k].shape == b[k].shape and (a[k] == b[k]).all() else 9.9) for k in a.files}
    print(n, "the same to the last bit" if max(d.values()) == 0 and set(a.files) == set(b.files) else {k: round(v, 7) for k, v in d.items() if v})
fa, fb = A.Folds(), B.Folds()
for name, a, b in (("the start", -4, 0), ("the wheel", 1, 9), ("letting go and the storm", 81, 98), ("standing", 99, 144), ("the lamp", 146.8, 151), ("the walk", 151.4, 160)):
    M = []
    for t in np.linspace(a, b, 12):
        x, y = A.shapes(A.act(float(t)), fa)["cloth"], B.shapes(B.act(float(t)), fb)["cloth"]
        d = np.linalg.norm(x - y, axis=1) * 1000
        M.append((np.median(d), np.quantile(d, 0.99), d.max()))
    print("%-26s clothes apart, mm: half the points under %.1f, 99%% under %.1f, most %.1f" % (name, *np.max(M, axis=0)))
