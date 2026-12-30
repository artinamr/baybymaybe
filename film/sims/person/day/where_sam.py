"""Sam's own tile in the picture round his change of place: is it out of sight just before and just after?"""
from skip import *
print("-----")
for t in (113.6, 114.7, 114.8, 116.217, 116.9, 117.0, 117.4, 117.88, 117.9, 117.92, 118.6, 119.0, 119.4, 119.8, 120.2, 120.4):
    v = View(cam_of(t), W, H); p = np.asarray(NL.sam_at(t)[0], float).reshape(-1)[:3]
    c = np.array([p + [dx * (TL.W / 2 + 0.03), dy, dz * (TL.H / 2 + 0.03)] for dx in (-1, 1) for dy in (-0.06, 0.06) for dz in (-1, 1)])
    q = v.to(c); u = v.px(q); ok = q[:, 2] > 0.05
    a = (u[:, 0].min(), u[:, 0].max(), u[:, 1].min(), u[:, 1].max()); seen = ok.any() and a[1] > 0 and a[0] < W and a[3] > 0 and a[2] < H
    print("%.3f  Sam at x %6.2f  %s  px %6.0f..%6.0f, %6.0f..%6.0f   rim %.2f" % (t, p[0], "in the picture" if seen else "out           ", *a, 1.3 * (1 - 0.85 * NL.night_at(t))))
