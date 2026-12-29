"""The left sleeve's new folds for the letting go (chain.py L), added to folds.npz without touching anything else:
    NEW=... python left_patch.py OLDFOLDER [shapes, 40]       OLDFOLDER: the set the folds of before belong to (person.py and data/person)
The packed shapes and weights stay as they are; a few shapes more, nothing but sleeve, are hung on behind, and only the moments of the letting go use them.
So every other moment of the film, and every other place of the clothes, stays the same to the last bit."""
import importlib.util
import os
import sys
from common import *
old, K = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 40
IN_FROM, IN_TO = 4 / 30, 0.30                            # seconds after letting go: the new ones come in as the arm begins to go another way. (Folds are looked up between four rows,
                                                         # so the row at 4/30 must still be nought for the film to be the same to the last bit up to 81.1 s)
OUT_FROM, OUT_TO = 1.4, 2.7                              # while the arm falls the old folds come back (it hangs the same way in the end)
import timeline as TM
sp = importlib.util.spec_from_file_location("p_old", old + "/person.py")
F = importlib.util.module_from_spec(sp)
sys.modules["p_old"] = F
sp.loader.exec_module(F)
q = P.figure()["cloth"]
g = P.rig()
arm = [i for i, n in enumerate(g.names) if n.endswith("_l") and n.startswith(("clav", "scap", "arm", "fore", "hand"))]
w = np.where(np.isin(q["I"], arm), q["W"], 0).sum(1)
w = np.clip((w - 0.05) / 0.70, 0, 1)
w = w * w * (3 - 2 * w)
N, Nt = np.load(WORK + "take_left.npy", mmap_mode="r"), np.load(WORK + "take_left_t.npy")
O, Ot = np.load(WORK + "take_off.npy", mmap_mode="r"), np.load(WORK + "take_off_t.npy")
rows = [i for i, t in enumerate(Nt) if t < OUT_TO]
assert np.abs(Nt[rows] - Ot[rows]).max() < 1e-6
on = np.where(w > 0)[0]
D, far = np.zeros((len(rows), len(on), 3), np.float32), []
for i in rows:
    t = TM.LET_GO + float(Nt[i])
    a, b = P.act(t), F.act(t)
    n = P.uncarry(P.blend(P.dual(*P.globals_of(a)), q["I"], q["W"]), N[i].astype(float) + a.root)
    o = F.uncarry(F.blend(F.dual(*F.globals_of(b)), q["I"], q["W"]), O[i].astype(float) + b.root)
    d = n - o
    m = np.linalg.norm(d, axis=1) * 1000
    far.append((t, np.quantile(m[w == 0], 0.99), m[(w > 0.2) & (w < 0.8)].max(), np.quantile(m[w > 0.95], 0.5), m[w > 0.95].max()))
    D[i] = (d * w[:, None] * P.soft(float(Nt[i]), IN_FROM, IN_TO) * (1 - P.soft(float(Nt[i]), OUT_FROM, OUT_TO)))[on] if Nt[i] > IN_FROM + 1e-6 else 0
print("new against old folds on the resting figure, mm:   time | elsewhere (99%), at the seam of the mask (most), sleeve (middle, most)")
for f in far[::9]:
    print("   %.2f | %5.1f %5.1f %5.1f %5.1f" % f)
A = D.reshape(len(rows), -1).astype(np.float64)
u, s, vt = np.linalg.svd(A, full_matrices=False)
print("points of the sleeve", len(on), "| moments", len(rows), "| left over with so many shapes, mm (rms, most):",
      {k: (round(1000 * float(np.sqrt((s[k:] ** 2).sum() / (len(rows) * len(on)))), 2), round(1000 * float(np.linalg.norm((A - (u[:, :k] * s[:k]) @ vt[:k]).reshape(len(rows), -1, 3), axis=2).max()), 1)) for k in (10, 20, 30, 40, 60, 80) if k < len(s)})
z = np.load(old + "/data/person/folds.npz")
E = {k: z[k] for k in z.files}
B = np.zeros((K, len(w), 3), np.float32)
B[:, on] = vt[:K].reshape(K, -1, 3)
B = B.reshape(K, -1)
m1 = np.abs(B).max(1) / 127
assert "B2" not in E, "this set has such shapes already: start from the one before"
E["B2"], E["s2"] = np.round(B / m1[:, None]).astype(np.int8), m1.astype(np.float32)          # (in a place of their own: the sums over the others stay the same to the last bit)
co = u[:, :K] * s[:K]
co[~D.reshape(len(rows), -1).any(1)] = 0                 # (nothing to add is nothing, not 1e-16)
print("rows of the patch that say something:", [round(float(Nt[i]), 4) for i in rows if co[i].any()][::max(len(rows) - 6, 1)], "| first rows, mm (rms, most):",
      {round(float(Nt[i]), 3): (round(1000 * float(np.sqrt((D[i] ** 2).sum(1).mean())), 2), round(1000 * float(np.linalg.norm(D[i], axis=1).max()), 1)) for i in rows[3:14]})
for k in list(E):
    if k.startswith("c_"):
        more = np.zeros((len(E[k]), K), np.float32)
        if k == "c_off":
            more[:len(rows)] = co
        E[k] = np.concatenate([E[k], more], 1)
back = (co.astype(np.float32) @ ((np.round(B / m1[:, None])) * m1[:, None])).reshape(len(rows), -1, 3)[:, on]
print("as packed: rms %.2f, most %.1f mm" % (1000 * float(np.sqrt(((back - D) ** 2).sum(2).mean())), 1000 * float(np.linalg.norm(back - D, axis=2).max())))
np.savez_compressed(P.DATA + "/folds_making.npz", **E)
os.replace(P.DATA + "/folds_making.npz", P.DATA + "/folds.npz")
print("folds", P.DATA, round(os.path.getsize(P.DATA + "/folds.npz") / 1e6, 1), "MB; shapes", len(E["B0"]), len(E["B1"]), len(E["B2"]))
