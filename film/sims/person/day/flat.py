"""
A flat hand, worked out from its own skin: every finger bends at its root until its flesh lies on what is touched.
    flat.py            prints the rows and where the wrist is; draws both (out/day/flat.jpg)
"""
import sys, os
sys.path.insert(0, "C:/Nerodyn/story-film/person/dev")
os.chdir("C:/Nerodyn/story-film/person/dev")
from gripper import *
from PIL import Image, ImageDraw
sys.path.insert(0, "C:/Nerodyn/story-film/person/dev/day")

def skin_of(row):
    """The hand's skin in its own axes (F along it, N out of the palm, T to the thumb), from the wrist."""
    f = P.Fig(); f.fingers("r", *P._told(row))
    G = P.globals_of(f.done())
    x = P.carry(P.blend(P.dual(*G), mi, mw), mv)
    return (x - W0) @ M
FG = {n: np.where(sum(part(f"f{n}{m}") for m in (1, 2, 3)) > 0.6)[0] for n in (1, 2, 3, 4, 5)}
TIP = {n: np.where(part(f"f{n}3") > 0.6)[0] for n in (1, 2, 3, 4, 5)}
PALM = np.where(sum(BW[me][:, g.i[n]] for n in ("hand_r", "meta3_r", "meta4_r") if n in g.i) > 0.6)[0]

def row_of(root, mid, end, thumb, lay, near):
    return P._hand(np.stack([root, mid, end], 1), thumb, 0, lay, near)

def fit(height, mid, end, thumb, lay, near, root=(0, 0, 0, 0), want=(0, 0, 0, 0), it=14):
    """height(skin in the hand's axes) -> how far off the surface; the roots bent until each finger's nearest skin is `want` mm off."""
    root = np.array(root, float)
    for k in range(4):
        lo, hi = -32.0, 60.0
        for _ in range(it):
            m = (lo + hi) / 2
            q = root.copy(); q[k] = m
            d = height(skin_of(row_of(q, mid, end, thumb, lay, near)))[FG[k + 2]].min() * 1000
            if d > want[k]: lo = m
            else: hi = m
        root[k] = (lo + hi) / 2
    return root

def draw(x, look, up, size=520, scale=2600, others=()):
    """The hand's mesh (any axes) seen along `look`, simply shaded; others: (polyline, colour)."""
    f = P.unit(np.asarray(look, float)); r_ = P.unit(np.cross(f, up)); u = np.cross(r_, f)
    c = x.mean(0)
    q = np.stack([(x - c) @ r_, -(x - c) @ u, (x - c) @ f], 1)
    im = Image.new("RGB", (size, size), (214, 214, 220)); d = ImageDraw.Draw(im)
    for L, col in others:
        L = np.asarray(L, float); p = np.stack([(L - c) @ r_, -(L - c) @ u], 1) * scale + size / 2
        d.polygon([tuple(a) for a in p], fill=col, outline=(90, 90, 110))
    n = np.cross(x[FH[:, 2]] - x[FH[:, 0]], x[FH[:, 3]] - x[FH[:, 1]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    l = P.unit(-f + 0.8 * u - 0.5 * r_)
    if (n @ -f > 0).mean() < 0.5: n = -n
    s = 0.45 + 0.55 * np.clip(n @ l, 0, 1)
    for i in np.argsort(-q[FH][:, :, 2].mean(1)):
        if n[i] @ f > 0.05: continue
        k = int(235 * s[i]); d.polygon([tuple(a) for a in q[FH[i], :2] * scale + size / 2], fill=(k, k, min(k + 4, 255)))
    return im
