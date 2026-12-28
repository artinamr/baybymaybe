"""How far each hand has to move out, sideways, to clear the trousers (mm, + = it is inside), moment by moment."""
import sys
import numpy as np
from t_person import parts, P, vw, fg, fo
g = P.rig()
q = fg["cloth"]
z = np.load("C:/Nerodyn/story-film/person/work/final/garb.npz")
trou = np.zeros(len(q["V"]), bool)
for nm in ("FR", "BR", "FL", "BL"):
    trou[np.unique(z["I_" + nm])] = True
hz = fg["hands"]
past = {}
for s in "lr":
    b = [i for i, n in enumerate(g.names) if n.endswith("_" + s) and (n.startswith(("hand", "meta", "fore2")) or (n[0] == "f" and n[1].isdigit()))]
    past[s] = np.where((np.isin(hz["I"], b) * hz["W"]).sum(1) > 0.7)[0]


def need(p, cell=0.010):
    d = P.dual(*P.globals_of(p))
    u = fo.at(p.cloth, q["V"])[trou]
    c = P.carry(P.blend(d, q["I"][trou], q["W"][trou]), u) - p.root
    h = P.carry(P.blend(d, hz["I"], hz["W"]), hz["V"]) - p.root
    R, _ = P.globals_of(p)
    A = R[g.i["pelvis"]]                       # the pelvis' own sideways and forwards
    ax = A @ np.array([1.0, 0, 0]); ax[2] = 0; ax /= np.linalg.norm(ax)
    ay = np.array([-ax[1], ax[0], 0])
    out = {}
    for s, k in (("l", -1), ("r", 1)):
        H = h[past[s]]
        cx, cy, cz = k * (c @ ax), c @ ay, c[:, 2]
        hx, hy, hz_ = k * (H @ ax), H @ ay, H[:, 2]
        j = (cx > 0.02) & (cz < 0.05) & (cz > -0.45)
        grid = np.full((80, 60), -9.0)
        a, b = ((cy[j] + 0.40) / cell).astype(int).clip(0, 79), ((cz[j] + 0.48) / cell).astype(int).clip(0, 59)
        np.maximum.at(grid, (a, b), cx[j])
        # (holes in the grid are filled from beside them)
        for _ in range(2):
            m = np.maximum.reduce([np.roll(grid, o, ax_) for o in (-1, 1) for ax_ in (0, 1)])
            grid = np.where(grid < -1, m, grid)
        a, b = ((hy + 0.40) / cell).astype(int), ((hz_ + 0.48) / cell).astype(int)
        ok = (a >= 0) & (a < 80) & (b >= 0) & (b < 60)
        v = np.where(ok, grid[a.clip(0, 79), b.clip(0, 59)] - hx, -9)
        out[s] = float(v.max()) if ok.any() and v.max() > -1 else -0.5
    return out


if __name__ == "__main__":
    a, b, st = (float(x) for x in sys.argv[1:4])
    for t in np.arange(a, b + 1e-6, st):
        r = need(P.act(float(t)))
        print("%.2f  l %5.0f  r %5.0f" % (t, r["l"] * 1000, r["r"] * 1000))
