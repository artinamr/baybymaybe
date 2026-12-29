"""link.py [folder]: a preview of the whole film from the farm at 30 a second (names: film pictures at 30 a second, minus before the film; depth as .z.png), dealt out for the encoder."""
import os, re, sys
from pathlib import Path
SRC = Path(next((a for a in sys.argv[1:] if not a.startswith("--")), "C:/Nerodyn/story-film/farm/p3"))
OUT = Path("C:/Nerodyn/story-film/player/p3")
got = {}
for f in SRC.iterdir():
    m = re.fullmatch(r"(-?)(\d+)(\.z)?\.(jpg|png)", f.name)
    if m: got[(int(m.group(1) + m.group(2)), bool(m.group(3)))] = f
nums = sorted({n for n, _ in got})
print(len(nums), "pictures from", nums[0], "to", nums[-1])
gone = [(n, z) for n in range(-120, 4801) for z in (False, True) if (n, z) not in got]
if gone:
    print(len(gone), "missing, the first:", gone[:12])
    if "--go" not in sys.argv: sys.exit(1)
for d in ("c", "z", "way", "wayz"):
    (OUT / d).mkdir(parents=True, exist_ok=True)
    for f in (OUT / d).iterdir(): f.unlink()
for (n, z), f in got.items():
    if n < -120 or n > 4800: continue
    if n < 0: to = OUT / ("wayz" if z else "way") / f"n{round(-n * 1000 / 30):05d}{'.z' if z else ''}{f.suffix}"
    else: to = OUT / ("z" if z else "c") / f"{n:05d}{f.suffix}"
    os.link(f, to)
print({d: len(list((OUT / d).iterdir())) for d in ("c", "z", "way", "wayz")})
