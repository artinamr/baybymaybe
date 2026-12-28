"""The film's own conversion as it is now, stage by stage."""
import subprocess, importlib.util, sys
import numpy as np
from PIL import Image
spec = importlib.util.spec_from_file_location("encode", "C:/Nerodyn/wt/story/tools/film/encode.py")
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
f = "C:/Nerodyn/story-film/m1/c/00252.jpg"
a = np.asarray(Image.open(f).convert("RGB"), np.float64) / 255
L = np.array([.2126, .7152, .0722])
def go(name, vf, want, pix="yuv420p", w=1920, h=1080):
    r = subprocess.run([E.tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-i", f, "-frames:v", "1", "-vf", vf, "-f", "rawvideo", "-"], capture_output=True)
    if r.stderr: print(name, r.stderr.decode()[-300:]); return
    if pix == "yuv420p":
        b = np.frombuffer(r.stdout, np.uint8); n = w * h
        got = [b[:n].mean(), b[n:n + n // 4].mean(), b[n + n // 4:].mean()]
    else:
        g, bb, rr = np.frombuffer(r.stdout, "<u2").reshape(3, h, w).astype(float) / 65535 * 255
        got = [rr.mean(), g.mean(), bb.mean()]
    print(f"{name:44s}", np.round(got, 3), "off by", np.round(np.array(got) - want, 3))
m = a.reshape(-1, 3).mean(0) * 255
lif = a * (1 + (1 - a) ** 3)
print("source size", a.shape)
W, H = a.shape[1], a.shape[0]
wide = E.to_sixteen(False)
go("gbrp16 as before", "format=gbrp16le", m, "rgb", W, H)
go("widened", wide.rstrip(","), m, "rgb", W, H)
e = "maxval*(val/maxval)*(1+1.0*pow(1-val/maxval,3))"
lut = f"lutrgb=r='{e}':g='{e}':b='{e}'"
go("widened, lifted", wide + lut, lif.reshape(-1, 3).mean(0) * 255, "rgb", W, H)
go("before, lifted", "format=gbrp16le," + lut, lif.reshape(-1, 3).mean(0) * 255, "rgb", W, H)
y = lif @ L
want = [y.mean() * 219 + 16, ((lif[..., 2] - y) / 1.8556).mean() * 224 + 128, ((lif[..., 0] - y) / 1.5748).mean() * 224 + 128]
go("the film now", E.picture_chain("", False, 1.0), want)

