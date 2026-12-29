"""Sheets of the finished small pictures (final/look), numbered: python tools/look.py <out prefix> <from> <to> <every> [cols] [rows] [width]"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

D = "C:/Nerodyn/story-film/final/look/"
out, a, b, k = sys.argv[1], *map(int, sys.argv[2:5])
c, r, w = [int(x) for x in sys.argv[5:8]] + [4, 6, 480][len(sys.argv) - 5 if len(sys.argv) > 5 else 0:]
h = w * 9 // 16
f = ImageFont.truetype("arial.ttf", max(12, w // 26))
ns = [n for n in range(a, b, k) if os.path.exists(D + f"{n:05d}.jpg")]
for s in range(0, len(ns), c * r):
    im = Image.new("RGB", (c * w, r * h))
    for i, n in enumerate(ns[s:s + c * r]):
        p = Image.open(D + f"{n:05d}.jpg").convert("RGB").resize((w, h), Image.LANCZOS)
        ImageDraw.Draw(p).text((6, 4), f"{n / 60:.1f}", font=f, fill=(255, 60, 200), stroke_width=2, stroke_fill=(0, 0, 0))
        im.paste(p, ((i % c) * w, (i // c) * h))
    q = f"{out}{s // (c * r):02d}.jpg"
    im.save(q, quality=90)
    print(q, f"{ns[s] / 60:.1f} to {ns[min(len(ns), s + c * r) - 1] / 60:.1f}")
