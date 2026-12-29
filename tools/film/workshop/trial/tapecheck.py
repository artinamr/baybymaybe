# tapecheck.py <tape.mp4> <folder of pictures> <n,n,..>: is each picture of the fallback the one it should be, and as light?
import sys, subprocess, io, glob, os
import numpy as np
from PIL import Image
F = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
tape, folder, ns = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3].split(",")]
files = sorted(glob.glob(folder + "/*.jpg") + [f for f in glob.glob(folder + "/*.png") if ".z." not in f])
def tapeframe(n):
    r = subprocess.run([F, "-v", "error", "-i", tape, "-vf", f"select=eq(n\\,{n}),format=yuv420p10le,zscale=w=640:h=360:filter=spline36:matrixin=709:rangein=limited:transferin=709:primariesin=709:matrix=gbr:range=full:transfer=709:primaries=709,format=gbrp16le,format=rgb48le", "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.uint16).reshape(360, 640, 3).astype(float) / 257
def own(i):
    return np.asarray(Image.open(files[i]).convert("RGB").resize((640, 360), Image.LANCZOS)).astype(float)
for n in ns:
    a = tapeframe(n)
    d = [np.abs(a - own(min(len(files) - 1, max(0, n + k)))).mean() for k in range(-3, 4)]
    k = int(np.argmin(d)) - 3
    b = own(n)
    mse = ((a - b) ** 2).mean()
    print(f"{n}: nearest is {k:+d}; mean {a.mean():.2f} against {b.mean():.2f}; {10 * np.log10(255 ** 2 / mse):.1f} dB; colour", (a - b).reshape(-1, 3).mean(0).round(2))
