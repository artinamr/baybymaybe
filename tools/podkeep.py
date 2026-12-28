"""
On the rented machine: every finished plate <name>.png becomes <name>.jxl (a seventh of the size),
is read back and compared, and only then the png goes. As tools/keep.py, with nothing but numpy,
OpenImageIO (Blender's own) and ffmpeg.

    FFMPEG=... python podkeep.py <dir>
"""
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

FF = os.environ["FFMPEG"]
d = sys.argv[1]


def one(f):
    p = os.path.join(d, f)
    q = p[:-4] + ".jxl"
    import OpenImageIO as oiio

    r = subprocess.run([FF, "-v", "error", "-y", "-i", p, "-c:v", "libjxl", "-distance", "0.15", "-effort", "5", "-xyb", "0", q + ".tmp.jxl"], capture_output=True, text=True)
    if r.returncode:
        return f"{f}: {r.stderr[-200:]}"
    i = oiio.ImageInput.open(p)
    s = i.spec()
    a = i.read_image(0, 0, 0, 3, "uint16").reshape(s.height, s.width, 3).astype(np.float32) / 65535
    i.close()
    raw = subprocess.run([FF, "-v", "error", "-i", q + ".tmp.jxl", "-pix_fmt", "rgb48le", "-f", "rawvideo", "-"], capture_output=True).stdout
    b = np.frombuffer(raw, "<u2")
    if b.size != a.size or np.abs(a - b.reshape(a.shape).astype(np.float32) / 65535).mean() > 0.004:
        os.remove(q + ".tmp.jxl")
        return f"{f}: not the same picture"
    os.replace(q + ".tmp.jxl", q)
    os.remove(p)
    return None


fs = [f for f in sorted(os.listdir(d)) if re.match(r"n?\d+\.png$", f) and time.time() - os.path.getmtime(os.path.join(d, f)) > 3]
with ThreadPoolExecutor(2) as ex:
    bad = [b for b in ex.map(one, fs) if b]
print(len(fs), "kept", *bad[:3])
