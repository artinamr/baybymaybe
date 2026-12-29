"""enc.py <clip> : the same sixteen-bit pictures by every codec, at (nearly) the same bytes; how well the gentle slopes come through."""
import os, subprocess, sys, time, json
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import encode as E
FF = "C:/Nerodyn/tools/ffmpeg/ffmpeg-n8.1-latest-win64-gpl-8.1/bin/ffmpeg.exe"
D = "C:/Nerodyn/story-film/player/ten/"
clip = sys.argv[1]
kinds = sys.argv[2].split(",")
goal = float(sys.argv[3]) if len(sys.argv) > 3 else None  # kilobytes
N, W, H = 64, 1920, 1080

def graph(bits, lift, noise=0):
    lut = E.to_sixteen(True, lift)
    d = "error_diffusion"
    n = f"noise=alls={noise}:allf=t," if noise else ""
    return (f"[0:v]{lut}zscale=matrixin=gbr:rangein=full:primariesin=709:transferin=709:matrix=709:range=limited:primaries=709:transfer=709:dither={d},"
            f"format=yuv420p{'10le' if bits == 10 else ''},setsar=1[out]")

SVT = "tune=0:irefresh-type=2:scd=0:enable-overlays=0:film-grain=0:tile-columns=1:enable-variance-boost=1:variance-boost-strength=2:luminance-qp-bias=12:enable-qm=1:qm-min=6:lp=4"
def args(kind, crf):
    c, bits = kind.rstrip("abc").split("-")[0], int(kind.split("-")[1].rstrip("abc"))
    if c == "av1":
        return ["-c:v", "libsvtav1", "-preset", "5", "-crf", str(crf), "-g", "32", "-svtav1-params", SVT, *E.BT709, "-f", "ivf"], "ivf", bits
    if c == "hevc":
        x = f"log-level=error:repeat-headers=1:aud=1:keyint=24:min-keyint=24:scenecut=0:open-gop=0:bframes=0:aq-mode=3:aq-strength=1.0:rc-lookahead=24:psy-rd=0.9:psy-rdoq=0:deblock=-1,-1:pools=4:frame-threads=2:ref=3"
        return ["-c:v", "libx265", "-preset", "medium", "-crf", str(crf), "-x265-params", x, *E.BT709, "-f", "hevc"], "hevc", bits
    return E.codec_args("h264", crf, 24, "slow", "4.2"), "h264", bits

def make(kind, crf, lift=1.0):
    a, ext, bits = args(kind, crf)
    out = f"{D}{clip}-{kind}-{crf}-{lift}.{ext}"
    if not os.path.exists(out):
        t = time.time()
        r = subprocess.run([FF, "-v", "error", "-y", "-i", f"{D}{clip}.mkv", "-filter_complex", graph(bits, lift), "-map", "[out]", *a, out], capture_output=True, text=True, env={**os.environ, "SVT_LOG": "1"})
        if r.returncode: sys.exit(r.stderr[-1500:])
        print(f"   {kind} at {crf}: {os.path.getsize(out)/1000:.0f} KB, {time.time()-t:.0f} s", flush=True)
    return out

seen = {}
def fit(kind, goal, lift):
    lo, hi, c = {"av1": (15, 62, 44), "hevc": (12, 40, 25), "h264": (12, 40, 26)}[kind.split("-")[0]]
    s = {}
    for _ in range(5):
        s[c] = os.path.getsize(make(kind, c, lift)) / 1000
        if len(s) == 1:
            n = c + round(np.log(s[c] / goal) / (0.062 if kind.startswith("av1") else 0.115))
        else:
            (c0, s0), (c1, s1) = sorted(s.items(), key=lambda q: abs(np.log(q[1] / goal)))[:2]
            k = (np.log(s1) - np.log(s0)) / (c1 - c0)
            n = c0 + round((np.log(goal) - np.log(s0)) / k)
        n = max(lo, min(hi, n))
        if n in s: break
        c = n
    b = min(s, key=lambda q: abs(np.log(s[q] / goal)))
    return b, s[b]

out = {}
for k in kinds:
    kind, lift = (k.split("@") + ["1.0"])[:2]
    if goal is None:
        f = make(kind, 44 if kind.startswith("av1") else 26, float(lift)); goal = os.path.getsize(f) / 1000
        out[k] = (f, goal); print("the goal:", round(goal), "KB"); continue
    c, s = fit(kind, goal, float(lift))
    out[k] = (f"{D}{clip}-{kind}-{c}-{float(lift)}." + ("ivf" if kind.startswith("av1") else kind.split("-")[0]), s)
json.dump(out, open(f"{D}{clip}.json", "w"))
print({k: (os.path.basename(v[0]), round(v[1])) for k, v in out.items()})
