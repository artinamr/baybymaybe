"""The grip's place in the hand (hand.py) goes into the bones' file."""
from common import *
f = os.environ["NEW"] + "/data/person/rig.npz"
d = dict(np.load(f))
g = P.rig()
q = np.load(WORK + "grip.npz")
h = g.hand["r"]
M = np.stack([h["F"], h["N"], h["T"]], 1)
c, b = M @ q["c"], M @ q["b"]           # from the wrist joint, and the bar's direction towards the thumb
fl = np.array([-1.0, 1, 1])
d["grip_c"], d["grip_b"] = np.stack([c * fl, c]), np.stack([b * fl, b])
np.savez(f, **d)
print(d["grip_c"], d["grip_b"], q["curl"], q["thumb"])
