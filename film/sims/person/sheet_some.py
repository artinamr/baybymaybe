"""Some pictures of a motion folder side by side, large: sheet_some.py DIR out.png height frame [frame ...] (30 a second)"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont
d, out, h = sys.argv[1], sys.argv[2], int(sys.argv[3])
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 20)
ims = []
for f in sys.argv[4:]:
    p = os.path.join(d, f"{int(f):05d}.png")
    im = Image.open(p).convert("RGB")
    im = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
    ImageDraw.Draw(im).text((8, 5), f"{int(f) / 30:.2f}", fill=(20, 20, 20), font=font)
    ims.append(im)
w = sum(i.width for i in ims) + 4 * (len(ims) - 1)
s = Image.new("RGB", (w, h), (90, 90, 90))
x = 0
for i in ims:
    s.paste(i, (x, 0))
    x += i.width + 4
s.save(out)
print(out, s.size)
