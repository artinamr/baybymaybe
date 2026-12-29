"""flash4.py <folder> : what a long exposure while it races would do to the flashes (tau in seconds; in display light), and what it looks like."""
import os, re, sys
import numpy as np
from PIL import Image
sys.argv, d = [sys.argv[0]], sys.argv[1]
exec(open("C:/Nerodyn/story-film/player/m2/flash3.py", encoding="utf-8").read().split("for d in sys.argv")[0])
fs = sorted((float(re.match(r"\d+_(-?[\d.]+)s", f).group(1)), f) for f in os.listdir(d))
pics = np.stack([np.asarray(Image.open(f"{d}/{f}").convert("RGB").resize((240, 144), Image.BOX), np.float32) for _, f in fs])
t = np.array([a for a, _ in fs])
kinds = [f.rsplit("_", 1)[1] for _, f in fs]
rows = []
for tau in (0, 0.06, 0.1, 0.14, 0.18, 0.24):
    out = pics.copy()
    for i in range(1, len(out)):
        dt = max(1e-3, t[i] - t[i - 1])
        keep = np.exp(-dt / tau) if tau and kinds[i].startswith("poster") else 0
        out[i] = pics[i] * (1 - keep) + out[i - 1] * keep
    lum = (lin[out.astype(np.uint8)] * [0.2126, 0.7152, 0.0722]).sum(axis=3)
    L = lum.reshape(len(out), H, 8, W, 8).mean(axis=(2, 4))
    at = np.arange(t[0], t[-1], 1 / 60); k = np.searchsorted(t, at, side="right") - 1
    L = L[k]; n = within(turns(L)) / 2; one = within(turns(boxes(L))) / 2
    best = max([0] + [c for c in np.arange(0.5, 12, 0.5) if boxes(n >= c).max() > 0.25])
    print(f"tau {tau:.2f}: as one {one.max():.1f}, each point {best:.1f}")
    a, b = np.searchsorted(t, 0.35), np.searchsorted(t, 2.2)
    rows.append(np.concatenate(list(out[np.linspace(a, b, 9).astype(int)]), axis=1))
Image.fromarray(np.concatenate(rows).clip(0, 255).astype(np.uint8)).save(d.rstrip("/") + "-tau.jpg", quality=88)
