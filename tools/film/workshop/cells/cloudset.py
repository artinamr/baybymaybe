"""cells/cloud: what the free machine has for cell 4 when it begins, by the same relative names (hard links)."""
import json, os
from pathlib import Path
F, to = Path("C:/Nerodyn/story-film/final"), Path("C:/Nerodyn/story-film/player/cells/cloud/room")
plan = json.loads(Path("C:/Nerodyn/wt/story/farm/encode.json").read_text(encoding="utf-8"))
j = plan["jobs"][0]
n = 0
for p in range(j["first"], j["last"] + 1):
    for src, dst in ((F / f"plates/{p:05d}.jxl", to / f"plates/{p:05d}.jxl"), (F / f"plates/{p:05d}.z.png", to / f"plates/{p:05d}.z.png"), (F / f"moves/{p:05d}.m.png", to / f"moves/{p:05d}.m.png")):
        if not dst.exists(): os.link(src, dst)
        n += 1
(to / "meta.json").write_text(json.dumps({"map": plan["map"]}))
print(n, "files;", j["what"], plan["args"])
