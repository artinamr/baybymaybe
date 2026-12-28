import json
m = json.load(open("C:/Nerodyn/story-film/film.meta.json", encoding="utf-8"))
for k, v in m.items():
    s = json.dumps(v)
    print(k, type(v).__name__, len(v) if hasattr(v, "__len__") else "", s[:420], "..." if len(s) > 420 else "")
for s in m.get("spots", []):
    k = s["keys"]
    print("spot", s["part"], len(k), k[0], k[-1])
