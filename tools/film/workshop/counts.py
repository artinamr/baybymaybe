"""What the page counts, from the film's own numbers (reads the farm's scripts, writes nothing there)."""
import json, os, sys
sys.dont_write_bytecode = True
from unittest.mock import MagicMock
FARM = "C:/Nerodyn/wt/farm/film"
sys.path.insert(0, FARM)
for k in ("bpy", "bmesh", "mathutils", "mathutils.noise"): sys.modules[k] = MagicMock()
import numpy as np
import crowd, flow, timeline as TM
r = lambda v: [round(float(x), 2) for x in sorted(v)]
C = crowd.Crowd()
z = np.zeros(flow.N)
night = flow.Night(z, z, z)
out = dict(website=r(C.off[C.go]), followup=r(flow.ends().when), mail=r(night.land[1:]))
print({k: len(v) for k, v in out.items()})
for k, v in out.items(): print(k, v)
# the clock on the wall: when does each minute turn over?
t = np.arange(9, 46.6, 1 / 240)
h = np.array([TM.hours(x) for x in t]) * 60
m = np.round(h).astype(int)
turn = t[1:][np.diff(m) != 0]
print("minutes that turn over between 9 and 46.6 s:", int(np.abs(np.diff(m)).sum()), "in", len(turn), "moments")
for a, b in ((9, 32.35), (32.35, 33.95), (33.95, 39.3), (39.3, 44), (44, 46.6)):
    k = (t[1:] >= a) & (t[1:] < b)
    print(f"  {a:6.2f} to {b:6.2f}: {int(np.abs(np.diff(m))[k].sum())} minutes")
json.dump(out, open("C:/Nerodyn/story-film/player/counts.json", "w"))
