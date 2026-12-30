import json
d = json.load(open("C:/Nerodyn/story-film/player/shelves/E01/E01-0/cell-004/note.json"))
print({k: (v if not isinstance(v, (dict, list)) or len(str(v)) < 200 else str(v)[:200]) for k, v in d.items()})
