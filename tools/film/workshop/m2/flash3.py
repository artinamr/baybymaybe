"""flash3.py <folder of harness/line.mjs> ... : flashes in a pull along the line, by the pictures that were caught (their names say when).
Counted as flash2.py counts them (WCAG 2.3.1), in both ways."""
import os, re, sys
import numpy as np
from PIL import Image
W, H = 30, 18
lin = np.where(np.arange(256) / 255 <= 0.04045, np.arange(256) / 255 / 12.92, ((np.arange(256) / 255 + 0.055) / 1.055) ** 2.4)
def light(p):
    a = np.asarray(Image.open(p).convert("RGB").resize((W * 8, H * 8), Image.BOX))
    return (lin[a] * [0.2126, 0.7152, 0.0722]).sum(axis=2).reshape(H, 8, W, 8).mean(axis=(1, 3))
def turns(L):
    hi = L[0].copy(); lo = L[0].copy(); way = np.zeros(L[0].shape, np.int8); T = np.zeros(L.shape, bool)
    for i in range(1, len(L)):
        l = L[i]; hi = np.maximum(hi, l); lo = np.minimum(lo, l)
        down = (way >= 0) & (hi - l >= 0.1) & (l < 0.8)
        up = (way <= 0) & (l - lo >= 0.1) & (lo < 0.8) & ~down
        way[down] = -1; way[up] = 1
        lo[down] = l[down]; hi[down] = l[down]; hi[up] = l[up]; lo[up] = l[up]
        T[i] = down | up
    return T
w, h = W // 3, H // 3
def boxes(m):
    c = np.pad(m.astype(np.float32).cumsum(-2).cumsum(-1), [(0, 0)] * (m.ndim - 2) + [(1, 0), (1, 0)])
    return (c[..., h:, w:] - c[..., :-h, w:] - c[..., h:, :-w] + c[..., :-h, :-w]) / (w * h)
def within(T):
    C = np.pad(T.astype(np.int16).cumsum(0), [(1, 0)] + [(0, 0)] * (T.ndim - 1)); n = len(T)
    return np.stack([C[i + 1] - C[max(0, i - 59)] for i in range(n)])
for d in sys.argv[1:]:
    fs = sorted((float(re.match(r"\d+_(-?[\d.]+)s", f).group(1)), f) for f in os.listdir(d))
    t = np.array([a for a, _ in fs]); L = np.stack([light(f"{d}/{f}") for _, f in fs])
    at = np.arange(t[0], t[-1], 1 / 60); k = np.searchsorted(t, at, side="right") - 1
    L = L[k]
    each = boxes(within(turns(L)) / 2 > 3).max(axis=(1, 2))          # share of a third where more than three flashes
    n = within(turns(L)) / 2
    B = boxes(L); one = within(turns(B)) / 2
    i = int(one.max(axis=(1, 2)).argmax())
    # each point: the count reached over more than a quarter of some third by third
    best = 0
    for c in np.arange(0.5, 12, 0.5):
        if (boxes(n >= c).max() > 0.25): best = c
    print(f"{d}: as one at most {one.max():.1f} in a second (at {at[i]:.2f} s); each point at most {best:.1f}")
