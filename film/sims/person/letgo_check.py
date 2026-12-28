"""Do the opening hands clear the handles as they leave (mm, minus is inside)? letgo_check.py"""
from way_check import *
import timeline as TM
q = FG["hands"]
ME = {}
for s in "rl":
    b = [i for i, n in enumerate(g.names) if n.endswith("_" + s) and (n.startswith(("hand", "meta", "fore")) or (n[0] == "f" and n[1].isdigit()))]
    ME[s] = np.where((np.isin(q["I"], b) * q["W"]).sum(1) > 0.5)[0]
for t in np.arange(80.94, 82.95, 1 / 30):
    p = P.act(float(t))
    D = P.dual(*P.globals_of(p))
    th = float(np.degrees(TM.wheel(t)))
    out = []
    for s in "rl":
        x = P.carry(P.blend(D, q["I"][ME[s]], q["W"][ME[s]]), q["V"][ME[s]])
        G = wheel_gap(x, th)
        out.append({k: int(round(v.min())) for k, v in G.items()})
    print(f"{t:.2f}", out[0], out[1], "<--" if min(min(o.values()) for o in out) < -5 else "")
