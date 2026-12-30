"""The proof of the lamp scene: the person's part of the picture only, at the film's real size."""
import sys
sys.argv = sys.argv[:1]
from lefthand import *
L = []
for t in (144.6, 147.1, 148.2, 150.0, 151.0, 151.6):
    X = P.shapes(P.act(t), fo); X = np.concatenate([X[k] for k in names]); c = np.asarray(cam_of(t), float); q = vw.Cam(c[:3], c[3:6], c[6], (2880, 1620)); s = q.px(X)
    m = 40
    x0, x1, y0, y1 = max(s[:, 0].min() - m, 0) / 2880, min(s[:, 0].max() + m, 2880) / 2880, max(s[:, 1].min() - m, 0) / 1620, min(s[:, 1].max() + m, 1620) / 1620
    # (down to the knees: the folds asked for lie between shoulder and knee)
    R, tt = P.globals_of(P.act(t)); kn = max(q.px(np.array([R[g.i[b]] @ g.head[g.i[b]] + tt[g.i[b]]]))[0, 1] for b in g.i if b.startswith("shin") or b.startswith("leg2"))
    y1 = min(y1, (kn + 30) / 1620)
    print("%.1f whole person x %d..%d y %d..%d; knee at y %d; part %.4f,%.4f,%.4f,%.4f = %.1f %% of the picture" % (t, s[:, 0].min(), s[:, 0].max(), s[:, 1].min(), s[:, 1].max(), kn, x0, y0, x1, y1, 100 * (x1 - x0) * (y1 - y0)))
    L.append("times=%.3f w=2880 spp=24 part=%.4f,%.4f,%.4f,%.4f" % (t, x0, y0, x1, y1))
print("\n".join(L))
open("C:/Nerodyn/story-film/person/dev/day/table8.txt", "w", newline="\n").write("\n".join(L) + "\n")
