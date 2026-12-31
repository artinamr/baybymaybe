"""
THE FINISHED PICTURES IN MOTION: every unbroken stretch that is home (final/look, small) is looked through by tools/pops.py, three at a
time, and what stands out is listed, with the light of the whole picture besides (a lamp that flickers, a picture that is too dark).

    python tools/finals.py [least=9] [from=<sixtieth>] [to=<sixtieth>] [done=1]      (done=1: also what was looked through before)

What has been looked through is written down in final/finals.json; a stretch comes again only as far as it is new.
"""
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.append(r"C:\Nerodyn\tools\pylib")
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LOOK = r"C:\Nerodyn\story-film\final\look"
BOOK = r"C:\Nerodyn\story-film\final\finals.json"
A = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
LEAST = float(A.get("least", 9))


def number(n):
    return -round(int(n[1:]) * 60 / 1000) if n[0] == "n" else int(n)


def name(k):
    return f"n{round(-k * 1000 / 60):05d}" if k < 0 else f"{k:05d}"


have = {number(f[:-4]): os.path.getmtime(os.path.join(LOOK, f)) for f in os.listdir(LOOK) if re.fullmatch(r"n?\d{5}\.jpg", f)}
lo, hi = int(A.get("from", -999)), int(A.get("to", 99999))
seen = set() if "done" in A or not os.path.exists(BOOK) else {int(k) for k, m in json.load(open(BOOK)).items() if have.get(int(k), 0) <= m}
K = sorted(k for k in have if lo <= k <= hi)
runs = []
for k in K:
    if runs and runs[-1][1] == k - 1 and k - runs[-1][0] < 240:
        runs[-1][1] = k
    elif runs and runs[-1][1] == k - 1:
        runs.append([k - 4, k])           # (overlapping, so that nothing falls between two pieces)
    else:
        runs.append([k, k])
runs = [r for r in runs if r[1] - r[0] >= 4 and any(k not in seen for k in range(r[0], r[1] + 1))]


def one(r):
    a, b = r
    q = subprocess.run([sys.executable, os.path.join(HERE, "pops.py"), LOOK, "fps=60", f"from={a / 60 - 0.004:.4f}", f"to={b / 60 + 0.004:.4f}", "top=5"], capture_output=True, text=True)
    out = [l.strip() for l in q.stdout.splitlines() if re.match(r"\s*-?\d+\.\d+ s", l) and float(l.split()[2]) >= LEAST]
    y = [cv2.imread(os.path.join(LOOK, name(k) + ".jpg"), 0).mean() for k in range(a, b + 1)]
    d = np.abs(np.diff(y, 2)) if len(y) > 2 else np.zeros(1)
    i = int(d.argmax())
    return r, out, f"light {min(y):.0f} to {max(y):.0f}, jerks at most {d[i]:.2f} (at {name(a + i + 1)})", q.returncode and q.stderr.strip()[-200:]


if __name__ == "__main__":
    print(len(K), "pictures,", len(runs), "stretches to look through", flush=True)
    with ThreadPoolExecutor(3) as ex:
        for (a, b), out, light, bad in ex.map(one, runs):
            print(f"{name(a)} to {name(b)}: {light}" + (" ERROR " + bad if bad else ""), flush=True)
            for l in out:
                print("      ", l, flush=True)
    book = json.load(open(BOOK)) if os.path.exists(BOOK) else {}
    book.update({str(k): have[k] for a, b in runs for k in range(a, b + 1)})
    json.dump(book, open(BOOK, "w"))
