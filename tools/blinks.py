"""
DOES THE LIGHT ON ANYTHING JUMP? Every finished picture is laid over the next one (as in changes.py), and looked at with half-closed eyes: how
bright each patch of a surface is, some forty points of the finished picture across. A patch that turns brighter or darker between two
pictures, and neither just before nor just after, had its light switched, or what shaded it was taken away. (In the storm the person stood in
full light from one picture to the next: the lamp above them had left the hall. lightsteps.py can't see that: no lamp had jumped.)

    python tools/blinks.py <from> <to> [least=7] [wide=5] [sheet=<out.jpg>] [rows=24] [skip=x0/x1/y0/y1/z0/z1,...]        (sixtieths; before the film: -240 to -1)
    python tools/blinks.py <from> <to> least=1.6 wide=16        (fainter, and wider: what stands outside the picture and is suddenly there takes light from a whole wall)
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
import changes as C

LOOK = r"C:\Nerodyn\story-film\final\look"
W, H = B.DW, B.DH


def pic(k):
    a = cv2.imread(os.path.join(LOOK, C.name(k) + ".jpg"), cv2.IMREAD_GRAYSCALE)
    return cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)


WIDE = float(next((a[5:] for a in sys.argv if a.startswith("wide=")), 5))


def soft(a, ok, s=WIDE):
    w = cv2.GaussianBlur(ok, (0, 0), s)
    return np.where(w > 0.35, cv2.GaussianBlur(a * ok, (0, 0), s) / np.maximum(w, 1e-3), 0)


def over(a, b, za, va, zb, ta, tb, wide=WIDE):
    """How much brighter each patch of a has become in b, where both see it."""
    p, q = B.Lens(ta), B.Lens(tb)
    R = np.array([[i @ j for j in (p.r, p.u, p.d)] for i in (q.r, q.u, q.d)])
    o = np.array([i @ (p.e - q.e) for i in (q.r, q.u, q.d)])
    m = B.FAR * np.exp2(-za * math.log2(B.FAR / B.NEAR))
    u, v = (2 * C.SX - 1) * p.k * m, (1 - 2 * C.SY) * p.kv * m
    X, Y, Z = [R[j, 0] * u + R[j, 1] * v + R[j, 2] * m + o[j] for j in range(3)]
    Z = np.maximum(Z, 0.05)
    gx, gy = 0.5 + 0.5 * X / Z / q.k + va[..., 0] / 1920, 0.5 - 0.5 * Y / Z / q.kv + va[..., 1] / 1080
    mx, my = (gx * W - 0.5).astype(np.float32), (gy * H - 0.5).astype(np.float32)
    there = cv2.remap(zb, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    ok = (np.abs(there * math.log2(B.FAR / B.NEAR) + np.log2(Z / B.FAR)) < 0.07) & (gx > 0.006) & (gx < 0.994) & (gy > 0.01) & (gy < 0.99) & (C.rim(za) == 0)
    d = cv2.remap(b, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) - a
    return soft(d, ok.astype(np.float32), wide)


def run(job):
    part, least, skip, wide = job
    cv2.setNumThreads(1)
    a, (za, va), D, deep = pic(part[0]), C.far(part[0]), [], []
    for k in part[1:]:
        b, (zb, vb) = pic(k), C.far(k)
        D.append(over(a, b, za, va, zb, (k - 1) / 60, k / 60, wide))
        deep.append(za)
        a, za, va = b, zb, vb
    K, out, g = np.ones((int(3 * wide) | 1,) * 2, np.uint8), [], int(4 * wide)
    for i in range(2, len(D) - 2):
        s = np.abs(D[i]) - 1.5 * cv2.dilate(np.maximum.reduce([np.abs(D[j]) for j in (i - 2, i - 1, i + 1, i + 2)]), K)
        for _ in range(200 if skip else 4):
            v = float(s.max())
            if v < least:
                break
            y, x = np.unravel_index(int(s.argmax()), s.shape)
            w = s[max(0, y - g):y + g, max(0, x - g):x + g]
            q = C.place(part[i], deep[i], x / W, y / H)
            if not any(all(lo <= c <= hi for c, lo, hi in zip(q, b[::2], b[1::2])) for b in skip):
                out.append((v, part[i], x / W, y / H, float(D[i][y, x]), q))
            w[:] = 0
    return out


if __name__ == "__main__":
    A = dict(a.split("=", 1) for a in sys.argv[3:] if "=" in a)
    LO, HI, LEAST, ROWS = int(sys.argv[1]), int(sys.argv[2]), float(A.get("least", 7)), int(A.get("rows", 24))
    home = {C.number(f.split(".")[0]) for f in os.listdir(C.PLATES) if re.fullmatch(r"n?\d{5}\.(jxl|png)", f)}
    runs = []
    for k in sorted(k for k in home if LO <= k < HI and k < 9600):
        if runs and runs[-1][-1] == k - 1:
            runs[-1].append(k)
        else:
            runs.append([k])
    skip = [[float(v) for v in b.split("/")] for b in A["skip"].split(",")] if "skip" in A else []
    parts = [r[i:i + 48 + 5] for r in runs for i in range(0, max(1, len(r) - 5), 48)]
    with ProcessPoolExecutor(int(A.get("many", 5))) as ex:
        found = sorted((f for p in ex.map(run, [(p, LEAST, skip, WIDE) for p in parts if len(p) > 5]) for f in p), key=lambda f: -f[0])
    print(f"{sum(map(len, runs))} pictures in {len(runs)} stretches; {len(found)} patches whose light jumps")
    for v, a, x, y, d, q in sorted(found[:int(A.get("top", 60))], key=lambda f: f[1]):
        print(f"  {a:05d} -> {a + 1:05d}  {(a + 1) / 60:8.3f} s  {d:+6.1f} at ({x:.3f}, {y:.3f}), in the hall {q[0]:.1f} {q[1]:.1f} {q[2]:.1f}")
    if "sheet" in A and found:
        cw, ch, rows = 420, 300, []
        for v, a, x, y, d, q in sorted(found[:ROWS], key=lambda f: f[1]):
            r = []
            for k in (a - 1, a, a + 1, a + 2):
                p = cv2.imread(os.path.join(C.FULL, C.name(k) + ".jpg"), cv2.IMREAD_REDUCED_COLOR_2)
                h, w = p.shape[:2]
                x0, y0 = int(np.clip(x * w - cw / 2, 0, w - cw)), int(np.clip(y * h - ch / 2, 0, h - ch))
                r.append(p[y0:y0 + ch, x0:x0 + cw].copy())
            cv2.putText(r[1], f"{a} {d:+.0f}", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
            rows.append(np.hstack(r))
        cv2.imwrite(A["sheet"], np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
