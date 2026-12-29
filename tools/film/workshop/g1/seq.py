"""seq.py <out.jpg> <columns> <width> <folder> <names or a-b[/step]> ...: pictures of a numbered folder side by side, their seconds written on (30 a second)."""
import sys, os
from PIL import Image, ImageDraw, ImageFont
out, cols, w, D = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
ns = []
for a in sys.argv[5:]:
    if "-" in a:
        r, _, s = a.partition("/")
        x, y = r.split("-")
        ns += list(range(int(x), int(y) + 1, int(s or 1)))
    else: ns.append(int(a))
h = w * 9 // 16
rows = -(-len(ns) // cols)
sheet = Image.new("RGB", (cols * (w + 4), rows * (h + 4)), (190, 0, 120))
d = ImageDraw.Draw(sheet)
font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", max(12, w // 24))
for i, n in enumerate(ns):
    f = f"{D}/{n:05d}.jpg"
    x, y = (i % cols) * (w + 4), (i // cols) * (h + 4)
    if not os.path.exists(f): continue
    sheet.paste(Image.open(f).convert("RGB").resize((w, h), Image.LANCZOS), (x, y))
    d.text((x + 5, y + h - w // 18), f"{n} {n / 30:.2f}", fill=(255, 220, 0), font=font, stroke_width=2, stroke_fill=(0, 0, 0))
sheet.save(out, quality=90)
print(sheet.size)
