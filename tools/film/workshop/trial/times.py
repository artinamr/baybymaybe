"""What times and rate do the encoders see, from a list of pictures?"""
import subprocess, sys
sys.dont_write_bytecode = True; sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import encode as E
from pathlib import Path
files = [Path(f"C:/Nerodyn/story-film/player/t1/c/{i:05d}.jpg") for i in range(12)]
deps = [Path(f"C:/Nerodyn/story-film/player/t1/z/{i:05d}.png") for i in range(12)]
for fps in (60, 30, 15):
    a = E.Source.listing(files, fps); d = E.Source.listing(deps, fps)
    g = E.coded_graph(E.FULL, False, True, 1.0, 2, 1.1)
    r = subprocess.run([E.tool("ffmpeg"), "-v", "error", *map(str, a.args(0, 12)), *map(str, d.args(0, 12)), "-filter_complex", g, "-map", "[out]", "-fps_mode", "passthrough", "-f", "framecrc", "-"], capture_output=True, text=True)
    head = [l for l in r.stdout.splitlines() if l.startswith("#")]; rows = [l.split(",") for l in r.stdout.splitlines() if not l.startswith("#")]
    print(fps, head[1:3], [q[2].strip() for q in rows], r.stderr[:300])
    out = f"C:/Nerodyn/story-film/player/t1/t{fps}.h264"
    subprocess.run([E.tool("ffmpeg"), "-v", "error", "-y", *map(str, a.args(0, 12)), *map(str, d.args(0, 12)), "-filter_complex", g, "-map", "[out]", "-fps_mode", "passthrough", *E.codec_args("h264", 23, 24, "quick"), out])
    print("   ", E.Source.look(Path(out)))
