"""quick.py <sixtieths,..> : the hand's lamp for a few rests, quickly made, into lamp/site (hard links of g1's film), to try the page with"""
import json, os, shutil, sys, types
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import numpy as np
import encode as E
P = Path("C:/Nerodyn/story-film/player"); g1 = P / "g1/site/story"; out = P / "lamp/site/story"
if not out.exists(): shutil.copytree(g1, out, copy_function=os.link)
doc = json.loads((g1 / "film.json").read_text())
own = E.avif
E.avif = lambda a, crf, dst, speed=3, data=False: own(a, crf, dst, speed=8, data=data)
E.numbers = lambda *a, **k: np.zeros((540, 960, 3), np.float32); E.beside = lambda *a: 0
work = P / "lamp/work"; work.mkdir(exist_ok=True)
meta = json.loads(Path("C:/Nerodyn/story-film/film.meta.json").read_text())
class J:
    a = types.SimpleNamespace(lamp="C:/Nerodyn/story-film/surfaces/rests", lamp_model="C:/Nerodyn/wt/farm/tools/handlamp.py", develop=None, lamp_crf=26)
    fps = doc["fps"]; lead = doc.get("lead", 0); moves = E.Moves(meta["camera"], meta.get("depth", {}), types.SimpleNamespace(files=[1]))
    at = lambda self, k: (None, None)
    def name(self, stem, ext, data):
        import hashlib
        n = f"{stem}-{hashlib.sha1(data).hexdigest()[:10]}.{ext}"; (out / "film" / n).write_bytes(data); return f"film/{n}"
j = J(); j.work = work
rests = [(0, round(int(n) / 60 * j.fps), round(int(n) / 60 * 1000), 0) for n in sys.argv[1].split(",")]
doc["lamps"] = E.Job.lamps(j, rests, meta["lamp"])
(out / "film.json").unlink(); (out / "film.json").write_text(json.dumps(doc))
print({k: v for k, v in doc["lamps"].items() if k not in ("curve",)})
