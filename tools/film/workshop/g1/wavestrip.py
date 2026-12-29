"""wavestrip.py <folder> <out> <from s> <to s> <step> <x0 y0 x1 y1> [scale]: a strip of the picture, one below the other, to see something travel."""
import sys
from PIL import Image, ImageDraw, ImageFont
D, out, a, z, st = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:6])
b = list(map(float, sys.argv[6:10])); k = float(sys.argv[10]) if len(sys.argv) > 10 else 3
ims = []
t = a
while t <= z + 1e-6:
    im = Image.open(f"{D}/{round(t * 30):05d}.jpg").convert("RGB"); w, h = im.size
    c = im.crop((int(b[0] * w), int(b[1] * h), int(b[2] * w), int(b[3] * h)))
    ims.append((t, c.resize((int(c.width * k), int(c.height * k)), Image.LANCZOS))); t += st
W, H = ims[0][1].size
s = Image.new("RGB", (W + 90, len(ims) * (H + 2)), (190, 0, 120)); d = ImageDraw.Draw(s); f = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 18)
for i, (t, c) in enumerate(ims):
    s.paste(c, (90, i * (H + 2))); d.text((6, i * (H + 2) + H // 2 - 9), f"{t:.2f}", fill=(255, 255, 255), font=f)
s.save(out, quality=90); print(s.size)
