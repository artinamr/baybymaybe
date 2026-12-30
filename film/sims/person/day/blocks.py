"""Mean light of a grid of places, picture by picture: what changes at once?   blocks.py da3 a b step"""
import sys, os
import numpy as np
from PIL import Image
D = "C:/Nerodyn/story-film/farm/" + sys.argv[1] + "/"
a, b, st = (float(q) for q in sys.argv[2:5])
T = [t for t in np.arange(a, b + 1e-6, st) if os.path.exists(D + "%06d.jpg" % round(t * 1000))]
G = []
for t in T:
    im = np.asarray(Image.open(D + "%06d.jpg" % round(t * 1000)).convert("L").resize((640, 360)), float)
    G.append(im.reshape(6, 60, 8, 80).mean((1, 3)))
G = np.array(G)
print("largest changes between two neighbours (place: column 0..7, row 0..5)")
for k in range(1, len(T)):
    d = G[k] - G[k - 1]
    o = np.argsort(-np.abs(d).ravel())[:5]
    print("%.2f  all %.1f (%+.1f)  " % (T[k], G[k].mean(), G[k].mean() - G[k - 1].mean()), "  ".join("%d,%d %+.0f" % (i % 8, i // 8, d.ravel()[i]) for i in o))
