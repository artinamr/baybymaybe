import subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
NO = {"creationflags": 0x4000}
def pic(f, k, w=1920, h=1080):
    v = f"crop={w}:{h}:0:0,select='eq(n\\,{k})',format=yuv420p10le,zscale=matrixin=709:transferin=709:primariesin=709:rangein=tv:matrix=gbr:transfer=709:primaries=709:range=pc,format=gbrp,format=rgb24"
    r = subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-r", "60", "-i", f, "-vf", v, "-fps_mode", "passthrough", "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, **NO)
    if len(r.stdout) != w * h * 3: sys.exit(r.stderr.decode()[-600:])
    return Image.frombytes("RGB", (w, h), r.stdout)
first, k = sys.argv[1], int(sys.argv[2]); x, y, s = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
rows = [("the plate", f"m-{first}-1920.mkv")] + [(f"{c} {q}", f"s-{first}-1920-{c}-set-{q}.{e}") for c, e, q in (("hevc", "hevc", 29), ("hevc", "hevc", 26), ("av1", "ivf", 44), ("av1", "ivf", 41), ("h264", "h264", 27), ("h264", "h264", 24))]
Z = 2
tiles = []
for name, f in rows:
    c = pic(f, k).crop((x, y, x + s, y + s)).resize((s * Z, s * Z), Image.BICUBIC)
    # (Lifted back is what the page shows: x * (1 + (1 - x)^3) undone.)
    X = np.linspace(0, 1, 4096); L = X * (1 + (1 - X) ** 3); a = np.asarray(c, float) / 255
    c = Image.fromarray(np.uint8(np.interp(a, L, X) * 255 + 0.5)); ImageDraw.Draw(c).text((6, 4), name, fill=(255, 60, 60)); tiles.append(c)
W = 4
im = Image.new("RGB", (W * s * Z + (W - 1) * 6, 2 * s * Z + 6), "white")
for i, t in enumerate(tiles): im.paste(t, ((i % W) * (s * Z + 6), (i // W) * (s * Z + 6)))
im.save("floorlook.png"); print(im.size)
