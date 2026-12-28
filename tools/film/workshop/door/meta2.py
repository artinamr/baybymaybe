import json
m = json.load(open("C:/Nerodyn/story-film/player/door/meta.json", encoding="utf-8"))
m["door"] = {"reach": 16, "focus": [0.6, 0.42], "lamp": {"pivot": [0, -2.3, 19.0], "hang": 11.5}, "camera": {"eye": [5.4, -15.6, 2.1], "at": [-3.6, 1.3, 4.75], "across": 53}}
json.dump(m, open("C:/Nerodyn/story-film/player/door/meta-real.json", "w", encoding="utf-8"))
