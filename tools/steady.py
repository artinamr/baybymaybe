"""
HOLDING THE LIGHT STILL. A path tracer's frames, cleaned one by one, breathe: soft patches a few
centimetres wide come and go from picture to picture. Here every frame is compared with its
neighbours, moved into its place by what moved (optical flow), and the soft part of the
difference is taken out where they agree. Edges and fine detail are left exactly as they are.

    python tools/steady.py <dir of plates> <out dir> [from to]        writes <name>.png (from, to: seconds of the film)
    python tools/steady.py measure <dir> [...]                        how much a run of frames breathes

`held(path)` gives one of them without writing anything (develop.read16 asks for it).
"""
import os
import re
import sys
import threading
from collections import OrderedDict
from concurrent.futures import Future, ThreadPoolExecutor

sys.path.append(r"C:\Nerodyn\tools\pylib")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np

WIDE = 480         # soft patches are looked for in a picture this small (a quarter of 1920, a sixth of 2880)
REACH = 3          # neighbours on each side
SIG = 0.0065       # how far apart (log light, 0..1) two pictures of the same place may be and still count
MOST = 0.03        # the most that is ever taken out


def read(path):
    """A plate (png or jxl) or a jpg: 0..1, red green blue."""
    if path.endswith(".jpg"):
        return cv2.imread(path, cv2.IMREAD_COLOR)[..., ::-1].astype(np.float32) / 255
    import keep
    return keep.read(path)


def small(a):
    h, w = a.shape[:2]
    return cv2.resize(a, (WIDE, h * WIDE // w), interpolation=cv2.INTER_AREA)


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


def settle(a, near):
    """The soft picture `a`, held against its neighbours. near: [(how many frames away, soft picture)]."""
    ga, r = grey(a)
    acc, wt = a.copy(), np.ones(a.shape[:2], np.float32)
    for k, b in near:
        m, ok = moved(b, flow(ga, g8(b, r)))
        # The same place? Judged over a patch, so one breath doesn't rule itself out.
        d = cv2.GaussianBlur(np.abs(m - a).max(-1), (0, 0), 1.6)
        w = np.exp(-(d / SIG) ** 2 / 2) * ok * (0.92 ** abs(k))
        acc += m * w[..., None]
        wt += w
    return acc / wt[..., None]


def fix(full, a, s):
    """Take the soft difference out of the full picture."""
    d = np.clip(s - a, -MOST, MOST)
    d = cv2.GaussianBlur(d, (0, 0), 0.8)
    d = cv2.resize(d, (full.shape[1], full.shape[0]), interpolation=cv2.INTER_CUBIC)
    return np.clip(full + d, 0, 1)


def when(name):
    """Seconds of the film a picture's name stands for (as in develop.py): six figures are thousandths, five a sixtieth; n: before the start."""
    n = name.lstrip("n")
    return (-1 if name[0] == "n" else 1) * int(n) / (1000 if len(n) == 6 or name[0] == "n" else 60)


class Near:
    """
    A folder of plates, each given out held against its neighbours: `Near.of(folder).plate(name)`. Soft pictures
    are kept in mind for a while, so running through a stretch reads every plate only once. Safe from several threads.
    """
    _all, _lock = {}, threading.Lock()

    @classmethod
    def of(cls, folder):
        folder = os.path.abspath(folder)
        with cls._lock:
            if folder not in cls._all:
                cls._all[folder] = cls(folder)
            return cls._all[folder]

    def __init__(self, folder, keep_=240):
        self.dir, self.keep = folder, keep_
        self.soft = OrderedDict()                 # name -> Future of its soft picture
        self.lock = threading.Lock()
        self.seen = None

    def names(self):
        """All the names in the film's order (looked up again when something has been added)."""
        import keep

        m = os.stat(self.dir).st_mtime_ns
        if self.seen is None or self.seen[0] != m:
            n = sorted(keep.names(self.dir), key=when)
            self.seen = (m, n, {x: i for i, x in enumerate(n)})
        return self.seen[1], self.seen[2]

    def near(self, name):
        """[(how many sixtieths away, name)] of the neighbours that are there."""
        n, at = self.names()
        i, t = at[name], when(name)
        w = [(round((when(m) - t) * 60), m) for m in n[max(i - REACH, 0):i + REACH + 1]]
        return [(k, m) for k, m in w if k and abs(k) <= REACH]

    def _soft(self, name, full=None):
        with self.lock:
            f = self.soft.get(name)
            mine = f is None
            if mine:
                f = self.soft[name] = Future()
                while len(self.soft) > self.keep:
                    self.soft.popitem(last=False)
        if mine:
            try:
                f.set_result(small(read(os.path.join(self.dir, name + ".png")) if full is None else full))
            except BaseException as e:
                with self.lock:
                    self.soft.pop(name, None)
                f.set_exception(e)
        return f.result()

    def plate(self, name):
        full = read(os.path.join(self.dir, name + ".png"))
        s = self._soft(name, full)
        nb = [(k, self._soft(m)) for k, m in self.near(name)]
        return fix(full, s, settle(s, nb)) if nb else full


def held(path):
    """The plate at `path` (png or jxl), held against the ones next to it in its folder."""
    d, f = os.path.split(path)
    return Near.of(d).plate(re.sub(r"\.(png|jxl)$", "", f))


def measure(S):
    """The breathing: how far each soft picture lies from the middle of its two neighbours, moved into place."""
    out = []
    for i in range(1, len(S) - 1):
        a = S[i]
        ga, r = grey(a)
        x, ok1 = moved(S[i - 1], flow(ga, g8(S[i - 1], r)))
        y, ok2 = moved(S[i + 1], flow(ga, g8(S[i + 1], r)))
        out.append(np.abs(a - (x + y) / 2).mean(-1) * ok1 * ok2)
    return np.mean(out, 0)


if __name__ == "__main__":
    cv2.setNumThreads(2)
    if sys.argv[1] == "measure":
        for d in sys.argv[2:]:
            fs = sorted(f for f in os.listdir(d) if re.match(r"n?\d+\.(png|jpg|jxl)$", f))
            e = measure([small(read(os.path.join(d, f))) for f in fs])
            print(d, "middle %.4f  nine in ten under %.4f  worst patch %.4f" % (np.median(e), np.percentile(e, 90), np.percentile(cv2.GaussianBlur(e, (0, 0), 6), 99.9)))
        sys.exit()
    src, out = sys.argv[1], sys.argv[2]
    lo, hi = (float(sys.argv[3]), float(sys.argv[4])) if len(sys.argv) > 4 else (-9, 1e9)
    os.makedirs(out, exist_ok=True)
    import keep

    todo = [n for n in sorted(keep.names(src), key=when) if lo <= when(n) <= hi and not os.path.exists(os.path.join(out, n + ".png"))]

    def one(n):
        a = Near.of(src).plate(n)
        cv2.imwrite(os.path.join(out, n + ".png"), (a[..., ::-1] * 65535 + 0.5).astype(np.uint16), [cv2.IMWRITE_PNG_COMPRESSION, 1])

    with ThreadPoolExecutor(4) as ex:
        list(ex.map(one, todo))
    print("DONE", len(todo))
