"""
WHAT CHANGES THAT DID NOT MOVE? Every finished picture is laid over the next one exactly (how far away every point is, the two cameras, and what
each thing does by itself: final/moves). On a surface that both of them see, nothing should be left over but slow light. Whatever is left
over between two pictures only, and not between those before and after, came or went or blinked: a blossom, a rivet, a small light.
(tools/pops.py works by sight alone, on pictures 384 wide: it can't see things that small, and in a fast pan it finds every post that passes.)

    python tools/changes.py <from> <to> [least=16] [sheet=<out.jpg>] [rows=36]        (sixtieths of the film, before it: -240 to -1)
    ... skip=x0/x1/y0/y1/z0/z1,...      not what lies in these boxes of the hall, in metres (the flap board, the red badge: they change all the time)
"""
import math
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(r"C:\Nerodyn\tools\pylib")
import cv2
import numpy as np

import between as B

FULL, MOVES = r"C:\Nerodyn\Story film pictures\Final film, every frame", r"C:\Nerodyn\story-film\final\moves"
PLATES = r"C:\Nerodyn\story-film\final\plates"
W, H = 1440, 810
K3, K = np.ones((3, 3), np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (33, 33))


def name(k):
    return f"{k:05d}" if k >= 0 else f"n{round(-k * 1000 / 60):05d}"


def number(n):
    return -round(int(n[1:]) * 60 / 1000) if n[0] == "n" else int(n)


def pic(k):
    a = cv2.imread(os.path.join(FULL, name(k) + ".jpg"), cv2.IMREAD_REDUCED_COLOR_2)
    return a if a.shape[1] == W else cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)


def far(k):
    m = cv2.imread(os.path.join(MOVES, name(k) + ".m.png"), cv2.IMREAD_UNCHANGED).astype(np.float32)
    return m[..., 0] / 65535, np.dstack([m[..., 2] - 32768, m[..., 1] - 32768]) / 64


Y0, X0 = np.mgrid[0:B.DH, 0:B.DW].astype(np.float32)
SX, SY = (X0 + 0.5) / B.DW, (Y0 + 0.5) / B.DH
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


def rim(z):
    """Where one thing ends and another begins: there the depth picture (480 wide) can't say which of them a point belongs to."""
    n = np.exp2(z * math.log2(B.FAR / B.NEAR))                     # (how near: it changes evenly over anything flat)
    e = np.abs(cv2.Laplacian(n, cv2.CV_32F, ksize=3)) / n
    return cv2.dilate((e > 0.22).astype(np.uint8), np.ones((5, 5), np.uint8))


