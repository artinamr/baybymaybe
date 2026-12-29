"""
DOES ANYTHING POP? Looks at the pictures themselves, not at the scene: every picture is moved into the place of
the next one (optical flow); what is left over is the part of the change that is not motion. Something that comes,
goes or flashes in one picture leaves a spike: much is left over between these two, little before and after.

    python tools/pops.py <dir of pictures> [fps=30] [from=s] [to=s] [top=40]        (jpg or plates; names as shot.py gives them)
    ... sheet=<out.jpg>          the worst ones as rows of three: before, after, and where

One line each: the moment, how strong (of 255, over a patch), where (0..1), how large.
"""
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.append(r"C:\Nerodyn\tools\pylib")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np

A = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)
SRC = sys.argv[1]
FPS = float(A.get("fps", 30))
LO, HI = float(A.get("from", -9)), float(A.get("to", 1e9))
TOP = int(A.get("top", 40))
W, H = 384, 216


def when(n):
    if n[0] == "-":
        return int(n) / FPS
    if n[0] == "n":
        return -int(n[1:]) / 1000
    return int(n) / (1000 if len(n) == 6 else FPS)


names = sorted({m[1] for m in (re.fullmatch(r"(-?n?\d+)\.(jpg|png|jxl)", f) for f in os.listdir(SRC)) if m}, key=when)
names = [n for n in names if LO <= when(n) <= HI]


def pic(n):
    p = os.path.join(SRC, n)
    if os.path.exists(p + ".jpg"):
        a = cv2.imread(p + ".jpg")
    else:
        import develop
        a = (np.clip(develop.develop(develop.raw16(p), when(n)), 0, 1)[..., ::-1] * 255).astype(np.uint8)
    return cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)


cv2.setNumThreads(1)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def left(a, b):
    """What of b is not a moved: seen from b, over patches of about a hundredth of the picture's width."""
    d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    d.setFinestScale(0)
    ga, gb = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    f = d.calc(gb, ga, None)
    m = cv2.remap(a, xx + f[..., 0], yy + f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    # (A place may be a little off: the nearest of what lies around it counts.)
    k = np.ones((3, 3), np.uint8)
    lo, hi = cv2.erode(m, k).astype(np.float32), cv2.dilate(m, k).astype(np.float32)
    b = b.astype(np.float32)
    e = np.maximum(np.maximum(lo - b, b - hi), 0).max(-1)
    return cv2.GaussianBlur(e, (0, 0), 1.7)


def run(i0, i1):
    out = []
    a = pic(names[i0])
    for i in range(i0, i1):
        b = pic(names[i + 1])
        out.append(left(a, b).astype(np.float16))
        a = b
    return out


step = 60
with ThreadPoolExecutor(int(A.get("threads", 6))) as ex:
    parts = list(ex.map(lambda i: run(i, min(i + step, len(names) - 1)), range(0, len(names) - 1, step)))
D = [d.astype(np.float32) for p in parts for d in p]
K = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))
found = []
for i, d in enumerate(D):
    near = [cv2.dilate(D[j], K) for j in (i - 2, i - 1, i + 1, i + 2) if 0 <= j < len(D)]
    s = d - 1.25 * np.max(near, 0)
    # (What comes in over the picture's edge is no pop.)
    s[:9] = s[-9:] = 0
    s[:, :9] = s[:, -9:] = 0
    v = float(s.max())
    if v > 2.0:
        y, x = np.unravel_index(int(s.argmax()), s.shape)
        n = int((s > v / 2).sum())
        found.append((v, when(names[i + 1]), x / W, y / H, 100 * n / (W * H), i))
found.sort(reverse=True)
print(f"{len(names)} pictures, {when(names[0]):.2f} to {when(names[-1]):.2f} s; {len(found)} spikes")
for v, t, x, y, n, i in sorted(found[:TOP], key=lambda f: f[1]):
    print(f"  {t:8.3f} s  {v:5.1f}  at ({x:.2f}, {y:.2f})  {n:.2f}% of the picture   {names[i]} -> {names[i + 1]}")
if "sheet" in A and found:
    rows = []
    for v, t, x, y, n, i in found[: int(A.get("rows", 12))]:
        a, b = (cv2.imread(os.path.join(SRC, names[k] + ".jpg")) for k in (i, i + 1))
        h, w = a.shape[:2]
        cw, ch = w // 3, h // 3
        x0, y0 = int(np.clip(x * w - cw / 2, 0, w - cw)), int(np.clip(y * h - ch / 2, 0, h - ch))
        c = b.copy()
        cv2.rectangle(c, (x0, y0), (x0 + cw, y0 + ch), (0, 0, 255), 3)
        r = [cv2.resize(q, (480, 270), interpolation=cv2.INTER_CUBIC) for q in (a[y0:y0 + ch, x0:x0 + cw], b[y0:y0 + ch, x0:x0 + cw], c)]
        cv2.putText(r[2], f"{t:.3f} s  {v:.1f}", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        rows.append(np.hstack(r))
    cv2.imwrite(A["sheet"], np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])
