"""
TWO WAYS OF DRAWING, on one machine, one after the other: how long does each take, and is it the same picture?

    farm.py send ab1 3 "run=film/ab.py out=out ways=fast:0,fast:1 rounds=2 times=101/125.4/148.5 w=960 spp=20 plates=1"

Every machine takes one of the times (deal=i/n). Pictures are named <time>_<way><round>; the times are printed as "TOOK".
"""
import os
import re
import subprocess
import sys
import time

import bpy

A = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:] if "=" in a)
i, n = map(int, A.pop("deal", "0/1").split("/"))
ways, rounds, times = A.pop("ways").split(","), int(A.pop("rounds", 1)), A.pop("times").split("/")
A.pop("run")
for r in range(rounds):
    for t in times[i::n]:
        for k, way in enumerate(ways):
            a = time.time()
            q = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "-noaudio", "--python-exit-code", "1", "-P", "film/shot.py", "--",
                                *(f"{x}={y}" for x, y in A.items()), f"times={t}", f"tag=_{k}{r}", f"try={way}"], capture_output=True, text=True, errors="replace")
            m = re.search(r"FRAME .*", q.stdout)
            print("TOOK", t, way, r, m.group(0) if m else (q.stdout + q.stderr)[-600:], f"whole {time.time() - a:.0f}s", flush=True)
