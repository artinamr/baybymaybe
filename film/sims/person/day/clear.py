"""How near the body comes to the tray and the card (metres; below nought: into it).   clear.py a b step"""
import sys
from plan import *
a, b, st = (float(x) for x in sys.argv[1:4])
def sd(p, lo, hi):
    c, h = (np.array(lo) + hi) / 2, (np.array(hi) - lo) / 2
    q = np.abs(p - c) - h
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0)
NAMES = ["thigh l", "shin l", "foot l", "toe l", "thigh r", "shin r", "foot r", "toe r", "belly", "chest", "shoulders", "neck", "head", "upper arm l", "forearm l", "hand l"] + [f"finger {f}{q} l" for f in "2345" for q in "ab"] + ["upper arm r", "forearm r", "hand r"] + [f"finger {f}{q} r" for f in "2345" for q in "ab"]
for t in np.arange(a, b + 1e-6, st):
    B = [q for q in body(P.act(float(t))) if q[0] == "limb"]
    top = 3.352 - SI.tray(float(t))
    boxes = {"pane": ((-7.48, -0.22, top - 0.026), (-6.36, 0.35, top)), "lip": ((-7.48, -0.22, top - 0.235), (-6.36, -0.194, top)), "card": ((-7.28, -0.008, top + 0.001), (-6.56, 0.048, top + 0.501))}
    out = []
    for k, (lo, hi) in boxes.items():
        r = []
        for q, n in zip(B, NAMES):
            u = np.linspace(0, 1, 15)[:, None]
            p = q[1] * (1 - u) + q[2] * u
            r.append((float((sd(p, lo, hi) - (q[3] * (1 - u[:, 0]) + q[4] * u[:, 0])).min()), n))
        r.sort()
        out.append(k + " " + ", ".join(f"{n} {x * 1000:.0f}" for x, n in r[:3]))
    print(f"{t:7.2f}  " + "  |  ".join(out))
