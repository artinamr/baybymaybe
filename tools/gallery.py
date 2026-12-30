"""
THE OWNER'S FOLDER: every picture drawn at full quality, where they can look at it.

    python tools/gallery.py stills <dir of finished jpgs> "<name of the round>"      the moments drawn while things are checked
    python tools/gallery.py film                                                     the frames of the film itself, as they come in (rollout.py calls it)

It is not in Pictures or on the Desktop: those two are copied to OneDrive, and this is ten thousand pictures.
"""
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = "C:/Nerodyn/Story film pictures"
STILLS, FILM = f"{HOME}/Checking (stills)", f"{HOME}/Final film, every frame"
PLATES, LOOK = "C:/Nerodyn/story-film/final/plates", "C:/Nerodyn/story-film/final/look"


def stills(src, name):
    """Names are thousandths of a second (n: before the start); here they are seconds, in order."""
    out = os.path.join(STILLS, name)
    os.makedirs(out, exist_ok=True)
    k = 0
    for f in sorted(os.listdir(src)):
        m = re.fullmatch(r"(n?)(\d{5,6})\.jpg", f)
        if m:
            t = int(m[2]) / 1000
            shutil.copy2(os.path.join(src, f), os.path.join(out, (f"000 way in, {t:.1f} s before" if m[1] else f"{t:07.3f} s") + ".jpg"))
            k += 1
    print(k, "pictures in", out)


def film():
    """Every plate that is there and not yet in the folder: developed at full size; and a small copy of each for looking a stretch through (final/look)."""
    r = subprocess.run([sys.executable, os.path.join(HERE, "quick.py"), PLATES, FILM, LOOK], capture_output=True, text=True, creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0))
    print((r.stdout.strip().splitlines() or r.stderr.strip().splitlines() or ["?"])[-1], "new in", FILM)


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
