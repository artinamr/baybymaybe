"""How a hanging hand gives way to the leg: give_num.py side t0 t1: how far out the arm was meant to be, how far into the leg it would be, and where it ends up"""
import sys
from common import *
s, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
g = P.rig()
seen = []
old = P._build


def build(S):
    f = P.Fig()
    f.pelvis(S["p"][:3], *S["p"][3:]); f.spine(*S["sp"]); f.neck(*S["nk"])
    for q in "rl":
        f.arm_by(q, S["a" + q]); f.fingers(q, *P._told(S["h" + q])); f.foot(q, S["f" + q])
    seen.append((S["a" + s].copy(), P._into(f, s)))
    return old(S)


P._build = build
last = None
for k in range(int(round(a * 60)), int(round(b * 60)) + 1):
    t = k / 60
    seen.clear()
    p = P.act(t)
    x = P.joint(p, "hand_" + s)
    v = 0 if last is None else np.linalg.norm(x - last) * 60
    last = x
    A, n = seen[-1]
    R, q = P.globals_of(p)
    out = (P.walk if t >= P.WALK_AT else P.lamp_off if t > 148.3 else P.let_go if t < 83.4 else P.watch).last.arm_read(s)
    print(f"{t:7.3f} flex {A[2]:6.1f} out meant {A[3]:5.1f} is {out[3]:5.1f} into {n*1000:7.1f} mm  give {P._give(n)*1000:5.1f}  hand {x[0]:.4f} {x[1]:.4f} {x[2]:.4f}  {v:.2f} m/s")
