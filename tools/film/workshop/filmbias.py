"""The film's own conversion: is its light right on the average, with each way of dithering?"""
import subprocess, importlib.util
import numpy as np
from PIL import Image
spec = importlib.util.spec_from_file_location("encode", "C:/Nerodyn/wt/story/tools/film/encode.py")
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
f = "C:/Nerodyn/story-film/m1/c/00252.jpg"
a = np.asarray(Image.open(f).convert("RGB"), np.float64) / 255
a = a * (1 + (1 - a) ** 3)
y = a @ [.2126, .7152, .0722]
want = [y.mean() * 219 + 16, ((a[..., 2] - y) / 1.8556).mean() * 224 + 128, ((a[..., 0] - y) / 1.5748).mean() * 224 + 128]
e = "maxval*(val/maxval)*(1+1.0*pow(1-val/maxval,3))"
lut = f"lutrgb=r='{e}':g='{e}':b='{e}'"
def go(name, vf, pix="yuv420p", w=1920, h=1080):
    r = subprocess.run([E.tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-i", f, "-frames:v", "1", "-vf", vf, "-f", "rawvideo", "-"], capture_output=True)
    if r.stderr: print(name, r.stderr.decode()[-300:]); return
    b = np.frombuffer(r.stdout, np.uint8)
    n = w * h
    got = [b[:n].mean(), b[n:n + n // 4].mean(), b[n + n // 4:].mean()]
    print(f"{name:34s} off by", np.round(np.array(got) - want, 3), "of the video's own steps")
Z = "zscale=w=1920:h=1080:filter=spline36:matrix=709:primaries=709:transfer=709:range=limited:rangein=full:primariesin=709:transferin=709:dither={d},format=yuv420p"
for d in ("error_diffusion", "none", "ordered", "random"):
    go("jpg > gbrp16 > lift > zscale " + d, f"format=gbrp16le,{lut}," + Z.format(d=d))
go("in floats, error_diffusion", f"format=gbrp16le,{lut},format=gbrpf32le," + Z.format(d="error_diffusion"))
