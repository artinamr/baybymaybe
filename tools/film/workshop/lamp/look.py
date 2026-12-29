"""look.py <number> : what the surfaces hold, and what my file holds"""
import sys, glob, json
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/farm/film"); sys.path.insert(0, "C:/Nerodyn/wt/farm/tools")
import numpy as np
from PIL import Image
import pack
n = int(sys.argv[1])
a = pack.unpack(f"C:/Nerodyn/story-film/surfaces/rests/{n:05d}.g.jxl")
print(a.shape, a.dtype, float(a.min()), float(a.max()), [round(float(a[k*810:(k+1)*810].mean()), 4) for k in range(4)])
b = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8) if a.dtype.kind == "f" else (a >> 8).astype(np.uint8)
Image.fromarray(np.concatenate([np.concatenate([b[0:810], b[810:1620]], 1), np.concatenate([b[1620:2430], b[2430:3240]], 1)], 0)).resize((1920, 1080)).save(f"C:/Nerodyn/story-film/player/lamp/surf-{n:05d}.jpg", quality=88)
