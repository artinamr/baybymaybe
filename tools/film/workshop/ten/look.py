import importlib.util, os, sys
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
T = r"C:\Nerodyn\wt\farm\tools"; sys.path.insert(0, T)
spec = importlib.util.spec_from_file_location("develop", os.path.join(T, "develop.py"))
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
R = "C:/Nerodyn/story-film/farm/r1/"
names = sys.argv[2:]
ims = []
import time
for n in names:
    t0 = time.time(); p = D.read16(R + n + ".png"); t1 = time.time(); a = D.develop(p, int(n) / 1000); t2 = time.time()
    e = (a * 255 + 0.5).astype(np.uint8)
    np.save(f"C:/Nerodyn/story-film/player/ten/{n}.npy", (a * 65535 + 0.5).astype(np.uint16)) if os.environ.get("KEEP") else None
    # how much of it is a gentle slope: over 32 px less than 3 codes and more than 0.5
    g = a.mean(2) * 255; k = 32; h, w = g.shape
    s = g[: h // k * k, : w // k * k].reshape(h // k, k, w // k, k)
    f = s.max((1, 3)) - s.min((1, 3))
    print(n, p.shape, p.dtype, f"read {t1-t0:.2f} s, graded {t2-t1:.2f} s; gentle slopes on {100*((f<3)&(f>0.4)).mean():.0f}% of the picture, darkest tenth {np.percentile(g,10):.0f}, middle {np.median(g):.0f}")
    ims.append(Image.fromarray(e).resize((640, 360), Image.LANCZOS))
c = 3
s = Image.new("RGB", (c * 646 - 6, -(-len(ims) // c) * 366 - 6), (200, 0, 120))
for i, m in enumerate(ims): s.paste(m, ((i % c) * 646, (i // c) * 366))
s.save(sys.argv[1], quality=90)
