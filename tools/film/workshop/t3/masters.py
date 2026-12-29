"""masters.py <first> <count>: a stretch of real plates as the encoder's own masters (ten bits, lossless), at 1920, 2560 and 2880 across.
m-<first>-<width>.mkv; the 2880 one is the plate itself, the picture only."""
import sys, os, time
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
sys.path.insert(0, "C:/Nerodyn/tools/pylib")
import encode as E
E.QUIET = {"creationflags": 0x4000}
first, count = int(sys.argv[1]), int(sys.argv[2])
D = Path("C:/Nerodyn/story-film/final/plates")
files = [D / f"{k:05d}.jxl" for k in range(first, first + count)]
deps = [D / f"{k:05d}.z.png" for k in range(first, first + count)]
gone = [f.name for f in files + deps if not f.exists()]
if gone:
    sys.exit(f"not there yet: {gone[:5]} ... {len(gone)}")
LARGE = E.Shape("-1440", (2560, 1440), (2560, 1536), (640, 360), 3, 90, {"hevc": "hvc1.2.4.L150.B0", "av1": "av01.0.12M.10", "at": "5.1"})
dev = E.Develop("C:/Nerodyn/wt/farm/tools/develop.py", 2)
pic = E.Plates(files, [k / 60 for k in range(first, first + count)], 60, dev, deps)
dep = E.Source.listing(deps, 60)
shapes = [E.FULL, LARGE]
g = [f"[{i}:v]split={len(shapes) + (i == 0)}" + "".join(f"[{x}{k}]" for k in range(len(shapes) + (i == 0))) for i, x in enumerate("vz")]
out = []
FF = ["-frames:v", count, "-fps_mode", "passthrough", "-c:v", "ffv1", "-level", "3", "-g", "1", "-slices", "16", "-slicecrc", "0", "-threads", "3", *E.BT709]
for i, s in enumerate(shapes):
    g.append(E.coded_graph(s, pic.size, True, True, 1.0, 2, 1.1, bits=10, pic=f"[v{i}]", dep=f"[z{i}]", k=f"m{i}"))
    out += ["-map", f"[outm{i}]", *FF, f"m-{first}-{s.size[0]}.mkv"]
g.append(E.picture_chain(f"[v{len(shapes)}]", pic.size, True, 1.0, (2880, 1620), bits=10) + "[whole]")
out += ["-map", "[whole]", *FF, f"m-{first}-2880.mkv"]
t = time.time()
fine, _, why = E.ffmpeg(["-y", *pic.args(0, count), *dep.args(0, count), "-filter_complex", ";".join(g), *out], pic.feed(0, count))
print("fine" if fine else why[-3000:], f"{time.time() - t:.0f} s")
for w in (1920, 2560, 2880):
    f = f"m-{first}-{w}.mkv"
    print(f, f"{os.path.getsize(f) / 1e6:.0f} MB")
