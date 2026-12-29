"""Why was the start screen's AV1 fifty times too large? The first pictures of it in several settings."""
import subprocess, sys, time
sys.dont_write_bytecode = True; sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import encode as E
from pathlib import Path
src = E.Source("C:/Nerodyn/story-film/door-test", 60)
order, _ = E.door_order(src.count); files = [src.files[i] for i in order][:9]
base = "tune=0:pred-struct=1:scd=0:enable-overlays=0:film-grain=0:enable-variance-boost=1:variance-boost-strength=2:luminance-qp-bias=12:lp=4"
def go(name, bits, preset, p, g=65, size=E.FULL.size):
    l = E.Source.listing(files, 60)
    graph = E.picture_chain("[0:v]", l.full, 1.0, size, bits=bits) + "[out]"
    out = Path("C:/Nerodyn/story-film/player/door/size-test.ivf"); t = time.time()
    r = subprocess.run([E.tool("ffmpeg"), "-v", "error", "-y", *map(str, l.args(0, 9)), "-filter_complex", graph, "-map", "[out]", "-frames:v", "9", "-fps_mode", "passthrough", "-c:v", "libsvtav1", "-preset", str(preset), "-crf", "34", "-g", str(g), "-svtav1-params", p, *E.BT709, "-f", "ivf", str(out)], capture_output=True, text=True, creationflags=0x4000)
    print(f"{name:42s} {out.stat().st_size / 1024:9.0f} KB  {time.time() - t:5.1f} s  {r.stderr[-200:]}", flush=True)
which = sys.argv[1:]
if "a" in which: go("as it is: ten bits, 3", 10, 3, base)
if "b" in which: go("eight bits, 3", 8, 3, base)
if "c" in which: go("ten bits, 5", 10, 5, base)
if "d" in which: go("ten bits, 3, two passes of references", 10, 3, base.replace("pred-struct=1", "pred-struct=2"))
if "e" in which: go("ten bits, 3, no variance boost", 10, 3, base.replace("enable-variance-boost=1:variance-boost-strength=2:", ""))
if "f" in which: go("ten bits, 3, no dark bias", 10, 3, base.replace(":luminance-qp-bias=12", ""))
if "g" in which: go("ten bits, 4", 10, 4, base)
if "h" in which:
    for name, p in {
        "as it is, preset 8": base,
        "no pred-struct": base.replace("pred-struct=1:", ""),
        "no variance boost": base.replace("enable-variance-boost=1:variance-boost-strength=2:", ""),
        "no dark bias": base.replace(":luminance-qp-bias=12", ""),
        "neither": base.replace("enable-variance-boost=1:variance-boost-strength=2:luminance-qp-bias=12:", ""),
        "with irefresh-type=2": base + ":irefresh-type=2",
    }.items(): go(name, 10, 8, p)
def quality(path, fmt, files):
    """How far the decoded pictures are from what went in (the light, in 255ths, lifted as it was encoded): all of it, and the dark smooth parts."""
    import numpy as np
    W, H = E.FULL.size; ten = fmt.endswith("10le"); n = len(files)
    r = subprocess.run([E.tool("ffmpeg"), "-v", "error", "-i", str(path), "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", fmt, "-"], capture_output=True)
    z = W * H * 3 // 2; a = np.frombuffer(r.stdout, "<u2" if ten else np.uint8).reshape(n, z)[:, :W * H].astype(np.float32) / (4 if ten else 1)
    l = E.Source.listing(files, 60); graph = E.picture_chain("[0:v]", l.full, 1.0, E.FULL.size, bits=10) + "[out]"
    r = subprocess.run([E.tool("ffmpeg"), "-v", "error", *map(str, l.args(0, n)), "-filter_complex", graph, "-map", "[out]", "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-"], capture_output=True)
    b = np.frombuffer(r.stdout, "<u2").reshape(n, z)[:, :W * H].astype(np.float32) / 4
    d = a - b; dark = b < 60
    return 10 * np.log10(219**2 / (d**2).mean()), 10 * np.log10(219**2 / (d[dark]**2).mean()), [10 * np.log10(219**2 / (q**2).mean()) for q in (d[0], d[-1])]
if "q" in which:
    say = lambda name, path, fmt: print(f"{name:34s} {Path(path).stat().st_size / 1024:7.0f} KB   all {quality(path, fmt, files)[0]:.2f} dB, dark {quality(path, fmt, files)[1]:.2f}, first and last {[round(float(x), 2) for x in quality(path, fmt, files)[2]]}", flush=True)
    W = "C:/Nerodyn/story-film/player/p1/work/"
    say("H.264, all 65 (weight of them)", next(Path(W).glob("door-h264-b*.h264")), "yuv420p")
    say("HEVC, all 65", next(Path(W).glob("door-hevc-*.hevc")), "yuv420p10le")
    for crf in (34, 30, 27):
        for p, nm in ((base.replace(":luminance-qp-bias=12", ""), "low delay, no dark bias"), (base.replace("pred-struct=1:", ""), "as the film")):
            l = E.Source.listing(files, 60); out = Path("C:/Nerodyn/story-film/player/door/size-test.ivf")
            graph = E.picture_chain("[0:v]", l.full, 1.0, E.FULL.size, bits=10) + "[out]"
            subprocess.run([E.tool("ffmpeg"), "-v", "error", "-y", *map(str, l.args(0, 9)), "-filter_complex", graph, "-map", "[out]", "-frames:v", "9", "-fps_mode", "passthrough", "-c:v", "libsvtav1", "-preset", "5", "-crf", str(crf), "-g", "65", "-svtav1-params", p, *E.BT709, "-f", "ivf", str(out)], capture_output=True, creationflags=0x4000)
            say(f"AV1 {crf}, {nm}, 9", out, "yuv420p10le")
