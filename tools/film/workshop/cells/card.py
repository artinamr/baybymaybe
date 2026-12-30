"""card.py <folder of card.mjs> <film pictures a frame of it> <depth pictures, e.g. C:/.../{k:05d}.png ({k}: its own number, {n}: the film picture's)>: the page's own textures against what went into the strip."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, r"C:\Nerodyn\wt\story\tools\film")
import numpy as np, strip as S, encode as E
from pathlib import Path
box, step, zs = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
E.CORES = 2
moves = Path("C:/Nerodyn/story-film/final/moves")
for f in sorted(box.glob("*.d"), key=lambda f: int(f.stem)):
    k = int(f.stem); n = k * step
    d = np.fromfile(f, np.uint8).astype(np.float32); m = np.fromfile(f.with_suffix(".m"), np.float32)
    dw = 480 if d.size == 480 * 270 else 320; dh = d.size // dw
    dep = E.Source.listing([Path(zs.format(k=k, n=n))], 60); mov = E.Source.listing([moves / f"{n:05d}.m.png"], 60)
    z = np.frombuffer(dep.raw(0, 1, "gray", (480, 270)), np.uint8).reshape(270, 480).astype(np.float32) / 255
    v = np.frombuffer(mov.raw(0, 1, "rgb48le"), "<u2").reshape(270, 480, 3)
    u = S.Under(z, S.points(v))
    light = (S.third(u.light) if dw == 320 else u.light) * 255
    own = S.nearest(u.best, u.own, 3 if dw == 320 else 2)
    own = np.clip(own, -256, 256)
    d = d.reshape(dh, dw); m = m.reshape(dh // 2, dw // 2, 2)
    a, b = np.abs(d - light), np.abs(m - own).max(-1)
    far = np.abs(own).max(-1)
    # ...and is it the right way round, and in its place: the same laid a cell aside must fit worse
    aside = min(np.abs(np.roll(m, (y, x), (0, 1)) - own).mean() for y, x in ((0, 1), (1, 0), (0, -1), (-1, 0)))
    print(f"{k:5d}: near off by {a.mean():.2f} (99%: {np.percentile(a, 99):.1f}); moves off by {b.mean():.3f} points (99%: {np.percentile(b, 99):.2f}, most {b.max():.1f}); the furthest goes {far.max():.0f}, {100 * (far > 0.5).mean():.0f}% of it moves; a cell aside {aside:.3f} against {np.abs(m - own).mean():.3f}")
