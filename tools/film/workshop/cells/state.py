import json
s = json.load(open("C:/Nerodyn/story-film/final/state.json"))
print(s.keys())
for k, r in s.get("runs", {}).items():
    print(k, {a: (b if not isinstance(b, (list, dict)) else f"{type(b).__name__} of {len(b)}") for a, b in r.items()}, (r.get("names") or [])[:4])
