import json, sys
a = json.load(open("C:/Nerodyn/story-film/player/door/meta-real.json", encoding="utf-8"))
b = json.load(open("C:/Nerodyn/story-film/film.meta.json", encoding="utf-8"))
print("keys old", sorted(a)); print("keys new", sorted(b))
for k in sorted(set(a) | set(b)):
    x, y = a.get(k), b.get(k)
    if x == y: print(f"{k}: same"); continue
    s = lambda v: json.dumps(v)[:300]
    if isinstance(x, list) and isinstance(y, list):
        n = sum(1 for p, q in zip(x, y) if p != q)
        first = next(((p, q) for p, q in zip(x, y) if p != q), None)
        print(f"{k}: {len(x)} -> {len(y)} entries, {n} differ; first {s(first)}")
    else: print(f"{k}: {s(x)} -> {s(y)}")
print(json.dumps(b.get("counts"))[:1500])
print(json.dumps(b.get("door")))
