"""The set that is in the film's folder, as it is there: does it load, and is it the lab's to the last point? Prints the time a pose takes."""
import sys
import time
sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
import numpy as np
import person as P
import timeline as TM
print(P.__file__, "| START", TM.START, "GIVE", TM.GIVE, "| starts from rest:", P.starts())
fg, fo = P.figure(), P.Folds()
n = {k: (len(v["V"]), len(v["F"])) for k, v in fg.items()}
print("points/faces", n, "in all", sum(a for a, b in n.values()), sum(b for a, b in n.values()))
T = []
for t in (-4.0, -2.0, 7.0, 44.5, 73.6, 81.5, 87.0, 97.0, 104.0, 148.4, 150.0, 152.4, 156.0):
    a = time.time()
    s = P.shapes(P.act(t), fo)
    T.append(time.time() - a)
    assert all(np.isfinite(v).all() for v in s.values())
print("seconds a pose:", np.round(T, 2))
for t in (5.0, 20.0, 22.0, 32.0, 43.0, 60.0, 80.9):
    print(t, "hands ahead of the wheel by", round(float(np.degrees(P.stroke(t) - TM.wheel(t))), 3), "degrees")
