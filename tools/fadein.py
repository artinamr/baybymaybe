"""
ONE THING COMES SLOWLY WHERE IT CAME AT ONCE. Something big that stands outside the picture takes light from everything in it. When it is suddenly
there (the tree at 98.6 s), a whole wall turns darker from one picture to the next. So these pictures are drawn twice, with it and without it, and laid
over each other in light itself (light adds up: half of each is what one would see if it let half the light through), more of the one and less of the other.

    python tools/fadein.py <dir without it> <from> <to>      (sixtieths: the first and the last picture that are both; the ones with it are at home)
The pictures with it go to final/old/fadein; the plates, the small looks and the owner's folder get the new ones. Run again it changes nothing.
"""
import os
import shutil
import sys
from unittest.mock import MagicMock

for m in ("bpy", "bmesh", "mathutils", "mathutils.noise", "mathutils.kdtree", "mathutils.bvhtree"):
    sys.modules.setdefault(m, MagicMock())
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "film")]
import numpy as np

import develop as D
import pack as K

S = r"C:\Nerodyn\story-film\final"


def one(job):
    k, f, d = job
    n = f"{k:05d}"
    keep, mine, other = os.path.join(S, "old", "fadein", n + ".jxl"), os.path.join(S, "plates", n + ".jxl"), os.path.join(d, n + ".jxl")
    if os.path.exists(keep):
        return f"{n} was done before"
    a, b = D.raw16(other), D.raw16(mine)                           # (without it, with it: 0..1, the logarithm of light)
    if np.abs(a - b).mean() > 0.035:                               # (from one picture to the next it is 15 thousandths; K1 had drawn another moment altogether: 77)
        return f"{n} NOT DONE: the two are not the same moment ({np.abs(a - b).mean() * 1000:.0f} thousandths apart)"
    la, lb = (np.exp2(p.astype(np.float32) * (D.HI - D.LO) + D.LO) for p in (a, b))
    y = np.clip((np.log2((1 - f) * la + f * lb) - D.LO) / (D.HI - D.LO), 0, 1)
    tmp = mine[:-4] + ".fade.jxl"
    if not K.pack(y, tmp):
        return f"{n} COULD NOT BE WRITTEN"
    shutil.copy2(mine, keep)
    os.replace(tmp, mine)
    small = os.path.join(S, "look", n + ".jpg")
    if os.path.exists(small):
        os.remove(small)                                           # (gallery.py makes it again, and the owner's picture with it)
    return f"{n} {100 * f:.1f}% of it there, {np.abs(a - b).mean() * 1000:.2f} thousandths apart"


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor

    d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    gone = [k for k in range(a, b + 1) if not os.path.exists(os.path.join(d, f"{k:05d}.jxl")) or not os.path.exists(os.path.join(S, "plates", f"{k:05d}.jxl"))]
    if gone:
        sys.exit(f"not all there yet: {gone[:8]} ... ({len(gone)})")
    os.makedirs(os.path.join(S, "old", "fadein"), exist_ok=True)
    u = lambda k: (k - a + 1) / (b - a + 2)
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(one, [(k, u(k) ** 2 * (3 - 2 * u(k)), d) for k in range(a, b + 1)]):
            print(r, flush=True)
    import subprocess

    subprocess.run([sys.executable, os.path.join(HERE, "gallery.py"), "film"], env={**os.environ, "ONLY_NEW": "1"})
