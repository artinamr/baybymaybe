"""
PICTURES DRAWN ONCE MORE OUTSIDE rollout.py (farm.py send ... plan=film/w2.txt) LAID INTO THE FILM.

    python tools/layin.py <dir of the new ones> [dry]
The plates as they were go to final/old; the new ones take their places; the small looks are taken away, so gallery.py develops them again (and the owner's pictures
with them). Only once the same numbers are home from every open order of rollout.py: what comes home later would lie over these again (it says so, and does nothing).
"""
import glob
import json
import os
import re
import shutil
import sys

S = r"C:\Nerodyn\story-film\final"


def owed():
    """The numbers some open order of rollout.py still has to bring."""
    runs = json.load(open(os.path.join(S, "state.json")))["runs"]
    for p in glob.glob(os.path.join(S, "new", "B*.json")):      # (sent, and not yet taken into the list)
        runs.setdefault(os.path.basename(p)[:-5], json.load(open(p)))
    left = set()
    for i, r in runs.items():
        if "back" in r or "stopped" in r:
            continue
        got = {int(x.split("-")[-1]) for x in r.get("got", [])}
        left |= {n for k, n in enumerate(r["names"]) if k // r.get("per", 14) not in got}
    return left


if __name__ == "__main__":
    new, dry = sys.argv[1], "dry" in sys.argv
    ns = sorted(f[:-4] for f in os.listdir(new) if re.fullmatch(r"n?\d{5}\.jxl", f))
    no = [n for n in ns if not os.path.exists(os.path.join(new, n + ".z.png")) or os.path.getsize(os.path.join(new, n + ".jxl")) < 1e5]
    late = sorted(set(ns) & owed())
    print(len(ns), "pictures,", ns[0], "to", ns[-1], "|", len(no), "not whole", no[:5], "|", len(late), "still to come from an open order", late[:3])
    if no or late or dry:
        raise SystemExit("nothing done")
    os.makedirs(os.path.join(S, "old"), exist_ok=True)
    for n in ns:
        for e in (".jxl", ".z.png"):
            mine = os.path.join(S, "plates", n + e)
            if os.path.exists(mine):
                os.replace(mine, os.path.join(S, "old", n + e))
            shutil.copy2(os.path.join(new, n + e), mine + ".part")
            os.replace(mine + ".part", mine)
        look = os.path.join(S, "look", n + ".jpg")
        if os.path.exists(look):
            os.remove(look)
    print(len(ns), "laid in; now: ONLY_NEW=1 python tools/gallery.py film")
