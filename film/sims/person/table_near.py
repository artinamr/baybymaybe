"""How near the body comes to the table top (a disc, radius 0.43, 0.712 to 0.740 over the floor), and to its foot."""
import numpy as np
from common import *
g = P.rig()
C = np.array([1.25, -2.05])
hand = BW[:, [k for k, b in enumerate(g.names) if b.endswith("_r") and (b[0] == "f" and b[1].isdigit() or b.startswith("meta") or b in ("hand_r", "fore2_r"))]].sum(1) > 0.5
out = []
for t in np.arange(148.4, 153.6, 0.1):
    v = skin(P.act(t))
    r = np.hypot(v[:, 0] - C[0], v[:, 1] - C[1]) - 0.43
    z = v[:, 2] - 0.9
    dz = np.maximum(np.maximum(0.712 - z, z - 0.740), 0)
    d = np.where(r > 0, np.hypot(np.maximum(r, 0), dz), np.where(dz > 0, dz, -1))
    foot = np.hypot(v[:, 0] - C[0], v[:, 1] - C[1])[z < 0.06].min() - 0.268
    out.append((round(float(t), 1), round(float(d[hand].min() * 1000)), round(float(d[~hand].min() * 1000)), round(float(foot * 1000))))
print("t, hand to the table's edge, the rest of the body to it, boots to the table's foot (mm)")
for o in out:
    print(o)
