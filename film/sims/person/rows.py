"""Rows of two kinks pictures one over the other: rows.py a.png b.png out.png row [row ...]  (rows counted from 0: head, spine5, pelvis, hand_r, hand_l, f33_r, f33_l, fore1_r, fore1_l, foot_r, foot_l)"""
import sys
from PIL import Image
O = "C:/Nerodyn/story-film/out/person/motion/"
a, b = Image.open(O + sys.argv[1]), Image.open(O + sys.argv[2])
h, w = a.size[1] // 11, a.size[0]
rows = [int(v) for v in sys.argv[4:]]
im = Image.new("RGB", (w, (2 * h + 6) * len(rows)))
for i, r in enumerate(rows):
    for j, p in enumerate((a, b)):
        im.paste(p.crop((0, r * h, w, (r + 1) * h)), (0, i * (2 * h + 6) + j * h))
im.save(O + sys.argv[3])
print(im.size)
