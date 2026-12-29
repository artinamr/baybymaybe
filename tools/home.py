"""
THE LAPTOP HELPS WITH THE REAL RENDER: whole stretches of their own, a few pictures at a time, while the free
machines draw the rest. The same picture, drawn the same way; it runs at the lowest priority, so the laptop stays usable.

    python tools/home.py door           the start screen, 65 pictures             into final/door
    python tools/home.py way            the way in, -4 to 0 (240 pictures)        into final/plates (rollout.py skips what is there)
    python tools/home.py end [n]        after that: from the end of order.txt backwards, n pictures

Stop it whenever you like: what is finished is kept, and the next start goes on from there.
A file named final/home/pause makes it stop by itself before the next few pictures.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(r"C:\Nerodyn\tools\pylib")
import cv2

import keep
import rollout as R

WORK = os.path.join(R.ROOT, "home")
PAUSE = os.path.join(WORK, "pause")
FEW = 6                      # pictures at a time (starting costs a minute and a half)
LOW = 0x40 if os.name == "nt" else 0


def collect(src, dst, names):
    """Whatever is finished in `src`, checked, into `dst`."""
    n = 0
    os.makedirs(dst, exist_ok=True)
    for f in sorted(os.listdir(src)) if os.path.isdir(src) else []:
        m = re.fullmatch(r"(n?\d+)\.(jxl|png)", f)
        if not m or (names is not None and m[1] not in names):
            continue
        p, z = os.path.join(src, f), os.path.join(src, m[1] + ".z.png")
        try:
            im = keep.read(p)
        except (OSError, ValueError, TypeError):
            im = None
        d = cv2.imread(z, cv2.IMREAD_UNCHANGED) if os.path.exists(z) else None
        if im is None or d is None or im.shape[:2] != R.SIZE or im.max() - im.min() < 0.05:
            print("NOT RIGHT, left where it is:", p, flush=True)
            continue
        os.replace(z, os.path.join(dst, m[1] + ".z.png"))
        os.replace(p, os.path.join(dst, f))
        n += 1
    return n


def there(d):
    return {f.rsplit(".", 1)[0] for f in os.listdir(d) if re.fullmatch(r"n?\d+\.(jxl|png)", f)} if os.path.isdir(d) else set()


def draw(what, dst, todo, args):
    """`todo`: [(name, seconds or number)]; `args(few)`: how shot.py is told of them."""
    src = os.path.join(WORK, what)
    os.makedirs(src, exist_ok=True)
    collect(src, dst, None)
    t0, made = time.time(), 0
    while True:
        done = there(dst)
        left = [x for x in todo() if x[0] not in done]
        if not left:
            print("ALL THERE:", what, len(done), flush=True)
            return
        if os.path.exists(PAUSE):
            print("paused;", len(left), "left of", what, flush=True)
            return
        few = left[:FEW]
        for f in os.listdir(src):            # (a half made one from the last time)
            if f != "shard.log":
                os.remove(os.path.join(src, f))
        r = subprocess.run([sys.executable, os.path.join(HERE, "bl.py"), "film/shot.py", "--", f"out={src}", *R.HOW.split(), *args(few)],
                           cwd=R.TREE, creationflags=LOW, capture_output=True, text=True, encoding="utf8", errors="replace", env={**os.environ, "FILM_STRICT": "1"})
        n = collect(src, dst, {x[0] for x in few})
        made += n
        print(time.strftime("%H:%M"), what, few[0][0], "to", few[-1][0], n, "good;", len(left) - n, "left;", f"{(time.time() - t0) / 60 / max(1, made):.1f} min each", flush=True)
        if n < len(few):
            print((r.stdout or "")[-600:], (r.stderr or "")[-300:], flush=True)
            if n == 0:
                raise SystemExit("nothing came of it: stopped")
        if dst.endswith("plates"):
            subprocess.run([sys.executable, os.path.join(HERE, "gallery.py"), "film"], creationflags=LOW, capture_output=True, env={**os.environ, "ONLY_NEW": "1"})


def plan(few):
    p = os.path.join(WORK, "plan.txt")
    open(p, "w", newline="\n").write("".join(f"{a} {t:.6f}\n" for a, t in few))
    return ["plan=" + p.replace("\\", "/")]


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    if sys.argv[1] == "door":
        draw("door", os.path.join(R.ROOT, "door"), lambda: [(f"{i:05d}", i) for i in range(65)], lambda few: ["door=" + ",".join(str(i) for _, i in few)])
    elif sys.argv[1] == "way":
        draw("way", os.path.join(R.ROOT, "plates"), lambda: [("n%05d" % round(-i / 60 * 1000), i / 60) for i in range(-240, 0)], plan)
    elif sys.argv[1] == "end":
        most = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 9

        def last():
            away = {n for r in R.load()["runs"].values() if not r.get("back") for n in r["names"]}
            return [x for x in R.wanted()[::-1][:most] if x[0] not in away]

        draw("end", os.path.join(R.ROOT, "plates"), last, plan)
