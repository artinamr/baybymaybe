"""gpuself.py <trace.json> [thread=CrGpuMain]: self time by event name on a thread, ms per second of trace"""
import json, sys
from collections import defaultdict
T = json.load(open(sys.argv[1], encoding="utf-8"))["traceEvents"]
want = sys.argv[2] if len(sys.argv) > 2 else "CrGpuMain"
names = {(e["pid"], e["tid"]): e["args"]["name"] for e in T if e.get("name") == "thread_name"}
for key in [k for k, v in names.items() if v == want]:
    ev = sorted((e for e in T if e.get("ph") == "X" and (e["pid"], e["tid"]) == key), key=lambda e: (e["ts"], -e.get("dur", 0)))
    if not ev: continue
    t0, t1 = ev[0]["ts"], max(e["ts"] + e.get("dur", 0) for e in ev)
    own, n = defaultdict(float), defaultdict(int)
    stack = []
    for e in ev:
        while stack and stack[-1][0]["ts"] + stack[-1][0].get("dur", 0) <= e["ts"]:
            q, inner = stack.pop(); own[q["name"]] += q.get("dur", 0) - inner; n[q["name"]] += 1
        if stack: stack[-1][1] += e.get("dur", 0)
        stack.append([e, 0])
    while stack:
        q, inner = stack.pop(); own[q["name"]] += q.get("dur", 0) - inner; n[q["name"]] += 1
    s = (t1 - t0) / 1e6
    print(f"{want} {key}: {s:.1f} s, busy {sum(own.values()) / 1000 / s:.0f} ms a second")
    for k, v in sorted(own.items(), key=lambda q: -q[1])[:18]:
        print(f"  {v / 1000 / s:7.1f} ms/s  {n[k] / s:7.0f} a second  {v / 1000 / max(1, n[k]):6.2f} ms each  {k}")
