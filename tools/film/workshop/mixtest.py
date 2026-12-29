"""One folder with the film and its way in, another with the depth of both, as the final render leaves them."""
import os, shutil, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import encode as E
root = Path("C:/Nerodyn/story-film/player/mixtest")
shutil.rmtree(root, ignore_errors=True)
pics, plates = root / "Final film, every frame", root / "plates"
pics.mkdir(parents=True); plates.mkdir()
g = Path("C:/Nerodyn/story-film/farm/g2")
src = sorted(f for f in g.iterdir() if f.suffix == ".jpg")[:60]
for i, f in enumerate(src):
    os.link(f, pics / f"{i:05d}.jpg")
    os.link(f.with_suffix("").with_suffix(".z.png") if not f.with_name(f.stem + ".z.png").exists() else f.with_name(f.stem + ".z.png"), plates / f"{i:05d}.z.png")
for i in range(1, 25):
    n = f"n{round(i / 60 * 1000):05d}"
    os.link(src[i], pics / f"{n}.jpg")
    os.link(src[i].with_name(src[i].stem + ".z.png"), plates / f"{n}.z.png")
    (plates / f"{n}.jxl").write_bytes(b"a plate, not a picture")
s = E.Source(pics, 60)
d = E.Source(plates, 60, depth=True)
print("film", s.count, s.files[0].name, s.files[-1].name, s.pattern)
print("depth", d.count, d.files[0].name, d.files[-1].name, d.pattern)
w = E.way_in(pics, 60); z = E.way_in(plates, 60, depth=True)
print("way in", len(w), w[0].name, w[-1].name, "| depth", len(z), z[0].name, z[-1].name)
