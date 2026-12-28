import sys, time, cProfile, pstats
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import numpy as np
import standin as S
f = S.Film(9600, 60); g = f.hall
def T(name, fn, n=20):
    t = time.perf_counter(); 
    for _ in range(n): fn()
    print(name, round((time.perf_counter() - t) / n * 1000, 1), "ms")
pic = np.empty((1080, 1920, 3), np.uint8)
T("wall copy", lambda: pic[:700].__setitem__(slice(None), g.wall[0][:, 100:2020]))
T("floor index", lambda: (g.floor_at + 77) % g.FLOOR)
at = (g.floor_at + 77) % g.FLOOR
T("floor index &", lambda: (g.floor_at + 77) & 4095)
T("floor take", lambda: g.floor[0][g.floor_row, at])
flat = g.floor[0].reshape(-1, 3)
idx = at + g.floor_row * g.FLOOR
T("floor take flat", lambda: np.take(flat, idx, axis=0))
f32 = g.floor[0].astype(np.uint32); one = (f32[..., 0] | f32[..., 1] << 8 | f32[..., 2] << 16).reshape(-1)
T("floor take u32", lambda: np.take(one, idx))
T("whole", lambda: f.frame(1000), 5)
