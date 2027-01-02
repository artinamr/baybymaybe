"""
ONE TILE OF THE STORM STARTS FROM ELSEWHERE: the storm was worked out once for the heaps as they lay (film/data/storm.npz,
jostle.npz, turns.npz), and it stops when they lie otherwise. If it is only a tile or two that stand a hand's breadth from
where they stood, and nothing else, nobody has to work it out again: it starts from where it stands now and goes the same way.

    python tools/bl.py tools/stormdump.py -- <new.npz>        what it starts from now (without FILM_STRICT)
    python tools/stormone.py <new.npz> [do]                   says who; with `do` it writes it down
"""
import os
import sys
from unittest.mock import MagicMock

for m in ("bpy", "bmesh", "mathutils", "mathutils.noise"):
    sys.modules.setdefault(m, MagicMock())
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "film")]
sys.path.append("C:/Nerodyn/tools/pylib")
import numpy as np

import storm as ST

D = os.path.join(HERE, "..", "film", "data")
new = np.load(sys.argv[1])
p0, q0 = new["p0"], new["q0"]
old = dict(np.load(os.path.join(D, "storm.npz")).items())
far = np.abs(old["p0"] - p0).max(1)
turn = np.degrees(2 * np.arccos(np.clip(np.abs((old["q0"] * q0).sum(1)), 0, 1)))
who = np.flatnonzero((far >= 0.003) | (turn > 0.5))
for i in who:
    print(f"tile {i}: {far[i] * 100:.1f} cm, {turn[i]:.1f} degrees from where it stood")
if len(who) > 4 or (far[who] > 0.3).any() or (turn[who] > 20).any():
    raise SystemExit("too many, or too far: work it out again (stormkeep.py, turnkeep.py, sims/jostle.py, sims/round.py)")
if "do" in sys.argv:
    for i in who:
        old["p0"][i], old["q0"][i] = p0[i], q0[i]
    np.savez_compressed(os.path.join(D, "storm.npz"), **old)
    for f in ("jostle.npz", "turns.npz"):
        z = dict(np.load(os.path.join(D, f)).items())
        print(f, z["check"], "->", ST.stamp(p0))
        z["check"] = ST.stamp(p0)
        np.savez_compressed(os.path.join(D, f), **z)
    print("written")
