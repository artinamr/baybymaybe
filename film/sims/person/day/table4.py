"""The pictures of trial da4: the new arm in motion, and the rests that changed since da3."""
import numpy as np
r = lambda a, b, s: [round(float(x), 3) for x in np.arange(a, b + 1e-6, s)]
L = [([118.3, 125.617], "w=1440 spp=40"), ([129.783, 154.583], "w=1440 spp=40"), (r(117.2, 118.7, 0.1) + [119.0] + r(124.6, 126.8, 0.2), "w=640 spp=8")]
with open("C:/Nerodyn/wt/farm-day/film/day.txt", "w", newline="\n") as f:
    for t, s in L:
        f.write("times=" + ",".join("%.3f" % x for x in t) + " " + s + "\n"); print(len(t), s)
