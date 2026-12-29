"""check.py <site folder>: every coded picture of that cell: its light must rise with its depth, one for one."""
import json, struct, subprocess, sys
import numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import encode as E
root = sys.argv[1]; doc = json.load(open(root + "/film.json"))
want = [(i * 37) % 96 for i in range(96)]
for st in doc["streams"]:
    c = st["name"].split("-")[0]; data = b""
    for file, _, first in st["chunks"]:
        d = open(f"{root}/{file}", "rb").read(); f0, n, at = struct.unpack_from("<III", d, 4); sizes = [z & 0x7FFFFFFF for z in struct.unpack_from(f"<{n}I", d, 16)]
        if c == "av1":
            if not data: data = b"DKIF" + struct.pack("<HH4sHHIIII", 0, 32, b"AV01", *st.get("coded", doc["coded"]), 60, 1, 99999, 0)
            for i, z in enumerate(sizes): data += struct.pack("<IQ", z, f0 + i) + d[at:at + z]; at += z
        else: data += d[at:]
    W, H = st.get("coded", doc["coded"]); dep = st.get("depth", doc["depth"]); h = st.get("size", doc["size"])[1]
    r = subprocess.run([E.tool("ffmpeg"), "-v", "error", "-f", {"av1": "ivf"}.get(c, c), "-i", "-", "-fps_mode", "passthrough", "-vf", f"extractplanes=y,format=gray", "-f", "rawvideo", "-"], input=data, capture_output=True)
    a = np.frombuffer(r.stdout, np.uint8).reshape(-1, H, W); lead = doc.get("lead", 0)
    pic = a[lead:lead + 96, 40:h - 40:20, 40:-40:20].mean((1, 2)); z = a[lead:lead + 96, dep["y"] + 6:dep["y"] + dep["rows"] - 6, 6:-6:6].mean((1, 2))
    ks = np.array(want); q = (z - 16) / 219 * 255; k = np.round((q - 20) / 2).astype(int); up = np.argsort(np.argsort(pic))
    print(f"{st['name']:9s} {len(a)} pictures, lead {lead}: depth says the right number in {(k == ks).sum()} of 96, the picture in {(up == ks).sum()} of 96; greys {pic.min():.1f} to {pic.max():.1f}")
