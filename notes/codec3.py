"""codec3.py <dir of .m.png> <first> <last> <step> [codecs] [codes]: what it costs to send the film's own answer in the strip's colour planes, and how exactly it arrives (pictures from the preview)"""
import sys; sys.path.append(r"C:\Nerodyn\tools\pylib")
import numpy as np, cv2
from codec import FF, W, H, CW, CH, load, yuv, cut, join, through
from mlook import read
import page as G
from concurrent.futures import ThreadPoolExecutor
KIND = {"line": (lambda v, top: np.clip(v / top, -1, 1), lambda c, top: c * top), "root": (lambda v, top: np.sign(v) * np.sqrt(np.minimum(np.abs(v) / top, 1)), lambda c, top: np.sign(c) * c * c * top),
        # straight near nothing, then ever coarser: v = sinh(c * s) / sinh(s) * top
        "sinh": (lambda v, top: np.arcsinh(np.clip(v / top, -1, 1) * np.sinh(5)) / 5, lambda c, top: np.sinh(c * 5) / np.sinh(5) * top)}
def soft(z):
    return cv2.GaussianBlur(cv2.dilate(z.astype(np.float32), np.ones((3, 3), np.uint8)), (0, 0), 0.6)
def frame(pic, z, v, kind, top):
    y, u, w = yuv(pic); d = cut(64 + 876 * soft(z) / 255, 68, 4)
    a, b = [np.full((36, 960), 512, np.float32)] * 2 if v is None else [cut(512 + 448 * KIND[kind][0](v[..., i], top), 34, 2) for i in (0, 1)]
    return b"".join(np.clip(np.vstack(p) + 0.5, 0, 1023).astype("<u2").tobytes() for p in ((y, d), (u, a), (w, b)))
if __name__ == "__main__":
    M, a, b, s = sys.argv[1], *map(int, sys.argv[2:5]); names = sys.argv[5].split(",") if len(sys.argv) > 5 else ["av1"]; kinds = sys.argv[6].split(",") if len(sys.argv) > 6 else ["root:256"]
    ks = list(range(a, b + 1, s)); P3 = "C:/Nerodyn/story-film/farm/p3/"
    P = [cv2.resize(cv2.imread(f"{P3}{k // 2:05d}.jpg"), (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) for k in ks]; Zs = [cv2.imread(f"{P3}{k // 2:05d}.z.png", -1) for k in ks]
    if Zs[0].shape != (270, 480): Zs = [cv2.resize(z, (480, 270), interpolation=cv2.INTER_LINEAR) for z in Zs]
    O = []
    for k in ks:
        o, z = read(f"{M}/{k:05d}.m.png"); O.append(G.halve(*G.grow(z, o)))
    m = np.array([np.hypot(o[..., 0], o[..., 1]) for o in O]); print(f"{len(ks)} pictures; moving by itself {(m > 0.3).mean() * 100:.1f}% of the cells, there {m[m > 0.3].mean():.1f}, one in 200 over {np.percentile(m, 99.5):.1f}, most {m.max():.0f}")
    for n in names:
        s0, _ = through(n, b"".join(frame(p, z, None, 0, 0) for p, z in zip(P, Zs)), "plain"); print(f"{n}: {s0 / len(ks) / 1024:.1f} KB a picture without")
        for kt in kinds:
            kind, top = kt.split(":"); top = float(top); s1, R = through(n, b"".join(frame(p, z, v, kind, top) for p, z, v in zip(P, Zs, O)), "field"); E = []
            for i in range(0, len(ks), 2):
                r = np.dstack([KIND[kind][1]((join(R[i][c][540:], 34, 2, 135) - 512) / 448, top) for c in (1, 2)]); d = np.hypot(*np.moveaxis(r - O[i], -1, 0)); mv = m[i] > 0.3
                E.append((d.mean(), np.median(d), np.percentile(d, 90), np.percentile(d, 99), d[~mv].mean() if (~mv).any() else 0, np.percentile(d[~mv], 99) if (~mv).any() else 0))
            print(f"   {kt}: {(s1 - s0) / len(ks) / 1024:+.2f} KB;  off by (mean, half, 90%, 99%) {np.mean(E, 0)[:4].round(2)}, where all stands {np.mean(E, 0)[4:].round(3)}", flush=True)
