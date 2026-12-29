"""Only the left arm's fall is new, and only as long as it is another one: the right arm's of another set comes back whole, the left one's from 84.4 s on (eased in from 83.3).
    NEW=... python one_arm.py FOLDER       FOLDER: the set that is in the film"""
import os
import sys
from common import *
A, B = 2.3, 3.4                          # seconds after letting go
f = os.environ["NEW"] + "/data/person/moves.npz"
with np.load(f) as a, np.load(sys.argv[1] + "/data/person/moves.npz") as b:
    d = {k: a[k] for k in a.files}
    e = {k: b[k] for k in b.files}
print("right arm's fall was", round(float(np.abs(d["fall_r"] - e["fall_r"]).max()), 3), "degrees away at most; put back")
d["fall_r"] = e["fall_r"]
n, o = d["fall_l"].astype(float), e["fall_l"].astype(float)
assert n.shape == o.shape, (n.shape, o.shape)
T = P.GONE["l"] + np.arange(len(n)) / P.FALL_RATE
k = np.array([P.smooth(t, A, B) for t in T])[:, None]
print("left arm: away from the old one, degrees, at", {x: round(float(np.abs(n - o)[np.argmin(np.abs(T - x))].max()), 2) for x in (0.4, 1.0, 1.5, 2.0, 2.3, 2.6, 2.9, 3.2, 3.4, 4.0)})
out = (n * (1 - k) + o * k).astype(np.float32)
out[T >= B - 1e-9] = e["fall_l"][T >= B - 1e-9]
d["fall_l"] = out
assert set(d) == set(e) and all((d[k] == e[k]).all() for k in d if k != "fall_l"), [k for k in d if k != "fall_l" and not (d[k] == e[k]).all()]
np.savez_compressed(f, **d)
print("the left arm's fall is the old one to the last bit from", round(81 + float(T[np.nonzero((d["fall_l"] != e["fall_l"]).any(1))[0].max() + 1]), 3), "s on")
