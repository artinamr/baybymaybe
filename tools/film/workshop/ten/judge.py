"""judge.py <clip> <files...>: how each encode shows the gentle slopes, against the sixteen-bit pictures; in codes of the screen's own 255."""
import os, subprocess, sys
sys.path.insert(0, "C:/Nerodyn/tools/pylib")
import numpy as np, cv2
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import encode as E
FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
D = "C:/Nerodyn/story-film/player/ten/"
clip, files = sys.argv[1], sys.argv[2:]
AT = 40; W, H = 1920, 1080
def frames(f, extra=""):
    r = subprocess.run([FF, "-v", "error", "-i", f, "-vf", f"select=eq(n\\,{AT})" + extra, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"], capture_output=True)
    assert r.returncode == 0, r.stderr[-800:]
    return np.frombuffer(r.stdout, "<u2").reshape(H, W, 3).astype(np.float32) / 65535
S = frames(D + clip + ".mkv") * 255
grid = np.linspace(0, 1, 4097); up = E.lift_curve(1.0, grid)
def shown(f, card=True):
    # the planes as the decoder has them, to colours in floats, then the shadows back
    bits = 10 if ("-10-" in f) else 8
    pf = "yuv444p16le"
    r = subprocess.run([FF, "-v", "error", "-i", D + f, "-vf", f"select=eq(n\\,{AT}),zscale=filter=bilinear:matrixin=709:rangein=limited:matrix=gbr:range=full:dither=none,format=gbrp16le", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"], capture_output=True)
    assert r.returncode == 0, r.stderr[-800:]
    a = np.frombuffer(r.stdout, "<u2").reshape(H, W, 3).astype(np.float32) / 65535
    a = np.round(a * 255) / 255 if card else np.round(a * 1023) / 1023  # what the browser makes of it on its way to the card: eight bits a colour; or the planes, handed over by ourselves
    return np.interp(a, up, grid).astype(np.float32) * 255
g = S.mean(2)
# gentle slopes: a 32 px window whose own (smoothed) picture moves by under 3 codes, and is not flat
sm = cv2.GaussianBlur(g, (0, 0), 3)
hi = cv2.dilate(sm, np.ones((33, 33))); lo = cv2.erode(sm, np.ones((33, 33)))
fine = np.abs(g - sm); busy = cv2.blur(fine, (33, 33))
gentle = (hi - lo < 4) & (hi - lo > 0.4) & (busy < 0.35)
dark = g < 60
def jumps(a, k=4):
    m = cv2.blur(a, (k, k), anchor=(k - 1, k // 2)); n = np.roll(m, -k, 1)
    m2 = cv2.blur(a, (k, k), anchor=(k // 2, k - 1)); n2 = np.roll(m2, -k, 0)
    return np.maximum(np.abs(n - m), np.abs(n2 - m2))
js = jumps(g)
print(f"{clip}: gentle slopes on {100*gentle.mean():.1f}% of the picture ({100*(gentle&dark).mean():.1f}% dark)")
print(f"{'':34s}  KB   whole picture  | gentle slopes: error   steps 95%  99%  99.9%  (the pictures themselves {np.percentile(js[gentle],99):.2f})")
crops = []
if gentle.any():
    dens = cv2.blur(gentle.astype(np.float32), (640, 360)); y, x = np.unravel_index(np.argmax(dens[180:-180, 320:-320]), dens[180:-180, 320:-320].shape)
    box = (y, x, y + 360, x + 640)
else: box = (0, 0, 360, 640)
def amp(a):
    c = a[box[0]:box[2], box[1]:box[3]]; r = S[box[0]:box[2], box[1]:box[3]]
    m = np.median(r, (0, 1)); return np.clip((c - m) * 7 + 118, 0, 255).astype(np.uint8)
crops.append(("sixteen bits", amp(S)))
def line(name, a, kb):
    e = a.mean(2); w = np.sqrt(((a - S) ** 2).mean()); psnr = 20 * np.log10(255 / w)
    er = cv2.GaussianBlur(e, (0, 0), 1.5) - cv2.GaussianBlur(g, (0, 0), 1.5)
    j = np.maximum(jumps(e) - js, 0)[gentle]
    print(f"{name:34s} {kb:5.0f}   {psnr:5.2f} dB       |   {np.sqrt((er[gentle]**2).mean()):.3f}          {np.percentile(j,95):.2f}  {np.percentile(j,99):.2f}  {np.percentile(j,99.9):.2f}")
line("8 bits, nothing encoded", np.round(S), 0)
for f in files:
    for card in ((True, False) if "-10-" in f else (True,)):
        a = shown(f, card); line(f.replace(clip + "-", "") + ("" if card else ", its planes"), a, os.path.getsize(D + f) / 1000); crops.append((f, amp(a)))
from PIL import Image
c = 2
s = Image.new("RGB", (c * 646 - 6, -(-len(crops) // c) * 366 - 6), (200, 0, 120))
for i, (_, m) in enumerate(crops): s.paste(Image.fromarray(m), ((i % c) * 646, (i // c) * 366))
s.save(f"C:/Nerodyn/story-film/player/shots/ten-{clip}.png"); print("crop at", box[1], box[0], "seven times the contrast:", [n for n, _ in crops])
