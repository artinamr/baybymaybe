"""beat.py <first> <file> <gop> ...: how much the picture jumps at a key picture beyond what the source does, in 255ths (as shown: the lift taken back), mean and the worst hundredth."""
import subprocess, sys
import numpy as np
FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
x = np.linspace(0, 1, 1025); lifted = x * (1 + (1 - x) ** 3)
def planes(f, w):
    h = w * 9 // 16
    v = f"crop={w}:{h}:0:0,format=gray10le,scale=960:540:flags=area"
    raw = subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-r", "60", "-i", f, "-vf", v, "-fps_mode", "passthrough", "-f", "rawvideo", "-"], capture_output=True, creationflags=0x4000).stdout
    y = (np.frombuffer(raw, "<u2").reshape(-1, 540, 960).astype(np.float32) - 64) / 876
    return np.interp(np.clip(y, 0, 1), lifted, x).astype(np.float32) * 255
first = sys.argv[1]
S = {}
for f, g in zip(sys.argv[2::2], sys.argv[3::2]):
    w = int(f.split("-")[2]); g = int(g)
    if w not in S: S[w] = planes(f"m-{first}-{w}.mkv", w)
    D = planes(f, w)
    e = np.abs((D[1:] - D[:-1]) - (S[w][1:] - S[w][:-1]))
    k = [i for i in range(len(e)) if (i + 1) % g == 0]; o = [i for i in range(len(e)) if (i + 1) % g]
    q = lambda a: (float(a.mean()), float(np.percentile(a, 99)))
    print(f"{f:36s} at a key picture {q(e[k])[0]:.2f} (99% {q(e[k])[1]:.1f}), between {q(e[o])[0]:.2f} (99% {q(e[o])[1]:.1f})")
