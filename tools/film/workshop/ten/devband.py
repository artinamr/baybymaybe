"""devband.py <plate> <seconds>: developing a plate in bands of rows instead of whole: as fast as it gets, and the same picture?"""
import sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import encode as E
import numpy as np
dev = E.Develop("C:/Nerodyn/wt/farm/tools/develop.py", 1)
f, t = sys.argv[1], float(sys.argv[2])
p = dev.by.read16(f)
a = time.time(); whole = np.clip(dev.by.develop(p, t), 0, 1).astype(np.float32); print(f"whole {time.time() - a:.2f} s")
for rows in (12, 20, 36, 60, 108, 216):
    a = time.time()
    out = np.empty(p.shape, np.float32)
    for y in range(0, p.shape[0], rows):
        out[y:y + rows] = np.clip(dev.by.develop(p[y:y + rows], t), 0, 1)
    print(f"bands of {rows}: {time.time() - a:.2f} s, differs by {np.abs(out - whole).max():.1e}", flush=True)
