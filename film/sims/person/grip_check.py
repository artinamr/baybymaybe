"""How well the hands hold through a turn: how far the wrist is from where it should be, the wood in the palm and under the fingers, how far a hand slides on it. grip_check.py"""
from common import *
import gripper as GR
r = np.radians
FG = P.figure()["hands"]
g = P.rig()
bones = lambda s, t: [i for i, n in enumerate(g.names) if n.endswith("_" + s) and t(n)]
worst = {}
for s in "rl":
    a0, a1 = P.ON[s]
    own = np.where((np.isin(FG["I"], bones(s, lambda n: n.startswith(("hand", "meta")) or (n[0] == "f" and n[1].isdigit()))) * FG["W"]).sum(1) > 0.7)[0]
    parts = {"palm": bones(s, lambda n: n.startswith(("hand", "meta"))), **{f"f{k}": bones(s, lambda n, k=k: n.startswith((f"f{k}2", f"f{k}3"))) for k in range(1, 6)}}
    sel = {k: np.where((np.isin(FG["I"], b) * FG["W"]).sum(1) > 0.6)[0] for k, b in parts.items()}
    prev, rows, slide = None, [], 0
    for th in np.arange(a0 + 8, a1 - 7, 4.0):
        p = P.helm(r(th))
        x = P.carry(P.blend(P.dual(*P.globals_of(p)), FG["I"], FG["W"]), FG["V"])
        c = P._hand_way(s, th % 180)[0]
        o = np.array([np.sin(r(c)), 0, np.cos(r(c))])
        d = x - P.HUB
        u = d @ o
        rho = np.linalg.norm(d - u[:, None] * o, axis=1)
        w = np.interp(u, GR.HA[:, 0], GR.HA[:, 1])
        G = 1000 * np.where((u > 0.826) | (u < 0.606), 99, rho - w)
        rows.append([G[sel[k]].min() for k in parts])
        # (the same skin in the wheel's own axes: does it stay where it is?)
        tan = np.array([np.cos(r(c)), 0, -np.sin(r(c))])
        y = np.stack([d @ o, d @ tan, d[:, 1]], 1)[own]
        if prev is not None:
            slide = max(slide, 1000 * float(np.linalg.norm(y - prev, axis=1).max()))
        prev = y
    R = np.array(rows)
    print(s, "through the hold, mm off the wood (least, most):", {k: (round(float(R[:, i].min()), 1), round(float(R[:, i].max()), 1)) for i, k in enumerate(parts)}, "| slides at most", round(slide, 2), "mm in 4 degrees")
