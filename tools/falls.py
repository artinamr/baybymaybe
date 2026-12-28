"""
Many ways for the last jobs to fall off the broken end, to choose one from (sims/ends.py, sims/fall.py).
On the farm: tool=falls deal=i/n many=96 out=DIR      each that ends with Sam's face to the lens is kept, <k>.npz
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "film"), os.path.join(HERE, "..", "film", "sims")]
import numpy as np

import ends
import fall
import lib as L

A = dict(a.split("=", 1) for a in L.argv() if "=" in a)
i, n = map(int, A.get("deal", "0/1").split("/"))
out = os.path.abspath(A["out"])
os.makedirs(out, exist_ok=True)
EYE = np.array([float(x) for x in A.get("eye", "28.1,-5.0,3.6").split(",")])
lines = []
for k in range(int(A.get("many", 8)))[i::n]:
    s0 = time.time()
    rng = np.random.default_rng(1000 + k)
    w = (float(rng.uniform(-1.6, 0.4)), float(rng.uniform(-1.5, 3.0)), float(rng.normal(0, 0.4)), float(rng.uniform(-0.7, -0.1)))
    z = fall.run(ends.start(*w, seed=3 + k), say=False)
    s, r = z["pos"][-1, -1].astype(float), z["rot"][-1, -1].astype(float)
    face, up = (L.quat_rot(r[None], np.array([v], float))[0] for v in ((0, -1, 0), (0, 0, 1)))
    v = (EYE - s) / np.linalg.norm(EYE - s)
    right = np.cross(-v, [0, 0, 1.0])
    right /= np.linalg.norm(right)
    turn = np.degrees(np.arctan2(up @ right, up @ np.cross(right, -v)))
    d = np.linalg.norm(np.diff(z["pos"][363:, -1], axis=0), axis=1)
    still = 63.55 + (np.flatnonzero(d > 0.0015).max() if (d > 0.0015).any() else 0) / 60
    far = np.linalg.norm(z["loose_pos"] - z["loose_pos"][:1], axis=2).max(0) if "loose_pos" in z and z["loose_pos"].shape[1] else np.zeros(1)
    good = face @ v > 0.45 and abs(turn) < 60 and s[1] < 1.2
    lines.append(f"{k:03d} Sam {s.round(2)} face {face @ v:+.2f} turned {turn:+4.0f} still {still:.2f} stirred {len(far)} most {far.max():.2f} six x {z['pos'][-1, :-1, 0].min():.1f}..{z['pos'][-1, :-1, 0].max():.1f} {'KEPT' if good else ''} {np.round(w, 2)} {time.time() - s0:.0f}s")
    print(lines[-1], flush=True)
    if good:
        np.savez_compressed(os.path.join(out, f"{k:03d}.npz"), start=np.array(w), **z)
open(os.path.join(out, f"falls-{i:02d}.txt"), "w").write("\n".join(lines) + "\n")
