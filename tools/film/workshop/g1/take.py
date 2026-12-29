"""take.py <folder of the farm> <name>: its pictures, hard-linked into player/<name>/c and /z as link30.py wants them."""
import os, sys
from pathlib import Path
src, out = Path(sys.argv[1]), Path("C:/Nerodyn/story-film/player") / sys.argv[2]
n = 0
for d in ("c", "z"): (out / d).mkdir(parents=True, exist_ok=True)
for f in src.iterdir():
    if f.name.endswith(".z.png"): to = out / "z" / f"{f.name[:-6]}.png"
    elif f.suffix == ".jpg": to = out / "c" / f.name
    else: continue
    if to.exists(): to.unlink()
    os.link(f, to); n += 1
c, z = ({int(p.stem) for p in (out / d).iterdir()} for d in ("c", "z"))
gaps = [k for k in range(min(c), max(c) + 1) if k not in c or k not in z]
print(n, "linked;", len(c), "pictures", min(c), "to", max(c), "; missing between them:", len(gaps), gaps[:12])
