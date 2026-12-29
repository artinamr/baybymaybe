"""plate.py <picture> ...: real plates of the film, developed as the encoder does it, into final/pics/<picture>.png (8 bits, 2880 x 1620)"""
import sys, os
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/tools/pylib")
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import numpy as np
from PIL import Image
import encode
dev = encode.Develop("C:/Nerodyn/wt/farm/tools/develop.py", 1)
D = "C:/Nerodyn/story-film/final/plates"
O = "C:/Nerodyn/story-film/player/final/pics"
for a in sys.argv[1:]:
    k = int(a)
    p = dev.picture(f"{D}/{k:05d}.jxl", k / 60)
    Image.fromarray((p * 255 + 0.5).astype(np.uint8)).save(f"{O}/{k:05d}.png", compress_level=1)
    print(k, p.shape, round(float(p.mean()), 4))
