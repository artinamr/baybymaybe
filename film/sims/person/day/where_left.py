"""Where the left hand hangs in the lamp scene, against the table's edge, the laptop and the legs."""
from lefthand import *
TX, TY, TR = 1.25, -2.05, 0.43
for t in (144.6, 146.0, 147.4, 148.2, 148.8, 149.0, 149.2, 149.6):
    p = pose(t, "both"); X = P.shapes(p, fo); X = np.concatenate([X[k] for k in names]); h = X[ishand]; a = X[isarm]
    c = np.asarray(cam_of(t), float); q = vw.Cam(c[:3], c[3:6], c[6], (2880, 1620)); s = q.px(h)
    L = X[isleg]; d = np.sqrt(((h[::7, None] - L[None, ::3]) ** 2).sum(2)).min()
    e = np.hypot(h[:, 0] - TX, h[:, 1] - TY).min() - TR
    e2 = np.hypot(a[:, 0] - TX, a[:, 1] - TY).min() - TR
    print("%.1f hand x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f  on the picture x %d..%d y %d..%d; from the table's rim (seen from above) %.0f mm, sleeve %.0f; from the trousers %.0f mm; px a metre %.0f; pelvis %s" % (t, h[:, 0].min(), h[:, 0].max(), h[:, 1].min(), h[:, 1].max(), h[:, 2].min(), h[:, 2].max(),
          s[:, 0].min(), s[:, 0].max(), s[:, 1].min(), s[:, 1].max(), e * 1000, e2 * 1000, d * 1000, q.k / np.linalg.norm(h.mean(0) - c[:3]), np.round(p.root, 3)))
print("table top 1.612..1.640")
