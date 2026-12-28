"""The arms as the wheel's own way has them while the hands slide off: what the first posture off the wheel should be near."""
from common import *
import timeline as TM, math
th0 = float(TM.wheel(81.0))
g = P.rig()
for T in np.arange(0.1, 0.66, 0.05):
    d = 0.36
    w = min(max(T - P.RIDE, 0.0), d)
    th = math.degrees(th0 + P.WHEEL_RATE * (min(T, P.RIDE) + w - w * w / (2 * d))) % 180.0
    off = {}
    for s, late in (("r", 0.0), ("l", P.LATE)):
        t = T - late
        off[s] = (0.014 * P.soft(t, 0.03, 0.16), P.BACK[s] * P.smooth(t, *P.BACKS), P.soft(t, 0.13, 0.0))
    A = P._state(P._at_helm(th, P.wave("helm", th / 180.0), off=off))
    f = P._build(A)
    print(f"{T:.2f}", " ".join(f"{s}: " + " ".join(f"{v:4.0f}" for v in A['a' + s]) + "  at " + " ".join(f"{v:.3f}" for v in f.pos('hand_' + s)) + " |" for s in "rl"))
