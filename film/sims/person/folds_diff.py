"""How far the clothes of a new take are from those of the take before, on the resting figure: folds_diff.py OLDFOLDER t0 t1 step   (old take in work/final/OLDFOLDER, moved by the film's person.py)"""
import importlib.util
import sys
from common import *
def load(name, folder):
    sp = importlib.util.spec_from_file_location(name, folder + "/person.py")
    m = importlib.util.module_from_spec(sp)
    sys.modules[name] = m
    sp.loader.exec_module(m)
    return m
F = load("p_film", "C:/Nerodyn/wt/farm/film")
old, a, b, st = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
q = P.figure()["cloth"]
A, At = np.load(WORK + old + "/take_end.npy", mmap_mode="r"), np.load(WORK + old + "/take_end_t.npy")
B, Bt = np.load(WORK + "take_end.npy", mmap_mode="r"), np.load(WORK + "take_end_t.npy")
W = np.zeros((len(q["V"]), 74))
np.put_along_axis(W, q["I"], q["W"], 1)
g = P.rig()
col = lambda *s: W[:, [i for i, n in enumerate(g.names) if n.startswith(s)]].sum(1)
part = {"sleeve r": sum(W[:, g.i[n]] for n in g.names if n.endswith("_r") and n.startswith(("arm", "fore"))) > 0.5, "sleeve l": sum(W[:, g.i[n]] for n in g.names if n.endswith("_l") and n.startswith(("arm", "fore"))) > 0.5,
        "leg r": sum(W[:, g.i[n]] for n in g.names if n.endswith("_r") and n.startswith(("leg", "shin", "foot"))) > 0.5, "leg l": sum(W[:, g.i[n]] for n in g.names if n.endswith("_l") and n.startswith(("leg", "shin", "foot"))) > 0.5}
part["rest"] = ~(part["sleeve r"] | part["sleeve l"] | part["leg r"] | part["leg l"])
def rest(M, X, t):
    p = M.act(float(t))
    return M.uncarry(M.blend(M.dual(*M.globals_of(p)), q["I"], q["W"]), X.astype(float) + p.root)
for t in np.arange(a, b + 1e-9, st):
    i, j = int(np.argmin(np.abs(At - t))), int(np.argmin(np.abs(Bt - t)))
    d = np.linalg.norm(rest(F, A[i], At[i]) - rest(P, B[j], Bt[j]), axis=1) * 1000
    print("%7.2f" % t, " ".join(f"| {k}: half {np.median(d[m]):4.1f} 99% {np.quantile(d[m], 0.99):5.1f}" for k, m in part.items()))
