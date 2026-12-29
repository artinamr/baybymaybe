"""metadiff.py [film.json]: what the film's own notes (film.meta.json) say otherwise than a film that was already put together."""
import json, sys
m = json.load(open("C:/Nerodyn/story-film/film.meta.json")); f = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "C:/Nerodyn/story-film/player/p3/site/story/film.json"))
print("in the notes:", sorted(m)); print("in the film:", sorted(f))
for k in sorted(set(m) & set(f)):
    if k == "camera": continue
    if k == "spots":
        a = {s["part"]: s["keys"] for s in m[k]}; b = {s["part"]: s["keys"] for s in f[k]}
        print("spots:", {p: (len(a.get(p, [])), len(b.get(p, []))) for p in sorted(set(a) | set(b)) if a.get(p) != b.get(p)} or "the same"); continue
    if m[k] == f[k]: print(k, "the same"); continue
    a, b = m[k], f[k]
    print(k, "differs", len(a) if hasattr(a, "__len__") else a, len(b) if hasattr(b, "__len__") else b)
    if isinstance(a, list) and isinstance(b, list): print("   ", [(x, y) for x, y in zip(a, b) if x != y][:6])
    if isinstance(a, dict) and isinstance(b, dict): print("   ", {q: (str(a.get(q))[:90], str(b.get(q))[:90]) for q in set(a) | set(b) if a.get(q) != b.get(q)})
