"""
Works out once when each tile of the storm turns (film/storm.py, when()): film/data/turns.npz, read by every machine from then on.
To be run again whenever film/data/storm.npz or the storm's wind changes.

    python tools/turnkeep.py
"""
import os
import sys
from unittest.mock import MagicMock

for m in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules.setdefault(m, MagicMock())
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
import numpy as np

import storm as ST

D = os.path.join(HERE, "..", "film", "data")
z = np.load(os.path.join(D, "storm.npz"))
if os.path.exists(os.path.join(D, "turns.npz")):
    os.remove(os.path.join(D, "turns.npz"))
s = ST.Storm(z["p0"], z["q0"], z["id"], z["tone"])
K = s.kept
np.savez_compressed(os.path.join(D, "turns.npz"), check=ST.stamp(s.p0), **{k: v.astype(np.int32 if len(k) == 2 else np.float32) for k, v in K.items()})
for k, w in (("up", "into the wind"), ("dn", "into their places")):
    d = K[k + "1"] - K[k + "0"]
    print(f"{len(d)} of {s.n} turn {w} at another time than they did: in {np.percentile(d, 50):.2f} s half of them, 1 in 100 in under {np.percentile(d, 1):.2f}, the quickest {d.min():.2f}")
