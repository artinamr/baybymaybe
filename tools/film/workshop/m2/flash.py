"""flash.py [folder] [pictures a second]: does the film flash? (WCAG 2.3.1: no more than three flashes in any one second; a
flash is a pair of opposing changes of a tenth of full light or more, the darker of the two under 0.8, over more than a
quarter of any third by third of the picture.) For the film as it plays, and for a reader who scrolls it at 2.6 times that."""
import os, sys
import numpy as np
from PIL import Image
D = sys.argv[1] if len(sys.argv) > 1 else "C:/Nerodyn/story-film/player/m2/c"
FPS = float(sys.argv[2]) if len(sys.argv) > 2 else 15
W, H = 16, 9
names = sorted(n for n in os.listdir(D) if n.endswith((".jpg", ".png")))
lin = np.where(np.arange(256) / 255 <= 0.04045, np.arange(256) / 255 / 12.92, ((np.arange(256) / 255 + 0.055) / 1.055) ** 2.4)
hi = lo = way = None
times = []   # per picture: a map of which points turned there
for n in names:
    a = np.asarray(Image.open(f"{D}/{n}").convert("RGB").resize((W * 10, H * 10), Image.BOX))
    L = (lin[a] * [0.2126, 0.7152, 0.0722]).sum(axis=2).reshape(H, 10, W, 10).mean(axis=(1, 3))
    if hi is None:
        hi = L.copy(); lo = L.copy(); way = np.zeros((H, W), np.int8)
        times.append(np.zeros((H, W), bool)); continue
    # The furthest it has gone the way it goes; a turn once it has come back a tenth.
    hi = np.maximum(hi, L); lo = np.minimum(lo, L)
    down = (way >= 0) & (hi - L >= 0.1) & (L < 0.8)
    up = (way <= 0) & (L - lo >= 0.1) & (lo < 0.8)
    up &= ~down
    way[down] = -1; way[up] = 1
    lo[down] = L[down]; hi[down] = L[down]
    hi[up] = L[up]; lo[up] = L[up]
    times.append(down | up)
T = np.array(times)
def box(m):
    # share of the points of any third by third of the picture
    w, h = W // 3, H // 3
    c = np.pad(m.astype(np.float32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    return ((c[h:, w:] - c[:-h, w:] - c[h:, :-w] + c[:-h, :-w]) / (w * h)).max()
for speed in (1, 1.6, 2.6):
    k = max(1, round(FPS * speed))
    C = np.pad(T.astype(np.int16).cumsum(0), ((1, 0), (0, 0), (0, 0)))
    bad = []
    for i in range(len(T)):
        c = C[i + 1] - C[max(0, i + 1 - k)]
        s6 = box(c >= 7)
        if s6 > 0.25: bad.append((i / FPS, s6, int(c.max())))
    # (Stretches.)
    out, was = [], None
    for t, s, m in bad:
        if was and t - was[1] < 0.5: was[1] = t; was[2] = max(was[2], s); was[3] = max(was[3], m)
        else:
            was = [t, t, s, m]; out.append(was)
    print(f"at {speed} times its pace: " + ("; ".join(f"{a:.1f} to {b:.1f} s, over {s * 100:.0f}% of a part of the picture, {m / 2:.1f} flashes in a second" for a, b, s, m in out) or "never more than three flashes in a second"))
c = T.astype(np.int16)
K = round(FPS)
C = np.pad(c.cumsum(0), ((1, 0), (0, 0), (0, 0)))
v = []
for i in range(K, len(T)):
    d = C[i + 1] - C[i + 1 - K]
    v.append((max((q for q in range(1, 20) if box(d >= q) > 0.25), default=0), i / FPS))
print("busiest seconds (turns in the light, over a quarter of a part of the picture):", ", ".join(f"{t:.1f} s: {q}" for q, t in sorted(v, reverse=True)[:12]))
