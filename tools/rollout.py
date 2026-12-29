"""
THE REAL RENDER, for days, on the free machines: ten at a time, a stretch of the film after another.

    python tools/rollout.py state                what is there, what is under way, what is left, and how long it takes
    python tools/rollout.py step                 keeps one run going and one waiting; waits for one to end, brings it
                                                 back, checks every picture, makes it small (JPEG XL) and a small graded copy to look at
    python tools/rollout.py again 8640 8820      pictures (60 a second) to be drawn once more

It works in its own checkout (C:/Nerodyn/wt/final, branch farm/final), so nothing half made on the other
one is ever drawn. What is to be drawn, in order: C:/Nerodyn/story-film/final/order.txt, one stretch a line:
    film 600 936        pictures of film/plan.txt, 60 a second (film 0 9601 12: every twelfth)
    way                 the way in, -4 to 0
Everything it knows is in final/state.json.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(r"C:\Nerodyn\tools\pylib")
REPO = "artinamr/baybymaybe"
TREE = "C:/Nerodyn/wt/final"
ROOT = "C:/Nerodyn/story-film/final"
STATE = os.path.join(ROOT, "state.json")
MACHINES = 10
MINUTES = 318                  # a machine takes no new picture after this long
GUESS = 7.0                    # minutes a picture, until it is known
HOW = "w=1920 spp=14 ss=1.5 plates=1 z=1 full=1 pack=1"        # (kept as large as they are drawn: 2880 x 1620)
SIZE = (1620, 2880)


def sh(*a, cwd=TREE, **k):
    return subprocess.run(a, cwd=cwd, capture_output=True, text=True, encoding="utf8", **k)


def load():
    return json.load(open(STATE)) if os.path.exists(STATE) else {"runs": {}, "minutes": []}


def save(s):
    json.dump(s, open(STATE + ".tmp", "w"), indent=1)
    os.replace(STATE + ".tmp", STATE)


def have():
    d = os.path.join(ROOT, "plates")
    return {f.rsplit(".", 1)[0] for f in os.listdir(d) if re.fullmatch(r"n?\d+\.(jxl|png)", f)} if os.path.isdir(d) else set()


def wanted():
    """[(name, seconds)] in the order they are to be drawn."""
    plan = sorted(int(x) for x in open(os.path.join(TREE, "film", "plan.txt")).read().split())
    out, seen = [], set()
    for line in open(os.path.join(ROOT, "order.txt")):
        w = line.split("#")[0].split()
        if not w:
            continue
        if w[0] == "film":
            a, b = int(w[1]), int(w[2])
            some = [(f"{f:05d}", f / 60) for f in plan if a <= f < b and (f - a) % int(w[3] if len(w) > 3 else 1) == 0]
        elif w[0] == "way":
            some = [("n%05d" % round(-i / 60 * 1000), i / 60) for i in range(-240, 0)]
        else:
            raise SystemExit("order.txt: " + line)
        for x in some:
            if x[0] not in seen:
                seen.add(x[0])
                out.append(x)
    return out


def rate(s):
    m = s["minutes"][-400:]
    return sum(m) / len(m) if m else GUESS


def send(s):
    done = have()
    away = {n for r in s["runs"].values() if not r.get("back") for n in r["names"]}
    todo = [x for x in wanted() if x[0] not in done and x[0] not in away]
    if not todo:
        return False
    n = int(MACHINES * MINUTES / rate(s) * 1.04)
    some = todo[:n]
    k = 1 + max([int(i[1:]) for i in s["runs"]] or [0])
    i = f"F{k:02d}"
    shards = min(MACHINES, max(1, len(some) // 3))
    open(os.path.join(TREE, "film", "now.txt"), "w", newline="\n").write("".join(f"{a} {t:.6f}\n" for a, t in some))
    os.makedirs(os.path.join(TREE, "farm"), exist_ok=True)
    json.dump({"id": i, "shards": shards, "os": ["windows-11-arm"], "args": f"{HOW} most={MINUTES} plan=film/now.txt"}, open(os.path.join(TREE, "farm", "job.json"), "w"), indent=1)
    sh("git", "add", "farm/job.json", "film/now.txt")
    r = sh("git", "commit", "-m", f"Film: {i}\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>")
    if r.returncode:
        raise SystemExit("commit: " + (r.stdout + r.stderr)[-300:])
    r = sh("git", "push", "origin", "HEAD:farm/final")
    if r.returncode:
        raise SystemExit("push: " + r.stderr[-300:])
    sha = sh("git", "rev-parse", "HEAD").stdout.strip()
    rid = None
    for _ in range(40):
        g = json.loads(sh("gh", "run", "list", "--repo", REPO, "--commit", sha, "--json", "databaseId").stdout or "[]")
        if g:
            rid = g[0]["databaseId"]
            break
        time.sleep(4)
    s["runs"][i] = dict(run=rid, sha=sha, sent=time.time(), names=[a for a, _ in some], first=some[0][0], last=some[-1][0])
    save(s)
    print("sent", i, len(some), "pictures,", some[0][0], "to", some[-1][0], flush=True)
    return True


def bring(s, i):
    """What a run has drawn, checked and put away."""
    import cv2

    import keep

    r = s["runs"][i]
    a = json.loads(sh("gh", "api", f"repos/{REPO}/actions/runs/{r['run']}/artifacts?per_page=100").stdout or "{}").get("artifacts", [])
    tmp = os.path.join(ROOT, "tmp", i)
    shutil.rmtree(tmp, ignore_errors=True)

    def one(x):
        for _ in range(4):
            q = sh("gh", "run", "download", str(r["run"]), "--repo", REPO, "-n", x["name"], "-D", os.path.join(tmp, x["name"]))
            if q.returncode == 0:
                return True
            shutil.rmtree(os.path.join(tmp, x["name"]), ignore_errors=True)
            time.sleep(10)
        return False

    with ThreadPoolExecutor(3) as ex:
        ok = list(ex.map(one, a))
    names = set(r["names"])
    good, bad = [], []
    os.makedirs(os.path.join(ROOT, "plates"), exist_ok=True)

    def check(p):
        n = os.path.basename(p)[:-4]
        try:
            im = keep.read(p)
        except (OSError, ValueError, TypeError):
            im = None
        z = cv2.imread(p[:-4] + ".z.png", cv2.IMREAD_UNCHANGED)
        if n not in names or im is None or z is None or im.shape[:2] != SIZE or im.max() - im.min() < 0.05:
            return n, False
        for q in (".z.png", p[-4:]):
            os.replace(p[:-4] + q, os.path.join(ROOT, "plates", n + q))
        return n, True

    fs = [os.path.join(d, f) for d, _, g in os.walk(tmp) for f in g if f.endswith((".png", ".jxl")) and not f.endswith((".z.png", ".tmp.jxl"))]
    with ThreadPoolExecutor(4) as ex:
        for n, o in ex.map(check, fs):
            (good if o else bad).append(n)
    for d, _, g in os.walk(tmp):
        for f in g:
            if f.endswith(".log"):
                s["minutes"] += [float(m) / 60 for m in re.findall(r"^took ([\d.]+)", open(os.path.join(d, f)).read(), re.M)]
    shutil.rmtree(tmp, ignore_errors=True)
    r["back"], r["good"], r["bad"], r["parts"] = time.time(), len(good), bad, f"{sum(ok)}/{len(a)}"
    save(s)
    left = names - set(good)
    print(i, "back:", len(good), "good,", len(bad), "bad,", len(left), "not drawn this time,", f"{rate(s):.1f} min a picture", flush=True)
    # Every picture at full quality into the owner's folder (and a small copy to look at), and the plates made small on the disk.
    for tool, *arg in (("gallery.py", "film"), ("keep.py", os.path.join(ROOT, "plates")), ("verify.py",)):
        q = subprocess.run([sys.executable, os.path.join(HERE, tool), *arg], capture_output=True, text=True, encoding="utf8", env={**os.environ, "ONLY_NEW": "1"})
        print(" ", tool, "\n    ".join((q.stdout.strip().splitlines() or q.stderr.strip().splitlines()[-3:] or ["?"])[:12]), flush=True)


def status(r):
    g = json.loads(sh("gh", "run", "view", str(r["run"]), "--repo", REPO, "--json", "status,conclusion").stdout or "{}")
    return g.get("status"), g.get("conclusion")


def step():
    os.makedirs(ROOT, exist_ok=True)
    s = load()
    t0 = time.time()
    while True:
        out = {i: r for i, r in s["runs"].items() if not r.get("back")}
        while len(out) < 2 and send(s):
            out = {i: r for i, r in s["runs"].items() if not r.get("back")}
        if not out:
            print("ALL THERE:", len(have()), "pictures")
            return
        for i, r in out.items():
            st, end = status(r)
            if st == "completed":
                time.sleep(5)
                bring(s, i)
                while len({k for k, v in s["runs"].items() if not v.get("back")}) < 2 and send(s):
                    pass
                state()
                return
        if time.time() - t0 > 9 * 3600:
            print("nothing has come back for nine hours")
            return
        time.sleep(60)


def state():
    s = load()
    w, h = wanted(), have()
    left = [x for x in w if x[0] not in h]
    out = {i: r for i, r in s["runs"].items() if not r.get("back")}
    print(len(w), "pictures in all,", len(w) - len(left), "there,", len(left), "left:", f"{len(left) * rate(s) / 60 / MACHINES:.0f} h at {rate(s):.1f} min each on {MACHINES} machines")
    for i, r in out.items():
        print(" under way:", i, r["first"], "to", r["last"], len(r["names"]), "pictures, sent", time.strftime("%H:%M", time.localtime(r["sent"])), status(r)[0])


def again(a, b):
    n = 0
    for f in have():
        if re.fullmatch(r"\d{5}", f) and int(a) <= int(f) < int(b):
            import gallery
            p = os.path.join(gallery.FILM, f + ".jpg")
            if os.path.exists(p):
                os.remove(p)       # (it is made again from the new plate)
            for d, e in (("plates", ".jxl"), ("plates", ".png"), ("plates", ".z.png"), ("look", ".jpg")):
                p = os.path.join(ROOT, d, f + e)
                if os.path.exists(p):
                    os.makedirs(os.path.join(ROOT, "old"), exist_ok=True)
                    os.replace(p, os.path.join(ROOT, "old", f + e))
            n += 1
    print(n, "set aside, to be drawn once more")


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
