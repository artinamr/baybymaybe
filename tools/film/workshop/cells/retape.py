"""An older test film's one long video cut into the pieces the page takes now (nothing is encoded again): retape.py <folder with film.json>"""
import hashlib
import json
import os
import subprocess
import sys

FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/"
at = sys.argv[1]
doc = json.load(open(at + "/film.json", encoding="utf-8"))
old = doc["tape"]["file"]
each = round(16 * doc["fps"])
cuts = ",".join(str(i) for i in range(each, doc["frames"], each))
subprocess.run([FF + "ffmpeg.exe", "-v", "error", "-y", "-i", f"{at}/{old}", "-c", "copy", "-f", "segment", "-segment_frames", cuts, "-reset_timestamps", "1", "-segment_format_options", "movflags=+faststart", f"{at}/film/tape-%02d.mp4"], check=True)
pieces, first = [], 0
for i in range(len(cuts.split(",")) + 1):
    f = f"{at}/film/tape-{i:02d}.mp4"
    n = int(subprocess.run([FF + "ffprobe.exe", "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", f], capture_output=True, text=True, check=True).stdout.strip().strip(","))
    data = open(f, "rb").read()
    name = f"film/tape-{i:02d}-{hashlib.sha256(data).hexdigest()[:10]}.mp4"
    os.replace(f, f"{at}/{name}")
    pieces.append([name, len(data), first])
    print(name, n, first)
    first += n
assert first == doc["frames"], first
doc["tape"] = {"size": doc["tape"]["size"], "bytes": sum(p[1] for p in pieces), "pieces": pieces}
json.dump(doc, open(at + "/film.json", "w", encoding="utf-8"), separators=(",", ":"))
