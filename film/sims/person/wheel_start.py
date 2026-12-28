"""The timeline's wheel and line starting from rest at t = -4.0, as asked for in timeline.py; does nothing once the timeline has it itself."""
import numpy as np
import timeline as TM
START, GIVE = -4.0, 1.3158


def run(t):
    t = np.asarray(t, float)
    u = np.clip((t - START) / GIVE, 0, 1)
    return np.where(u < 1, START + GIVE / 2 + GIVE * (u ** 3 - u ** 4 / 2), t)


if abs(float(TM.wheel(START + 0.05)) - float(TM.wheel(START))) > 0.02:
    _w, _p = TM.wheel, TM.phase
    TM.wheel = lambda t: np.where(np.asarray(t, float) < 0, 0.94 * run(t), _w(t))
    TM.phase = lambda t: np.where(np.asarray(t, float) < 0, run(t), _p(t))
