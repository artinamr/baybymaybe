"""look2.py <out.jpg> <cols> <width> <seconds...>: pictures of the real film's moving pass, with their second written in."""
import sys
from PIL import Image, ImageDraw
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
ts = [float(x) for x in sys.argv[4:]]
h = w * 9 // 16
rows = -(-len(ts) // cols)
sheet = Image.new("RGB", (cols * w, rows * h))
for i, t in enumerate(ts):
    im = Image.open(f"C:/Nerodyn/story-film/m1/c/{min(4797, round(t * 30)):05d}.jpg").convert("RGB").resize((w, h), Image.LANCZOS)
    d = ImageDraw.Draw(im); d.rectangle((0, h - 14, 52, h), fill=(0, 0, 0)); d.text((3, h - 13), f"{t:.1f} s", fill=(255, 255, 255))
    sheet.paste(im, (i % cols * w, i // cols * h))
sheet.save(out, quality=88)
