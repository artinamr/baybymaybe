"""Does the strip reach the encoder just as it was made, in every size and depth of colour? And is the picture the one it was?"""
import sys, json
sys.dont_write_bytecode = True
sys.path.insert(0, r"C:\Nerodyn\wt\story\tools\film")
import numpy as np
import encode as E
from pathlib import Path
F = Path("C:/Nerodyn/story-film/final")
names = ["01020", "01021", "01022"]
pics = E.Source.listing([Path(f"C:/Nerodyn/story-film/farm/y2/{n}.jpg") for n in ("043800", "043808", "043817")], 60)
dep = E.Source.listing([F / f"plates/{n}.z.png" for n in names], 60)
mov = E.Source.listing([F / f"moves/{n}.m.png" for n in names], 60)
E.CORES = 4
for shape in E.SHAPES:
    for bits in (8, 10):
        rows = [r[0] for r in E.strips(dep, mov, 0, 3, [(shape, bits)])]
        chain = E.picture_chain("", pics.size, pics.full, 1.0, shape.size, bits=bits)
        fine, out, why = E.ffmpeg([*pics.args(0, 3), *E.under(shape, bits, 60), "-filter_complex", f"[0:v]{chain}[p];{E.UNDER};[p][s]vstack=2:shortest=1[out]", "-map", "[out]", "-frames:v", 3, "-f", "rawvideo", "-"], iter(rows))
        w, h = shape.coded; ph = shape.size[1]
        a = np.frombuffer(out, np.uint8 if bits == 8 else "<u2").reshape(3, -1)
        fine2, pure, _ = E.ffmpeg([*pics.args(0, 3), "-vf", chain, "-frames:v", 3, "-f", "rawvideo", "-"])
        b = np.frombuffer(pure, a.dtype).reshape(3, -1)
        same = same_p = True
        for k in range(3):
            y, u, v = a[k][:w * h].reshape(h, w), a[k][w * h:w * h * 5 // 4].reshape(h // 2, w // 2), a[k][w * h * 5 // 4:].reshape(h // 2, w // 2)
            low = np.concatenate([y[ph:].ravel(), u[ph // 2:].ravel(), v[ph // 2:].ravel()])
            same &= np.array_equal(low, np.frombuffer(rows[k], a.dtype))
            top = np.concatenate([y[:ph].ravel(), u[:ph // 2].ravel(), v[:ph // 2].ravel()])
            same_p &= np.array_equal(top, b[k])
        print(shape.tag or "-1080", bits, "bits:", "the strip is as it was" if same else "THE STRIP IS CHANGED", ";", "the picture too" if same_p else "THE PICTURE IS CHANGED", why[:200])
