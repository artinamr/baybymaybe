"""The stand-in film's own coded frames as one video, to encode another stream of it from."""
import json, struct, subprocess, sys
root = "C:/Nerodyn/story-film/player/standin/story/"
doc = json.load(open(root + "film.json"))
st = next(s for s in doc["streams"] if s["name"] == "h264")
ff = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
p = subprocess.Popen([ff, "-v", "error", "-y", "-framerate", "60", "-f", "h264", "-i", "-", "-c", "copy", "-bsf:v", "setts=ts=N/60/TB:duration=1/60/TB", "coded.mkv"], stdin=subprocess.PIPE)
for f, n, first in st["chunks"]:
    d = open(root + f, "rb").read(); at = struct.unpack_from("<I", d, 12)[0]
    p.stdin.write(d[at:])
p.stdin.close(); sys.exit(p.wait())
