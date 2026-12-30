import json, sys
from PIL import Image
for line in sys.stdin:
    line = line.strip()
    if not line.startswith("["): print(line); continue
    name, left, top, right, radius, w, h, paper, y = json.loads(line)
    im = Image.open(f"C:/Nerodyn/story-film/player/shots/corners/{name}.png").convert("RGB")
    k = im.width / w
    at = lambda x, y: im.getpixel((min(im.width - 1, max(0, round(x * k))), min(im.height - 1, max(0, round(y * k)))))
    print(f"{name:13} {w}x{h}, page at {y:.0f}, corner {radius}: behind it left {at(left + 2, top + 2)}, right {at(right - 3, top + 2)}; above the sheet {at(w / 2, top - 6)}; in it {at(w / 2, top + 30)}; player.paper {paper}")
