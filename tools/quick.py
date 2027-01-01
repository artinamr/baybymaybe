"""
DEVELOPED TEN TIMES QUICKER, for the owner's folder: what develop.py does to a plate is the same for every point,
so it is worked out once for 64 x 64 x 64 colours and ffmpeg looks each point up between them.

    python tools/quick.py <dir of plates> <out dir> <dir of small copies> [at once]      only what is new; .jpg, 2880 wide and 640 wide
    python tools/quick.py check <plate.jxl> ...                                          against develop.py, in 255ths

(The film itself is developed by develop.py's own sums when it is put together.)
"""
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import develop as D
import cv2
import numpy as np

import pack

cv2.setNumThreads(1)
TMP = tempfile.mkdtemp(prefix="lut")
_known = {}
GRAIN = np.random.default_rng(7).integers(0, 257, (1700, 3000, 3), dtype=np.uint32)


def cube(level):
    v = np.linspace(0, 1, level * level, dtype=np.float32)
    b, g, r = np.meshgrid(v, v, v, indexing="ij")
    return np.stack((r, g, b), -1).reshape(level ** 3, level ** 3, 3)          # (ffmpeg's order: red runs quickest)


def key(t):
    return repr({a: np.round(np.asarray(b, float), 5).tolist() for a, b in sorted(D.grade_at(t).items())})


def table(t):
    """Where the looked-up colours of the moment t lie, and how many there are (the finer ones only where the light stays as it is)."""
    # (Each moment by itself: or whoever began close to a change had the coarse ones for all that lasts after it.)
    k = key(t)
    level = 12 if key(t - 0.5) == k == key(t + 0.5) else 8
    k = (k, level)
    if k not in _known:
        p = os.path.join(TMP, f"{len(_known)}.raw")
        np.clip(D.develop(cube(level), t) * 65535 + 0.5, 0, 65535).astype("<u2").tofile(p)
        _known[k] = (p, level ** 3)
    return _known[k]


def deep(path, t):
    """The developed picture, 0..65535."""
    w, h = pack._head(path)
    lut, side = table(t)
    r = subprocess.run([pack.FF, "-v", "error", "-threads", "2", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{side}x{side}", "-i", lut, "-filter_complex_threads", "1",
                        "-filter_complex", "[0]format=rgb48le[a];[a][1]haldclut=interp=tetrahedral,format=rgb48le", "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True)
    a = np.frombuffer(r.stdout, "<u2")
    if a.size != w * h * 3:
        raise ValueError(f"{path}: {r.stderr[-300:]!r}")
    return a.reshape(h, w, 3)


def one(src, out, small, n):
    a = deep(os.path.join(src, n + ".jxl"), D.when(n))
    h, w = a.shape[:2]
    k = int("".join(c for c in n if c.isdigit()))
    y, x = k * 37 % (1700 - h), k * 53 % (3000 - w)                    # (a grain less than one step, so that a dark wall fades without a stair in it)
    q = ((a.astype(np.uint32) + GRAIN[y:y + h, x:x + w]) // 257).clip(0, 255).astype(np.uint8)[..., ::-1]
    cv2.imwrite(os.path.join(out, n + ".tmp.jpg"), q, [cv2.IMWRITE_JPEG_QUALITY, 92])
    os.replace(os.path.join(out, n + ".tmp.jpg"), os.path.join(out, n + ".jpg"))
    cv2.imwrite(os.path.join(small, n + ".jpg"), cv2.resize(q, (640, 360), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90])


def new(src, out, small, at_once=2):
    import keep

    os.makedirs(out, exist_ok=True)
    os.makedirs(small, exist_ok=True)
    a, b = set(os.listdir(out)), set(os.listdir(small))
    def due(n):                  # there is none of it yet, or the plate has been drawn anew since
        w, *l = (os.path.join(d, n + e) for d, e in ((src, ".jxl"), (out, ".jpg"), (small, ".jpg")))
        return os.path.exists(w) and (n + ".jpg" not in a or n + ".jpg" not in b or min(map(os.path.getmtime, l)) < os.path.getmtime(w))

    ns = [n for n in keep.names(src) if due(n)]
    # (What is being made better, and will be drawn again, does not go into the owner's folder: final/redo.txt, "from to" in pictures of 60 a second.)
    f = os.path.join(os.path.dirname(src.rstrip("/\\")), "redo.txt")
    redo = [tuple(map(int, l.split()[:2])) for l in open(f) if l[:1].isdigit()] if os.path.exists(f) else []
    ns = [n for n in ns if not n.isdigit() or not any(x <= int(n) < y for x, y in redo)]
    for n in ns:
        table(D.when(n))
    with ThreadPoolExecutor(int(at_once)) as ex:
        list(ex.map(lambda n: one(src, out, small, n), ns))
    return len(ns)


if __name__ == "__main__":
    import time

    if sys.argv[1] == "check":
        for p in sys.argv[2:]:
            t = D.when(os.path.basename(p).split(".")[0])
            table(t)
            s = time.time()
            a = deep(p, t).astype(np.float32) / 257
            m = time.time()
            b = D.develop(D.raw16(p[:-4] + ".png"), t) * 255
            d = np.abs(a - b)
            print(f"{t:8.3f} s: apart {d.mean():.3f} of 255, one point in a thousand over {np.percentile(d, 99.9):.2f}, most {d.max():.2f}; {m - s:.2f} s instead of {time.time() - m:.2f} s")
    else:
        s = time.time()
        k = new(*sys.argv[1:])
        print(k, "pictures", f"{(time.time() - s) / max(k, 1):.2f} s each")
