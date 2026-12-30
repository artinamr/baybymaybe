"""Pieces of pictures side by side.   crop.py out cols width x0,y0,x1,y1 file ..."""
import sys
from PIL import Image, ImageDraw
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
b = [float(x) for x in sys.argv[4].split(",")]
ims = []
for p in sys.argv[5:]:
    im = Image.open(p).convert("RGB"); W, H = im.size
    im = im.crop((int(b[0] * W), int(b[1] * H), int(b[2] * W), int(b[3] * H)))
    im = im.resize((w, round(im.size[1] * w / im.size[0])), Image.LANCZOS)
    ImageDraw.Draw(im).text((6, 4), p.replace("\\", "/").split("/")[-1][:-4], fill=(255, 120, 0)); ims.append(im)
h = ims[0].size[1]
o = Image.new("RGB", (cols * w, (len(ims) + cols - 1) // cols * h))
for i, a in enumerate(ims): o.paste(a, (i % cols * w, i // cols * h))
o.save("C:/Nerodyn/story-film/out/day/" + out, quality=92); print(o.size)
