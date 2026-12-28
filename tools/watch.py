"""
What the eye would catch: every picture is foretold from the two beside it (what moved, half way), and where one
does not come true, something has jumped, flashed, popped up or gone in a single picture.

    python tools/watch.py <folder of jpgs named by film time or frame> <out.jpg> [top=24] [from= to=] [fps=60]
Prints the worst moments and draws them: before, the picture, after, what is wrong.
"""
import glob
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import steady  # noqa: F401  (it knows where cv2 lives)
import cv2
import numpy as np

cv2.setNumThreads(1)
B = 16


def load(p):
    im = cv2.imread(p)
    return cv2.resize(im, (640, 360), interpolation=cv2.INTER_AREA) if im.shape[1] != 640 else im


def flow(a, b):
    d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    return d.calc(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), cv2.cvtColor(b, cv2.COLOR_BGR2GRAY), None)


X, Y = np.meshgrid(np.arange(640, dtype=np.float32), np.arange(360, dtype=np.float32))


def warp(a, f, k):
    return cv2.remap(a, X + f[..., 0] * k, Y + f[..., 1] * k, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def wrong(p):
    a, b, c = map(load, p)
    # Each neighbour is drawn on to the middle picture; what neither can explain is new.
    fa, fc = flow(b, a), flow(b, c)
    ea = np.abs(warp(a, fa, 1.0).astype(np.float32) - b).mean(-1)
    ec = np.abs(warp(c, fc, 1.0).astype(np.float32) - b).mean(-1)
    e = np.minimum(ea, ec)
    # A flash: the whole picture lighter or darker than both its neighbours.
    m = [x.astype(np.float32).mean() for x in (a, b, c)]
    flash = abs(m[1] - (m[0] + m[2]) / 2)
    # A jump: things move this way and then that.
    j = np.hypot(*np.moveaxis(fa + fc, -1, 0))
    j = cv2.blur(j, (B * 2, B * 2))[::B, ::B]
    sp = np.median(np.hypot(fc[..., 0], fc[..., 1]))
    e = cv2.blur(e, (B, B))[::B, ::B]
    i, q = np.unravel_index(e.argmax(), e.shape), np.unravel_index(j.argmax(), j.shape)
    return float(e.max()), i, float(flash), float(np.percentile(j, 90)), float(j.max()), q, float(sp)


if __name__ == "__main__":
    O = dict(a.split("=", 1) for a in sys.argv[3:])
    fps = float(O.get("fps", 60))
    F = {}
    for p in glob.glob(os.path.join(sys.argv[1], "*.jpg")):
        n = os.path.splitext(os.path.basename(p))[0].replace("n", "-")
        F[int(n) / 1000 if len(n.strip("-")) == 6 else int(n) / fps] = p
    T = sorted(t for t in F if float(O.get("from", -9)) <= t <= float(O.get("to", 999)))
    tri = [(T[i - 1], T[i], T[i + 1]) for i in range(1, len(T) - 1) if T[i + 1] - T[i - 1] < 0.09]
    with ProcessPoolExecutor(6) as ex:
        R = list(ex.map(wrong, [tuple(F[t] for t in x) for x in tri], chunksize=16))
    e, fl, j90, jm, sp = (np.array([r[k] for r in R]) for k in (0, 2, 3, 4, 6))

    def odd(v, floor):
        """How far each stands out from the second either side of it."""
        from numpy.lib.stride_tricks import sliding_window_view as W

        n = 21
        w = W(np.pad(v, n // 2, mode="reflect"), n)
        med = np.median(w, 1)
        return (v - med) / np.maximum(np.median(np.abs(w - med[:, None]), 1) * 2.5, floor)

    kinds = dict(new=odd(e, 2.0), flash=odd(fl, 0.25), jump=odd(j90, 0.6), jumpspot=odd(jm, 2.5))
    top = int(O.get("top", 24))
    score = np.maximum.reduce([kinds[k] for k in kinds])
    out, used = [], []
    for i in np.argsort(-score):
        if len(out) >= top or score[i] < 1.6:
            break
        if any(abs(tri[i][1] - u) < 0.12 for u in used):
            continue
        used.append(tri[i][1])
        kind = max(kinds, key=lambda k: kinds[k][i])
        r = R[i]
        at = r[1] if kind != "jumpspot" else r[5]
        print(f"{tri[i][1]:7.2f} s  {kind:8s} {score[i]:5.1f}  at x {at[1] * B / 640:.2f} y {at[0] * B / 360:.2f}   new {r[0]:.0f}  light {r[2]:.2f}  jump {r[3]:.1f} px, most {r[4]:.1f}  pace {r[6]:.1f} px")
        a, b, c = (load(F[t]) for t in tri[i])
        d = np.clip(np.abs(warp(a, flow(b, a), 1.0).astype(np.float32) - b) * 3, 0, 255).astype(np.uint8)
        x, y = int(at[1] * B), int(at[0] * B)
        row = [a, b, c, d]
        for q in row[:3]:
            cv2.rectangle(q, (x - 28, y - 28), (x + 28, y + 28), (40, 160, 255), 1)
        cv2.putText(row[1], f"{tri[i][1]:.2f} {kind}", (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (40, 160, 255), 2)
        out.append(np.concatenate(row, 1))
    print(len(tri), "looked at,", len(out), "shown")
    if out:
        im = np.concatenate(out, 0)
        k = min(1.0, 2200 / im.shape[1])
        cv2.imwrite(sys.argv[2], cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])
