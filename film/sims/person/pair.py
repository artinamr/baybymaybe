"""Before and after, side by side, with their names: pair.py out.png scale x0,y0,x1,y1(0..1) before.png after.png [name before] [name after]"""
import sys
from PIL import Image, ImageDraw, ImageFont
out, k, box = sys.argv[1], float(sys.argv[2]), [float(v) for v in sys.argv[3].split(",")]
names = sys.argv[6:8] if len(sys.argv) > 7 else ["before", "after"]
ims = []
for f in sys.argv[4:6]:
    im = Image.open(f).convert("RGB")
    w, h = im.size
    im = im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
    ims.append(im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS))
W, H = ims[0].size
s = Image.new("RGB", (2 * W + 12, H + 44), (24, 24, 26))
q = ImageDraw.Draw(s)
ft = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 24)
for i, im in enumerate(ims):
    s.paste(im, (i * (W + 12), 44))
    q.text((i * (W + 12) + 10, 6), names[i], fill=(240, 240, 240), font=ft)
s.save(out)
print(out, s.size)
