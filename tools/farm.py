"""
Send a job to the farm, or bring one back.
    python tools/farm.py send <id> <shards> "<shot.py args>" [os,os]       (MOST=4 before it: no more than four machines at once)
    python tools/farm.py get <id>            waits for the run, then unpacks into C:/Nerodyn/story-film/farm/<id>
"""
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

REPO = "artinamr/baybymaybe"
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = "C:/Nerodyn/story-film/farm"


def sh(*a, **k):
    return subprocess.run(a, cwd=HERE, capture_output=True, text=True, encoding="utf8", **k)


def send(i, n, args, os_="windows-11-arm"):
    os.makedirs(os.path.join(HERE, "farm"), exist_ok=True)
    json.dump({"id": i, "shards": int(n), "os": os_.split(","), "args": args, "most": int(os.environ.get("MOST", 10))}, open(os.path.join(HERE, "farm", "job.json"), "w"), indent=1)
    sh("git", "add", "-A")
    r = sh("git", "commit", "-m", f"Film: {i}\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>")
    print(r.stdout.strip().splitlines()[0] if r.stdout else r.stderr[-400:])
    r = sh("git", "push", "origin", "HEAD:" + (sh("git", "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() or "farm/film"))      # (every working copy sends from its own branch)
    print((r.stderr or r.stdout).strip().splitlines()[-1])


def run_of(i):
    for _ in range(40):
        sha = sh("git", "log", "--format=%H", "-1", "--grep", f"^Film: {i}$").stdout.strip()
        r = json.loads(sh("gh", "run", "list", "--repo", REPO, "--commit", sha, "--json", "databaseId,status,conclusion").stdout or "[]")
        if r:
            return r[0]["databaseId"]
        time.sleep(5)
    raise SystemExit("no run")


def get(i, wait=True):
    rid = run_of(i)
    d = os.path.join(OUT, i)
    got = set()
    t0 = time.time()
    over = False
    while True:
        a = json.loads(sh("gh", "api", f"repos/{REPO}/actions/runs/{rid}/artifacts?per_page=100").stdout or "{}").get("artifacts", [])
        def one(x):
            tmp = os.path.join(OUT, "tmp", x["name"])
            shutil.rmtree(tmp, ignore_errors=True)
            r = sh("gh", "run", "download", str(rid), "--repo", REPO, "-n", x["name"], "-D", tmp)
            if r.returncode:
                return
            os.makedirs(d, exist_ok=True)
            for f in os.listdir(tmp):
                os.replace(os.path.join(tmp, f), os.path.join(d, f))
            got.add(x["name"])

        new = [x for x in a if x["name"] not in got and not x["expired"]]
        if new:
            with ThreadPoolExecutor(6) as ex:
                list(ex.map(one, new))
        s = json.loads(sh("gh", "run", "view", str(rid), "--repo", REPO, "--json", "status,conclusion").stdout or "{}")
        if s.get("status") == "completed" and not over:
            over = True   # (one more look: the last pieces arrive as it ends)
            time.sleep(4)
            continue
        if over and len(got) >= len(a):
            print(i, s["conclusion"], len(got), "parts", len(os.listdir(d)) if os.path.isdir(d) else 0, "files", f"{time.time() - t0:.0f}s")
            return
        if not wait:
            print(i, s, len(got))
            return
        time.sleep(50)           # (GitHub answers five thousand questions an hour, and several of these wait at once)


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
