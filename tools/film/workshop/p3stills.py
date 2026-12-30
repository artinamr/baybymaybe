"""The rests whose real pictures are at home, by the names encode.py --rest wants (milliseconds): hard links in p3/stills."""
import os
from pathlib import Path
R = [0, 504, 721, 850, 1117, 1307, 1518, 1849, 2055, 2364, 2540, 2844, 3060, 3252, 3375, 3753, 4031, 4410, 4704, 4884, 5139, 5580, 5871, 6030, 6217, 6649, 6973, 7316, 7537, 7787, 8087, 8490, 8892, 9275]
src, to = Path("C:/Nerodyn/story-film/final/plates"), Path("C:/Nerodyn/story-film/player/p3/stills")
to.mkdir(exist_ok=True)
n = 0
for k in R:
    a, b = src / f"{k:05d}.jxl", to / f"{round(k * 1000 / 60)}.jxl"
    if a.exists():
        if b.exists(): b.unlink()
        os.link(a, b); n += 1
print(n, "of", len(R))
