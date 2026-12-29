"""The right hand between the leg and the table on the way out: how near it is to either, with the walk's own numbers changed: pass_try.py"""
import sys
import numpy as np
from t_person import *
TX, TY, R, Z0, Z1 = 1.25, -2.05, 0.43, 0.706, 0.746
H = fg["hands"]["V"][:, 0] > 0


def edge(p):
    """How far the hand is into the table's top: over how much of its height, straight out (mm); minus: clear."""
    v = P.carry(P.blend(P.dual(*P.globals_of(p)), fg["hands"]["I"], fg["hands"]["W"]), fg["hands"]["V"])[H]
    r = np.hypot(v[:, 0] - TX, v[:, 1] - TY)
    z = v[:, 2] - P.FLOOR
    dz = np.maximum(np.maximum(Z0 - z, z - Z1), 0)
    out = np.where(r > R, np.hypot(r - R, dz), np.where(dz > 0, dz, -(R - r)))
    return out.min() * 1000, v


def look(name=""):
    print(name)
    for t in np.arange(151.2, 152.55, 0.1):
        p = P.act(float(t))
        f = P.walk.last
        a, v = edge(p)
        print("  %.2f s=%.3f  hand to table %5.0f mm | to the leg %5.0f mm | hand x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f | out %.1f fwd %.1f elbow %.1f | pelvis x %.3f y %.3f" % (
            t, P.walked(t), a, -P._into(f, "r") * 1000, v[:, 0].min(), v[:, 0].max(), v[:, 1].min(), v[:, 1].max(), v[:, 2].min() - P.FLOOR, v[:, 2].max() - P.FLOOR, *(f.arm_read("r")[[3, 2, 5]]), *p.root[:2]))


if __name__ == "__main__":
    look("as it is")
