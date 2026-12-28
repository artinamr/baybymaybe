"""
From frames with gaps to a smooth film: every missing picture between two rendered ones is
worked out by RIFE on the laptop's graphics chip (and its depth picture with it).

    python tools/smooth.py <dir with <ms>.jpg|png and <ms>.z.png> <out dir> <fps> [from to] [only=c|z]

Writes <out>/c/<frame>.jpg|png and <out>/z/<frame>.png, numbered at <fps>. The gaps may differ
from stretch to stretch. Carries on where it stopped. names=60 : the names are frames at 60 a
second (five digits), not milliseconds.
"""
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image

RIFE = r"C:\Nerodyn\tools\rife\rife-ncnn-vulkan-20221029-windows"
only = next((a[5:] for a in sys.argv if a.startswith("only=")), "cz")
UNIT = float(next((a[6:] for a in sys.argv if a.startswith("names=")), 1000))
DIG = 6 if UNIT == 1000 else 5
sys.argv = [a for a in sys.argv if "=" not in a]
src, out, fps = sys.argv[1], sys.argv[2], float(sys.argv[3])
lo, hi = (float(sys.argv[4]), float(sys.argv[5])) if len(sys.argv) > 5 else (-1.0, 1e9)
os.makedirs(out + "/c", exist_ok=True)
os.makedirs(out + "/z", exist_ok=True)
ext = next(f.split(".")[-1] for f in sorted(os.listdir(src)) if not f.endswith(".z.png") and f[:1].isdigit())
T = sorted(int(f.split(".")[0]) for f in os.listdir(src) if f.endswith("." + ext) and not f.endswith(".z.png") and f[:1].isdigit())
T = [t for t in T if lo <= t / UNIT <= hi]
deep = os.path.exists(f"{src}/{T[0]:0{DIG}d}.z.png")

# Stretches of even spacing.
runs, a = [], 0
for i in range(1, len(T)):
    if i + 1 == len(T) or T[i + 1] - T[i] != T[i] - T[i - 1]:
        runs.append((a, i))
        a = i
tmp = os.path.join(out, "tmp" + only)
kinds = [k for k in (("c", "z") if deep else ("c",)) if k in only]


def link(a, b):
    try:
        os.link(a, b)
    except OSError:
        shutil.copy(a, b)


def go(names, n, dst, grey):
    """names: the pictures in order; n: how many to write; -> list of files"""
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp + "/i")
    os.makedirs(tmp + "/o")
    for i, f in enumerate(names):
        if grey:
            Image.open(f).convert("RGB").save(f"{tmp}/i/{i:06d}.png", compress_level=1)
        else:
            link(f, f"{tmp}/i/{i:06d}.{ext}")
    e = "png" if grey else ext
    r = subprocess.run([RIFE + r"\rife-ncnn-vulkan.exe", "-i", os.path.abspath(tmp + "/i"), "-o", os.path.abspath(tmp + "/o"), "-m", RIFE + r"\rife-v4.6", "-n", str(n), "-f", f"%08d.{e}", "-j", "2:2:3"], capture_output=True, text=True)
    got = sorted(os.listdir(tmp + "/o"))
    if len(got) < n:
        sys.exit(f"RIFE wrote {len(got)} of {n}\n{r.stderr[-600:]}")
    return [f"{tmp}/o/{g}" for g in got]


for a, b in runs:
    t0, st = T[a], T[a + 1] - T[a]
    # In pieces, so a stop costs little and the names stay in step.
    piece = 60
    for s in range(a, b, piece):
        e = min(b, s + piece)
        first = int(np.ceil(T[s] / UNIT * fps - 1e-6))
        last = int(np.ceil(T[e] / UNIT * fps - 1e-6)) - 1 + (1 if e == len(T) - 1 else 0)
        if last < first or all(os.path.exists(f"{out}/{q}/{k:05d}.{ext if q == 'c' else 'png'}") for k in range(first, last + 1) for q in kinds):
            continue
        k = st / UNIT * fps                         # pictures out for each one in
        if abs(k - 1) < 1e-6:
            for i in range(s, e + (1 if e == len(T) - 1 else 0)):
                f = int(round(T[i] / UNIT * fps))
                if "c" in kinds:
                    shutil.copy(f"{src}/{T[i]:0{DIG}d}.{ext}", f"{out}/c/{f:05d}.{ext}")
                if "z" in kinds:
                    shutil.copy(f"{src}/{T[i]:0{DIG}d}.z.png", f"{out}/z/{f:05d}.png")
            continue
        # RIFE's i-th of n lies at i * count / n among the ones in: so n = count * k must be whole.
        idx = list(range(s, e + 1))
        while abs(len(idx) * k - round(len(idx) * k)) > 1e-6:
            idx.append(idx[-1])
        n = int(round(len(idx) * k))
        shift = first - T[s] / UNIT * fps            # (where the first whole frame lies after the first picture)
        if abs(shift) > 1e-3:
            sys.exit(f"{T[s]} ms does not start on a frame at {fps} a second")
        for kind in kinds:
            names = [f"{src}/{T[i]:0{DIG}d}.{ext}" if kind == "c" else f"{src}/{T[i]:0{DIG}d}.z.png" for i in idx]
            got = go(names, n, None, kind == "z")
            for j in range(first, last + 1):
                g = got[j - first]
                if kind == "z":
                    Image.open(g).convert("L").save(f"{out}/z/{j:05d}.png", compress_level=1)
                else:
                    os.replace(g, f"{out}/c/{j:05d}.{ext}")
        print(f"{T[s] / UNIT:.2f} to {T[e] / UNIT:.2f} s", flush=True)
shutil.rmtree(tmp, ignore_errors=True)
print("DONE", len(os.listdir(out + "/c")), "pictures")
