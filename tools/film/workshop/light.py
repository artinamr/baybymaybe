"""light.py: how light the film is where the bar, the count, the buttons and the last words stand (1440x810), second by second: with ink, with paper."""
import numpy as np
from PIL import Image
lin = lambda v: np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
def lum(im): 
    a = lin(np.asarray(im, float) / 255)
    return a @ np.array([0.2126, 0.7152, 0.0722])
INK, PAPER = lum([10, 11, 16]), lum([246, 245, 242])
con = lambda a, b: (np.maximum(a, b) + 0.05) / (np.minimum(a, b) + 0.05)
# boxes in parts of the picture (x0, y0, x1, y1)
BOX = {"bar left": (0.03, 0.02, 0.25, 0.075), "bar right": (0.7, 0.02, 0.97, 0.075), "count": (0.75, 0.1, 0.97, 0.2), "foot": (0.03, 0.9, 0.97, 0.97)}
def at(t):
    L = lum(Image.open(f"C:/Nerodyn/story-film/m1/c/{min(4797, round(t * 30)):05d}.jpg").convert("RGB"))
    h, w = L.shape
    out = []
    for n, (x0, y0, x1, y1) in BOX.items():
        p = L[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)].ravel()
        # the worst twentieth, for each
        out.append(f"{np.quantile(con(INK, p), 0.05):4.1f}/{np.quantile(con(PAPER, p), 0.05):4.1f}")
    return out
print("seconds  " + "  ".join(f"{n:>9}" for n in BOX) + "     (ink/paper, to 1)")
for t in [*range(88, 160, 2), 157, 159, 159.9]:
    print(f"{t:7.1f}  " + "  ".join(f"{x:>9}" for x in at(t)))
print()
P_of = lambda t: np.interp(t, [143, 156, 160], [25.8, 28.0, 29.6])
for t in np.arange(150.5, 159.95, 0.5):
    L = lum(Image.open(f"C:/Nerodyn/story-film/m1/c/{min(4797, round(t * 30)):05d}.jpg").convert("RGB")); h, w = L.shape
    top, foot = L[: int(0.09 * h)], L[int(0.9 * h):]
    srgb = lambda v: int(round(255 * (1.055 * v ** (1 / 2.4) - 0.055)))
    print(f"t {t:5.1f}  P {P_of(t):5.2f}  top: median {srgb(np.median(top)):3d}  foot: median {srgb(np.median(foot)):3d}   (the two are even at 118)")
