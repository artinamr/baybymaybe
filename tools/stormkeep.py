"""
Writes down once how the storm is worked out from the heaps (which tile takes which place, and when): film/data/storm.npz.
Every machine reads it from then on. To be run again whenever the heaps or film/storm.py change (then tools/turnkeep.py, tools/stormdump.py and sims/jostle.py too, in this order).

    python tools/bl.py tools/stormkeep.py
"""
import os
import sys

os.environ["STORM_FRESH"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
import numpy as np

import lib as L
import storm as ST
import world as WD

L.reset()
w = WD.World()
w.pose(86.0)
S = w.storm
f = os.path.join(HERE, "..", "film", "data", "storm.npz")
D = {k: getattr(S, k) for k in ST.KEPT}
D = {k: v.astype(np.float32) if v.dtype.kind == "f" else v.astype(np.int32) if v.dtype.kind == "i" else v for k, v in D.items()}
was = "C:/Nerodyn/story-film/out/storm_in.npz"
if os.path.exists(was):
    z = np.load(was)
    print("against the heaps the making way was worked out for: furthest", float(np.abs(z["p0"] - S.p0).max()) if len(z["p0"]) == S.n else "other number", "stamps", ST.stamp(z["p0"]), ST.stamp(S.p0), ST.stamp(D["p0"].astype(float)))
np.savez_compressed(f, floor_n=S.floor_n, **D)
print("kept", S.n, "tiles,", round(os.path.getsize(f) / 1e6, 1), "MB", {k: str(v.dtype) for k, v in D.items()})
