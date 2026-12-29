"""
IS EVERY FINAL PICTURE WHAT IT SHOULD BE? Each is held against the preview of the whole film at the same moment
(640 wide, thirty a second): a machine that lost a picture's print, a light or a whole set would show up here.

    python tools/verify.py [preview dir]          all that is new in final/look (made by gallery.py); known ones are skipped
    python tools/verify.py [preview dir] look=<dir of jpgs> all=1

Names: five figures are sixtieths in `look` and thirtieths in the preview; six (and n before them) thousandths.
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.append(r"C:\Nerodyn\tools\pylib")
import cv2
import numpy as np

A = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
PRE = next((a for a in sys.argv[1:] if "=" not in a), "C:/Nerodyn/story-film/farm/p3")
LOOK = A.get("look", "C:/Nerodyn/story-film/final/look")
DONE = "C:/Nerodyn/story-film/final/verified.json"
W, H = 320, 180
cv2.setNumThreads(1)


def pic(p):
    a = cv2.imread(p)
    return None if a is None else cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)


def when(n):
    k = n.lstrip("n")
    return (-1 if n[0] == "n" else 1) * int(k) / (1000 if len(k) == 6 or n[0] == "n" else 60)


def there(k):
    return os.path.join(PRE, ("-%04d" % -k if k < 0 else "%05d" % k) + ".jpg")


def one(n):
    a = pic(os.path.join(LOOK, n + ".jpg"))
    x = when(n) * 30
    ks = {round(x)} if abs(x - round(x)) < 0.05 else {int(np.floor(x)), int(np.ceil(x))}
    b = [q for q in (pic(there(k)) for k in sorted(ks)) if q is not None]
    if a is None or not b:
        return n, None, None
    # Between what the one shows and what the other shows (and what lies next to it there): anything of it is right.
    e = np.ones((3, 3) if len(b) == 1 else (5, 5), np.uint8)
    lo = np.min([cv2.erode(q, e) for q in b], 0)
    hi = np.max([cv2.dilate(q, e) for q in b], 0)
    d = np.maximum(np.maximum(lo - a, a - hi), 0).max(-1)
    d = cv2.GaussianBlur(d, (0, 0), 3)
    y, xx = np.unravel_index(int(d.argmax()), d.shape)
    return n, float(d.max()), (round(xx / W, 2), round(y / H, 2), round(float(np.abs(a.mean((0, 1)) - np.mean([q.mean((0, 1)) for q in b], 0)).max()), 2))


known = json.load(open(DONE)) if os.path.exists(DONE) and "look" not in A else {}
names = sorted((f[:-4] for f in os.listdir(LOOK) if re.fullmatch(r"n?\d+\.jpg", f)), key=when)
if "all" not in A:
    names = [n for n in names if n not in known]
with ThreadPoolExecutor(6) as ex:
    res = list(ex.map(one, names))
none = [n for n, v, _ in res if v is None]
v = np.array([v for _, v, _ in res if v is not None] or [0.0])
lim = max(8.0, float(np.median(v) + 8 * np.median(np.abs(v - np.median(v)))))
bad = sorted([(v, n, w) for n, v, w in res if v is not None and (v > lim or w[2] > 4)], reverse=True)
print(f"{len(res)} pictures held against {os.path.basename(PRE)}: farthest apart (of 255, over a patch) middle {np.median(v):.1f}, one in a hundred over {np.percentile(v, 99):.1f}, most {v.max():.1f}; {len(none)} with nothing to compare; {len(bad)} to look at (over {lim:.1f})")
for x, n, w in bad[:30]:
    print(f"   {n} ({when(n):.3f} s)  {x:.1f} at ({w[0]}, {w[1]}), as a whole {w[2]} apart")
if "look" not in A:
    known.update({n: v for n, v, _ in res if v is not None})
    json.dump(known, open(DONE, "w"))
