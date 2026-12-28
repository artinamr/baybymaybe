"""Pelvis height, leg stretch, knee bend and foot roll, 60 a second: legs_num.py t0 t1 [every]"""
import sys
from common import *
a, b = float(sys.argv[1]), float(sys.argv[2])
ev = int(sys.argv[3]) if len(sys.argv) > 3 else 1
P.rig()
last = None
print("   t      s    p.x    p.y    p.z | vz    ay    az  | reachL reachR | kneeL kneeR | rollL liftL rollR liftR | flexR elbR flexL elbL")
R = []
for k in range(int(round(a * 60)) - 2, int(round(b * 60)) + 3):
    t = k / 60
    p = P.act(t)
    f = max((q for q in (P.walk, P.lamp_off, P.let_go, P.watch, P.stand, P.look_up, P.look_down, P.helm, P.start) if hasattr(q, "last") and np.allclose(q.last.root, p.root, atol=1e-9)), key=lambda q: 1, default=None)
    f = f.last if f else None
    kn = {}
    for s in "lr":
        h, n, q = (P.joint(p, x + s) for x in ("leg1_", "shin1_", "foot_"))
        u, v = n - h, q - n
        kn[s] = np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1)))
    R.append((t, P.walked(t), p.root.copy(), None if f is None else dict(f.reach), kn, None if f is None else {q: f.now.get(q) for q in ("fl", "fr")}, None if f is None else {q: f.arm_read(q) for q in "rl"}))
X = np.array([r[2] for r in R])
V = np.gradient(X, 1 / 60, axis=0)
A = np.gradient(V, 1 / 60, axis=0)
for i in range(2, len(R) - 2):
    if (i - 2) % ev:
        continue
    t, s, x, reach, kn, ft, ar = R[i]
    c = f"{t:7.3f} {s:6.3f} {x[0]:6.3f} {x[1]:6.3f} {x[2]:6.4f} | {V[i, 2]:5.2f} {A[i, 1]:5.1f} {A[i, 2]:5.1f} |"
    if reach:
        c += f" {reach.get('leg_l', 0):.4f} {reach.get('leg_r', 0):.4f} |"
    c += f" {kn['l']:5.1f} {kn['r']:5.1f} |"
    if ft and ft["fl"] is not None:
        c += f" {ft['fl'][4]:6.1f} {ft['fl'][2]:.3f} {ft['fr'][4]:6.1f} {ft['fr'][2]:.3f} |"
    if ar:
        c += f" {ar['r'][2]:6.1f} {ar['r'][5]:6.1f} {ar['l'][2]:6.1f} {ar['l'][5]:6.1f}"
    print(c)
