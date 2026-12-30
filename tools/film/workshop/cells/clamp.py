"""clamp.py <film picture,...>: what the way through the browser's RGB does to the strip: the moves and the nearness, as they are read back now, with the spreading of the colour undone, and with nothing clipped."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, r"C:\Nerodyn\wt\story\tools\film")
import numpy as np, strip as S, encode as E
from pathlib import Path
E.CORES = 2
moves = Path("C:/Nerodyn/story-film/final/moves")
W, H = 480, 270
def up(c):
    """Twice the size, as a card does it (its samples stand in the middle of four)."""
    p = np.pad(c, 1, "edge")
    a = np.empty((c.shape[0] * 2, p.shape[1]))
    a[0::2] = 0.75 * p[1:-1] + 0.25 * p[:-2]; a[1::2] = 0.75 * p[1:-1] + 0.25 * p[2:]
    b = np.empty((a.shape[0], c.shape[1] * 2))
    b[:, 0::2] = 0.75 * a[:, 1:-1] + 0.25 * a[:, :-2]; b[:, 1::2] = 0.75 * a[:, 1:-1] + 0.25 * a[:, 2:]
    return b
def mean(a): return (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4
def back(a):
    """...and back again, exactly."""
    h, w = a.shape
    p = np.pad(a, 1, "edge"); k = [-0.25, 0.75, 0.75, -0.25]
    rows = sum(k[i] * p[i:i + h - 1:2] for i in range(4))
    return sum(k[i] * rows[:, i:i + w - 1:2] for i in range(4))
plain = lambda c: np.sign(c) * np.minimum(np.abs(c), 1) ** 2 * 256
if __name__ == "__main__":
    for n in map(int, sys.argv[1].split(",")):
        k = n // 2
        dep = E.Source.listing([Path(f"C:/Nerodyn/story-film/player/p3/z/{k:05d}.png")], 60); mov = E.Source.listing([moves / f"{n:05d}.m.png"], 60)
        z = np.frombuffer(dep.raw(0, 1, "gray", (W, H)), np.uint8).reshape(H, W).astype(np.float32) / 255
        v = np.frombuffer(mov.raw(0, 1, "rgb48le"), "<u2").reshape(H, W, 3)
        u = S.Under(z, S.points(v))
        own = np.clip(S.nearest(u.best, u.own, 2), -256, 256)
        Y = np.round(u.light * 876 + 64); C = np.round(S.code(own) * 448 + 512)      # ten bits
        y = (Y - 64) / 876; cb, cr = [(C[..., i] - 512) / 896 for i in (0, 1)]
        CB, CR = up(cb), up(cr)
        r, g, b = y + 1.5748 * CR, y - 0.1873 * CB - 0.4681 * CR, y + 1.8556 * CB
        out = ((np.stack([r, g, b]) > 1.002) | (np.stack([r, g, b]) < -0.002)).any(0)
        q = lambda a: np.round(np.clip(a, 0, 1) * 255) / 255
        R, G, B = q(r), q(g), q(b)
        yy = 0.2126 * R + 0.7152 * G + 0.0722 * B
        a = np.stack([mean(R), mean(G), mean(B)]); ya = 0.2126 * a[0] + 0.7152 * a[1] + 0.0722 * a[2]
        now = np.stack([plain(2 * (a[2] - ya) / 1.8556), plain(2 * (a[0] - ya) / 1.5748)], -1)
        undone = np.stack([plain(2 * back((B - yy) / 1.8556)), plain(2 * back((R - yy) / 1.5748))], -1)
        q8 = lambda a: np.round(np.clip(a * 224 + 128, 0, 255)) / 224 - 128 / 224
        raw = np.stack([plain(2 * back(q8(CB))), plain(2 * back(q8(CR)))], -1)
        e = lambda m: np.abs(m - own).max(-1)
        t = lambda x: f"{x.mean():6.3f} (99%: {np.percentile(x, 99):6.2f}, most {x.max():6.1f})"
        print(f"{n:5d} clipped {100 * out.mean():4.1f}% | now {t(e(now))} | spreading undone {t(e(undone))} | nothing clipped {t(e(raw))} | nearness off by {255 * np.abs(yy - y).mean():.2f} (99%: {255 * np.percentile(np.abs(yy - y), 99):.1f}, most {255 * np.abs(yy - y).max():.0f})")
