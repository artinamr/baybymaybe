import subprocess, importlib.util
import numpy as np
from PIL import Image
spec = importlib.util.spec_from_file_location("encode", "C:/Nerodyn/wt/story/tools/film/encode.py")
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
D = "C:/Nerodyn/story-film/player/avif/"
FF = E.tool("ffmpeg")
v = [0, 1, 16, 64, 128, 200, 254, 255]
# a 16-bit PNG of the same steps
a = np.zeros((3, 64, 512), "<u2")
for i, k in enumerate(v): a[:, :, i * 64:i * 64 + 64] = k * 257
subprocess.run([FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "gbrp16le", "-s", "512x64", "-i", "-", "-frames:v", "1", "-pix_fmt", "rgb48be", D + "steps16.png"], input=a.tobytes())
for name, pix in (("steps8.mkv", "yuv420p"), ("steps10.mkv", "yuv420p10le")):
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", D + "steps16.png", "-vf", f"zscale=matrixin=gbr:rangein=full:matrix=709:range=limited:transferin=709:transfer=709:primariesin=709:primaries=709,format={pix}", "-c:v", "ffv1", "-colorspace", "bt709", "-color_range", "tv", D + name])
K = 65535 / 65280
def mix(k): return f"colorchannelmixer=rr={k:.9f}:gg={k:.9f}:bb={k:.9f},"
e = "maxval*(val/maxval)*(1+1.0*pow(1-val/maxval,3))"
lut = f"lutrgb=r='{e}':g='{e}':b='{e}',"
want = np.array(v) / 255; lifted = want * (1 + (1 - want) ** 3) * 255
def see(f, vf):
    r = subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-i", D + f, "-frames:v", "1", "-vf", vf.rstrip(","), "-f", "rawvideo", "-"], capture_output=True)
    if r.stderr: return r.stderr.decode()[-200:]
    b = np.frombuffer(r.stdout, "<u2").reshape(3, 64, 512)
    return [round(int(b[0, 32, i * 64 + 32]) / 257, 2) for i in range(8)]
print("wanted, lifted".ljust(40), lifted.round(2).tolist())
for f in ("steps.png", "steps.jpg"):
    print(f, "gain only".ljust(28), see(f, "format=gbrp16le," + mix(K)))
    print(f, "lift, gain".ljust(28), see(f, "format=gbrp16le," + lut + mix(K)))
print("steps16.png", "as it is".ljust(26), see("steps16.png", "format=gbrp16le"))
print("steps16.png", "down, lift, gain".ljust(26), see("steps16.png", "format=gbrp16le," + mix(1 / K) + lut + mix(K)))
for f in ("steps8.mkv", "steps10.mkv"): print(f, "as it is".ljust(28), see(f, "format=gbrp16le"))
