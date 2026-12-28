"""Pictures of one folder side by side: strip_jpg.py DIR out.png across scale x0,y0,x1,y1(0..1) f0 f1 every"""
import sys, os
from PIL import Image, ImageDraw
d, out, across, k, box, a, b, e = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), [float(v) for v in sys.argv[5].split(",")], int(sys.argv[6]), int(sys.argv[7]), int(sys.argv[8])
I = []
for f in range(a, b + 1, e):
    p = f"{d}/{f:05d}.jpg"
    if not os.path.exists(p):
        continue
    im = Image.open(p).convert("RGB")
    w, h = im.size
    im = im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
    im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
    ImageDraw.Draw(im).text((5, 4), "%.3f" % (f / 30), fill=(255, 220, 140))
    I.append(im)
w, h = I[0].size
S = Image.new("RGB", (w * min(across, len(I)), h * ((len(I) + across - 1) // across)))
for i, im in enumerate(I):
    S.paste(im, (w * (i % across), h * (i // across)))
S.save(out)
print(out, len(I), S.size)
