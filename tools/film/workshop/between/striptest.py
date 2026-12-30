"""tools/film/strip.py against what the page was tried with (lab.py), and against the studio's own `field`."""
import sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, r"C:\Nerodyn\story-film\player\between")
import lab as L, between as B
import numpy as np
sys.path.insert(0, r"C:\Nerodyn\wt\story\tools\film")
import strip as S
class Shape:
    def __init__(s, size, coded, depth, guard, rows): s.size, s.coded, s.depth, s.guard, s.rows = size, coded, depth, guard, rows
FULL = Shape((1920, 1080), (1920, 1152), (480, 270), 4, 68)
LIGHT = Shape((1280, 720), (1280, 768), (320, 180), 2, 46)
BIG = Shape((2560, 1440), (2560, 1536), (480, 270), 4, 68)
def take(raw, shape, bits):
    a = np.frombuffer(raw, np.uint8 if bits == 8 else "<u2")
    w, h = shape.coded[0], shape.coded[1] - shape.size[1]
    return a[:w * h].reshape(h, w), a[w * h:w * h * 5 // 4].reshape(h // 2, w // 2), a[w * h * 5 // 4:].reshape(h // 2, w // 2)
for n in ("043800", "088600", "099200"):
    z, v = L.raw(n)
    t = time.time(); u = S.Under(z, v); t1 = time.time()
    for bits in (8, 10):
        a = take(u.lay(FULL, bits), FULL, bits)
        b = L.strip(z, v, 1.0, 1.0, 1, 0.6, bits)
        print(n, bits, [int(np.abs(p.astype(int) - q.astype(int)).max()) for p, q in zip(a, b)], f"{t1 - t:.3f} s + {time.time() - t1:.3f}")
    # the light one, put together again, against the full one
    y, c0, c1 = take(u.lay(LIGHT, 10), LIGHT, 10)
    join = lambda p, g, rows, w, h: np.concatenate([p[g:g + rows, j * w:(j + 1) * w] for j in range(4)])[:h]
    e = (join(y, 2, 46, 320, 180) / 4 - 16) / 219
    import cv2
    ref = cv2.resize(u.light, (320, 180), interpolation=cv2.INTER_AREA)
    m = np.dstack([join(c, 1, 23, 160, 90) for c in (c0, c1)])
    m = B.plain((m / 4 - 128) / 112)
    near = cv2.resize(u.own[..., 0], (160, 90), interpolation=cv2.INTER_NEAREST)
    print("   light:", f"{np.abs(e - ref).max():.4f} from an area mean; moves up to {np.abs(m).max():.0f} points, beside the full ones' middle on the mean {np.abs(m[..., 0] - near).mean():.2f}")
    Y, C0, C1 = take(u.lay(BIG, 10), BIG, 10)
    a = take(u.lay(FULL, 10), FULL, 10)
    print("   big: the same to its left", all((p[: q.shape[0], : q.shape[1]] == q).all() for p, q in zip((Y, C0, C1), a)), "and nothing beside it", Y[:, 1920:].max(), C0[:, 960:].min(), C1[:, 960:].max())
