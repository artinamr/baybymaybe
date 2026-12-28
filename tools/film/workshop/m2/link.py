"""link.py: the m2 preview (names: film frames at 30 a second, every second one; minus before the film; depth as .z.png) dealt out for the encoder."""
import os, re, sys
from pathlib import Path
SRC = Path("C:/Nerodyn/story-film/farm/m2")
OUT = Path("C:/Nerodyn/story-film/player/m2")
got = {}
for f in SRC.iterdir():
    m = re.fullmatch(r"(-?)(\d+)(\.z)?\.(jpg|png)", f.name)
    if m: got[(int(m.group(1) + m.group(2)), bool(m.group(3)))] = f
nums = sorted({n for n, _ in got})
print(len(nums), "pictures from", nums[0], "to", nums[-1])
step = 2
want = list(range(nums[0], nums[-1] + 1, step))
gone = [(n, z) for n in want for z in (False, True) if (n, z) not in got]
if gone:
    print(len(gone), "missing, the first:", gone[:12])
    if "--go" not in sys.argv: sys.exit(1)
for d in ("c", "z", "way", "wayz"):
    (OUT / d).mkdir(parents=True, exist_ok=True)
    for f in (OUT / d).iterdir(): f.unlink()
for (n, z), f in got.items():
    if n < 0:
        ms = round(-n * 1000 / 30)
        to = OUT / ("wayz" if z else "way") / f"n{ms:05d}{'.z' if z else ''}{f.suffix}"
    else:
        to = OUT / ("z" if z else "c") / f"{n // step:05d}{f.suffix}"
    os.link(f, to)
print({d: len(list((OUT / d).iterdir())) for d in ("c", "z", "way", "wayz")})
