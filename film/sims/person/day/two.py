"""Two sheets of a trial: moments, and hands large.   two.py folder"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
D = "C:/Nerodyn/story-film/farm/" + sys.argv[1] + "/"
F = ImageFont.truetype("arial.ttf", 15)
def cell(t, box, w, h):
    im = Image.open(D + t + ".jpg").convert("RGB")
    W, H = im.size
    im = im.crop((int(box[0] * W), int(box[1] * H), int(box[2] * W), int(box[3] * H))).resize((w, h), Image.LANCZOS)
    ImageDraw.Draw(im).text((5, 3), t, fill=(255, 120, 0), font=F, stroke_width=2, stroke_fill=(0, 0, 0))
    return im
def sheet(cells, cols, w, h, out):
    im = Image.new("RGB", (cols * w, -(-len(cells) // cols) * h))
    for i, (t, box) in enumerate(cells):
        im.paste(cell(t, box, w, h), (i % cols * w, i // cols * h))
    im.save(out, quality=90)
    print(out, im.size)
full = (0, 0, 1, 1)
if __name__ == "__main__":
    T = "116400 116600 116800 117000 117200 117400 122600 122800 123000 123200 123400 123800 118300 118800 121933 125617 129783 145400 146600 147200 148200 150000 151450 154583".split()
    sheet([(t, full) for t in T], 6, 426, 240, "C:/Nerodyn/story-film/out/day/" + sys.argv[1] + "-a.jpg")
