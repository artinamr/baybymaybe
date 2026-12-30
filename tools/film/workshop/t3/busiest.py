"""busiest.py <first> <picture n>: where the plate has the finest detail, as x,y of a 300x170 box at 2560 wide."""
import subprocess, sys
import numpy as np
FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
first, n = sys.argv[1], int(sys.argv[2])
raw = subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-r", "60", "-i", f"m-{first}-2560.mkv", "-vf", f"select='eq(n,{n})',crop=2560:1440:0:0,format=gray10le", "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, creationflags=0x4000).stdout
y = np.frombuffer(raw, "<u2").reshape(1440, 2560).astype(np.float32) / 1023
h = np.abs(4 * y[1:-1, 1:-1] - y[:-2, 1:-1] - y[2:, 1:-1] - y[1:-1, :-2] - y[1:-1, 2:])
c = np.cumsum(np.cumsum(np.pad(h, ((1, 0), (1, 0))), 0), 1)
best = sorted(((float(c[j + 170, i + 300] - c[j, i + 300] - c[j + 170, i] + c[j, i]) / 51000, i, j) for j in range(0, 1438 - 170, 40) for i in range(0, 2558 - 300, 40)), reverse=True)
kept = []
for e, i, j in best:
    if all(abs(i - a) > 300 or abs(j - b) > 170 for _, a, b in kept):
        kept.append((e, i, j))
    if len(kept) > 5: break
print(first, n, [(round(e, 4), i, j) for e, i, j in kept])
