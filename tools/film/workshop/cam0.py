import json
m = json.load(open("C:/Nerodyn/story-film/film.meta.json", encoding="utf-8"))
for k in m["camera"][:4]: print([round(v, 4) for v in k])
print({k: (v if k in ("depth", "up", "door") else len(v)) for k, v in m.items()})
