"""make.py: plates of the final film's own size and kind that say which they are, by one grey of the whole picture and the same number in the depth: does the encoder keep them together?
The film's first cell (96), and the three on either side of it that have a say in its light."""
import os, re, sys
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/tools/pylib"); sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
import cv2, numpy as np, pack
out = "C:/Nerodyn/story-film/player/p2/plates/"
os.makedirs(out, exist_ok=True)
for f in os.listdir(out): os.remove(out + f)
names = [f"{i:05d}" for i in range(99)] + ["n00017", "n00033", "n00050"]
for name in names:
    i = int(name.lstrip("n"))
    k = (i * 37) % 96 if name[0] != "n" else 50  # (in no order that a neighbour could pass for)
    assert pack.pack(np.full((1620, 2880, 3), 14000 + k * 380, np.uint16), out + name + ".jxl")
    cv2.imwrite(f"{out}{name}.z.png", np.full((270, 480), 20 + 2 * k, np.uint8))
print(len(names), "plates")
