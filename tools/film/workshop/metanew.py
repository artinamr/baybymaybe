"""metanew.py: film.meta.json as it is now against the film.json of the scratch film (tracks, parts, counts), with some tolerance"""
import json
a = json.load(open("C:/Nerodyn/story-film/player/door/site/story/film.json", encoding="utf-8"))
b = json.load(open("C:/Nerodyn/story-film/film.meta.json", encoding="utf-8"))
print("new meta:", {k: (len(v) if hasattr(v, "__len__") else v) for k, v in b.items()})
def flat(v):
    return [float(x) for q in v for x in (flat(q) if isinstance(q, list) else [q])] if isinstance(v, list) else [float(v)]
for k in ("map", "focus", "lamp", "dust", "parallax", "creep", "paper"):
    x, y = a.get(k), b.get(k)
    if x is None or y is None: print(k, "old" if y is None else "new", "only"); continue
    fx, fy = flat(x), flat(y)
    worst = max((abs(p - q) for p, q in zip(fx, fy)), default=0) if len(fx) == len(fy) else None
    print(f"{k}: {len(x)} -> {len(y)} keys" + (f", at most {worst:.4f} apart" if worst is not None else ", another number of values"))
A = {s["part"]: s["keys"] for s in a["spots"]}; B = {s["part"]: s["keys"] for s in b["spots"]}
import collections
print("parts:", collections.Counter(s["part"] for s in a["spots"]) == collections.Counter(s["part"] for s in b["spots"]))
for i, (s, u) in enumerate(zip(a["spots"], b["spots"])):
    if s["part"] != u["part"] or len(s["keys"]) != len(u["keys"]) or max(abs(p - q) for p, q in zip(flat(s["keys"]), flat(u["keys"]))) > 0.02:
        print(f"  part {i} {s['part']}: {s['keys'][0][0]:.2f} to {s['keys'][-1][0]:.2f} s in {len(s['keys'])} -> {u['part']} {u['keys'][0][0]:.2f} to {u['keys'][-1][0]:.2f} s in {len(u['keys'])}")
print(len(a["spots"]), "->", len(b["spots"]))
for k in sorted(set(a["counts"]) | set(b["counts"])):
    x, y = a["counts"].get(k), b["counts"].get(k)
    if x is None or y is None: print("counts", k, x and len(x), "->", y and len(y)); continue
    fx, fy = flat(x), flat(y)
    same = len(fx) == len(fy) and max(abs(p - q) for p, q in zip(sorted(fx), sorted(fy))) < 0.02
    print(f"counts {k}: {len(x)} -> {len(y)}", "same" if same else f"differ: {[round(v, 2) for v in fx][:12]} -> {[round(v, 2) for v in fy][:12]}")
import numpy as np
def at(keys, t):
    k = np.array(keys, float); return np.array([np.interp(t, k[:, 0], k[:, i]) for i in range(1, k.shape[1])]).T
print("\nwhere the new parts and the focus really lie elsewhere (more than 2% of the picture):")
for s, u in zip(a["spots"], b["spots"]):
    t = np.arange(u["keys"][0][0], u["keys"][-1][0], 0.1)
    d = np.abs(at(s["keys"], t) - at(u["keys"], t)).max(1)
    if d.max() > 0.02: print(f"  {u['part']:9} {t[0]:.1f}..{t[-1]:.1f}: up to {d.max():.3f} at {t[d.argmax()]:.1f} s; over 2% from {t[d > .02][0]:.1f} to {t[d > .02][-1]:.1f} s")
t = np.arange(0, 159.9, 0.1); d = np.abs(at(a["focus"], t) - at(b["focus"], t)).max(1)
print(f"  focus: up to {d.max():.3f} at {t[d.argmax()]:.1f} s", "" if d.max() < .02 else f"over 2% from {t[d > .02][0]:.1f} to {t[d > .02][-1]:.1f} s")
