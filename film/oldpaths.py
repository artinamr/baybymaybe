"""The two places where the old line leaves the level, shared by whatever rides them (no Blender needed beyond lib)."""
import numpy as np

import lib as L
import timeline as TM

Z = TM.BELT
CLIMB_PTS = [(-19.2, Z), (-18.2, Z), (-17.4, Z + 0.06), (-16.4, Z + 0.75), (-12.6, 8.62), (-11.75, 9.34), (-10.9, 9.50), (-10.05, 9.51)]
R0, R1, RZ = TM.RAMP
RAMP_PTS = [(R0 - 2.4, Z), (R0 - 0.6, Z), (R0 + 0.7, Z + 0.16), (R1 - 1.6, RZ - 0.38), (R1 - 0.5, RZ - 0.02), (R1, RZ)]
CLIMB, RAMP = L.Path(CLIMB_PTS, 900), L.Path(RAMP_PTS, 900)
climb_speed = (CLIMB.len - 0.6 - 0.12) / (32.35 - 28.55)


def ride(p, s):
    """A tile standing on a path at s: pos, rot."""
    q, d = p.at(np.array([s]))[0], p.dir(np.array([s]))[0]
    up = np.array([-d[1], d[0]])
    a = np.arctan2(d[1], d[0])
    return np.array([q[0] + up[0] * 0.275, TM.LINE_Y, q[1] + up[1] * 0.275]), np.array([np.cos(-a / 2), 0, np.sin(-a / 2), 0])
