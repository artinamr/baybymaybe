"""
THE VIEW OUT OF THE GREAT DOOR, put together once and kept in film/tex: gulfmake.py <folder with gulfsky.py's parts> [sky]

The parts (sky_<name>.exr, land.exr, land_z.exr) come from a free machine: farm.py send ev1 3 "run=film/gulfsky.py out=out sky=...".
"""
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "film"))
import gulf as G

FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/"


def read(p):
    """An .exr, by ffmpeg (OpenCV here cannot read the small ones)."""
    pf, w, h = [subprocess.run([FF + "ffprobe.exe", "-v", "error", "-show_entries", "stream=" + k, "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip().strip(",") for k in ("pix_fmt", "width", "height")]
    w, h = int(w), int(h)
    raw = subprocess.run([FF + "ffmpeg.exe", "-v", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", pf, "-"], capture_output=True, check=True).stdout
    ty = np.float16 if "f16" in pf else np.float32
    b = np.frombuffer(raw, ty).astype(np.float32)
    n = len(b) // (w * h)
    if pf.startswith("gbr"):
        a = b.reshape(n, h, w)
        return np.stack([a[2], a[0], a[1]] + ([a[3]] if n == 4 else []), -1)
    return b.reshape(h, w, n)


if __name__ == "__main__":
    D, sky = sys.argv[1], (sys.argv[2:] or ["flamingo_pan"])[0]
    G.read = read
    st = G.Still(f"{D}/sky_{sky}.exr", f"{D}/land.exr", f"{D}/land_z.exr", tone=dict(calm=0.80, haze=0.75, thick=1.15), mist=1.6)      # (a quiet evening: the clouds only just there)
    T = os.path.join(HERE, "..", "film", "tex")
    np.save(os.path.join(T, "gulf_band.npy"), st.band.astype(np.float32))
    # Half floats, and an .exr any reader takes: ffmpeg writes it (rows from the top, planes green, blue, red).
    a = np.minimum(st.pic, 64).astype(np.float32)
    h, w = a.shape[:2]
    subprocess.run([FF + "ffmpeg.exe", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gbrpf32le", "-s", f"{w}x{h}", "-i", "-", "-c:v", "exr", "-format", "half", "-compression", "zip16", os.path.join(T, "gulf.exr")],
                   input=np.stack([a[..., 1], a[..., 2], a[..., 0]]).tobytes(), check=True)
    b = read(os.path.join(T, "gulf.exr"))
    print(a.shape, "kept to", float(np.abs(b - a).max() / a.max()), os.path.getsize(os.path.join(T, "gulf.exr")) // 1000, "KB")
