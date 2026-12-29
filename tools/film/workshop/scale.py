"""scale.py <out> <cols> <t,t,t...>: pictures of the preview p3 with a scale across (twentieths; green: quarters)"""
import sys, os
from PIL import Image, ImageDraw
F = "C:/Nerodyn/story-film/farm/p3"
out, cols, ts = sys.argv[1], int(sys.argv[2]), [float(t) for t in sys.argv[3].split(",")]
W = 640
tiles = []
for t in ts:
    i = round(t * 30)
    p = f"{F}/{i:05d}.jpg" if i >= 0 else f"{F}/-{-i:04d}.jpg"
    im = Image.open(p).convert("RGB").resize((W, 360))
    d = ImageDraw.Draw(im)
    d.text((6, 6), f"{t}", fill=(255, 0, 200))
    for k in range(1, 20):
        d.line([(k * W / 20, 340), (k * W / 20, 360)], fill=(255, 0, 200) if k % 5 else (0, 255, 0), width=1)
    tiles.append(im)
o = Image.new("RGB", (cols * W, (len(tiles) + cols - 1) // cols * 360))
for i, im in enumerate(tiles):
    o.paste(im, (i % cols * W, i // cols * 360))
o.save(out, quality=88)
print(o.size)
