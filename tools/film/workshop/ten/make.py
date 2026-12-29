"""make.py <name> <plate.png> <seconds> [frames] [zoom] [dx dy]: a slow camera move over one real plate, in 16 bits (FFV1), as the final film's pictures will come: graded from the plate, never eight bits."""
import importlib.util, os, subprocess, sys
import numpy as np
sys.dont_write_bytecode = True
T = r"C:\Nerodyn\wt\farm\tools"
sys.path.insert(0, T)
spec = importlib.util.spec_from_file_location("develop", os.path.join(T, "develop.py"))
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
import cv2
name, src, t = sys.argv[1], sys.argv[2], float(sys.argv[3])
n = int(sys.argv[4]) if len(sys.argv) > 4 else 64
zoom = float(sys.argv[5]) if len(sys.argv) > 5 else 1.03
dx, dy = (float(sys.argv[6]), float(sys.argv[7])) if len(sys.argv) > 7 else (0.6, 0.15)
a = D.develop(D.read16(src), t).astype(np.float32)
h, w = a.shape[:2]
print(name, a.shape, "median", round(float(np.median(a)), 3))
FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
out = f"C:/Nerodyn/story-film/player/ten/{name}.mkv"
p = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", "1920x1080", "-r", "60", "-i", "-", "-c:v", "ffv1", "-level", "3", "-threads", "4", "-slices", "4", "-pix_fmt", "gbrp16le", out], stdin=subprocess.PIPE)
for i in range(n):
    s = (1920 / w) * (1.01 + (zoom - 1) * i / n)
    M = np.array([[s, 0, 960 - s * (w / 2 + dx * i * w / 1920)], [0, s, 540 - s * (h / 2 + dy * i * w / 1920)]], np.float32)
    b = cv2.warpAffine(a, M, (1920, 1080), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    p.stdin.write((np.clip(b, 0, 1) * 65535 + 0.5).astype("<u2").tobytes())
p.stdin.close(); p.wait()
print(out, os.path.getsize(out) // 1000000, "MB")
