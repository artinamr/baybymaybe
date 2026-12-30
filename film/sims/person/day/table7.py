"""The pictures of trial da7: the night with Sam in his place, his rim down to an ember."""
import numpy as np
r = lambda a, b, s: [round(float(x), 3) for x in np.arange(a, b + 1e-6, s)]
L = [([116.217], "w=1440 spp=40"), (r(113.6, 116.8, 0.2), "w=640 spp=8")]
with open("C:/Nerodyn/wt/farm-day/film/day.txt", "w", newline="\n") as f:
    for t, s in L:
        f.write("times=" + ",".join("%.3f" % x for x in t) + " " + s + "\n"); print(len(t), s)
