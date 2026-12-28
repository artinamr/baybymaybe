"""Pictures side by side, as large as they are: sheet_of.py out across [x0,y0,x1,y1] file ..."""
import sys
from PIL import Image, ImageDraw, ImageFont
out, across, a = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
box = None
if a[0].count(",") == 3:
    box = tuple(int(v) for v in a.pop(0).split(","))
I = [Image.open(f).convert("RGB") for f in a]
I = [i.crop(box) if box else i for i in I]
w, h = max(i.width for i in I), max(i.height for i in I)
s = Image.new("RGB", (across * (w + 4) - 4, -(-len(I) // across) * (h + 4) - 4), (90, 90, 90))
q = ImageDraw.Draw(s)
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 15)
for k, (i, f) in enumerate(zip(I, a)):
    x, y = (k % across) * (w + 4), (k // across) * (h + 4)
    s.paste(i, (x, y))
    q.text((x + 6, y + 3), f.replace("\\", "/").split("/")[-1].rsplit(".", 1)[0], fill=(255, 255, 255), font=font)
s.save(out)
print(out, s.size)
