"""
What comes out of a finished cell's streams: the depth and the moves in the strip against what went in, for every stream.
   python -B strips.py <cell folder> <first film picture> [every]
"""
import sys, json
sys.dont_write_bytecode = True
sys.path.insert(0, r"C:\Nerodyn\wt\story\tools\film")
import numpy as np
import encode as E, strip as S
from pathlib import Path
from PIL import Image
box = Path(sys.argv[1]); first = int(sys.argv[2]); every = int(sys.argv[3]) if len(sys.argv) > 3 else 12
P = Path("C:/Nerodyn/story-film/player/cells")
note = json.loads((box / "note.json").read_text())
ks = list(range(0, note["n"], every))
E.CORES = 4
dep = E.Source.listing([P / f"plates/{first + k:05d}.z.png" for k in ks], 60)
mov = E.Source.listing([P / f"moves/{first + k:05d}.m.png" for k in ks], 60)
plain = lambda c: np.sign(c) * np.minimum(np.abs(c), 1) ** 2 * 256      # -1..1 -> points
for name, (codec, shape) in E.STREAMS.items():
    if name not in note["files"]: continue
    f = box / note["files"][name]["file"]
    bits = E.BITS[codec]; step = 1 << (bits - 8)
    w, h = shape.coded; ph = shape.size[1]; low = h - ph
    sel = "+".join(f"eq(n\\,{k})" for k in ks)
    fine, out, why = E.ffmpeg(["-i", f, "-vf", f"select='{sel}',crop={w}:{low}:0:{ph}", "-fps_mode", "passthrough", "-pix_fmt", E.YUV[bits], "-f", "rawvideo", "-"])
    kind = np.uint8 if bits == 8 else "<u2"
    a = np.frombuffer(out, kind).reshape(len(ks), -1).astype(np.float32) / step
    b = np.stack([np.frombuffer(r[0], kind) for r in E.strips(dep, mov, 0, len(ks), [(shape, bits)])]).astype(np.float32) / step
    n = w * low
    used = shape.depth[0] * 4
    lum = np.zeros((low, w), bool); lum[shape.guard: shape.guard + shape.rows, :used] = True
    col = np.zeros((low // 2, w // 2), bool); col[shape.guard // 2: (shape.guard + shape.rows) // 2, : used // 2] = True
    d = np.abs(a[:, :n] - b[:, :n])[:, lum.ravel()]
    ca, cb = a[:, n:].reshape(len(ks), 2, -1)[..., col.ravel()], b[:, n:].reshape(len(ks), 2, -1)[..., col.ravel()]
    c = np.abs(ca - cb)
    m = np.abs(plain((ca - 128) / 112) - plain((cb - 128) / 112))
    big = np.abs(plain((cb - 128) / 112)).max()
    print(f"{name:10s} light {d.mean():.2f} (99%: {np.percentile(d, 99):.1f}, most {d.max():.0f}) of 255;  colour {c.mean():.2f} (99%: {np.percentile(c, 99):.1f}, most {c.max():.0f});  moves off by {m.mean():.2f} points (99%: {np.percentile(m, 99):.1f}, most {m.max():.0f}; the furthest goes {big:.0f})", why[:200])
