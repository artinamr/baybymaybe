"""
Pictures of sound, to be looked at: a spectrogram (pitch upwards, an octave the same height everywhere), the level under
it, seconds along the foot, and marks where something should be.

    python look.py <out.jpg> <file> [<file> ...] [--from s] [--to s] [--at 0] [--w 1800] [--h 300] [--marks marks.json]

Several files are drawn one under the other on the same times. `--at`: the second of film the file's first sample is at.
marks.json: [[second, "word"], ...].
"""
import json
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ears import RATE, db, read

LOW, HIGH = 27.5, 16000.0
INK, PAPER = (24, 26, 34), (250, 249, 246)


def font(size):
    for f in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def colours():
    """From the dark (quiet) through indigo and orange to white (loud)."""
    stops = [(0, (8, 8, 14)), (0.3, (38, 28, 110)), (0.55, (150, 50, 130)), (0.78, (245, 140, 60)), (1, (255, 250, 220))]
    t = np.zeros((256, 3), np.uint8)
    for i in range(256):
        x = i / 255
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if a <= x <= b:
                k = (x - a) / (b - a)
                t[i] = [int(p + (q - p) * k) for p, q in zip(ca, cb)]
                break
    return t


MAP = colours()


def spectrogram(x, w, h, rate=RATE, top=None, span=85):
    """x (n,) as an image array (h, w, 3): log frequency from LOW to HIGH; long windows for the low, short for the high."""
    out = np.full((h, w), -200.0)
    f = LOW * (HIGH / LOW) ** (np.arange(h)[::-1] / (h - 1))
    n = len(x)
    for size, lo, hi in ((16384, 0, 140), (8192, 140, 420), (4096, 420, 1500), (2048, 1500, 1e9)):
        rows = np.where((f >= lo) & (f < hi))[0]
        if not len(rows):
            continue
        win = np.hanning(size)
        gain = 2 / win.sum()
        hop = max(1, n / w)
        # (Where a column is wider than the window's own step, the loudest of a few windows in it.)
        k = max(1, min(4, int(hop / (size / 4))))
        for a in range(0, w, 64):
            cols = np.arange(a, min(w, a + 64))
            best = None
            for j in range(k):
                c = ((cols + (j + 0.5) / k) * hop).astype(int) - size // 2
                idx = c[:, None] + np.arange(size)
                seg = np.where((idx >= 0) & (idx < n), x[np.clip(idx, 0, n - 1)], 0) * win
                s = np.abs(np.fft.rfft(seg, axis=1)) * gain
                best = s if best is None else np.maximum(best, s)
            b = f[rows] * size / rate
            i = np.clip(b.astype(int), 0, size // 2 - 1)
            t = b - i
            # (Where a row spans several bins, the loudest of them.)
            up = f[rows] * ((HIGH / LOW) ** (1 / (h - 1)) - 1) * size / rate
            v = best[:, i] * (1 - t) + best[:, i + 1] * t
            for m in range(1, int(max(1, up.max())) + 1):
                ok = up >= m
                if ok.any():
                    v[:, ok] = np.maximum(v[:, ok], best[:, np.minimum(i[ok] + m, size // 2)])
            out[np.ix_(rows, cols)] = 20 * np.log10(v.T + 1e-10)
    top = out.max() if top is None else top
    return MAP[(np.clip((out - top + span) / span, 0, 1) * 255).astype(int)], top


def sheet(path, files, a=None, z=None, at=0.0, w=1800, h=300, marks=(), names=None, notes=None, top=None, same=False):
    left, foot, gap = 52, 20, 16
    env = 46
    img = Image.new("RGB", (left + w + 8, (h + env + foot + gap + 18) * len(files) + 6), PAPER)
    d = ImageDraw.Draw(img)
    small, mid = font(11), font(13)
    y = 4
    for k, f in enumerate(files):
        x = f if isinstance(f, np.ndarray) else read(f)
        x = np.atleast_2d(x)
        t0 = at if a is None else a
        i0 = int(max(0, (t0 - at) * RATE))
        i1 = x.shape[1] if z is None else int((z - at) * RATE)
        seg = x[:, i0:i1]
        m = seg.mean(0)
        dur = seg.shape[1] / RATE
        pic, got = spectrogram(m, w, h, top=top)
        if same and top is None:
            top = got
        d.text((left, y), (names or files)[k] if names or not isinstance(f, np.ndarray) else "", fill=INK, font=mid)
        y += 18
        img.paste(Image.fromarray(pic), (left, y))
        for fr in (55, 110, 220, 440, 880, 1760, 3520, 7040, 14080):
            yy = y + (h - 1) * (1 - np.log(fr / LOW) / np.log(HIGH / LOW))
            d.line([(left - 4, yy), (left, yy)], fill=INK)
            d.text((4, yy - 6), str(fr), fill=INK, font=small)
        # The level (left and right), 60 dB of it.
        ey = y + h + 2
        for ch, c in zip(range(seg.shape[0]), ((91, 61, 240), (230, 120, 40))):
            n = max(1, seg.shape[1] // w)
            e = np.sqrt(np.mean(seg[ch][: n * w].reshape(-1, n)[:w] ** 2, axis=1)) if seg.shape[1] >= w else np.abs(seg[ch])
            pts = [(left + i * w / len(e), ey + env - max(0, min(1, (db(v) + 70) / 70)) * env) for i, v in enumerate(e)]
            d.line(pts, fill=c)
        d.line([(left, ey + env), (left + w, ey + env)], fill=INK)
        step = next(s for s in (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 60) if dur / s <= 30)
        s0 = np.ceil(t0 / step) * step
        while s0 < t0 + dur:
            xx = left + (s0 - t0) / dur * w
            d.line([(xx, ey + env), (xx, ey + env + 4)], fill=INK)
            d.text((xx - 8, ey + env + 5), f"{s0:g}" if step >= 1 else f"{s0:.2f}", fill=INK, font=small)
            s0 += step
        for t, word in marks:
            if t0 <= t < t0 + dur:
                xx = left + (t - t0) / dur * w
                d.line([(xx, y), (xx, y + h)], fill=(120, 230, 255))
                d.text((xx + 2, y + 2), word, fill=(190, 245, 255), font=small)
        y = ey + env + foot + gap
    img.save(path, quality=88)


if __name__ == "__main__":
    args = sys.argv[1:]
    opt = {}
    files = []
    i = 0
    while i < len(args):
        if args[i].startswith("--"):
            opt[args[i][2:]] = args[i + 1]
            i += 2
        else:
            files.append(args[i])
            i += 1
    marks = json.load(open(opt["marks"], encoding="utf8")) if "marks" in opt else []
    sheet(
        files[0], files[1:], a=float(opt["from"]) if "from" in opt else None, z=float(opt["to"]) if "to" in opt else None,
        at=float(opt.get("at", 0)), w=int(opt.get("w", 1800)), h=int(opt.get("h", 300)), marks=marks, same=True,
    )
