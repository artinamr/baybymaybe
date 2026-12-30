import sys, time
sys.dont_write_bytecode = True
import numpy as np
from camkeys import pose, off
k = np.load("C:/Nerodyn/story-film/player/k60.npy"); T = k[:, 0]; n = len(k)
for tol in (0.02, 0.05, 0.1):
    t0 = time.time()
    keep = np.zeros(n, bool); keep[::16] = True; keep[[0, 1, n - 2, n - 1]] = True
    for turn in range(40):
        i = np.flatnonzero(keep)
        far, near = off(pose(k[i], T), k[:, 1:])
        bad = np.flatnonzero((far + near > tol) & ~keep)
        if not len(bad): break
        a = np.searchsorted(i, bad) - 1
        for j in np.unique(a): keep[(i[j] + i[j + 1]) // 2] = True
    i = np.flatnonzero(keep)
    far, near = off(pose(k[i], T), k[:, 1:])
    step = lambda x: x
    print(f"within {tol} points: {len(i)} of {n} keys, {len(i) * 36 / 1024:.0f} KB of {n * 36 / 1024:.0f}, {turn} turns, {time.time() - t0:.1f} s; worst {float((far + near).max()):.3f}, mean {float((far + near).mean()):.4f}")
