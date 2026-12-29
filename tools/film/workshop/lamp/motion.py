"""motion.py <first picture> [n]: what the lamp's true light would add to the film if it had its surfaces in motion too. Two strips more under a coded picture
(matt colour and facing, 480 x 270 each, cut into four): made here from the preview's own pictures and depth, 30 a second. Bytes with and without, by codec."""
import os, subprocess, sys, tempfile
sys.path.append("C:/Nerodyn/tools/pylib")
import cv2, numpy as np
from PIL import Image
P = "C:/Nerodyn/story-film/player/p3/"; FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"; OUT = "C:/Nerodyn/story-film/player/lamp/motion/"
os.makedirs(OUT, exist_ok=True)
a, n = int(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 96
def strip(x):  # 270 x 480 -> 72 x 1920
    out = np.zeros((72, 1920) + x.shape[2:], np.uint8) + 128
    for k in range(4):
        r = x[68 * k : 68 * k + 68]; out[: len(r), 480 * k : 480 * k + 480] = r
    return out
def surfaces(pic, z):
    small = cv2.resize(pic, (480, 270), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    lum = cv2.GaussianBlur(small.max(-1), (0, 0), 24)[..., None]
    matt = np.clip(small / (lum * 2 + .05), 0, 1)  # (the picture without its light, roughly)
    d = 0.7 * (90 / 0.7) ** (1 - z.astype(np.float32) / 255); d = cv2.GaussianBlur(d, (0, 0), 1)
    f = 0.5 / 0.42; y, x = np.mgrid[0:270, 0:480].astype(np.float32)
    p = np.stack([(x / 480 - .5) / f * d, (y / 270 - .5) / f * d * 270 / 480, d], -1)
    m = np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)); m /= np.linalg.norm(m, axis=-1, keepdims=True) + 1e-9
    return np.uint8(matt * 255), np.uint8(np.clip(m * .5 + .5, 0, 1) * 255)
made = {k: open(OUT + k + ".rgb", "wb") for k in ("base", "more")}
for i in range(a, a + n):
    pic = np.asarray(Image.open(P + f"c/{i:05d}.jpg").convert("RGB")); z = np.asarray(Image.open(P + f"z/{i:05d}.png").convert("L").resize((480, 270), Image.BILINEAR))
    big = cv2.resize(pic, (1920, 1080), interpolation=cv2.INTER_CUBIC); s, f = surfaces(pic, z)
    base = np.concatenate([big, strip(np.repeat(z[..., None], 3, -1))])
    made["base"].write(base.tobytes()); made["more"].write(np.concatenate([base, strip(s), strip(f)]).tobytes())
    if i == a: Image.fromarray(np.concatenate([base, strip(s), strip(f)])[1060:]).save(OUT + "look.png")
for f in made.values(): f.close()
enc = {
    "h264": (["-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "25", "-g", "24", "-bf", "0", "-x264-params", "aq-mode=3"], ".264"),
    "hevc": (["-pix_fmt", "yuv420p10le", "-c:v", "libx265", "-preset", "medium", "-crf", "24", "-x265-params", "keyint=24:min-keyint=24:bframes=0:log-level=error"], ".hevc"),
    "av1": (["-pix_fmt", "yuv420p10le", "-c:v", "libsvtav1", "-preset", "7", "-crf", "38", "-g", "32", "-svtav1-params", "pred-struct=1"], ".ivf"),
}
for c, (args, ext) in enc.items():
    size = {}
    for k, h in (("base", 1152), ("more", 1296)):
        o = OUT + f"{a}-{c}-{k}{ext}"
        subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"1920x{h}", "-r", "30", "-i", OUT + k + ".rgb", "-threads", "3", *args, o], check=True, creationflags=0x4000)
        size[k] = os.path.getsize(o)
    print(f"{a} {c}: {size['base'] / 1e3:.0f} KB, with the strips {size['more'] / 1e3:.0f} KB: {100 * (size['more'] / size['base'] - 1):.0f}% more, {(size['more'] - size['base']) / n:.0f} bytes a picture", flush=True)
for k in made: os.remove(OUT + k + ".rgb")
