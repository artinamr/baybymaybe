"""keys.py <film folder> [stream]: how much of the weight is key frames, and what a longer group would save."""
import json, struct, sys
from pathlib import Path
d = Path(sys.argv[1]); doc = json.loads((d / "film.json").read_text(encoding="utf-8"))
for s in doc["streams"]:
    if len(sys.argv) > 2 and s["name"] != sys.argv[2]: continue
    key, delta, first = [], [], []
    for f, *_ in s["chunks"]:
        b = (d / f).read_bytes()
        n, start = struct.unpack_from("<II", b, 8)
        sizes = struct.unpack_from(f"<{n}I", b, 16)
        for i, z in enumerate(sizes):
            (key if z >> 31 else delta).append(z & 0x7FFFFFFF)
    K, D = sum(key), sum(delta)
    k, m = K / len(key), D / len(delta)
    g = s["gop"]
    say = lambda G: (k + (G - 1) * m) / G / ((k + (g - 1) * m) / g)
    print(f"{s['name']:9} gop {g}: key {k/1e3:.0f} KB each, the others {m/1e3:.1f} KB; keys are {K/(K+D)*100:.0f}% of {(K+D)/1e6:.1f} MB; with groups of " + ", ".join(f"{G}: {say(G)*100:.0f}%" for G in (12, 16, 24, 32, 48, 64)))
