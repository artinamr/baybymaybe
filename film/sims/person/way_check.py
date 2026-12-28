"""Do the hands and forearms keep clear of the wheel on their way? The nearest they come to any handle, spoke, the rim and the hub (mm, minus is inside), and the arms' reach. way_check.py"""
import sys
from common import *
from gripper import HA
import strip as ST
r = np.radians
if os.environ.get("OT"):
    P.OPEN = P.OPEN.copy()
    P.OPEN[12:16] = [float(v) for v in os.environ["OT"].split(",")]
SP = np.array([(0.12, 0.030), (0.14, 0.033), (0.158, 0.025), (0.18, 0.022), (0.235, 0.028), (0.295, 0.034), (0.365, 0.029), (0.405, 0.023), (0.42, 0.026), (0.432, 0.033), (0.448, 0.033), (0.468, 0.028)])
FG = P.figure()
g = P.rig()


def wheel_gap(x, th):
    """mm off the wheel, and which part is nearest."""
    d = x - P.HUB
    R = np.hypot(d[:, 0], d[:, 2])
    y = np.abs(d[:, 1])
    rim = np.maximum(np.maximum(0.465 - R, R - 0.605), y - 0.052)
    hub = np.maximum(R - 0.134, y - 0.09)
    a = np.degrees(np.arctan2(d[:, 0], d[:, 2])) - th
    a = (a + 22.5) % 45 - 22.5
    u, v = R * np.cos(r(a)), R * np.sin(r(a))
    rho = np.hypot(v, y)
    hs = np.where((u > 0.606) & (u < 0.826), rho - np.interp(u, HA[:, 0], HA[:, 1]), 9.0)
    ss = np.where((u > 0.12) & (u < 0.468), rho - np.interp(u, SP[:, 0], SP[:, 1]), 9.0)
    return {k: 1000 * v for k, v in dict(rim=rim, hub=hub, handle=hs, spoke=ss).items()}


STEPS = float(sys.argv[1]) if __name__ == "__main__" and len(sys.argv) > 1 else 2.0

if __name__ == "__main__":
    q = FG["hands"]
    for s in "rl":
        t0, t1 = P.ON[s]
        w = t1 - t0
        b = [i for i, n in enumerate(g.names) if n.endswith("_" + s) and (n.startswith(("hand", "meta", "fore")) or (n[0] == "f" and n[1].isdigit()))]
        me = np.where((np.isin(q["I"], b) * q["W"]).sum(1) > 0.5)[0]
        rows = []
        for u in np.arange(w - 6, 181 + 7, STEPS):
            th = (t0 + u) % 180
            p = P.helm(r(th))
            f = P.helm.last
            x = P.carry(P.blend(P.dual(*P.globals_of(p)), q["I"][me], q["W"][me]), q["V"][me])
            G = wheel_gap(x, th)
            k = P._hand_way(s, th)
            rows.append((round(float(k[3]), 2), round(float(k[2]), 2), {n: int(round(v.min())) for n, v in G.items()}, round(f.reach[s], 3)))
        print(s)
        for q_ in rows:
            m = min(q_[2].values())
            print("  way", q_[0], "closed", q_[1], q_[2], "reach", q_[3], "  <-- in it" if m < -5 else "")
