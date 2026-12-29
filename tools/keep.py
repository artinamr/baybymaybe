"""
ROOM ON THE DISK. A plate as a 16 bit png is 8 MB (1920 wide) or 20 MB (2880); kept as JPEG XL it is a
tenth of that and develops to the same picture (0.3 of 255 apart on average).

    python tools/keep.py <dir of plates>      every <name>.png becomes <name>.jxl, is read back and compared, and only then the png goes

`read(path)` reads either (give it the name with .png or without an ending).
"""
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.append(r"C:\Nerodyn\tools\pylib")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "film"))
import cv2
import numpy as np

import pack


def read(path):
    """A plate, 0..1, red green blue: the png if it is there, else the jxl."""
    p = re.sub(r"\.(png|jxl)$", "", path)
    if os.path.exists(p + ".png"):
        return cv2.imread(p + ".png", cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float32) / 65535
    return pack.unpack(p + ".jxl").astype(np.float32) / 65535


def names(d):
    """The plates in a folder, by name, whichever way they are kept."""
    return sorted({f.split(".")[0] for f in os.listdir(d) if re.match(r"-?n?\d+\.(png|jxl)$", f)})


def keep(p):
    a = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    if a is None or a.dtype != np.uint16 or not pack.pack(a[..., ::-1], re.sub(r"\.png$", ".jxl", p)):
        return p, False
    os.remove(p)
    return p, True


if __name__ == "__main__":
    d = sys.argv[1]
    fs = [os.path.join(d, f) for f in sorted(os.listdir(d)) if re.match(r"-?n?\d+\.png$", f)]
    with ThreadPoolExecutor(3) as ex:
        bad = [p for p, ok in ex.map(keep, fs) if not ok]
    for p in bad:
        print("NOT KEPT", p)
    print(len(fs) - len(bad), "plates kept as jxl,", len(bad), "left as they are")
