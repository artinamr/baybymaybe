"""Numbers for the whole performance: planted feet that slide, joints that jump, feet under the floor, and how long a pose takes."""
import time
import numpy as np
from common import *
import timeline as TM
g = P.rig()


def joints(p):
    R, t = P.globals_of(p)
    return np.array([R[j] @ g.tail[j] + t[j] for j in range(g.n)]), R, t


# (planted feet: feet_slide.py, measured on the boots' own soles)
# the whole part at 30 frames a second
def run(a, b, name, limit):
    last = v0 = None
    big, sp, T = [], 0, np.arange(a, b, 1 / 30)
    low = 9
    for t in T:
        x, R, tt = joints(P.act(t))
        if last is not None:
            v = (x - last) * 30
            sp = max(sp, np.linalg.norm(v, axis=1).max())
            if v0 is not None:
                acc = np.linalg.norm(v - v0, axis=1)
                k = acc.argmax()
                if acc[k] > limit:
                    big.append((round(float(t), 2), g.names[k], round(float(acc[k]), 2)))
            v0 = v
        last = x
    print(f"{name}: fastest joint {sp:.2f} m/s; changes of speed over {limit} m/s in a frame: {len(big)}", big[:6])


run(70, 81.0, "helm", 0.35)
run(80.9, 98.5, "hands off to standing", 0.35)
run(145, 157.5, "lamp and walk", 0.45)
t = time.time()
for x in np.linspace(60, 156, 60):
    P.act(x)
print("a pose takes (ms)", round((time.time() - t) / 60 * 1000, 1))
