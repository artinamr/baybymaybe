import subprocess, importlib.util
import numpy as np
from PIL import Image
spec = importlib.util.spec_from_file_location("encode", "C:/Nerodyn/wt/story/tools/film/encode.py")
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
D = "C:/Nerodyn/story-film/player/avif/"
a = np.zeros((64, 512, 3), np.uint8)
v = [0, 1, 16, 64, 128, 200, 254, 255]
for i, k in enumerate(v): a[:, i * 64:i * 64 + 64] = k
Image.fromarray(a).save(D + "steps.png"); Image.fromarray(a).save(D + "steps.jpg", quality=100, subsampling=0)
for f in ("steps.png", "steps.jpg"):
    for name, vf in (("format=gbrp16le", "format=gbrp16le"), ("gbrp, zscale", "format=gbrp,zscale=range=full:rangein=full,format=gbrp16le"), ("scale full", "scale=flags=accurate_rnd+full_chroma_int:in_range=pc:out_range=pc,format=gbrp16le")):
        r = subprocess.run([E.tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-i", D + f, "-frames:v", "1", "-vf", vf, "-f", "rawvideo", "-"], capture_output=True)
        b = np.frombuffer(r.stdout, "<u2").reshape(3, 64, 512)
        print(f"{f} {name:16s}", [int(b[0, 32, i * 64 + 32]) for i in range(8)], r.stderr.decode()[-200:])
print("exact".ljust(27), [k * 257 for k in v])
