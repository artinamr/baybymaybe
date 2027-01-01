"""
Can the words be read? Their contrast against what lies right behind them, picture by picture (the page's own shade is in it).
    python tools/wordlight.py <dir> <from> <to> [least]        one line a picture under `least` (4.5), and the worst of all
    (<dir>: a trial's pictures, or C:/Nerodyn/story-film/final/look: the finished ones)
"""
import glob
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import words as WD
from PIL import Image, ImageDraw, ImageFilter

K, W, H = WD.K, WD.W, WD.H


def lines(t):
    """[(x0, y0, x1, y1, size)] of every line that stands at t, as words.py sets them."""
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    out = []
    for c in K.on(t):
        if c[0] == "turn":
            continue
        ft, fl = WD.font(55, 500), WD.font(19, 400)
        T = WD.balance(d, c[4], ft, (9.4 if c[1] == "main" else 10.6) * 55)
        L = WD.wrap(d, c[5], fl, 380) if c[5] else []
        y = 0.64 * H if (c[0], c[1]) in K.LOW else 122
        for s in T:
            out.append((40, y + 8, 40 + d.textlength(s, font=ft), y + 58, 55))
            y += 1.02 * 55
        y += 18
        for s in L:
            out.append((40, y + 2, 40 + d.textlength(s, font=fl), y + 24, 19))
            y += 28
    return out


def lum(a):
    a = np.asarray(a, float) / 255
    a = np.where(a <= 0.03928, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    return a @ (0.2126, 0.7152, 0.0722)


def grounds():
    """How strong the page's own ground behind each card is (components/story/timeline.ts of the player's branch)."""
    f = r"C:\Nerodyn\wt\story\components\story\timeline.ts"
    t = open(f, encoding="utf-8").read() if os.path.exists(f) else ""
    g = re.search(r"GROUND = ([\d.]+)", t)
    own = {(a, b): float(k) for a, b, k in re.findall(r'id: "([\w-]+)", part: "(\w+)"[^}\n]*?ground: ([\d.]+)', t)}
    return own, float(g[1]) if g else 0.25


OWN, ELSE = grounds()


def behind(im, t):
    """The picture with the page's ground (app/story/story.css, .st-ground) and without the words."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    on = [(c[0], c[1]) for c in K.on(t)]
    low = any(c in K.LOW for c in on)
    k = max([OWN.get(c, ELSE) for c in on] or [0])
    r = np.hypot((x - 0.05 * W) / (0.48 * W), (y - (0.78 if low else 0.26) * H) / (0.54 * H))
    a = k * np.interp(r, [.42, .52, .60, .68, .76, .84, .92, 1], [1, .97, .87, .71, .51, .30, .11, 0])[..., None]
    bg = np.array([240, 239, 236] if K.light(t) else [5, 5, 7], np.float32)
    im = im.convert("RGB").resize((W, H), Image.LANCZOS)
    return Image.fromarray(np.uint8(np.asarray(im, np.float32) * (1 - a) + bg * a))


def measure(path, t):
    """The least contrast of each line: against the brightest twentieth of what is behind it, seen as large as a stroke of its letters."""
    ls = lines(t)
    if not ls:
        return []
    im = behind(Image.open(path), t)
    fg = lum(np.array([10, 11, 16] if K.light(t) else [246, 245, 242]))
    out = []
    for x0, y0, x1, y1, s in ls:
        q = lum(im.filter(ImageFilter.BoxBlur(3 if s > 30 else 1)).crop((int(x0), int(y0), int(x1), int(y1))))
        b = np.percentile(q, 95) if fg > 0.5 else np.percentile(q, 5)
        hi, lo = max(fg, b), min(fg, b)
        x = np.unravel_index(np.argmax(q if fg > 0.5 else -q), q.shape)
        out.append(((hi + 0.05) / (lo + 0.05), s, int(x0 + x[1]), int(y0 + x[0])))
    return out


if __name__ == "__main__":
    dr, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    least = float(sys.argv[4]) if len(sys.argv) > 4 else 4.5
    worst = (99,)
    n = 0
    for p in sorted(glob.glob(os.path.join(dr, "*.jpg"))):
        f = os.path.basename(p)[:-4]                   # (a trial's names are milliseconds, the finished film's sixtieths: final/look)
        if not f.isdigit():
            continue
        t = int(f) / (1000 if len(f) == 6 else 60)
        if not a <= t <= b:
            continue
        m = measure(p, t)
        if not m:
            continue
        n += 1
        c = min(m)
        worst = min(worst, (c[0], t, c))
        if c[0] < least:
            print(f"{t:7.3f}  {c[0]:4.1f} to 1, size {c[1]}, brightest at {c[2]},{c[3]}")
    print(n, "pictures with words; the least:", worst)
