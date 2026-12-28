"""Where a hanging hand has to give way to the leg, and by how much: give_all.py t0 t1 [every 1/60]"""
import sys
from common import *
a, b = float(sys.argv[1]), float(sys.argv[2])
e = float(sys.argv[3]) if len(sys.argv) > 3 else 1 / 60
seen = []
old = P._build


def build(S):
    f = P.Fig()
    f.pelvis(S["p"][:3], *S["p"][3:]); f.spine(*S["sp"]); f.neck(*S["nk"])
    for q in "rl":
        f.arm_by(q, S["a" + q]); f.fingers(q, *P._told(S["h" + q])); f.foot(q, S["f" + q])
    seen.append({q: (P._give(P._into(f, q)), S["a" + q][3], S["a" + q][2]) for q in "rl"})
    return old(S)


P._build = build
R = {"r": [], "l": []}
for k in range(int(round((b - a) / e)) + 1):
    t = a + k * e
    seen.clear()
    P.act(t)
    if seen:
        for q in "rl":
            R[q].append((t, *seen[-1][q]))
for q in "rl":
    r = np.array(R[q])
    print(q, "moments it gives way:", int((r[:, 1] > 0).sum()), "of", len(r))
    on = False
    for t, g, out, fl in r:
        if g > 0:
            print(f"   {t:8.3f} out {out:5.1f} flex {fl:6.1f} gives {g*1000:5.1f} mm = {np.degrees(g/0.66):4.1f} degrees")
