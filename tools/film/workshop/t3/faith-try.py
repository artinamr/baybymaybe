"""faith-try.py <first> <width> <codec> <q,q,...>: the measure of what is left (tools/film/faith.py), beside the bytes, for the settled recipe at some qualities."""
import json, subprocess, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import numpy as np
import encode as E, faith as F
E.CORES = 3
FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
NO = {"creationflags": 0x4000}
first, w, codec, qs = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4].split(",")
h = w * 9 // 16
GOP = {"h264": 24, "hevc": 24, "av1": 32}[codec]
LEVEL = {1280: "4.0", 1920: "4.2", 2560: "5.1"}[w]
src = f"m-{first}-{w}.mkv"
book = Path(f"faith-{first}.json"); B = json.loads(book.read_text()) if book.exists() else {}
def pairs(out, step=2):
    g = f"[0:v]crop={w}:{h}:0:0,format=gray10le,select='not(mod(n\\,{step}))'[a];[1:v]crop={w}:{h}:0:0,format=gray10le,select='not(mod(n\\,{step}))'[b];[a][b]vstack=2"
    p = subprocess.Popen([FF, "-hide_banner", "-loglevel", "error", "-r", "60", "-i", src, "-r", "60", "-i", out, "-filter_complex", g, "-fps_mode", "passthrough", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, **NO)
    n = w * h * 2 * 2
    while len(b := p.stdout.read(n)) == n:
        v = np.frombuffer(b, "<u2").reshape(2 * h, w)
        yield v[:h], v[h:]
for q in qs:
    out = f"s-{first}-{w}-{codec}-set-{q}.{E.SUFFIX[codec]}"
    if not Path(out).exists():
        pre = "format=yuv420p10le" if codec != "h264" else E.TO_EIGHT
        subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-r", "60", "-i", src, "-vf", pre, "-fps_mode", "passthrough", *E.held(E.codec_args(codec, q, GOP, None, LEVEL)), out], check=True, **NO)
    t = time.time()
    cut = E.SPLIT[codec](Path(out).read_bytes())
    keys = [s for _, s, k in cut if k]; rest = [s for _, s, k in cut if not k]
    each = (sum(keys) / len(keys) + (GOP - 1) * sum(rest) / len(rest)) / GOP / 1024
    P = list(pairs(out))
    m, got = F.left(P)
    last = P[len(P) // 2]
    f = F.fields(*last)
    y, x = np.unravel_index(np.argsort(f, axis=None)[:4], f.shape)
    B[f"{w}-{codec}-{q}"] = {"kb": each, "left": m, "mean": float(np.mean([F.fields(*p).mean() for p in P[::4]])), "each": got}
    book.write_text(json.dumps(B, indent=1))
    print(f"{first} {w} {codec} {q}: {each:6.2f} KB   what is left in the worst: {m:.4f}   (all pictures' worst {np.mean(got):.4f}, the whole mean {B[f'{w}-{codec}-{q}']['mean']:.4f}); worst fields at {[(int(a) * 64, int(b) * 64) for a, b in zip(x, y)]}  {time.time() - t:.1f} s", flush=True)
