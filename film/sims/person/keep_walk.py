"""take_end = the new simulation up to the hand on the lamp, then eased back into the clothes of the walk that was accepted (work/final/OLDFOLDER):
    keep_walk.py OLDFOLDER 150.3 151.2 [153.0 153.8]      the last two: when the right sleeve follows (that arm goes another way past the table)
The body of the accepted walk must be the same as now (way_diff.py): only the folds are mixed, on the resting figure."""
import importlib.util
import os
import sys
from common import *
old, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
c, d = (float(sys.argv[4]), float(sys.argv[5])) if len(sys.argv) > 5 else (a, b)
q = P.figure()["cloth"]
g = P.rig()
N = np.load(WORK + "take_end.npy")
Nt = np.load(WORK + "take_end_t.npy")
O, Ot = np.load(WORK + old + "/take_end.npy", mmap_mode="r"), np.load(WORK + old + "/take_end_t.npy")
arm = [i for i, n in enumerate(g.names) if n.endswith("_r") and n.startswith(("arm", "fore", "hand"))]
w = np.where(np.isin(q["I"], arm), q["W"], 0).sum(1)
w = np.clip((w - 0.05) / 0.75, 0, 1)
w = w * w * (3 - 2 * w)
sp = importlib.util.spec_from_file_location("p_film", "C:/Nerodyn/story-film/person/work/set1355/person.py")          # the body the old clothes were made on
F = importlib.util.module_from_spec(sp)
sys.modules["p_film"] = F
sp.loader.exec_module(F)
last, big = None, []
for i, t in enumerate(Nt):
    t = float(t)
    if t < a - 1e-6:
        continue
    j = int(np.argmin(np.abs(Ot - t)))
    assert abs(Ot[j] - t) < 1e-5, (t, Ot[j])
    k0, k1 = P.soft(t, a, b), P.soft(t, c, d)
    k = (k0 * (1 - w) + k1 * w)[:, None]
    p = P.act(t)
    D = P.blend(P.dual(*P.globals_of(p)), q["I"], q["W"])
    # (the old clothes on their own body: the same but for that arm, so both are taken to the resting figure by the body they were made on)
    n = P.uncarry(D, N[i].astype(float) + p.root)
    r = F.act(t)
    o = F.uncarry(F.blend(F.dual(*F.globals_of(r)), q["I"], q["W"]), O[j].astype(float) + r.root)
    u = n * (1 - k) + o * k
    N[i] = (P.carry(D, u) - p.root).astype(np.float32)
    if last is not None:
        m = np.linalg.norm(u - last, axis=1) * 1000
        big.append((float(np.quantile(m, 0.99)), float(m.max()), round(t, 2)))
    last = u
np.save(WORK + "new_end.npy", N)
np.save(WORK + "new_end_t.npy", Nt)
os.replace(WORK + "new_end.npy", WORK + "take_end.npy")
os.replace(WORK + "new_end_t.npy", WORK + "take_end_t.npy")
print("mixed from", a, "| moved in a frame on the resting figure, mm (99%, most, when): 150.3 to 151.3:", max(x for x in big if x[2] < 151.3), "| afterwards:", max(x for x in big if x[2] >= 151.3))
