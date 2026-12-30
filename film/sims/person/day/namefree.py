"""How much of the name on Aroha's card is hidden by the person (percent, letter by letter), as the film's lens sees it.   namefree.py t t t"""
from inside_day import *
from PIL import Image
im = np.asarray(Image.open("C:/Nerodyn/wt/farm-day/film/tex/new/aroha-done.png").convert("RGBA"), float)
a = im[..., 3] if im[..., 3].min() < 250 else 255 - im[..., :3].mean(2)
H_, W_ = a.shape
top = a[: int(H_ * 0.42)] > 60
rows = np.where(top.any(1))[0]; cols = np.where(top.any(0))[0]
if __name__ == "__main__": print("picture", W_, "x", H_, " the name: rows", rows.min(), rows.max(), "columns", cols.min(), cols.max())
gaps = np.where(~top[:, cols.min():cols.max() + 1].any(0))[0] + cols.min()
ys, xs = np.where(top)
CW, CH = 0.72, 0.50
# (the print fills the card's face: across x -7.28 to -6.56, down from its upper edge)
def pts(t):
    up = D._rise(float(t)); z = 1.9875 + up - 0.004 * np.exp(-(((t - 118.0) / 0.10) ** 2))
    k = np.arange(0, len(xs), 7)
    return np.stack([-7.28 + CW * (xs[k] + 0.5) / W_, np.full(len(k), -0.0085), z - CH * (ys[k] + 0.5) / H_], 1), xs[k]
import byday as D
def hidden(t, pose=None):
    c = np.asarray(cam_of(float(t)), float); X = P.shapes(pose or P.act(float(t)), fo); X = np.concatenate([X[k] for k in names])
    q = vw.Cam(c[:3], c[3:6], c[6], (1920, 1080)); _, iz, tid, _, _ = vw.cast(q, X, T); iz = iz.reshape(1080, 1920)
    p, x = pts(t); s = q.px(p); i, j = np.clip(s[:, 1].astype(int), 0, 1079), np.clip(s[:, 0].astype(int), 0, 1919)
    return iz[i, j] > s[:, 2] * 1.0005, x, s
if __name__ == "__main__":
    for t in sys.argv[1:]:
        h, x, s = hidden(float(t))
        e = np.linspace(xs.min(), xs.max() + 1, 11)
        print("%7.2f  hidden %3.0f %% of the name; tenths from its left: %s   name on the picture x %d to %d, y %d to %d" % (float(t), 100 * h.mean(), " ".join("%3.0f" % (100 * h[(x >= a_) & (x < b_)].mean()) if ((x >= a_) & (x < b_)).any() else "  -" for a_, b_ in zip(e[:-1], e[1:])), s[:, 0].min(), s[:, 0].max(), s[:, 1].min(), s[:, 1].max()))
