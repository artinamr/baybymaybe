from pathlib import Path
from PIL import Image
for p in sorted(Path("C:/Nerodyn/story-film/out").rglob("*.png"), key=lambda p: -p.stat().st_mtime)[:60]:
    try:
        im = Image.open(p); print(im.size, im.mode, p.relative_to("C:/Nerodyn/story-film/out").as_posix())
    except Exception as e:
        print("?", p.name, e)
