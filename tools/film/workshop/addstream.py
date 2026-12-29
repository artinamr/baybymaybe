"""addstream.py <film folder> <folder with other streams>: puts the second one's streams (and files) into the first one's film."""
import json, shutil, sys
from pathlib import Path
a, b = Path(sys.argv[1]), Path(sys.argv[2])
A, B = (json.loads((x / "film.json").read_text(encoding="utf-8")) for x in (a, b))
assert (A["fps"], A["frames"]) == (B["fps"], B["frames"]), "not the same film"
for s in B["streams"]:
    A["streams"] = [t for t in A["streams"] if t["name"] != s["name"]] + [s]
    for f, *_ in s["chunks"]:
        if not (a / f).exists(): shutil.copy2(b / f, a / f)
order = ["av1", "hevc", "h264", "av1-720", "hevc-720", "h264-720"]
A["streams"].sort(key=lambda s: order.index(s["name"]))
(a / "film.json").write_text(json.dumps(A, separators=(",", ":")), encoding="utf-8")
print([(s["name"], round(s["bytes"] / 1e6, 1), len(s["chunks"])) for s in A["streams"]])
