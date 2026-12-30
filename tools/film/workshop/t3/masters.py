"""masters.py <first> <count>: a stretch of real plates as the encoder's own masters (ten bits, lossless), at 1920, 2560 and 1280 across, each with its
strip (depth and moves) underneath, just as the film's own are; m-<first>-<width>.mkv. The 2880 one is the plate itself, the picture only."""
import sys, os, time
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
sys.path.insert(0, "C:/Nerodyn/tools/pylib")
import encode as E
E.QUIET = {"creationflags": 0x4000}
E.CORES = 4
first, count = int(sys.argv[1]), int(sys.argv[2])
R = Path("C:/Nerodyn/story-film/final")
ks = range(first, first + count)
files, deps, movs = [R / f"plates/{k:05d}.jxl" for k in ks], [R / f"plates/{k:05d}.z.png" for k in ks], [R / f"moves/{k:05d}.m.png" for k in ks]
gone = [f.name for f in files + deps + movs if not f.exists()]
if gone:
    sys.exit(f"not there yet: {gone[:5]} ... {len(gone)}")
dev = E.Develop("C:/Nerodyn/wt/farm/tools/develop.py", 2)
pic = E.Plates(files, [k / 60 for k in ks], 60, dev, deps)
t = time.time()
FF = ["-frames:v", count, "-fps_mode", "passthrough", "-c:v", "ffv1", "-level", "3", "-g", "1", "-slices", "16", "-slicecrc", "0", "-threads", "3", *E.BT709]
g, out = [f"[0:v]split={len(E.SHAPES) + 1}" + "".join(f"[v{i}]" for i in range(len(E.SHAPES) + 1))], []
for i, s in enumerate(E.SHAPES):
    g.append(f"{E.picture_chain(f'[v{i}]', pic.size, True, 1.0, s.size, bits=10)}[o{i}]")
    out += ["-map", f"[o{i}]", *FF, f"p-{first}-{s.size[0]}.mkv"]
g.append(E.picture_chain(f"[v{len(E.SHAPES)}]", pic.size, True, 1.0, (2880, 1620), bits=10) + "[whole]")
out += ["-map", "[whole]", *FF, f"m-{first}-2880.mkv"]
fine, _, why = E.ffmpeg(["-y", *pic.args(0, count), "-filter_complex", ";".join(g), *out], pic.feed(0, count))
if not fine:
    sys.exit(why[-3000:])
print(f"developed: {time.time() - t:.0f} s", flush=True)
dep, mov = E.Source.listing(deps, 60), E.Source.listing(movs, 60)
rows = list(E.strips(dep, mov, 0, count, [(s, 10) for s in E.SHAPES]))
for i, s in enumerate(E.SHAPES):
    w = s.size[0]
    fine, _, why = E.ffmpeg(["-y", "-i", f"p-{first}-{w}.mkv", *E.under(s, 10, 60), "-filter_complex", f"[0:v]setsar=1[p];{E.UNDER};[p][s]vstack=2:shortest=1[o]", "-map", "[o]", *FF, f"m-{first}-{w}.mkv"], (r[i] for r in rows))
    if not fine:
        sys.exit(why[-3000:])
    os.unlink(f"p-{first}-{w}.mkv")
print(f"with their strips: {time.time() - t:.0f} s")
for w in (1280, 1920, 2560, 2880):
    print(f"m-{first}-{w}.mkv", f"{os.path.getsize(f'm-{first}-{w}.mkv') / 1e6:.0f} MB")
