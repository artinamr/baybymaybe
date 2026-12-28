"""leave.py <out> <seconds...>: the rough film at those seconds, four in a row, the second written on each; the words' corner marked"""
import sys
from PIL import Image, ImageDraw, ImageFont
out, *ss = sys.argv[1:]
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 22)
w, h, cols = 460, 259, 4
rows = (len(ss) + cols - 1) // cols
o = Image.new("RGB", (cols * (w + 8), rows * (h + 8)), (120, 0, 80))
for i, s in enumerate(ss):
    im = Image.open(f"C:/Nerodyn/story-film/m1/c/{round(float(s) * 30):05d}.jpg").convert("RGB").resize((w, h), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.rectangle([w * 0.035, h * 0.12, w * 0.48, h * 0.5], outline=(255, 120, 60))
    d.text((w - 70, h - 32), s, fill=(255, 210, 120), font=font)
    o.paste(im, ((i % cols) * (w + 8), (i // cols) * (h + 8)))
o.save(out, quality=90); print(o.size)
