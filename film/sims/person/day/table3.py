"""The pictures of trial da3, one line for each machine."""
import numpy as np
r = lambda a, b, s: [round(float(x), 3) for x in np.arange(a, b + 1e-6, s)]
L = [
    (r(116.4, 118.6, 0.1) + r(118.8, 121.4, 0.2) + r(142.2, 145.8, 0.2), "w=640 spp=8"),
    (r(122.8, 124.2, 0.1) + r(124.4, 126.8, 0.2) + r(128.4, 132.2, 0.2), "w=640 spp=8"),
    ([116.217, 118.3, 121.933, 125.617], "w=1440 spp=40"),
    ([129.783, 148.2, 154.583], "w=1440 spp=40"),
]
with open("C:/Nerodyn/wt/farm-day/film/day.txt", "w", newline="\n") as f:
    for t, s in L:
        f.write("times=" + ",".join("%.3f" % x for x in t) + " " + s + "\n")
        print(len(t), s)
