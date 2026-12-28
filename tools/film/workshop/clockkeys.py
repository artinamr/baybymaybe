"""The wall's clock and the board's changes, as the picture's own scripts have them now (reads them, writes nothing there)."""
import json, sys, re
sys.dont_write_bytecode = True
from unittest.mock import MagicMock
FARM = "C:/Nerodyn/wt/farm/film"
sys.path.insert(0, FARM)
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"): sys.modules[k] = MagicMock()
import numpy as np
import timeline as TM
def keys(a, b, tol):
    t = np.arange(a, b + 1e-9, 1 / 60)
    m = np.array([TM.hours(x) * 60 for x in t])
    keep = {0, len(t) - 1}
    def go(i, j):
        if j - i < 2: return
        k = np.arange(i + 1, j)
        d = np.abs(m[k] - (m[i] + (m[j] - m[i]) * (t[k] - t[i]) / (t[j] - t[i])))
        n = int(d.argmax())
        if d[n] > tol: keep.add(int(k[n])); go(i, int(k[n])); go(int(k[n]), j)
    go(0, len(t) - 1)
    return [[round(float(t[i]), 2), round(float(m[i]), 1)] for i in sorted(keep)]
ev = keys(9, 33.95, 0.12)
ni = keys(33.95, 44, 1.2)
re_ = keys(90.4, 95.9, 1.0)
print(len(ev), ev); print(len(ni), ni); print(len(re_), re_)
src = open(FARM + "/world.py", encoding="utf-8").read()
blk = src[src.index("BOARD = ["):]; blk = blk[:blk.index("\n]\n")]
print([float(x) for x in re.findall(r"^\s+(?:\((-?[\d.]+),|\*(?:told|ticking)\(([\d.]+),)", blk, re.M) for x in x if x])
print([l.strip() for l in blk.splitlines() if "ticking(" in l or "told(" in l])
for t in (9, 12, 20, 24.6, 27.2, 30, 32.35, 33.9, 36, 38, 39.3, 41, 43.9, 46, 90.4, 92, 93, 94, 95.9, 100):
    h = TM.hours(t); print(t, f"{int(h) % 24}:{h * 60 % 60:05.2f}", end="  ")
json.dump(dict(clock=ev + ni[1:] + re_), open("C:/Nerodyn/story-film/player/clock.json", "w"))
