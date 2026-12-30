"""A film of a few cells out of the forty finished pictures, there and back: to try the encoder's cells on real plates before a whole cell of them exists.
   python -B fake.py <first> <count> [way pictures]      -> plates/ and moves/ (hard links)"""
import os, sys, shutil
S = "C:/Nerodyn/story-film/final"
first, count = int(sys.argv[1]), int(sys.argv[2])
way = int(sys.argv[3]) if len(sys.argv) > 3 else 0
for d in ("plates", "moves"):
    os.makedirs(d, exist_ok=True)
    for f in os.scandir(d): os.unlink(f.path)
def src(i):
    k = i % 78
    return 1020 + (k if k < 40 else 78 - k)
n = 0
for i in range(first - 3 if first else -way, first + count + 3):
    name = f"n{round(-i * 1000 / 60):05d}" if i < 0 else f"{i:05d}"
    s = f"{src(i):05d}"
    if not os.path.exists(f"{S}/plates/{s}.jxl"): sys.exit(s + " is not there")
    os.link(f"{S}/plates/{s}.jxl", f"plates/{name}.jxl"); os.link(f"{S}/plates/{s}.z.png", f"plates/{name}.z.png"); os.link(f"{S}/moves/{s}.m.png", f"moves/{name}.m.png")
    n += 1
print(n, "pictures")
