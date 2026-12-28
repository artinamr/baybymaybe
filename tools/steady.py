"""
HOLDING THE LIGHT STILL. A path tracer's frames, cleaned one by one, breathe: soft patches a few
centimetres wide come and go from picture to picture. Here every frame is compared with its
neighbours, moved into its place by what moved (optical flow), and the soft part of the
difference is taken out where they agree. Edges and fine detail are left exactly as they are.

    python tools/steady.py <dir of plates, <frame>.png> <out dir> [from to]      (names: running frame numbers)
    python tools/steady.py measure <dir> [...]                                    how much a run of frames breathes
"""
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.append(r"C:\Nerodyn\tools\pylib")
import cv2
import numpy as np

K = 4              # soft patches are looked for at a quarter of the size
REACH = 3          # neighbours on each side
SIG = 0.0065       # how far apart (log light, 0..1) two pictures of the same place may be and still count
MOST = 0.03        # the most that is ever taken out


def read(path):
    a = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    return a.astype(np.float32) / (65535 if a.dtype == np.uint16 else 255)


def small(a):
    h, w = a.shape[:2]
    return cv2.resize(a, (w // K, h // K), interpolation=cv2.INTER_AREA)


_dis = None


def flow(a, b):
    """Where each place of a lies in b (both small, grey 8 bit)."""
    d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    d.setFinestScale(0)
    return d.calc(a, b, None)


def grey(s):
    g = s.mean(-1)
    lo, hi = np.percentile(g, 0.5), np.percentile(g, 99.5)
    return (np.clip((g - lo) / max(hi - lo, 1e-3), 0, 1) * 255).astype(np.uint8), (lo, hi)


def g8(s, r):
    return (np.clip((s.mean(-1) - r[0]) / max(r[1] - r[0], 1e-3), 0, 1) * 255).astype(np.uint8)


def moved(b, f):
    h, w = f.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    mx, my = x + f[..., 0], y + f[..., 1]
    out = cv2.remap(b, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    ok = ((mx >= 0) & (mx <= w - 1) & (my >= 0) & (my <= h - 1)).astype(np.float32)
    return out, ok


def settle(S, i, reach=REACH):
    """The soft picture i, held against its neighbours. S: small pictures by number."""
    a = S[i]
    ga, r = grey(a)
    acc, wt = a.copy(), np.ones(a.shape[:2], np.float32)
    for j in range(i - reach, i + reach + 1):
        if j == i or j not in S:
            continue
        b = S[j]
        f = flow(ga, g8(b, r))
        m, ok = moved(b, f)
        # The same place? Judged over a patch, so one breath doesn't rule itself out.
        d = cv2.GaussianBlur(np.abs(m - a).max(-1), (0, 0), 1.6)
        w = np.exp(-(d / SIG) ** 2 / 2) * ok * (0.92 ** abs(j - i))
        acc += m * w[..., None]
        wt += w
    return acc / wt[..., None]


def fix(full, a, s):
    """Take the soft difference out of the full picture."""
    d = np.clip(s - a, -MOST, MOST)
    d = cv2.GaussianBlur(d, (0, 0), 0.8)
    d = cv2.resize(d, (full.shape[1], full.shape[0]), interpolation=cv2.INTER_CUBIC)
    return np.clip(full + d, 0, 1)


def measure(S, names):
    """The breathing: how far each soft picture lies from the middle of its two neighbours, moved into place."""
    out = []
    for i in names[1:-1]:
        if i - 1 not in S or i + 1 not in S:
            continue
        a = S[i]
        ga, r = grey(a)
        x, ok1 = moved(S[i - 1], flow(ga, g8(S[i - 1], r)))
        y, ok2 = moved(S[i + 1], flow(ga, g8(S[i + 1], r)))
        e = np.abs(a - (x + y) / 2).mean(-1) * ok1 * ok2
        out.append(e)
    e = np.mean(out, 0)
    return e


if __name__ == "__main__":
    if sys.argv[1] == "measure":
        for d in sys.argv[2:]:
            fs = sorted(f for f in os.listdir(d) if re.match(r"\d+\.(png|jpg)$", f))
            S = {i: small(read(os.path.join(d, f))) for i, f in enumerate(fs)}
            e = measure(S, list(S))
            print(d, "middle %.4f  nine in ten under %.4f  worst patch %.4f" % (np.median(e), np.percentile(e, 90), np.percentile(cv2.GaussianBlur(e, (0, 0), 6), 99.9)))
        sys.exit()
    src, out = sys.argv[1], sys.argv[2]
    lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 10 ** 9)
    os.makedirs(out, exist_ok=True)
    fs = {int(f[:-4]): f for f in os.listdir(src) if re.match(r"\d+\.png$", f)}
    ns = sorted(n for n in fs)
    pos = {n: i for i, n in enumerate(ns)}
    S = {}
    cv2.setNumThreads(3)
    for n in ns:
        if not lo <= n <= hi or os.path.exists(os.path.join(out, fs[n])):
            continue
        i = pos[n]
        for j in range(i - REACH, i + REACH + 1):
            if 0 <= j < len(ns) and j not in S:
                S[j] = small(read(os.path.join(src, fs[ns[j]])))
        for j in [j for j in S if j < i - REACH]:
            del S[j]
        full = read(os.path.join(src, fs[n]))
        r = fix(full, S[i], settle(S, i))
        cv2.imwrite(os.path.join(out, fs[n]), (r * 65535 + 0.5).astype(np.uint16), [cv2.IMWRITE_PNG_COMPRESSION, 1])
    print("DONE")
