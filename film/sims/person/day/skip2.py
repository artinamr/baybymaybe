"""When are Sam's old place (0) and his new one (4) both out of the picture? 1920 x 1080."""
from skip import *
print("-----")
def rng(t, k):
    v = View(cam_of(t), W, H); p, h = NL.ribbon(float(NL.base_s(t) + k * NL.PITCH)); p = np.asarray(p, float).reshape(3)
    c = np.array([p + [dx * (TL.W / 2 + 0.03), dy, dz * (TL.H / 2 + 0.03)] for dx in (-1, 1) for dy in (-0.06, 0.06) for dz in (-1, 1)])
    q = v.to(c); u = v.px(q); ok = q[:, 2] > 0.05
    a = (u[:, 0].min(), u[:, 0].max(), u[:, 1].min(), u[:, 1].max())
    seen = ok.any() and a[1] > 0 and a[0] < W and a[3] > 0 and a[2] < H
    return a, seen
for t in np.arange(115.6, 121.01, 0.2):
    (a, sa), (b, sb) = rng(t, 0), rng(t, 4)
    print("%.1f  old %s px %5.0f..%5.0f, %5.0f..%5.0f     new %s px %5.0f..%5.0f, %5.0f..%5.0f     night %.2f" % (t, "IN " if sa else "out", *a, "IN " if sb else "out", *b, NL.night_at(t)))
