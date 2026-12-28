"""The reach for the lamp with the figure's own hands and clothes: finger to knob, hand to shade, everything to the table, feet, trunk. reach_check.py"""
import sys
from common import *
from lamp_near import DOME, KNOB
np.set_printoptions(precision=1, suppress=True, linewidth=200)
FG, g = P.figure(), P.rig()
q = FG["hands"]
bones = [i for i, n in enumerate(g.names) if n.endswith("_r") and (n.startswith(("hand", "meta", "fore2")) or (n[0] == "f" and n[1].isdigit()))]
H = np.where((np.isin(q["I"], bones) * q["W"]).sum(1) > 0.5)[0]
TIPB = (q["I"][H] == g.i["f23_r"]) * q["W"][H]
tip = TIPB.sum(1) > 0.5
LX, LY = P.SWITCH[:2]
TABLE = np.array([1.25, -2.05])
import strip as ST
hung = ST.Hung()
NK = next(n for n in g.names if n.startswith("neck"))


def lamp(v, press):
    """mm between points and the shade, and the knob (minus: inside)."""
    r, z = np.hypot(v[:, 0] - LX, v[:, 1] - LY), v[:, 2] - P.FLOOR
    d = np.sqrt((r[:, None] - DOME[:, 0]) ** 2 + (z[:, None] - DOME[:, 1]) ** 2).min(1)
    ins = (r < 0.132) & (z < 0.970 + 0.098 * np.sqrt(np.clip(1 - (r / 0.132) ** 2, 0, 1))) & (z > 0.96)
    k = np.sqrt((r[:, None] - KNOB[:, 0]) ** 2 + (z[:, None] - KNOB[:, 1] + press) ** 2).min(1)
    kin = (r < np.interp(z + press, KNOB[:, 1], KNOB[:, 0], left=0, right=0)) & (z + press > 1.064) & (z + press < 1.0875)
    return 1000 * np.where(ins, -d, d), 1000 * np.where(kin, -k, k), r, z


def table(v):
    r = np.hypot(v[:, 0] - TABLE[0], v[:, 1] - TABLE[1])
    z = v[:, 2] - P.FLOOR
    dz = np.maximum(np.maximum(0.712 - z, z - 0.740), 0)
    top = np.where(r > 0.43, np.hypot(r - 0.43, dz), np.where(dz > 0, dz, -np.minimum(0.43 - r, 0.014)))
    foot = (r[z < 0.06] - 0.268).min() if (z < 0.06).any() else 9
    return 1000 * top.min(), 1000 * foot


if __name__ == "__main__":
    X = np.array([P.joint(P.act(float(t)), "f31_r") for t in np.arange(149.0, 151.5, 1 / 30)])
    v = np.linalg.norm(np.diff(X, axis=0), axis=1) * 30
    print("hand: fastest going", v[:30].max().round(2), "m/s, coming back", v[36:].max().round(2))
    print("time | finger on knob: height over it, nearest | rest of the hand to shade, knob | body to table top, boots to its foot | arm reach, wrist (palm, flex, side) | feet apart, trunk flex side turn, lean")
    for t in np.arange(149.0, 151.6, 0.1):
        p = P.act(float(t))
        s = P.shapes(p, hung)
        f = P.lamp_off.last
        press = 0.004 * np.exp(-((t - 150.0) / 0.10) ** 2)
        v = s["hands"][H]
        d, k, r, z = lamp(v, press)
        on = tip & (r < 0.012)
        body = np.concatenate([s["cloth"], s["boots"], s["hands"]])
        a, b = table(body)
        c = [lamp(s[n], press)[0].min() for n in ("cloth", "cuffs")]
        ft = [P.joint(p, "foot_" + x) for x in "lr"]
        tr = P.joint(p, NK) - P.joint(p, "pelvis")
        lean = np.degrees(np.arccos(tr[2] / np.linalg.norm(tr)))
        print(f"{t:.1f} | {(1000 * (z[on].min() - 1.0875 + press) if on.any() else np.nan):6.1f} {k[tip].min():6.1f} | {d[~tip].min():6.1f} {k[~tip].min():6.1f}  sleeve {min(c):6.0f} | {a:6.0f} {b:6.0f} | {f.reach.get("r", 0):.3f} {f.arm_read('r')[-3:]} | {np.linalg.norm(ft[1][:2] - ft[0][:2]):.2f} {f.now['sp']} {lean:.0f}")
