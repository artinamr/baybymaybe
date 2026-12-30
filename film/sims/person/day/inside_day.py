"""inside.py for the day: where the film's camera (from the film's own keys) sees the cloth from its inside; pixels of the 1920 picture.   inside_day.py a b step [least]"""
import sys, os
from base import *
from plan import cam_of
sys.path.insert(0, "C:/Nerodyn/story-film/person/dev")
os.chdir("C:/Nerodyn/story-film/person/dev")
import view as vw
a, b, st = (float(v) for v in sys.argv[1:4]) if __name__ == "__main__" else (0, 0, 1)
least = int(sys.argv[4]) if __name__ == "__main__" and len(sys.argv) > 4 else 3
fg, fo = P.figure(), P.Folds()
names = list(fg)
T, part, n, off = [], [], 0, {}
for k in names:
    f = vw.tris(fg[k]["F"]); T.append(f + n); part.append(np.full(len(f), names.index(k))); off[k] = n; n += len(fg[k]["V"])
T, part = np.ascontiguousarray(np.concatenate(T).astype(np.int32)), np.concatenate(part)
rest = fg["cloth"]["V"]
def look(t):
    c = np.asarray(cam_of(float(t)), float)
    X = P.shapes(P.act(float(t)), fo); X = np.concatenate([X[k] for k in names])
    q = vw.Cam(c[:3], c[3:6], c[6], (1920, 1080))
    p, iz, tid, b0, b1 = vw.cast(q, X, T)
    ok = np.where(tid >= 0)[0]
    m = part[tid[ok]] == names.index("cloth")
    tr = T[tid[ok[m]]]
    nn = np.cross(X[tr[:, 1]] - X[tr[:, 0]], X[tr[:, 2]] - X[tr[:, 0]])
    bk = ((q.eye - X[tr].mean(1)) * nn).sum(1) < 0
    r = rest[tr[bk] - off["cloth"]].mean(1) if bk.any() else np.zeros((0, 3))
    return len(ok), r, ok[m][bk], q
if __name__ == "__main__":
    for t in np.arange(a, b + 1e-9, st):
        N, r, w, q = look(t)
        if len(r) < least: continue
        h = np.where(np.abs(r[:, 0]) > 0.24, "sleeve", np.where(r[:, 2] > 1.12, "chest", np.where(r[:, 2] > 0.99, "waist", np.where(r[:, 2] < 0.3, "hem", "leg"))))
        u, k = np.unique(h, return_counts=True)
        print("%7.2f  %5d of %6d px  %s" % (t, len(r), N, "   ".join("%s %d (rest x %.2f y %.2f z %.2f; at %d,%d)" % (n_, c_, *np.median(r[h == n_], 0), np.median(w[h == n_] % q.W), np.median(w[h == n_] // q.W)) for n_, c_ in zip(u, k))), flush=True)
