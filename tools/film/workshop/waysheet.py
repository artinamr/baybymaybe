from pathlib import Path
from PIL import Image, ImageDraw
W = Path("C:/Nerodyn/story-film/door-test/way")
fs = sorted(W.glob("n*.jpg"), reverse=True) + [W / "000000.jpg"]
pick = [fs[i] for i in range(0, 97, 6)][:16] + [fs[-1]]
pick = pick[:15] + [fs[93], fs[96]] + [Path("C:/Nerodyn/story-film/m1/c/00000.jpg")]
s = Image.new("RGB", (6 * 320, 3 * 180))
for i, f in enumerate(pick[:18]):
    im = Image.open(f).convert("RGB").resize((320, 180), Image.LANCZOS)
    ImageDraw.Draw(im).text((5, 3), f"{f.parent.name}/{f.stem}", fill=(255, 220, 150))
    s.paste(im, (i % 6 * 320, i // 6 * 180))
s.save("C:/Nerodyn/story-film/player/shots/way.jpg", quality=90)
