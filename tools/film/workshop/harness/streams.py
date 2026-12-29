"""
streams.py <site folder with film.json> <pictures: number> [...] : each stream's own picture at these places in the coded film (the way in counted), put side by side
with the first stream's; the light (mean of the picture, the lift taken back) and the depth must be the same in all, and it says how far each is from the picture it was made of
(REF=<file> REFZ=<file> for one number).
"""
import json, os, struct, subprocess, sys, tempfile
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import encode as E
root = sys.argv[1]; ks = [int(k) for k in sys.argv[2:]]
doc = json.load(open(root + "/film.json"))
ung = np.array(doc.get("ungrade") or np.linspace(0, 1, 2)); grid = np.linspace(0, 1, len(ung))
def unit(st, k):
    """The run of units from the key frame before picture k to it."""
    ch = [c for c in st["chunks"] if c[2] <= k][-1]
    d = open(f"{root}/{ch[0]}", "rb").read()
    first, n, at = struct.unpack_from("<III", d, 4)
    sizes = struct.unpack_from(f"<{n}I", d, 16)
    off = [at]
    for z in sizes: off.append(off[-1] + (z & 0x7FFFFFFF))
    i = k - first; j = i
    while not sizes[j] >> 31: j -= 1
    return [d[off[q]:off[q + 1]] for q in range(j, i + 1)]
def decode(st, k):
    us = unit(st, k); c = st["name"].split("-")[0]
    size = st.get("coded", doc["coded"])
    if c == "av1":
        head = b"DKIF" + struct.pack("<HH4sHHIIII", 0, 32, b"AV01", *size, 60, 1, len(us), 0)
        data = head + b"".join(struct.pack("<IQ", len(u), i) + u for i, u in enumerate(us)); f = "ivf"
    else: data, f = b"".join(us), {"h264": "h264", "hevc": "hevc"}[c]
    r = subprocess.run([E.tool("ffmpeg"), "-v", "error", "-f", f, "-i", "-", "-vf", f"select=eq(n\\,{len(us) - 1}),format=yuv420p10le" if c != "h264" else f"select=eq(n\\,{len(us) - 1})", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "yuv420p10le" if c != "h264" else "yuv420p", "-"], input=data, capture_output=True)
    assert r.returncode == 0 and r.stdout, r.stderr[-400:]
    w, h = size; ten = c != "h264"
    a = np.frombuffer(r.stdout, "<u2" if ten else np.uint8).astype(np.float32) / (4 if ten else 1)
    y = a[: w * h].reshape(h, w); u = a[w * h : w * h * 5 // 4].reshape(h // 2, w // 2); v = a[w * h * 5 // 4 :].reshape(h // 2, w // 2)
    W, H = st.get("size", doc["size"]); d = st.get("depth", doc.get("depth"))
    Y = (y[:H] - 16) / 219; U = np.repeat(np.repeat((u[: H // 2] - 128) / 224, 2, 0), 2, 1); V = np.repeat(np.repeat((v[: H // 2] - 128) / 224, 2, 0), 2, 1)
    rgb = np.clip(np.stack([Y + 1.5748 * V, Y - 0.187324 * U - 0.468124 * V, Y + 1.8556 * U], -1), 0, 1)
    rgb = np.interp(rgb, grid, ung) * 255
    z = np.zeros((d["h"], d["w"]))
    for i in range(4):
        n = min(d["rows"], d["h"] - i * d["rows"]); z[i * d["rows"] : i * d["rows"] + n] = y[d["y"] : d["y"] + n, i * d["w"] : (i + 1) * d["w"]]
    return rgb, np.clip((z - 16) / 219 * 255, 0, 255)
box = lambda a, k: a[: a.shape[0] // k * k, : a.shape[1] // k * k].reshape(a.shape[0] // k, k, a.shape[1] // k, k, -1).mean((1, 3))
for k in ks:
    base = None
    for st in doc["streams"]:
        rgb, z = decode(st, k)
        m = rgb.astype(float).mean((0, 1)); small = box(rgb, rgb.shape[0] // 180); zs = box(z[..., None], z.shape[0] // 90)
        if base is None: base = small, zs, st["name"]
        line = f"{k:6d} {st['name']:9s} {st['codec']:18s} mean {m[0]:7.3f} {m[1]:7.3f} {m[2]:7.3f}  depth {z.mean():7.3f}   against {base[2]}: {np.abs(small - base[0]).mean():.3f} (depth {np.abs(zs - base[1]).mean():.3f})"
        if os.environ.get("REF"):
            src = E.Source.listing([E.Path(os.environ["REF"])], 60); W, H = st.get("size", doc["size"]); a = E.numbers(src, (W, H)) * 255
            line += f"   against its own picture: {20 * np.log10(255 / np.sqrt(((a - rgb) ** 2).mean())):.2f} dB, light off by {np.abs(rgb.astype(float).mean((0, 1)) - a.astype(float).mean((0, 1))).max():.3f}"
        print(line)
