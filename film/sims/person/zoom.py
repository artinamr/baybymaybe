"""zoom.py in out x0,y0,x1,y1(pixels) scale"""
import sys
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB")
b = [int(v) for v in sys.argv[3].split(",")]
k = float(sys.argv[4])
c = im.crop(b)
c.resize((int(c.width * k), int(c.height * k)), Image.LANCZOS).save(sys.argv[2])
print(im.size, c.size)
