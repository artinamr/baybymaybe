"""Where a still's colour drifts: after ffmpeg's lift and dither, and after the AVIF."""
import glob, io, subprocess, importlib.util
import numpy as np
from PIL import Image
spec = importlib.util.spec_from_file_location("encode", "C:/Nerodyn/wt/story/tools/film/encode.py")
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
png = "C:/Nerodyn/story-film/player/rest/8400.png"
def ycc(a):
    a = a.astype(np.float64).reshape(-1, 3).mean(0) if a.ndim == 3 else a
    y = a @ [.2126, .7152, .0722]
    return np.array([y, (a[2] - y) / 1.8556, (a[0] - y) / 1.5748])
src = np.asarray(Image.open(png).convert("RGB"))[:, :2200]
x = src / 255; lifted = x * (1 + (1 - x) ** 3) * 255
print("source, lifted:", ycc(lifted).round(3))
def rgb(chain, w=2880, h=1620):
    r = subprocess.run([E.tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-i", png, "-frames:v", "1", "-vf", chain, "-f", "rawvideo", "-"], capture_output=True)
    if r.stderr: print(r.stderr.decode()[-300:])
    return np.frombuffer(r.stdout, np.uint8).reshape(h, w, 3)
e = "maxval*(val/maxval)*(1+1.0*pow(1-val/maxval,3))"
lut = f"lutrgb=r='{e}':g='{e}':b='{e}'"
for name, chain in [("16 bit, lift, zscale dither", f"format=gbrp16le,{lut},zscale=w=2880:h=1620:filter=spline36:dither=error_diffusion,format=gbrp,format=rgb24"),
                    ("the same, no lift", "format=gbrp16le,zscale=w=2880:h=1620:filter=spline36:dither=error_diffusion,format=gbrp,format=rgb24"),
                    ("lift, format only", f"format=gbrp16le,{lut},format=gbrp,format=rgb24")]:
    g = rgb(chain)[:, :2200]
    ref = lifted if "no lift" not in name else src
    print(f"{name}: off by {(ycc(g) - ycc(ref)).round(3)}")
g = rgb(f"format=gbrp16le,{lut},zscale=w=2880:h=1620:filter=spline36:dither=error_diffusion,format=gbrp,format=rgb24")
for ss in ("4:2:0", "4:4:4"):
    b = io.BytesIO(); Image.fromarray(g).save(b, "AVIF", quality=62, speed=6, subsampling=ss)
    d = np.asarray(Image.open(b).convert("RGB"))
    print(f"AVIF {ss}: {len(b.getvalue()) / 1024:.0f} KB, off by {(ycc(d[:, :2200]) - ycc(g[:, :2200])).round(3)} from what went in")
