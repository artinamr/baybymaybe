"""link30.py [folder first ...]: the m2 preview dealt out at 30 pictures a second (each held twice), with the newer stretches in their places
(a folder of jpgs numbered as film pictures at 30 a second, depth beside them as z/<same>.png)."""
import os, sys
from pathlib import Path
P = Path("C:/Nerodyn/story-film/player")
OUT = P / "g1" / "all"
new = [P / "g1"] if len(sys.argv) < 2 else [Path(a) for a in sys.argv[1:]]
for d in ("c", "z"):
    (OUT / d).mkdir(parents=True, exist_ok=True)
    for f in (OUT / d).iterdir(): f.unlink()
base = {d: {int(f.stem): f for f in (P / "m2" / d).iterdir()} for d in ("c", "z")}
last = max(base["c"])
got = {d: {} for d in ("c", "z")}
for s in new:
    for d in ("c", "z"):
        for f in (s / d).iterdir(): got[d][int(f.stem)] = f
n = 0
for i in range(2 * last + 1):
    for d in ("c", "z"):
        f = got[d].get(i) or base[d][i // 2]
        os.link(f, OUT / d / f"{i:05d}{f.suffix}")
    n += i in got["c"]
print(2 * last + 1, "pictures,", n, "of them new")
