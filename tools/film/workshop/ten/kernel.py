"""kernel.py <plate> <seconds>: the encoder's way of making a picture smaller, beside the studio's own (comp.smaller): are they one and the same?"""
import sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import encode as E
import numpy as np
from pathlib import Path
dev = E.Develop("C:/Nerodyn/wt/farm/tools/develop.py", 1)
sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
import comp
f, t = sys.argv[1], float(sys.argv[2])
src = E.Plates([Path(f)], [t], 60, dev)
print("the plate", src.size, "neighbours", dev.reach, dev.how, "in rows", dev.apart)
a = time.time(); mine = np.clip(E.numbers(src, (1920, 1080)), 0, 1); b = time.time()
pic = dev.picture(f, t); c = time.time(); his = np.clip(comp.smaller(pic, 1920), 0, 1); d = time.time()
e = np.abs(mine - his) * 255
print(f"mine {b - a:.2f} s with developing, his {d - c:.2f} s and developing {c - b:.2f}; of 255: mean {e.mean():.3f}, 99.9% under {np.quantile(e, 0.999):.3f}, most {e.max():.2f}")
old = E.resized
E.resized = lambda was, to: f"zscale=w={to[0]}:h={to[1]}:filter=spline36"
other = np.clip(E.numbers(src, (1920, 1080)), 0, 1); E.resized = old
e = np.abs(other - his) * 255
print(f"splines, as before, against his: mean {e.mean():.3f}, 99.9% under {np.quantile(e, 0.999):.3f}, most {e.max():.2f}")
