"""How high hips, chest and head are over the floor, and how far apart the feet, every tenth of a second: heights.py t0 t1 [step]"""
import sys
from common import *
a, b = float(sys.argv[1]), float(sys.argv[2])
st = float(sys.argv[3]) if len(sys.argv) > 3 else 0.1
print("person from", P.__file__)
print("   t    | hips mm  chest  crown | knees l r | hips x  crown x | ankles x l r, lift l r (mm)")
z0 = None
for t in np.arange(a, b + 1e-9, st):
    p = P.act(float(t))
    h, c, k = (P.joint(p, n, e) for n, e in (("pelvis", False), ("spine5", False), ("head", True)))
    fl, fr = P.joint(p, "foot_l"), P.joint(p, "foot_r")
    kn = []
    for s in "lr":
        u, v = P.joint(p, "shin1_" + s) - P.joint(p, "leg1_" + s), P.joint(p, "foot_" + s) - P.joint(p, "shin1_" + s)
        kn.append(np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1))))
    z = np.array([h[2], c[2], k[2]]) * 1000
    z0 = z if z0 is None else z0
    print(f"{t:7.2f} | " + " ".join(f"{v:6.1f}" for v in z - z0) + f" | {kn[0]:4.1f} {kn[1]:4.1f} | {h[0]:6.3f} {k[0]:6.3f} | {fl[0]:6.3f} {fr[0]:6.3f}  {(fl[2] - P.FLOOR) * 1000:5.0f} {(fr[2] - P.FLOOR) * 1000:5.0f}")
