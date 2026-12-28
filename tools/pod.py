"""
The rented machine, from home (it runs tools/pod.sh):

    python tools/pod.py send <id> "<shot.py args>" [each=4]      a new job: pushed with the film as it stands
    python tools/pod.py look <address>                            what it is doing
    python tools/pod.py get  <address> <id> [once]                fetch what is done into C:/Nerodyn/story-film/pod/<id>, until the job ends
"""
import json
import os
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = "C:/Nerodyn/story-film/pod"
UA = {"User-Agent": "Mozilla/5.0"}


def sh(*a):
    r = subprocess.run(a, cwd=HERE, capture_output=True, text=True, encoding="utf8")
    return (r.stdout + r.stderr).strip()


def send(i, args, *more):
    o = {"id": i, "args": args, "each": 4, **{k: int(v) if v.isdigit() else v for k, v in (m.split("=", 1) for m in more)}}
    json.dump(o, open(os.path.join(HERE, "farm", "pod.json"), "w"), indent=1)
    sh("git", "add", "-A")
    print(sh("git", "commit", "-m", f"Pod: {i}\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>").splitlines()[0])
    print(sh("git", "push", "origin", "HEAD:farm/film").splitlines()[-1])


def fetch(u, tries=5):
    for k in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90).read()
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(2 + 3 * k)


def look(base):
    print(fetch(base.rstrip("/") + "/log.txt").decode("utf8", "replace")[-1500:])


def get(base, i, once=""):
    base = base.rstrip("/")
    d = os.path.join(OUT, i)
    os.makedirs(d, exist_ok=True)
    t0, still = time.time(), 0
    while True:
        L = json.loads(fetch(base + "/list.json"))
        todo = [(p, n) for p, n in L.items() if p.startswith(f"out/{i}/") and (p.endswith(".txt") or not os.path.exists(os.path.join(d, os.path.basename(p))) or os.path.getsize(os.path.join(d, os.path.basename(p))) != n)]

        def one(x):
            p, n = x
            b = fetch(base + "/" + p)
            if len(b) != n and not p.endswith(".txt"):
                return 0
            q = os.path.join(d, os.path.basename(p))
            open(q + ".part", "wb").write(b)
            os.replace(q + ".part", q)
            return len(b)

        with ThreadPoolExecutor(8) as ex:
            n = sum(ex.map(one, todo))
        logs = [open(os.path.join(d, f), encoding="utf8", errors="replace").read() for f in os.listdir(d) if f.startswith("log")]
        ended = logs and all("DONE" in l.strip().splitlines()[-1] for l in logs if l.strip())
        have = len([f for f in os.listdir(d) if f.endswith((".jxl", ".jpg"))])
        print(f"{time.strftime('%H:%M')} {have} pictures, {n / 1e6:.0f} MB fetched", flush=True)
        if once or (ended and not [x for x in todo if not x[0].endswith(".txt")]):
            return
        time.sleep(45)


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
