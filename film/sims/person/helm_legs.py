from common import *
P.rig()
prev = None
for th in np.arange(0, 180, 3.0):
    p = P.helm(np.radians(th))
    f = P.helm.last
    k = {}
    for s in "lr":
        h, n, q = (P.joint(p, x + s) for x in ("leg1_", "shin1_", "foot_"))
        u, v = n - h, q - n
        k[s] = np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))
    x = P.joint(p, "foot_r")
    print(f"{th:5.0f} z {p.root[2]:.4f} reach l {f.reach['leg_l']:.4f} r {f.reach['leg_r']:.4f} knee l {k['l']:5.1f} r {k['r']:5.1f} arms r {f.reach.get('arm_r', 0):.3f} l {f.reach.get('arm_l', 0):.3f} ankle r z {x[2]:.4f}")
