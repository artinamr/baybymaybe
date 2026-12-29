"""
A finished picture, 16 bits deep, kept small: JPEG XL, made by ffmpeg, read back and compared before
anything is thrown away. Needs nothing but numpy and ffmpeg, so the machines can do it as well as the laptop.
Where ffmpeg is: the variable FFMPEG, else the laptop's own copy.
"""
import os
import subprocess

import numpy as np

FF = os.environ.get("FFMPEG") or r"C:\Nerodyn\tools\ffmpeg\ffmpeg-n8.1-latest-win64-gpl-8.1\bin\ffmpeg.exe"
CLOSE = "0.2"        # libjxl's distance: under 1 nobody sees it; at 0.2 a developed picture lies 0.3 of 255 from what it was


def _head(path):
    """Width and height of a jxl, from its first bytes (so that ffprobe is not needed)."""
    b = open(path, "rb").read(64)
    if b[:2] != b"\xff\x0a":                 # in a box: the bare stream begins after jxlc's (or the first jxlp's) head
        for k in (b"jxlc", b"jxlp"):
            i = b.find(k)
            if i >= 0:
                b = open(path, "rb").read(i + 64)[i + 4 + (4 if k == b"jxlp" else 0):]
                break
    n = int.from_bytes(b[2:18], "little")
    at = 0

    def take(k):
        nonlocal at
        v = (n >> at) & ((1 << k) - 1)
        at += k
        return v

    def u32():
        return 1 + take((9, 13, 18, 30)[take(2)])

    if take(1):                              # sizes that are whole eights
        h = 8 * (1 + take(5))
        r = take(3)
        w = 8 * (1 + take(5)) if r == 0 else None
    else:
        h = u32()
        r = take(3)
        w = u32() if r == 0 else None
    if w is None:
        a, b_ = ((1, 1), (12, 10), (4, 3), (3, 2), (16, 9), (5, 4), (2, 1))[r - 1]
        w = h * a // b_
    return w, h


def unpack(path):
    """The picture in a jxl: red green blue, 0..65535."""
    w, h = _head(path)
    r = subprocess.run([FF, "-v", "error", "-i", path, "-pix_fmt", "rgb48le", "-f", "rawvideo", "-"], capture_output=True)
    a = np.frombuffer(r.stdout, "<u2")
    if a.size != w * h * 3:
        raise ValueError(f"{path}: {a.size} numbers for {w} x {h}; {r.stderr[-200:]!r}")
    return a.reshape(h, w, 3)


def pack(a, path, close=CLOSE):
    """`a` (0..1, or 16 bit whole numbers) into `path` (.jxl). True only if it was read back and is the same picture."""
    q = a if a.dtype == np.uint16 else np.clip(a * 65535 + 0.5, 0, 65535).astype(np.uint16)
    h, w = q.shape[:2]
    tmp = path[:-4] + ".tmp.jxl"
    try:
        r = subprocess.run([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{w}x{h}", "-i", "-", "-c:v", "libjxl", "-distance", close, "-effort", "5", "-xyb", "0", tmp],
                           input=np.ascontiguousarray(q).tobytes(), capture_output=True)
        if r.returncode:
            print("pack:", r.stderr[-300:], flush=True)
            return False
        b = unpack(tmp)
        e = float(np.abs(b.astype(np.float32) - q.astype(np.float32)).mean()) / 65535
        if b.shape != q.shape or e > 0.004:
            print(f"pack: off by {e:.4f}", flush=True)
            return False
        os.replace(tmp, path)
        return True
    except (OSError, ValueError) as x:
        print("pack:", x, flush=True)
        return False
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
