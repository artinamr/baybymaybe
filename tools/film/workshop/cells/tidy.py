"""Old encodes among my scripts: only the streams go, by name."""
import os
R = "C:/Nerodyn/story-film/player"
n = b = 0
for d, ends in (("ten", (".ivf", ".hevc", ".h264")), ("t1", (".h264",)), ("t3", (".ivf", ".hevc", ".h264", ".mkv"))):
    for e in os.scandir(f"{R}/{d}"):
        if e.is_file() and e.name.endswith(ends):
            b += e.stat().st_size; n += 1; os.unlink(e.path)
print(n, "streams gone,", round(b / 1e6), "MB")
