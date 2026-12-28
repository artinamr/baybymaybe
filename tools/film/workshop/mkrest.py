"""Stand-in stills: the film's own pictures (800 wide), made larger, with a small mark in the corner that says which it is.
   mkrest.py <the encoder's --rests table> <out folder>"""
import re, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
rows = re.findall(r"^\s+(\d+\.\d\d)\s+(\d+)\s+(\d+)", open(sys.argv[1], encoding="utf-8").read(), re.M)
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 30)
for P, ms, k in rows:
    im = Image.open(f"C:/Nerodyn/story-film/m1/c/{int(k):05d}.jpg").convert("RGB").resize((2880, 1620), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    x, y = 2880 - 520, 1620 - 110
    d.rectangle([x, y, x + 440, y + 52], outline=(255, 190, 110), width=2)
    d.text((x + 16, y + 5), f"still of P {P} at {ms} ms", fill=(255, 210, 150), font=font)
    im.save(out / f"{ms}.png", compress_level=1)
print(len(rows), "stills in", out)
