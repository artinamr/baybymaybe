"""The next version goes to the film: everything is written beside its place first, then renamed in one go. The one before is kept."""
import filecmp
import os
import shutil
import sys
import time
SRC, DST = "C:/Nerodyn/story-film/person/next/", "C:/Nerodyn/wt/farm/film/"
KEEP = "C:/Nerodyn/story-film/person/work/published_" + time.strftime("%H%M%S") + "/"
files = ["data/person/rig.npz", "data/person/moves.npz", "data/person/figure.npz", "data/person/folds.npz", "person.py"]
files = [f for f in files if not (os.path.exists(DST + f) and filecmp.cmp(SRC + f, DST + f, shallow=False))]
size = sum(os.path.getsize(SRC + f) for f in ["data/person/rig.npz", "data/person/moves.npz", "data/person/figure.npz", "data/person/folds.npz"]) / 1e6
assert size < 60, size
os.makedirs(KEEP + "data/person", exist_ok=True)
for f in files:
    if os.path.exists(DST + f):
        shutil.copy2(DST + f, KEEP + f)
    shutil.copyfile(SRC + f, DST + f + ".tmp")
t0 = time.time()
for f in files:
    for k in range(200):
        try:
            os.replace(DST + f + ".tmp", DST + f)
            break
        except PermissionError:
            time.sleep(0.05)
    else:
        sys.exit("could not replace " + f)
print("replaced in", round(time.time() - t0, 3), "s:", files, "| data in all", round(size, 1), "MB | the one before is in", KEEP)
for f in files:
    assert filecmp.cmp(SRC + f, DST + f, shallow=False), f
