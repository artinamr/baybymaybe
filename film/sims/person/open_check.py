"""How near each finger comes to the wood while the hands open (mm off the nearest handle; minus is inside), and to the rim: open_check.py t0 t1 [rate 30]"""
from way_check import *
import timeline as TM
t0, t1 = float(sys.argv[1]), float(sys.argv[2])
rate = float(sys.argv[3]) if len(sys.argv) > 3 else 30.0
q = FG["hands"]
bones = lambda s, t: [i for i, n in enumerate(g.names) if n.endswith("_" + s) and t(n)]
SEL = {}
for s in "rl":
    parts = {"palm": bones(s, lambda n: n.startswith(("hand", "meta"))), **{k: bones(s, lambda n, k=k: n[0] == "f" and n[1] == str(k)) for k in range(1, 6)}, "arm": bones(s, lambda n: n.startswith("fore"))}
    SEL[s] = {k: np.where((np.isin(q["I"], b) * q["W"]).sum(1) > 0.5)[0] for k, b in parts.items()}
print("          right: palm thumb  1st  2nd  3rd  4th | rim (hand, arm) spoke        left: the same")
bad = 9e9
for t in np.arange(round(t0 * rate), round(t1 * rate) + 1) / rate:
    p = P.act(float(t))
    D = P.dual(*P.globals_of(p))
    th = float(np.degrees(TM.wheel(t)))
    line = []
    for s in "rl":
        G = {}
        for k, i in SEL[s].items():
            x = P.carry(P.blend(D, q["I"][i], q["W"][i]), q["V"][i])
            G[k] = {a: float(v.min()) for a, v in wheel_gap(x, th).items()}
        h = [G[k]["handle"] for k in ("palm", 1, 2, 3, 4, 5)]
        rim = min(G[k]["rim"] for k in ("palm", 1, 2, 3, 4, 5))
        line.append(" ".join("%5s" % (("%.1f" % v) if v < 400 else "-") for v in h) + " | %4.0f %4.0f %4.0f" % (rim, G["arm"]["rim"], min(min(G[k]["spoke"], G[k]["hub"]) for k in G)))
        if t > TM.LET_GO + 0.03:
            bad = min(bad, *h, rim, G["arm"]["rim"], G["arm"]["handle"])
    print("%.3f  " % t, line[0], "   ", line[1], " <--" if any(float(v) < -1.5 for l in line for v in l.replace("|", "").split() if v != "-") else "")
print("deepest after the moment:", round(bad, 1), "mm")
