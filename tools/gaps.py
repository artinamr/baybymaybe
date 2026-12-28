"""
How far apart may the rendered pictures be? Leaves every other real picture out, lets RIFE work it
out from the two beside it, and compares: the middle is where an in-between is at its worst.

    python tools/gaps.py <folder of jpgs> <work folder> <fps of the names, or 1000 for ms> [from= to=] [out=list.txt]

Prints, second by second, how wrong the in-betweens are: the worst spot (a 9 px patch, of 255) and how
much of the picture is off by more than 10. The gap tested is twice the folder's own spacing.
"""
import glob
import os
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import steady  # noqa: F401  (it knows where cv2 lives)
import cv2
import numpy as np

cv2.setNumThreads(1)
RIFE = r"C:\Nerodyn\tools\rife\rife-ncnn-vulkan-20221029-windows"


def differ(p):
    a, b = (cv2.imread(q).astype(np.float32) for q in p)
    if a.shape != b.shape:
        a = cv2.resize(a, (b.shape[1], b.shape[0]))
    # (Noise is not the in-between's fault: both are looked at through a small blur.)
    d = cv2.blur(np.abs(cv2.GaussianBlur(a, (0, 0), 1.2) - cv2.GaussianBlur(b, (0, 0), 1.2)).max(-1), (9, 9))
    i = np.unravel_index(d.argmax(), d.shape)
    return float(d.max()), float((d > 10).mean() * 100), float(d.mean()), i[1] / d.shape[1], i[0] / d.shape[0]


if __name__ == "__main__":
    src, tmp, unit = sys.argv[1], sys.argv[2], float(sys.argv[3])
    O = dict(a.split("=", 1) for a in sys.argv[4:])
    F = {int(os.path.basename(p)[:-4].replace("n", "-")): p for p in glob.glob(src + "/*.jpg")}
    T = [t for t in sorted(F) if float(O.get("from", -9)) <= t / unit <= float(O.get("to", 999))]
    runs, a = [], 0
    for i in range(1, len(T)):
        if i + 1 == len(T) or T[i + 1] - T[i] != T[i] - T[i - 1]:
            if i - a >= 4:
                runs.append(T[a:i + 1])
            a = i
    todo = []
    for r, run in enumerate(runs):
        n = (len(run) - 1) // 2 * 2 + 1
        run = run[:n]
        d = f"{tmp}/{r:03d}"
        ev = run[::2]
        if not (os.path.isdir(d + "/o") and len(os.listdir(d + "/o")) >= 2 * len(ev)):
            shutil.rmtree(d, ignore_errors=True)
            os.makedirs(d + "/i")
            os.makedirs(d + "/o")
            for k, t in enumerate(ev):
                shutil.copy(F[t], f"{d}/i/{k:06d}.jpg")
            subprocess.run([RIFE + r"\rife-ncnn-vulkan.exe", "-i", os.path.abspath(d + "/i"), "-o", os.path.abspath(d + "/o"), "-m", RIFE + r"\rife-v4.6", "-n", str(2 * len(ev)), "-f", "%08d.png", "-j", "2:2:3"], capture_output=True)
        o = sorted(os.listdir(d + "/o"))
        for k in range(1, n, 2):
            todo.append((run[k] / unit, (run[1] - run[0]) / unit, d + "/o/" + o[k], F[run[k]]))
    with ProcessPoolExecutor(6) as ex:
        R = list(ex.map(differ, [x[2:] for x in todo], chunksize=8))
    rows = sorted((x[0], x[1], *r) for x, r in zip(todo, R))
    f = open(O["out"], "w") if "out" in O else None
    if f:
        for x in rows:
            print(*(f"{v:.3f}" for v in x), file=f)
    s0 = int(rows[0][0])
    while s0 <= rows[-1][0]:
        g = [x for x in rows if s0 <= x[0] < s0 + 1]
        if g:
            w = max(g, key=lambda x: x[2])
            print(f"{s0:4d}s gap {2 * g[0][1] * 1000:.0f}ms worst {w[2]:5.1f} at {w[0]:.2f} ({w[5]:.2f},{w[6]:.2f})  off {np.mean([x[3] for x in g]):5.2f}%  mean {np.mean([x[4] for x in g]):.2f}")
        s0 += 1
