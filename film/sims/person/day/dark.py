import sys
import numpy as np
from PIL import Image
for d, ts in (("da3", (117.4, 117.5, 117.6, 117.7, 117.8, 117.9, 118.0, 118.1, 118.2, 118.4, 118.6)), ("da2", (147.4, 148.2, 149.0, 149.6, 150.0, 150.4, 151.0, 151.2))):
    for t in ts:
        try: im = np.asarray(Image.open("C:/Nerodyn/story-film/farm/%s/%06d.jpg" % (d, round(t * 1000))).convert("RGB"), float)
        except FileNotFoundError: continue
        h, w = im.shape[:2]
        a = im[int(0.62 * h):, int(0.10 * w):int(0.42 * w)] if d == "da3" else im
        l = a.mean(2); i = np.unravel_index(l.argmin(), l.shape)
        print(d, t, w, "darkest", a[i].round(), "at", i, "pixels under 100:", int((l < 100).sum()), "under 70:", int((l < 70).sum()))
