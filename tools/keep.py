"""
ROOM ON THE DISK. A finished full-size plate is 8 MB as a 16 bit png; kept as JPEG XL it is 1.1 MB
and develops to the same picture (0.3 of 255 apart on average).

    python tools/keep.py <dir of plates>      every <name>.png becomes <name>.jxl, is read back and compared, and only then the png goes

`read(path)` reads either (give it the name with .png or without an ending).
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.append(r"C:\Nerodyn\tools\pylib")
import cv2
import numpy as np

FF = r"C:\Nerodyn\tools\ffmpeg\ffmpeg-n8.1-latest-win64-gpl-8.1\bin\ffmpeg.exe"
PR = FF.replace("ffmpeg.exe", "ffprobe.exe")


def size(path):
    r = subprocess.run([PR, "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True)
    return tuple(int(x) for x in r.stdout.strip().strip(",").split(",")[:2])


def read(path):
    """A plate, 0..1, red green blue: the png if it is there, else the jxl."""
    p = re.sub(r"\.(png|jxl)$", "", path)
    if os.path.exists(p + ".png"):
        a = cv2.imread(p + ".png", cv2.IMREAD_UNCHANGED)
        return a[..., ::-1].astype(np.float32) / 65535
    w, h = size(p + ".jxl")
    r = subprocess.run([FF, "-v", "error", "-i", p + ".jxl", "-pix_fmt", "rgb48le", "-f", "rawvideo", "-"], capture_output=True)
    return np.frombuffer(r.stdout, "<u2").reshape(h, w, 3).astype(np.float32) / 65535


def names(d):
    """The plates in a folder, by name, whichever way they are kept."""
    return sorted({f.split(".")[0] for f in os.listdir(d) if re.match(r"n?\d+\.(png|jxl)$", f)})


def keep(p):
    q = re.sub(r"\.png$", ".jxl", p)
    r = subprocess.run([FF, "-v", "error", "-y", "-i", p, "-c:v", "libjxl", "-distance", "0.15", "-effort", "5", "-xyb", "0", q + ".tmp.jxl"], capture_output=True, text=True)
    if r.returncode:
        return p, r.stderr[-200:]
    a = cv2.imread(p, cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float32) / 65535
    os.replace(q + ".tmp.jxl", q)
    w, h = size(q)
    raw = subprocess.run([FF, "-v", "error", "-i", q, "-pix_fmt", "rgb48le", "-f", "rawvideo", "-"], capture_output=True).stdout
    b = np.frombuffer(raw, "<u2").reshape(h, w, 3).astype(np.float32) / 65535
    e = float(np.abs(a - b).mean())
    if a.shape != b.shape or e > 0.004:
        os.remove(q)
        return p, f"off by {e:.4f}"
    os.remove(p)
    return p, None


if __name__ == "__main__":
    d = sys.argv[1]
    fs = [os.path.join(d, f) for f in sorted(os.listdir(d)) if re.match(r"n?\d+\.png$", f)]
    with ThreadPoolExecutor(3) as ex:
        bad = [r for r in ex.map(keep, fs) if r[1]]
    print(len(fs) - len(bad), "kept small,", len(bad), "left as they were", bad[:3])
