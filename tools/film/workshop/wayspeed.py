"""How quickly the picture moves along the way in: where small blocks of one picture lie in the next."""
from pathlib import Path
import numpy as np
from PIL import Image
W = Path("C:/Nerodyn/story-film/door-test/way")
fs = sorted(W.glob("n*.jpg"), reverse=True) + [W / "000000.jpg"]
def load(f):
    a = np.asarray(Image.open(f).convert("L"), np.float32)
    return np.sqrt(a + 2)
def motion(a, b, n=96):
    """Median and upper quartile of the blocks' shift, in px of 1920 (only blocks with something in them)."""
    out = []
    win = np.outer(np.hanning(n), np.hanning(n))
    for y in range(0, 540 - n + 1, n // 2):
        for x in range(0, 960 - n + 1, n // 2):
            p, q = a[y:y+n, x:x+n], b[y:y+n, x:x+n]
            if p.std() < .35: continue
            f = np.fft.rfft2((p - p.mean()) * win) * np.conj(np.fft.rfft2((q - q.mean()) * win))
            c = np.fft.irfft2(f / (np.abs(f) + 1e-3 * np.abs(f).max()), s=(n, n))
            j, i = np.unravel_index(int(np.argmax(c)), c.shape)
            if c[j, i] < .05: continue
            out.append((-(i - n if i > n / 2 else i) * 2, -(j - n if j > n / 2 else j) * 2))
    o = np.array(out, float)
    if len(o) < 4: return None
    m = np.median(o, 0)
    s = np.hypot(*o.T)
    return m[0], m[1], np.median(s), np.percentile(s, 80), len(o)
prev = load(fs[0])
rows = []
for k in range(1, 97):
    cur = load(fs[k])
    r = motion(prev, cur)
    rows.append((-3.2 + (k - .5) / 30, r))
    prev = cur
for i in range(0, 96, 4):
    g = [r for _, r in rows[i:i + 4] if r]
    if not g: print(f"{rows[i][0]:+.2f}  -"); continue
    g = np.array(g).mean(0)
    print(f"{rows[i][0]+.05:+.2f} s   right {g[0]:+6.1f}  down {g[1]:+6.1f}   half move {g[2]:5.1f} px a picture ({g[2]*30/1920:4.2f} widths a second), a fifth more than {g[3]:5.1f}   [{g[4]:.0f}]")
