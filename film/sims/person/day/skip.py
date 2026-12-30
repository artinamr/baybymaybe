"""Sam's change of place at 114.75: where his old and his new place are in the picture, then and round it."""
from base import *
from plan import View, cam_of
import tile as TL
W, H = 1920, 1080
def box(s):
    p, h = NL.ribbon(s); p = np.asarray(p, float).reshape(3); a = float(np.asarray(h).reshape(-1)[0]) if np.size(h) == 1 else None
    return p, h
for t in (114.0, 114.2, 114.4, 114.6, 114.7, 114.74, 114.76, 114.8, 114.9, 115.0, 115.2, 115.5):
    v = View(cam_of(t), W, H); out = []
    for name, s in (("old place", NL.base_s(t)), ("new place", NL.base_s(t) + NL.AHEAD * NL.PITCH), ("Aroha's place 1", NL.base_s(t) + NL.PITCH)):
        p, h = NL.ribbon(float(s)); p = np.asarray(p, float).reshape(3)
        c = np.array([p + [dx * TL.W / 2, 0, dz * TL.H / 2] for dx in (-1, 1) for dz in (-1, 1)])
        q = v.to(c); u = v.px(q); ok = q[:, 2] > 0
        out.append("%s x %.2f: px %5.0f..%5.0f, %5.0f..%5.0f%s" % (name, p[0], u[:, 0].min(), u[:, 0].max(), u[:, 1].min(), u[:, 1].max(), "" if ok.all() else " (behind)"))
    print("%.2f  " % t + "   ".join(out))
print("night", [round(float(NL.night_at(t)), 2) for t in (113.6, 114.0, 114.4, 114.75, 115)])
