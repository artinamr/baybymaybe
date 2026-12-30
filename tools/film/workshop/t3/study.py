"""study.py <first> <width> <codec> <q,q,...> <name=extra params> ...: which settings keep most of the picture for the same bytes.
The encoder's own recipe, the extra ones put after it (the last word wins). Judged at the size it is made in, against its own master:
SSIM and XPSNR of the brightness and of the colours, VMAF (neg), and `beat`: how much more the picture changes at a key picture than the source does,
against the pictures between (1 = no beat to be seen)."""
import json, re, subprocess, sys, time
import numpy as np
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import encode as E
E.CORES = 3
FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
NO = {"creationflags": 0x4000}
first, w, codec, qs = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4].split(",")
h = w * 9 // 16
GOP = {"h264": 24, "hevc": 24, "av1": 32}[codec]
LEVEL = {1280: "4.0", 1920: "4.2", 2560: "5.1"}[w]
src = f"m-{first}-{w}.mkv"
book = Path(f"study-{first}.json")
B = json.loads(book.read_text()) if book.exists() else {}

def planes(f, n=None):
    """The brightness of every picture, half size (for the beat)."""
    v = f"crop={w}:{h}:0:0,format=gray10le,scale=960:540:flags=area"
    raw = subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-r", "60", "-i", f, "-vf", v, "-fps_mode", "passthrough", "-f", "rawvideo", "-"], capture_output=True, **NO).stdout
    return np.frombuffer(raw, "<u2").reshape(-1, 540, 960).astype(np.float32) / 4

S = None
for v in sys.argv[5:]:
    name, _, extra = v.partition("=")
    for q in qs:
        args = E.codec_args(codec, q, GOP, None, LEVEL)
        if extra:
            k = {"h264": "-x264-params", "hevc": "-x265-params", "av1": "-svtav1-params"}[codec]
            for part in extra.split(";"):
                if part.startswith("preset="):
                    args[args.index("-preset") + 1] = part[7:]
                elif part.startswith("g="):
                    args[args.index("-g") + 1] = part[2:]
                else:
                    i = args.index(k) + 1
                    drop = {p.split("=")[0] for p in part.split(":")}
                    args[i] = ":".join([p for p in args[i].split(":") if p.split("=")[0] not in drop] + part.split(":"))
        out = f"s-{first}-{w}-{codec}-{name}-{q}.{E.SUFFIX[codec]}"
        t = time.time()
        pre = "format=yuv420p10le" if codec != "h264" else E.TO_EIGHT
        r = subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-r", "60", "-i", src, "-vf", pre, "-fps_mode", "passthrough", *E.held(args), out], capture_output=True, text=True, **NO)
        if r.returncode:
            print(name, q, "FAILED", r.stderr[-400:]); continue
        took = time.time() - t
        cut = E.SPLIT[codec](Path(out).read_bytes())
        keys = [s for _, s, k in cut if k]; rest = [s for _, s, k in cut if not k]
        each = (sum(keys) / len(keys) + (GOP - 1) * sum(rest) / len(rest)) / GOP / 1024
        g = f"[0:v]crop={w}:{h}:0:0,format=yuv420p10le,split=3[a0][a1][a2];[1:v]crop={w}:{h}:0:0,format=yuv420p10le,split=3[b0][b1][b2];[a0][b0]ssim[s];[a1][b1]xpsnr[x];[a2][b2]libvmaf=model=version=vmaf_v0.6.1neg:n_threads=4[v]"
        r = subprocess.run([FF, "-hide_banner", "-nostats", "-r", "60", "-i", out, "-r", "60", "-i", src, "-filter_complex", g, "-map", "[s]", "-f", "null", "-", "-map", "[x]", "-f", "null", "-", "-map", "[v]", "-f", "null", "-"], capture_output=True, text=True, **NO).stderr
        ss = re.search(r"SSIM Y:([\d.]+) \S+ U:([\d.]+) \S+ V:([\d.]+)", r)
        xp = re.search(r"XPSNR\s+y: ([\d.]+)\s+u: ([\d.]+)\s+v: ([\d.]+)", r)
        vm = re.search(r"VMAF score: ([\d.]+)", r)
        if S is None:
            S = planes(src); dS = S[1:] - S[:-1]
        D = planes(out)
        e = np.abs((D[1:] - D[:-1]) - dS).mean(axis=(1, 2))
        kk = [i for i, (_, _, k) in enumerate(cut) if k and i]
        beat = np.mean([e[i - 1] for i in kk]) / np.mean([x for i, x in enumerate(e) if i + 1 not in kk]) if kk else 0
        row = {"kb": each, "key": sum(keys) / len(keys) / 1024, "ssim": [float(x) for x in ss.groups()], "xpsnr": [float(x) for x in xp.groups()], "vmaf": float(vm[1]), "beat": float(beat), "s": took}
        B[f"{w}-{codec}-{name}-{q}"] = row
        book.write_text(json.dumps(B, indent=1))
        print(f"{w} {codec} {name:14s} {q}: {each:6.2f} KB (key {row['key']:4.0f})  SSIM {row['ssim'][0]:.4f} {row['ssim'][1]:.4f} {row['ssim'][2]:.4f}  XPSNR {row['xpsnr'][0]:.2f} {row['xpsnr'][1]:.2f} {row['xpsnr'][2]:.2f}  VMAF {row['vmaf']:.2f}  beat {beat:.2f}  {took:.0f} s", flush=True)
