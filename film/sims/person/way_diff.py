"""How far feet, hips, hands and head of the set in work are from those of the set in the film's folder: way_diff.py t0 t1 [rate]"""
import importlib.util
import os
import sys
sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
import numpy as np
def load(name, folder):
    sp = importlib.util.spec_from_file_location(name, folder + "/person.py")
    m = importlib.util.module_from_spec(sp)
    sys.modules[name] = m
    sp.loader.exec_module(m)
    return m
A, B = load("p_film", "C:/Nerodyn/wt/farm/film"), load("p_lab", "C:/Nerodyn/story-film/person/lab")
t0, t1, r = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 60
N = [("foot_l", 0), ("foot_r", 0), ("toe_l", 1), ("toe_r", 1), ("shin1_l", 0), ("shin1_r", 0), ("pelvis", 0), ("hand_l", 0), ("hand_r", 0), ("head", 1)]
T = np.arange(round(t0 * r), round(t1 * r) + 1) / r
D = np.array([[np.linalg.norm(np.array(A.joint(a, n, bool(e))) - np.array(B.joint(b, n, bool(e)))) for n, e in N] for a, b in ((A.act(float(t)), B.act(float(t))) for t in T)]) * 1000
for j, (n, e) in enumerate(N):
    k = int(D[:, j].argmax())
    print(f"{n:8s} most {D[k, j]:7.1f} mm at {T[k]:.3f} s | middle {np.median(D[:, j]):6.1f} | over 20 mm in {100 * (D[:, j] > 20).mean():.0f} % of the time", "" if not (D[:, j] > 20).any() else "from %.2f to %.2f" % (T[D[:, j] > 20][0], T[D[:, j] > 20][-1]))
