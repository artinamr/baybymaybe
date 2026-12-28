"""An AVIF from light and colour worked out here: exact on the average, dithered. Against Pillow's, for size and truth."""
import io, subprocess, sys, time, importlib.util
import numpy as np
from PIL import Image
spec = importlib.util.spec_from_file_location("encode", "C:/Nerodyn/wt/story/tools/film/encode.py")
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
D = "C:/Nerodyn/story-film/player/avif/"
png = "C:/Nerodyn/story-film/player/rest/8400.png"
r = subprocess.run([E.tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-i", png, "-frames:v", "1", "-vf", "format=rgb48le", "-f", "rawvideo", "-"], capture_output=True)
a = np.frombuffer(r.stdout, "<u2").reshape(1620, 2880, 3).astype(np.float32) / 65535
a = a * (1 + (1 - a) ** 3)
Y = a @ np.array([.2126, .7152, .0722], np.float32)
half = a.reshape(810, 2, 1440, 2, 3).mean((1, 3)); y2 = half @ np.array([.2126, .7152, .0722], np.float32)
cb, cr = (half[..., 2] - y2) / 1.8556 + 128 / 255, (half[..., 0] - y2) / 1.5748 + 128 / 255
rng = np.random.default_rng(5)
q = lambda p, k=1.0: np.uint8(np.clip(np.floor(p * 255 + 0.5 + (rng.random(p.shape, np.float32) - rng.random(p.shape, np.float32)) * 0.5 * k), 0, 255))
raw = q(Y).tobytes() + q(cb).tobytes() + q(cr).tobytes()
def ycc(x):
    x = x.astype(np.float64)[:, :2200].reshape(-1, 3).mean(0); y = x @ [.2126, .7152, .0722]
    return np.array([y, (x[2] - y) / 1.8556, (x[0] - y) / 1.5748])
want = ycc(a * 255)
for crf in (18, 24, 30):
    f = f"{D}own-{crf}.avif"
    t = time.time()
    r = subprocess.run([E.tool("ffmpeg"), "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-color_range", "pc", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "iec61966-2-1", "-s", "2880x1620", "-i", "-",
                        "-frames:v", "1", "-c:v", "libaom-av1", "-still-picture", "1", "-crf", str(crf), "-b:v", "0", "-cpu-used", "4", "-aom-params", "tune=ssim:enable-chroma-deltaq=0", "-pix_fmt", "yuv420p", "-color_range", "pc", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "iec61966-2-1", "-f", "avif", f], input=raw, capture_output=True)
    if r.stderr: print(r.stderr.decode()[-500:])
    d = np.asarray(Image.open(f).convert("RGB"))
    n = len(open(f, "rb").read())
    m = float(np.sqrt(((d.astype(float) - a * 255)[:, :2200] ** 2).mean()))
    print(f"own, crf {crf}: {n / 1024:.0f} KB in {time.time() - t:.1f} s, off by {(ycc(d) - want).round(3)}, rms {m:.2f}")
g = np.uint8(np.clip(a * 255 + .5, 0, 255))
for ql in (62, 75):
    b = io.BytesIO(); Image.fromarray(g).save(b, "AVIF", quality=ql, speed=4, subsampling="4:2:0")
    d = np.asarray(Image.open(b).convert("RGB")); m = float(np.sqrt(((d.astype(float) - a * 255)[:, :2200] ** 2).mean()))
    print(f"Pillow, quality {ql}: {len(b.getvalue()) / 1024:.0f} KB, off by {(ycc(d) - want).round(3)}, rms {m:.2f}")
