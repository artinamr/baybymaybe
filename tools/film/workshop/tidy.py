"""tidy.py [go]: throws away what I made and nobody needs any more; without "go" it only says what."""
import os, sys
from pathlib import Path
HOME = Path("C:/Nerodyn/story-film/player")
GONE = [
    ("trial encodes and masters of the encoder's study", [*HOME.glob("t3/m-*.mkv"), *HOME.glob("t3/s-*.ivf"), *HOME.glob("t3/s-*.hevc"), *HOME.glob("t3/s-*.h264"), *HOME.glob("t3/*.y4m")]),
    ("the preview's half-finished parts (its film stays)", [f for f in (HOME / "p3/work").rglob("*") if f.is_file()]),
    ("old screenshots", [*HOME.glob("shots/**/*.png")]),
    ("the plain video's trial", [f for f in (HOME / "tapetest").rglob("*") if f.is_file()]),
    ("the page's film made of two cells, and its pictures (the two sheets stay)", [f for d in ("site", "site-still", "shots") for f in (HOME / "real" / d).rglob("*") if f.is_file()]),
    ("the start screen's trial site (the preview has the real one)", [f for f in (HOME / "door/site").rglob("*") if f.is_file()]),
]
go = sys.argv[1:] == ["go"]
for what, files in GONE:
    # (Only plain files of my own, and none that stands somewhere else as well but for its name here.)
    files = [f for f in files if not f.is_symlink() and HOME in f.resolve().parents]
    size = sum(f.stat().st_size for f in files if f.stat().st_nlink == 1)
    print(f"{what}: {len(files)} files, {size / 1e6:.0f} MB" + ("" if not files else f"  ({files[0].relative_to(HOME)} ...)"))
    if go:
        for f in files:
            f.unlink()
        for d in sorted({p for f in files for p in f.parents if HOME in p.parents}, key=lambda d: -len(d.parts)):
            if not any(d.iterdir()):
                d.rmdir()
