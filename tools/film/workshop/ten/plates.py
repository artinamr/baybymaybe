"""
plates.py <a real plate.png> <out folder> <first film frame> <how many> [zoom at the end] [dx dy, parts of the width]: made-up plates of the final film's kind
(<frame>.jxl, sixteen bits, logarithmic, <frame>.z.png beside), a slow camera move over a real one. To try the encoder on before the real ones are here.
"""
import os, subprocess, sys
sys.path.insert(0, "C:/Nerodyn/tools/pylib")
import cv2, numpy as np
src, out, first, n = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
zoom, dx, dy = [float(x) for x in (sys.argv[5:8] + ["1.06", "0.03", "0.01"][len(sys.argv[5:8]):])]
os.makedirs(out, exist_ok=True)
a = cv2.imread(src, cv2.IMREAD_UNCHANGED); z = cv2.imread(src.replace(".png", ".z.png"), cv2.IMREAD_UNCHANGED)
if z.ndim > 2: z = z[..., 0]
W, H = 1920, 1080
def frame(im, w, h, k):
    s = 1 + (zoom - 1) * k; ih, iw = im.shape[:2]; q = iw / w
    m = np.array([[q / s, 0, iw / 2 - q / s * w / 2 + dx * k * iw], [0, q / s, ih / 2 - q / s * h / 2 + dy * k * iw]], np.float32)
    return cv2.warpAffine(im, m, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
ff = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
p = subprocess.Popen([ff, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr48le", "-s", f"{W}x{H}", "-r", "60", "-i", "-", "-c:v", "libjxl", "-distance", "0.15", "-effort", "4", "-xyb", "0", "-start_number", str(first), "-f", "image2", os.path.join(out, "%05d.jxl")], stdin=subprocess.PIPE)
for i in range(n):
    k = 0.5 - 0.5 * np.cos(np.pi * i / (n - 1))
    p.stdin.write(frame(a, W, H, k).astype("<u2").tobytes())
    cv2.imwrite(os.path.join(out, f"{first + i:05d}.z.png"), frame(z, 480, 270, k))
p.stdin.close(); print("done", p.wait(), a.shape, z.shape)
