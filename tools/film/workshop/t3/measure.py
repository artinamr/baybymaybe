"""measure.py <first> <what> ...: the masters of a stretch (masters.py) through the film's own encoder settings, and what is left of the picture.
what = codec:width:quality, e.g. hevc:2560:26. Bytes are given for a group as the film has it (a key picture and the ones that hang on it).
The likeness is taken at 2560 by 1440 (a 1440p monitor), the smaller size enlarged as a good player does it, against the plate made to that size."""
import json, re, subprocess, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import encode as E
E.QUIET = {"creationflags": 0x4000}
FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
first = sys.argv[1]
GOP = {"h264": 24, "hevc": 24, "av1": 32}
LEVEL = {1920: "4.2", 2560: "5.1"}
book = Path(f"sizes-{first}.json")
B = json.loads(book.read_text()) if book.exists() else {}
for what in sys.argv[2:]:
    codec, w, q = what.split(":")[:3]
    w = int(w)
    preset = what.split(":")[3] if what.count(":") > 2 else None
    tag = what.replace(":", "-")
    src = f"m-{first}-{w}.mkv"
    out = f"e-{first}-{tag}.{E.SUFFIX[codec]}"
    pre = ["-vf", "format=yuv420p10le"] if codec != "h264" else ["-vf", E.TO_EIGHT]
    t = time.time()
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-i", src, *pre, *E.codec_args(codec, q, GOP[codec], preset, LEVEL[w]), out], check=True, creationflags=0x4000, stderr=subprocess.DEVNULL)
    took = time.time() - t
    data = Path(out).read_bytes()
    cut = E.SPLIT[codec](data) if isinstance(E.SPLIT, dict) else E.SPLIT(codec, data)
    keys = [s for _, s, k in cut if k]
    rest = [s for _, s, k in cut if not k]
    g = GOP[codec]
    each = (sum(keys) / len(keys) + (g - 1) * sum(rest) / len(rest)) / g
    h = w * 9 // 16
    up = "" if w == 2560 else ",zscale=w=2560:h=1440:filter=bicubic:param_a=0:param_b=0.5"
    base = f"m-{first}-2560.mkv"
    graph = (
        f"[0:v]crop={w}:{h}:0:0{up},format=yuv420p10le,split=3[a0][a1][a2];[1:v]crop=2560:1440:0:0,format=yuv420p10le,split=3[b0][b1][b2];"
        f"[a0][b0]ssim[s];[a1][b1]xpsnr[x];[a2][b2]libvmaf=model=version=vmaf_v0.6.1neg:n_threads=4[v]"
    )
    r = subprocess.run([FF, "-hide_banner", "-nostats", "-r", "60", "-i", out, "-r", "60", "-i", base, "-filter_complex", graph, "-map", "[s]", "-f", "null", "-", "-map", "[x]", "-f", "null", "-", "-map", "[v]", "-f", "null", "-"], capture_output=True, text=True, creationflags=0x4000)
    ssim = re.search(r"SSIM Y:([\d.]+)", r.stderr)
    xp = re.search(r"XPSNR\s+y: ([\d.]+)", r.stderr)
    vm = re.search(r"VMAF score: ([\d.]+)", r.stderr)
    if not (ssim and xp and vm):
        print(r.stderr[-1500:])
    row = {"kb": each / 1024, "key": sum(keys) / len(keys) / 1024, "ssim": float(ssim[1]) if ssim else 0, "xpsnr": float(xp[1]) if xp else 0, "vmaf": float(vm[1]) if vm else 0, "s": took, "n": len(cut)}
    B[tag] = row
    book.write_text(json.dumps(B, indent=1))
    print(f"{tag:22s} {row['kb']:7.1f} KB a picture (key {row['key']:6.0f})  whole film {row['kb'] * 9720 * 1024 / 1e6:5.0f} MB   SSIM {row['ssim']:.4f}  XPSNR {row['xpsnr']:.2f}  VMAF {row['vmaf']:.2f}   {len(cut) / took:.1f} a second", flush=True)
