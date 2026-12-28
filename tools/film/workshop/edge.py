import sys
from PIL import Image
for p in sys.argv[1:]:
    im = Image.open(p).convert("RGB")
    w, h = im.size
    print(p, im.size, [im.getpixel((x, h // 2)) for x in range(w - 20, w, 2)])
