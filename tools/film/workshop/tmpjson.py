import sys, struct, json, hashlib
from pathlib import Path
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
sys.argv = ["encode.py"]
import encode as E
out = Path("C:/Nerodyn/wt/story/public/story")
meta = json.loads(Path("C:/Nerodyn/story-film/player/live/meta.json").read_text(encoding="utf-8"))
class J: pass
j = J(); j.meta = meta; j.seconds = 160.0
j.n = 9600
tr = E.Job.tracks(j)
chunks = []
for f in sorted((out / "film").glob("h264-*.bin")):
    b = f.read_bytes()[:16]
    m, first, n, start = struct.unpack("<4sIII", b)
    chunks.append([f"film/{f.name}", f.stat().st_size, first])
chunks.sort(key=lambda c: c[2])
d = meta.get("depth", {})
doc = {"v": 1, "id": "tmp", "fps": 60, "frames": 9600, "size": [1920, 1080], "coded": [1920, 1152],
  "depth": {"y": 1084, "w": 480, "h": 270, "rows": 68, "near": d.get("near", 1.5), "far": d.get("far", 60), "curve": d.get("curve", "log")}, **tr}
doc["ungrade"] = E.ungrade_of(1.0)
sheets = [f"film/{f.name}" for f in sorted((out / "film").glob("sheet-*.avif"))]
doc["posters"] = {"step": 30, "w": 320, "h": 180, "cols": 8, "rows": 5, "count": 320, "sheets": sheets}
doc["streams"] = [{"name": "h264", "codec": "avc1.64002a", "gop": 24, "crf": 27, "bytes": sum(c[1] for c in chunks), "chunks": chunks}]
(out / "film.json").write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
print(len(chunks), "chunks", len(sheets), "sheets", doc["streams"][0]["bytes"] / 1e6, "MB")
