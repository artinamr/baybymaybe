"""sheet.py <out.jpg> <columns> <width> <seconds | P..> ...: the preview itself at those moments, with the seconds written on"""
import sys, subprocess
from PIL import Image, ImageDraw, ImageFont
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
ts = [float(a) for a in sys.argv[4:]]
h = w * 9 // 16
rows = -(-len(ts) // cols)
sheet = Image.new("RGB", (cols * (w + 6), rows * (h + 6)), (190, 0, 120))
d = ImageDraw.Draw(sheet)
font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 18)
for i, t in enumerate(ts):
    n = round(t * 15)
    f = f"C:/Nerodyn/story-film/player/m2/c/{n:05d}.jpg" if t >= 0 else f"C:/Nerodyn/story-film/player/m2/way/n{round(max(1, round(-t * 15)) / 15 * 1000):05d}.jpg"
    im = Image.open(f).resize((w, h), Image.LANCZOS)
    x, y = (i % cols) * (w + 6), (i // cols) * (h + 6)
    sheet.paste(im, (x, y))
    d.text((x + 6, y + h - 24), f"{t:.2f}", fill=(255, 220, 0), font=font, stroke_width=2, stroke_fill=(0, 0, 0))
sheet.save(out, quality=88)
print(sheet.size)
