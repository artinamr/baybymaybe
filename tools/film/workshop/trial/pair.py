"""pair.py <coded picture> ... : is each picture of the plates' cells where it belongs? Held against the plate of its own moment and those beside it (light, and depth)."""
import json, os, struct, subprocess, sys
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film"); sys.path.insert(0, "C:/Nerodyn/story-film/player/harness")
argv = sys.argv; ks = [int(k) for k in argv[1:]]
sys.argv = ["streams.py", "C:/Nerodyn/story-film/player/p1/site/story"]
import encode as E, streams as S
from PIL import Image
P = "C:/Nerodyn/story-film/player/p1/plates/"
dev = E.Develop("C:/Nerodyn/wt/farm/tools/develop.py", 2); lead = S.doc["lead"]
box = lambda a, k: a[: a.shape[0] // k * k, : a.shape[1] // k * k].reshape(a.shape[0] // k, k, a.shape[1] // k, k, -1).mean((1, 3))
def plate(k):
    f = k - lead
    name = f"{f:05d}" if f >= 0 else f"n{round(-f / 60 * 1000):05d}"
    from pathlib import Path
    a = dev.picture(Path(P + name + ".jxl"), f / 60); a = np.asarray(a, np.float32)
    if a.dtype == np.uint16 or a.max() > 2: a = a / 65535
    return a * 255, np.asarray(Image.open(P + name + ".z.png").convert("L"), np.float32)
for k in ks:
    near = {i: plate(k + i) for i in (-2, -1, 0, 1, 2)}
    for st in S.doc["streams"]:
        rgb, z = S.decode(st, k); s = 1080 // rgb.shape[0]
        e = {}
        for i, (a, d) in near.items():
            a = a if rgb.shape[0] == 1080 else np.asarray(Image.fromarray(np.uint8(np.clip(a, 0, 255))).resize((rgb.shape[1], rgb.shape[0]), Image.LANCZOS), np.float32)
            d = d if z.shape[0] == 270 else np.asarray(Image.fromarray(np.uint8(d)).resize((z.shape[1], z.shape[0]), Image.BOX), np.float32)
            e[i] = float(np.abs(a - rgb).mean()), float(np.abs(d - z).mean())
        best = min(e, key=lambda i: e[i][0]); bz = min(e, key=lambda i: e[i][1])
        print(f"{k:5d} {st['name']:9s} picture {best:+d}, depth {bz:+d}   " + " ".join(f"{e[i][0]:.3f}/{e[i][1]:.3f}" for i in e), flush=True)
