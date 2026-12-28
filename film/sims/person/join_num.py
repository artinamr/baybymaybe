"""What jumps at the joins: every joint just before and just after, in mm; and the speeds on both sides"""
from common import *
import timeline as TM
g = P.rig()
N = ("pelvis", "spine5", "head", "hand_l", "hand_r", "f23_r", "shin1_l", "shin1_r", "foot_l", "foot_r", "toes_l", "toes_r", "fore1_l", "fore1_r")
N = [n for n in N if n in g.i]
e = 1e-4
for name, t in (("start>helm", 0.0), ("letting go", TM.LET_GO), ("watch", TM.LET_GO + P.LETGO_TIME), ("up", TM.LET_GO + P.OFF["look"]), ("down", TM.LET_GO + P.OFF["down"]), ("stand", TM.LET_GO + P.OFF["stand"]), ("lamp", P.LAMP_AT - P.PRESS), ("walk", P.WALK_AT)):
    q = [np.array([P.joint(P.act(t + d), n) for n in N]) for d in (-0.02, -e, e, 0.02)]
    j = np.linalg.norm(q[2] - q[1], axis=1) * 1000
    v0, v1 = (q[1] - q[0]) / (0.02 - e), (q[3] - q[2]) / (0.02 - e)
    print(f"{name:11s} {t:8.3f}  " + "  ".join(f"{n} {a:.2f}/{b*1000:.0f}" for n, a, b in zip(N, j, np.linalg.norm(v1 - v0, axis=1))))