def left(a, b, za, va, zb, ta, tb):
    """What of a is not in b where it should be by now; 0 where b doesn't see it."""
    p, q = B.Lens(ta), B.Lens(tb)
    R = np.array([[i @ j for j in (p.r, p.u, p.d)] for i in (q.r, q.u, q.d)])
    o = np.array([i @ (p.e - q.e) for i in (q.r, q.u, q.d)])
    m = B.FAR * np.exp2(-za * math.log2(B.FAR / B.NEAR))
    u, v = (2 * SX - 1) * p.k * m, (1 - 2 * SY) * p.kv * m
    X, Y, Z = [R[j, 0] * u + R[j, 1] * v + R[j, 2] * m + o[j] for j in range(3)]
    Z = np.maximum(Z, 0.05)
    gx, gy = 0.5 + 0.5 * X / Z / q.k + va[..., 0] / 1920, 0.5 - 0.5 * Y / Z / q.kv + va[..., 1] / 1080
    there = cv2.remap(zb, (gx * B.DW - 0.5).astype(np.float32), (gy * B.DH - 0.5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    same = np.abs(there * math.log2(B.FAR / B.NEAR) + np.log2(Z / B.FAR)) < 0.07
    ok = same & (gx > 0.006) & (gx < 0.994) & (gy > 0.01) & (gy < 0.99) & (rim(za) == 0)
    up = lambda f: cv2.resize(f.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    c = cv2.remap(b, up(gx - SX) * W + XX, up(gy - SY) * H + YY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    lo, hi = cv2.erode(c, K3).astype(np.float32), cv2.dilate(c, K3).astype(np.float32)
    a = a.astype(np.float32)
    e = np.maximum(np.maximum(lo - a, a - hi), 0).max(-1)
    return cv2.GaussianBlur(e, (0, 0), 0.9) * cv2.resize(ok.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)


def place(k, z, x, y):
    """Where in the hall a point of the picture is."""
    p, m = B.Lens(k / 60), B.FAR * 2 ** (-float(z[min(B.DH - 1, int(y * B.DH)), min(B.DW - 1, int(x * B.DW))]) * math.log2(B.FAR / B.NEAR))
    return p.e + p.r * (2 * x - 1) * p.k * m + p.u * (1 - 2 * y) * p.kv * m + p.d * m


def run(job):
    part, least, skip = job
    cv2.setNumThreads(1)
    a, (za, va), D = pic(part[0]), far(part[0]), []
    deep = [za]
    for k in part[1:]:
        b, (zb, vb) = pic(k), far(k)
        D.append(left(a, b, za, va, zb, (k - 1) / 60, k / 60))
        a, za, va = b, zb, vb
        deep.append(zb)
    out = []
    for i in range(2, len(D) - 2):
        s = D[i] - 1.6 * cv2.dilate(np.maximum.reduce([D[i - 2], D[i - 1], D[i + 1], D[i + 2]]), K)
        for _ in range(400 if skip else 6):
            v = float(s.max())
            if v < least:
                break
            y, x = np.unravel_index(int(s.argmax()), s.shape)
            w = s[max(0, y - 24):y + 24, max(0, x - 24):x + 24]
            q = place(part[i], deep[i], x / W, y / H)
            if not any(all(lo <= c <= hi for c, lo, hi in zip(q, b[::2], b[1::2])) for b in skip):
                out.append((v, part[i], x / W, y / H, int((w > v / 2).sum()), q))
            w[:] = 0
    return out


if __name__ == "__main__":
    A = dict(a.split("=", 1) for a in sys.argv[3:] if "=" in a)
    LO, HI, LEAST, ROWS = int(sys.argv[1]), int(sys.argv[2]), float(A.get("least", 16)), int(A.get("rows", 36))
    home = {number(f.split(".")[0]) for f in os.listdir(PLATES) if re.fullmatch(r"n?\d{5}\.(jxl|png)", f)}
    runs = []
    for k in sorted(k for k in home if LO <= k < HI and k < 9600):
        if runs and runs[-1][-1] == k - 1:
            runs[-1].append(k)
        else:
            runs.append([k])
    skip = [[float(v) for v in b.split("/")] for b in A["skip"].split(",")] if "skip" in A else []
    parts = [r[i:i + 48 + 5] for r in runs for i in range(0, max(1, len(r) - 5), 48)]
    with ProcessPoolExecutor(int(A.get("many", 5))) as ex:
        found = sorted((f for p in ex.map(run, [(p, LEAST, skip) for p in parts if len(p) > 5]) for f in p), key=lambda f: -f[0])
    print(f"{sum(map(len, runs))} pictures in {len(runs)} stretches; {len(found)} changes that are no movement")
    for v, a, x, y, n, q in sorted(found[:int(A.get("top", 90))], key=lambda f: f[1]):
        print(f"  {a:05d} -> {a + 1:05d}  {(a + 1) / 60:8.3f} s  {v:5.1f} at ({x:.3f}, {y:.3f}), {n} points, in the hall {q[0]:.1f} {q[1]:.1f} {q[2]:.1f}")
    if "sheet" in A and found:
        cw, ch, cells = 300, 170, []
        for v, a, x, y, n, q in sorted(found[:ROWS], key=lambda f: f[1]):
            r = []
            for k in (a, a + 1):
                p = cv2.imread(os.path.join(FULL, name(k) + ".jpg"))
                h, w = p.shape[:2]
                x0, y0 = int(np.clip(x * w - cw / 2, 0, w - cw)), int(np.clip(y * h - ch / 2, 0, h - ch))
                r.append(p[y0:y0 + ch, x0:x0 + cw].copy())
            cv2.putText(r[0], f"{a} {v:.0f}", (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1)
            cells.append(np.hstack([r[0], np.full((ch, 2, 3), 255, np.uint8), r[1], np.full((ch, 8, 3), 0, np.uint8)]))
        while len(cells) % 3:
            cells.append(np.zeros_like(cells[0]))
        cv2.imwrite(A["sheet"], np.vstack([np.hstack(cells[i:i + 3]) for i in range(0, len(cells), 3)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
