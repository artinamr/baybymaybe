"""One part of several pictures, enlarged, side by side: crop_big.py out.png scale across x0,y0,x1,y1(0..1) file file ..."""
import sys, os
from PIL import Image, ImageDraw
out, k, across, box = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), [float(v) for v in sys.argv[4].split(",")]
I = []
for f in sys.argv[5:]:
    im = Image.open(f).convert("RGB")
    w, h = im.size
    im = im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
    im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
    ImageDraw.Draw(im).text((5, 4), os.path.basename(f)[:-4], fill=(255, 220, 140))
    I.append(im)
w, h = I[0].size
S = Image.new("RGB", (w * min(across, len(I)), h * ((len(I) + across - 1) // across)))
for i, im in enumerate(I):
    S.paste(im, (w * (i % across), h * (i // across)))
S.save(out)
print(out, S.size)
