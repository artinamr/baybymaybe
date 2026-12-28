import json, re
m = json.load(open("C:/Nerodyn/story-film/film.meta.json", encoding="utf-8"))
for k, v in m.items():
    if isinstance(v, list): print(k, len(v), json.dumps(v[:2])[:300], "...", json.dumps(v[-1])[:200])
    else: print(k, json.dumps(v)[:300])
print("creep", json.dumps(m.get("creep")))
print("creepP", json.dumps(m.get("creepP")))
print("parallax", json.dumps(m.get("parallax"))[:600])
