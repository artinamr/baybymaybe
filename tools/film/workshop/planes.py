"""The light and colour on the card against the picture they were made from."""
import json, sys
import numpy as np
from PIL import Image
S = "C:/Nerodyn/story-film/player/shots/"
LEAD = 192
K = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0     # the lift
for i, r in enumerate(json.load(open(S + "planes.json"))):
    src = np.asarray(Image.open(f"C:/Nerodyn/story-film/m1/c/{r['shown'] - LEAD:05d}.jpg").convert("RGB"), np.float64) / 255
    print(f"P {r['P']} frame {r['shown'] - LEAD} ({r['codec']}, hardware {r['hard']})")
    lifted = src * (1 + K * (1 - src) ** 3)
    for k in ("film", "still"):
        a = lifted
        w, h = r[k]["y"]; y = np.fromfile(f"{S}plane-{i}-{k}-y.raw", np.uint8).reshape(h, w).astype(float)
        cw, ch = r[k]["c"]; c = np.fromfile(f"{S}plane-{i}-{k}-c.raw", np.uint8).reshape(ch, cw, 2).astype(float)
        Y = (a @ [0.2126, 0.7152, 0.0722])
        Cb, Cr = (a[..., 2] - Y) / 1.8556 * 255 + 128, (a[..., 0] - Y) / 1.5748 * 255 + 128
        Y = Y * 255
        N = 20
        cells = lambda q: np.asarray(Image.fromarray(q.astype(np.float32)).resize((80, 45), Image.BOX))[: , :73]   # (left of the mark)
        for name, got, want in (("light", y, Y), ("Cb", c[..., 0], Cb), ("Cr", c[..., 1], Cr)):
            d = cells(got) - cells(want)
            print(f"   {k:5s} {name:5s} off by {d.mean():+.3f} (median {np.median(d):+.3f}, nine tenths within {np.quantile(np.abs(d), .9):.2f}) of 255")
