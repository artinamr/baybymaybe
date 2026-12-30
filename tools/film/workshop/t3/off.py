import subprocess, sys
import numpy as np
FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
def planes(f, w, h):
    v = f"crop={w}:{h}:0:0,format=gray10le,scale=480:270:flags=area"
    raw = subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-i", f, "-vf", v, "-fps_mode", "passthrough", "-f", "rawvideo", "-"], capture_output=True, creationflags=0x4000).stdout
    return np.frombuffer(raw, "<u2").reshape(-1, 270, 480).astype(np.float32) / 4
a = planes(sys.argv[1], 1920, 1080); b = planes(sys.argv[2], 1920, 1080)
print(a.shape, b.shape)
for i in range(0, len(b), 6):
    d = [np.abs(b[i] - a[j]).mean() for j in range(len(a))]
    print(i, "nearest", int(np.argmin(d)), round(float(min(d)), 2), "same", round(float(d[i]), 2))
