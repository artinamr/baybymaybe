"""Look at frames as a film: python tools/movie.py <dir of <ms>.jpg> <out.mp4> <fps>"""
import os
import subprocess
import sys

FF = r"C:\Nerodyn\tools\ffmpeg\ffmpeg-n8.1-latest-win64-gpl-8.1\bin\ffmpeg.exe"
d, out, fps = sys.argv[1:4]
fs = sorted(f for f in os.listdir(d) if f.endswith(".jpg"))
lst = os.path.join(d, "list.txt")
with open(lst, "w") as f:
    for x in fs:
        f.write(f"file '{x}'\nduration {1 / float(fps)}\n")
subprocess.run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(fps), out], check=True)
print(out, len(fs), "frames", os.path.getsize(out) // 1024, "KB")
