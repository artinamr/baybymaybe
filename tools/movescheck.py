"""
Are the moves (tools/moves.py) all there and do they fit the film?   python tools/movescheck.py <folder of .m.png> [every]
Each is held against the depth of the finished picture of the same moment (final/plates), or as long as there is none, of the
preview's (farm/p3, thirty a second): if both saw the same thing at every point, the moves belong to what the film shows. And: does anything jump from one picture to the next?
"""
import glob
import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.append(r"C:\Nerodyn\tools\pylib")
import cv2
import numpy as np

P3 = "C:/Nerodyn/story-film/farm/p3"
PLATES = "C:/Nerodyn/story-film/final/plates"


def second(name):
    return -int(name[1:]) / 1000 if name[0] == "n" else int(name) / 60


def one(p):
    n = os.path.basename(p)[:-6]
    a = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if a is None or a.shape != (270, 480, 3):
        return n, None, None, None, None
    v = (a[..., 1:].astype(np.float32) - 32768) / 64
    m = np.hypot(v[..., 0], v[..., 1])
    k = second(n) * 30
    bad = where = None
    q = f"{PLATES}/{n}.z.png"
    if not os.path.exists(q) and abs(k - round(k)) < 1e-3:
        k = round(k)
        q = f"{P3}/{k:05d}.z.png" if k >= 0 else f"{P3}/-{-k:04d}.z.png"
    if os.path.exists(q):
        z = cv2.imread(q, -1)
        if z is not None:
            z = (z if z.shape == (270, 480) else cv2.resize(z, (480, 270), interpolation=cv2.INTER_NEAREST)).astype(np.float32)
            d = a[..., 0].astype(np.float32) / 257
            # (the same thing, or something within a point of it)
            lo, hi = cv2.erode(z, np.ones((3, 3), np.uint8)) - 5, cv2.dilate(z, np.ones((3, 3), np.uint8)) + 5
            off = cv2.erode(((d < lo) | (d > hi)).astype(np.uint8), np.ones((2, 2), np.uint8))
            bad = float(off.mean() * 100)
            if bad > 0:
                y, x = np.nonzero(off)
                where = (round(float(np.median(x)) / 480, 2), round(float(np.median(y)) / 270, 2))
    return n, float((m > 0.2).mean() * 100), float(m.max()), bad, where


def main():
    d, every = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1
    F = sorted(glob.glob(d + "/*.m.png"), key=lambda p: second(os.path.basename(p)[:-6]))
    have = {os.path.basename(p)[:-6] for p in F}
    want = [f"n{int(round(-k / 60 * 1000)):05d}" for k in range(-240, 0)] + [f"{k:05d}" for k in range(9600)]
    print(f"{len(F)} there, {len([w for w in want if w not in have])} missing of {len(want)}")
    with ProcessPoolExecutor(3) as ex:
        R = list(ex.map(one, F[::every], chunksize=16))
    print("unreadable:", [r[0] for r in R if r[1] is None][:20])
    R = [r for r in R if r[1] is not None]
    B = [r for r in R if r[3] is not None]
    if B:
        b = np.array([r[3] for r in B])
        print(f"{len(B)} held against the preview's depth: something else seen at {b.mean():.2f}% of the points on average, 99 in 100 under {np.percentile(b, 99):.2f}%")
        last = -9
        for r in sorted([r for r in B if r[3] > 1.0], key=lambda r: second(r[0])):
            if second(r[0]) - last > 0.5:
                print(f"   {second(r[0]):7.2f} s ({r[0]}): {r[3]:.1f}% round {r[4]}")
            last = second(r[0])
    m = np.array([r[2] for r in R])
    print(f"the fastest thing in each: half under {np.median(m):.1f}, nine in ten under {np.percentile(m, 90):.1f}, most {m.max():.0f} at {R[int(m.argmax())][0]}")


if __name__ == "__main__":
    main()
