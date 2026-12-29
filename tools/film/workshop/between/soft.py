# soft.py: the depth as the leaning, the dust and the lamp see it today (dilated twice, softened 1.1, then nine looks), and the
# crisper one that travels for the moves (dilated once, 0.6), widened and softened on the page: which numbers come closest?
import sys
sys.dont_write_bytecode = True
sys.path[:0] = [r"C:\Nerodyn\wt\farm\tools", r"C:\Nerodyn\tools\pylib"]
import cv2, numpy as np
Y = r"C:\Nerodyn\story-film\farm\y2"
g = lambda a, s: cv2.GaussianBlur(a, (0, 0), s) if s else a
box = np.ones((3, 3), np.uint8); ONE = np.ones(1, np.float32)
def today(z):
    a = g(cv2.dilate(z, box, iterations=2), 1.1)
    return cv2.sepFilter2D(a, -1, np.array([1, 2, 1], np.float32) / 4, np.array([1, 2, 1], np.float32) / 4)
def field(z):   # (between.py's: only what is nearer by more than a step)
    b = cv2.dilate(z, box)
    return g(np.where(b > z + 0.004, b, z), 0.6)
def line(a, w, axis):
    """max of three, then the weights, along one axis."""
    k = np.ones((1, 3) if axis else (3, 1), np.uint8)
    a = cv2.dilate(a, k)
    w = np.array(w, np.float32)
    w = np.concatenate([w[:0:-1], w]); w /= w.sum()
    return cv2.sepFilter2D(a, -1, w if axis else ONE, ONE if axis else w)
def gauss(s, n=2): return [np.exp(-i * i / (2 * s * s)) for i in range(n + 1)]
rows = {}
for t in ("001500", "043800", "047400", "068800", "081300", "088600", "090500", "099200", "117600", "130000", "142600", "152000"):
    z = cv2.imread(f"{Y}\\{t}.z.png", -1).astype(np.float32) / 255
    a, f = today(z), field(z)
    edge = np.abs(cv2.dilate(z, box, iterations=4) - cv2.erode(z, box, iterations=4)) > 0.05
    if not edge.any(): continue
    for s in (0.9, 1.0, 1.1, 1.16, 1.25, 1.35):
        for n in (2, 3):
            b = line(line(f, gauss(s, n), 1), gauss(s, n), 0)
            rows.setdefault((s, n), []).append((np.abs(a - b)[edge].mean() * 255, np.abs(a - b).max() * 255))
    rows.setdefault("as it comes", []).append((np.abs(a - f)[edge].mean() * 255, np.abs(a - f).max() * 255))
for k, v in rows.items():
    v = np.array(v)
    print(k, "at edges, off by", v[:, 0].mean().round(2), "of 255; worst", v[:, 1].max().round(1))
