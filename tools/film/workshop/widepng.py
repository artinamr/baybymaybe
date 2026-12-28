import subprocess, importlib.util
import numpy as np
spec = importlib.util.spec_from_file_location("encode", "C:/Nerodyn/wt/story/tools/film/encode.py")
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
D = "C:/Nerodyn/story-film/player/avif/"
for f, k in (("steps.png", "rgb24"), ("steps.jpg", "yuvj444p")):
    r = subprocess.run([E.tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-i", D + f, "-frames:v", "1", "-vf", E.widen(k, True).rstrip(","), "-f", "rawvideo", "-"], capture_output=True)
    b = np.frombuffer(r.stdout, "<u2").reshape(3, 64, 512)
    print(f, [round(int(b[0, 32, i * 64 + 32]) / 257, 2) for i in range(8)], r.stderr.decode()[-200:])
