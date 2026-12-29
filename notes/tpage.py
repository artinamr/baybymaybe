"""tpage.py y1|y2 [variants]: the page's sum against the drawn picture between"""
import sys, os, time, itertools
import page as G, cv2, numpy as np
from mlook import read
from concurrent.futures import ProcessPoolExecutor
F = "C:/Nerodyn/story-film/farm/"; MV = "C:/Nerodyn/story-film/out/mv1/"
def pic(p): return cv2.imread(p).astype(np.float32)
def err(p, T): return float(np.sqrt(((p - T) ** 2).mean())), float((cv2.blur(np.abs(p - T).mean(-1), (9, 9)) > 10).mean() * 100)
def fine(p): y = p @ G.LUM; return float(np.abs(y - cv2.GaussianBlur(y, (0, 0), 1.2)).mean())
def deep(p, blur):
    z = cv2.imread(p, -1).astype(np.float32) / 255; return z
VAR = {"plain": dict(), "fine960": dict(size=(960, 540)), "fine1920": dict(size=(1920, 1080)), "exactz": dict(z16=True), "own270": dict(full=True), "both1920": dict(full=True, z16=True, size=(1920, 1080)), "noblur": dict(blur=0), "nogrow": dict(k=1), "nograw0": dict(k=1, blur=0),
       "t6": dict(turns=6), "near": dict(soft=False), "near1920": dict(soft=False, size=(1920, 1080)), "far": dict(close=0.08), "lost6": dict(lost=6.0), "lost1.5": dict(lost=1.5), "both": dict(blur=0, close=0.08), "t2": dict(turns=2), "t3": dict(turns=3), "both8": dict(blur=0, close=0.08, turns=8), "both960": dict(blur=0, close=0.08, size=(960, 540)), "c12": dict(blur=0, close=0.12, lost=4.0), "nog": dict(blur=0, close=0.08, k=1), "best": dict(size=(960, 540), k=1, blur=0, soft=False)}
def job(a):
    n, pa, pt, pb, ma, mb, ta, tb, m, names, out = a; A, T, B = pic(pa), pic(pt), pic(pb); R = {"fade": 0.5 * (A + B)}; dt = {}
    oa, za = read(ma); ob, zb = read(mb); oa, ob = oa * m, ob * m; ya, yb = deep(pa[:-4] + ".z.png", 0), deep(pb[:-4] + ".z.png", 0)
    for v in names:
        o = dict(VAR[v]); k, blur, z16, full = o.pop("k", 3), o.pop("blur", 0.6), o.pop("z16", False), o.pop("full", False); t0 = time.time()
        (ca, wa), (cb, wb) = G.grow(za if z16 else ya, oa, k), G.grow(zb if z16 else yb, ob, k)
        if not full: wa, wb = G.halve(ca, wa), G.halve(cb, wb)
        if blur: ca, cb = cv2.GaussianBlur(ca.astype(np.float32), (0, 0), blur), cv2.GaussianBlur(cb.astype(np.float32), (0, 0), blur)
        R[v] = G.moment(A, B, ca.astype(np.float32), cb.astype(np.float32), wa.astype(np.float32), wb.astype(np.float32), ta, tb, 0.5, **o); dt[v] = time.time() - t0
    if out:
        for k, p in dict(R, truth=T).items(): cv2.imwrite(f"{out}-{k}.png", np.clip(p, 0, 255).astype(np.uint8))
    return n, float(np.percentile(np.hypot(oa[..., 0], oa[..., 1]), 99)), {k: err(p, T) for k, p in R.items()}, {k: fine(p) / fine(T) for k, p in R.items()}
if __name__ == "__main__":
    m, names = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "plain").split(","); ms = lambda t: "%06d" % round(t * 1000); J = []
    if m == "y1":
        for i, t in enumerate((1.5, 43.8, 68.8, 88.6, 90.5, 99.2, 117.6, 142.6)): J.append((f"{t:6.1f}", f"{F}y1/{i + 1}0000.jpg", f"{F}y1/{i + 1}0002.jpg", f"{F}y1/{i + 1}0004.jpg", f"{MV}{ms(t)}.m.png", f"{MV}{ms(t + 2 / 60)}.m.png", t, t + 2 / 60, 2.0, names, f"p3/pg1-{t:.1f}"))
    else:
        for t in (1.5, 43.8, 47.4, 68.8, 81.3, 88.6, 90.5, 99.2, 117.6, 130.0, 142.6, 152.0): J.append((f"{t:6.1f}", f"{F}y2/{ms(t)}.jpg", f"{F}y2/{ms(t + 1 / 120)}.jpg", f"{F}y2/{ms(t + 1 / 60)}.jpg", f"{MV}{ms(t)}.m.png", f"{MV}{ms(t + 1 / 60)}.m.png", t, t + 1 / 60, 1.0, names, f"p3/pg2-{t:.1f}"))
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(job, J))
    for n, x, e, s in R: print(f"{n}  own {x:5.1f}  " + "  ".join(f"{k} {v[0]:5.2f} {v[1]:4.1f}% {s[k]:.2f}" for k, v in e.items()))
    print("mean  ", "  ".join(f"{k} {np.mean([r[2][k][0] for r in R]):.2f} {np.mean([r[2][k][1] for r in R]):.1f}%" for k in R[0][2]))
