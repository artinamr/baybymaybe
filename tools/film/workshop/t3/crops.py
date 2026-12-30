"""crops.py <first> <picture n> <x,y,w,h at 2560 wide> <zoom> <out.jpg> <tag> ...: the same piece of a picture out of several encodes (and the plate: "ref"), as a 2560 wide window shows it."""
import subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw
FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
first, n, box, zoom, out = sys.argv[1:6]
x, y, w, h = map(int, box.split(",")); zoom = int(zoom)
SUF = {"h264": "h264", "hevc": "hevc", "av1": "ivf"}
tiles = []
for tag in sys.argv[6:]:
    if tag == "ref":
        src, W = f"m-{first}-2560.mkv", 2560
    else:
        # (Out of measure.py: codec-width-quality; out of study.py: width-codec-name-quality.)
        a = tag.split("-")
        c, W, src = (a[0], int(a[1]), f"e-{first}-{tag}.{SUF[a[0]]}") if a[0] in SUF else (a[1], int(a[0]), f"s-{first}-{tag}.{SUF[a[1]]}")
    H = W * 9 // 16
    up = "" if W == 2560 else ",zscale=w=2560:h=1440:filter=bicubic:param_a=0:param_b=0.5"
    # (The lift taken back, roughly as the page does it: a picture to judge by eye.)
    f = f"select='eq(n,{n})',crop={W}:{H}:0:0{up},crop={w}:{h}:{x}:{y},format=yuv420p10le,zscale=matrixin=709:rangein=limited:primariesin=709:transferin=709:range=full:matrix=gbr:primaries=709:transfer=709,format=gbrp,format=rgb24"
    raw = subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-i", src, "-vf", f, "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, creationflags=0x4000).stdout
    im = Image.frombytes("RGB", (w, h), raw)
    k = [0] * 256
    # x = d(1 + (1-d)^3) turned round
    inv = [0.0] * 256
    for i in range(256):
        lo, hi = 0.0, 1.0
        for _ in range(30):
            m = (lo + hi) / 2
            if m * (1 + (1 - m) ** 3) < i / 255: lo = m
            else: hi = m
        inv[i] = lo
    im = im.point([round(255 * v) for v in inv] * 3)
    if __import__("os").environ.get("SAT"): im = __import__("PIL.ImageEnhance").ImageEnhance.Color(im).enhance(float(__import__("os").environ["SAT"]))
    im = im.resize((w * zoom, h * zoom), Image.NEAREST)
    ImageDraw.Draw(im).text((8, 6), tag, fill=(255, 80, 60))
    tiles.append(im)
cols = 2
W, H = w * zoom, h * zoom
sheet = Image.new("RGB", (cols * W + 8, ((len(tiles) + 1) // cols) * (H + 8)), (128, 0, 0))
for i, t in enumerate(tiles):
    sheet.paste(t, ((i % cols) * (W + 8), (i // cols) * (H + 8)))
sheet.save(out, quality=95)
print(sheet.size)
