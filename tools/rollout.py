"""
THE REAL RENDER, for days, on the free machines, ten at a time. The whole film goes out as ONE run of some 250 small
jobs of 40 pictures, ten under way and the others waiting: it goes on by itself, whether this laptop is on or not.

    python tools/rollout.py send [list] [per]    everything that is wanted and not there (or a list: lines "name seconds"), `per` pictures a job
    python tools/rollout.py step [n]             brings back what is ready, checks every picture, makes the owner's copy and a small
                                                 one to look at; comes back after n jobs (12), when the run has ended, or when something is wrong
    python tools/rollout.py state                what is there, what is under way, what is left, and how long it takes
    python tools/rollout.py stop [F02]           stops the run, or this one (what is drawn by then still comes back)
    python tools/rollout.py again 8640 8820      pictures (60 a second) to be drawn once more
    python tools/rollout.py extra 8 30 way 2316:2580 4320:5334 [later] [try=list:1] [dry]    one more run beside it (`later`: in line behind
                                                 the one under way on farm/final), of these stretches, from this checkout as it is
    python tools/rollout.py beside 8 3500        eight machines more, beside the run under way: the way in, then that run's last 3500
                                                 pictures from its end backwards. When the two meet: `stop F02`, then `send` for the few left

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
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(r"C:\Nerodyn\tools\pylib")
REPO = "artinamr/baybymaybe"
TREE = "C:/Nerodyn/wt/final"
ROOT = "C:/Nerodyn/story-film/final"
STATE = os.path.join(ROOT, "state.json")
MACHINES = 18                  # (ten of the run under way, eight beside it; the account may have twenty at once, two stay free for the site)
PER = 40                       # pictures a job: under five hours of a machine
MINUTES = 318                  # a machine takes no new picture after this long
GUESS = 7.0                    # minutes a picture, until it is known
HOW = "w=1920 spp=14 ss=1.5 plates=1 z=1 full=1 pack=1"        # (kept as large as they are drawn: 2880 x 1620)
SIZE = (1620, 2880)


def sh(*a, cwd=TREE, most=180, **k):
    """Runs it, in three minutes at most. What it says goes into files, not through a pipe: a pipe that nobody closed held the fetching up for
    two hours one night. Too slow counts as failed."""
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        p = subprocess.Popen(a, cwd=cwd, stdin=subprocess.DEVNULL, stdout=out, stderr=err, **k)
        try:
            p.wait(most)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
        say = []
        for f in (out, err):
            f.seek(0)
            say.append(f.read().decode("utf8", "replace").replace("\r\n", "\n"))
    return subprocess.CompletedProcess(a, p.returncode, *say)


def load():
    s = json.load(open(STATE)) if os.path.exists(STATE) else {"runs": {}, "minutes": []}
    d = os.path.join(ROOT, "new")               # (a run sent while another of these is busy fetching: written down for itself, so nobody writes over it)
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if f[:-5] not in s["runs"]:
            s["runs"][f[:-5]] = json.load(open(os.path.join(d, f)))
    return s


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


def artifacts(run):
    r = sh("gh", "api", "--paginate", f"repos/{REPO}/actions/runs/{run}/artifacts?per_page=100", "--jq", ".artifacts[] | .name")
    return r.stdout.split() if r.returncode == 0 else []


def status(r):
    g = json.loads(sh("gh", "run", "view", str(r["run"]), "--repo", REPO, "--json", "status,conclusion").stdout or "{}")
    return g.get("status"), g.get("conclusion")


def jobs(r):
    """How many of its jobs are under way, waiting, done, failed."""
    q = sh("gh", "api", "--paginate", f"repos/{REPO}/actions/runs/{r['run']}/jobs?per_page=100", "--jq", '.jobs[] | select(.name != "plan") | [.name, .status, .conclusion // "-"] | @tsv')
    n = {}
    if q.returncode:                 # (no answer, or asked too often: next time)
        return n
    for line in q.stdout.splitlines():
        a, st, c = line.split("\t")
        k = c if st == "completed" else st
        n.setdefault(k, []).append(a)
    return n


def send(s, todo=None, per=PER):
    done = have()
    away = {n for r in s["runs"].values() if not r.get("back") for n in r["names"]}
    todo = [x for x in (todo or wanted()) if x[0] not in done and x[0] not in away]
    if not todo:
        return False
    some = todo[:per * 250]                   # (a run may have 256 jobs)
    shards = -(-len(some) // per)
    k = 1 + max([int(i[1:]) for i in s["runs"] if i[0] == "F"] or [0])
    i = f"F{k:02d}"
    open(os.path.join(TREE, "film", "now.txt"), "w", newline="\n").write("".join(f"{a} {t:.6f}\n" for a, t in some))
    os.makedirs(os.path.join(TREE, "farm"), exist_ok=True)
    json.dump({"id": i, "shards": shards, "os": ["windows-11-arm"], "most": int(os.environ.get("MOST", 10)), "args": f"{HOW} most={MINUTES} per={per} plan=film/now.txt"}, open(os.path.join(TREE, "farm", "job.json"), "w"), indent=1)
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
    s["runs"][i] = dict(run=rid, sha=sha, sent=time.time(), names=[a for a, _ in some], first=some[0][0], last=some[-1][0], per=per, got=[])
    save(s)
    print("sent", i, len(some), "pictures in", shards, "jobs,", some[0][0], "to", some[-1][0], "run", rid, flush=True)
    return True


def beside(machines="8", most="3500", per="34"):
    """A second run, from the other checkout's branch (farm/film: nothing there waits for anything), the same film."""
    import farm

    d = sh("git", "diff", "--name-only", "HEAD", "farm/film", "--", "film").stdout.split()
    if [x for x in d if x != "film/now.txt"]:
        raise SystemExit("the film's source is not the same in both checkouts: " + " ".join(d[:9]))
    s = load()
    f = [r for r in s["runs"].values() if not r.get("back")][-1]
    done, when = have(), dict(wanted())
    way = [f"n{round(k / 60 * 1000):05d}" for k in range(240, 0, -1)]
    some = [n for n in way if n not in done] + [n for n in f["names"][::-1] if n not in done][: int(most)]
    when.update({f"n{round(k / 60 * 1000):05d}": -k / 60 for k in range(240, 0, -1)})
    i = "B%02d" % (1 + sum(x[0] == "B" for x in s["runs"]))
    n = -(-len(some) // int(per))
    if n > 250:
        raise SystemExit(f"{n} jobs: too many for one run")
    open(os.path.join(HERE, "..", "film", "now.txt"), "w", newline="\n").write("".join(f"{a} {when[a]:.6f}\n" for a in some))
    os.environ["MOST"] = machines
    farm.send(i, n, f"{HOW} most={MINUTES} per={per} plan=film/now.txt")
    rid = farm.run_of(i)
    os.makedirs(os.path.join(ROOT, "new"), exist_ok=True)
    json.dump(dict(run=rid, sent=time.time(), names=some, first=some[0], last=some[-1], per=int(per), got=[]), open(os.path.join(ROOT, "new", i + ".json"), "w"))
    print("sent", i, len(some), "pictures in", n, "jobs, run", rid, flush=True)


def extra(machines, per, *stretch):
    """One more run beside those under way, from the other checkout's branch: stretches that stand for good (extra 8 30 way 2316:2580 4320:5334; `way` is the way in, -4 to 0; with
    `dry` it only counts; with `later` it waits in line behind the run under way on farm/final instead of going beside it (only one can wait there: a
    newer one takes the place of the one that waits); `try=list:1` and the like go to the drawing). What is there already is not drawn again:
    `again a b` first, where the film has changed."""
    import farm

    dry, stretch = stretch[-1] == "dry", [q for q in stretch if q != "dry"]
    later, stretch = "later" in stretch, [q for q in stretch if q != "later"]
    more, stretch = " ".join(q for q in stretch if "=" in q), [q for q in stretch if "=" not in q]
    how = f"{HOW} {more}".strip()
    s, done = load(), have()
    # (On its way: in a run that hasn't ended, in a job whose pictures are not at home yet. What came home and was set aside is not.)
    away = {n for i, r in s["runs"].items() if not r.get("back") for j, n in enumerate(r["names"]) if f"{i}-{j // r['per']}" not in r["got"]}
    plan = sorted(int(x) for x in open(os.path.join(HERE, "..", "film", "plan.txt")).read().split())
    some, when = [], {}
    for q in stretch:
        if q == "way":
            here = [("n%05d" % round(-i / 60 * 1000), i / 60) for i in range(-240, 0)]
        else:
            a, b = map(int, q.split(":"))
            here = [(f"{f:05d}", f / 60) for f in plan if a <= f < b]
        new = [x for x in here if x[0] not in done and x[0] not in away and x[0] not in when]
        print(q, len(here), "pictures,", len(new), "to be drawn")
        some += [x[0] for x in new]
        when.update(new)
    jobs_ = -(-len(some) // int(per))
    print(len(some), "pictures in", jobs_, "jobs, about", f"{len(some) * rate(s) / 60 / int(machines):.1f} h on {machines} machines")
    if dry or not some:
        return
    if jobs_ > 250:
        raise SystemExit("too many jobs for one run")
    kind = "F" if later else "B"
    i = kind + "%02d" % (1 + max([int(x[1:]) for x in s["runs"] if x[0] == kind] or [0]))
    now = "".join(f"{n} {when[n]:.6f}\n" for n in some)
    if later:                      # (from the other checkout, whose runs wait for one another: brought up to this one's commit first)
        head = sh("git", "rev-parse", "HEAD", cwd=os.path.join(HERE, "..")).stdout.strip()
        r = sh("git", "merge", "--no-edit", "-X", "theirs", head)
        if r.returncode:
            raise SystemExit("merge: " + (r.stdout + r.stderr)[-400:])
        d = sh("git", "diff", "--stat", head, "--", "film", "tools", ":!film/now.txt").stdout.strip()
        if d:
            raise SystemExit("the two checkouts differ after the merge:\n" + d[-600:])
        open(os.path.join(TREE, "film", "now.txt"), "w", newline="\n").write(now)
        json.dump({"id": i, "shards": jobs_, "os": ["windows-11-arm"], "most": int(machines), "args": f"{how} most={MINUTES} per={per} plan=film/now.txt"},
                  open(os.path.join(TREE, "farm", "job.json"), "w", newline="\n"), indent=1)
        sh("git", "add", "farm/job.json", "film/now.txt")
        r = sh("git", "commit", "-m", f"Film: {i}\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>")
        if r.returncode:
            raise SystemExit("commit: " + (r.stdout + r.stderr)[-300:])
        r = sh("git", "push", "origin", "HEAD:farm/final")
        if r.returncode:
            raise SystemExit("push: " + r.stderr[-300:])
        sha, rid = sh("git", "rev-parse", "HEAD").stdout.strip(), None
        for _ in range(40):
            g = json.loads(sh("gh", "run", "list", "--repo", REPO, "--commit", sha, "--json", "databaseId").stdout or "[]")
            if g:
                rid = g[0]["databaseId"]
                break
            time.sleep(4)
    else:
        open(os.path.join(HERE, "..", "film", "now.txt"), "w", newline="\n").write(now)
        os.environ["MOST"] = machines
        farm.send(i, jobs_, f"{how} most={MINUTES} per={per} plan=film/now.txt")
        rid = farm.run_of(i)
    os.makedirs(os.path.join(ROOT, "new"), exist_ok=True)
    json.dump(dict(run=rid, sent=time.time(), names=some, first=some[0], last=some[-1], per=int(per), got=[]), open(os.path.join(ROOT, "new", i + ".json"), "w"))
    print("sent", i, "run", rid, flush=True)


def fetch(s, i, names):
    """These jobs' pictures, checked and put away. Says what is wrong, if anything is."""
    import cv2

    import keep

    r = s["runs"][i]
    want = set(r["names"])
    plates = os.path.join(ROOT, "plates")
    os.makedirs(plates, exist_ok=True)

    def check(p):
        n = os.path.basename(p)[:-4]
        try:
            im = keep.read(p)
        except (OSError, ValueError, TypeError):
            im = None
        z = cv2.imread(p[:-4] + ".z.png", cv2.IMREAD_UNCHANGED)
        if n not in want or im is None or z is None or im.shape[:2] != SIZE or im.max() - im.min() < 0.05:
            return n, False
        for q in (".z.png", p[-4:]):
            os.replace(p[:-4] + q, os.path.join(plates, n + q))
        return n, True

    def down(x):
        """One job's pictures, in at most two and a half minutes a try (a line that died while the laptop slept would wait for ever)."""
        tmp = os.path.join(ROOT, "tmp", x)
        for _ in range(4):
            shutil.rmtree(tmp, ignore_errors=True)
            if sh("gh", "run", "download", str(r["run"]), "--repo", REPO, "-n", x, "-D", tmp, most=150).returncode == 0:
                return x, tmp
            time.sleep(8)
        return x, None

    good, bad, lost = [], [], []
    line = ThreadPoolExecutor(3)
    for x, tmp in line.map(down, names):
        if tmp is None:
            lost.append(x)
            continue
        fs = [os.path.join(d, f) for d, _, g in os.walk(tmp) for f in g if f.endswith((".png", ".jxl")) and not f.endswith((".z.png", ".tmp.jxl"))]
        with ThreadPoolExecutor(3) as ex:
            for n, o in ex.map(check, fs):
                (good if o else bad).append(n)
        for d, _, g in os.walk(tmp):
            for f in g:
                if f.endswith(".log"):
                    s["minutes"] += [float(m) / 60 for m in re.findall(r"^took ([\d.]+)", open(os.path.join(d, f)).read(), re.M)]
        shutil.rmtree(tmp, ignore_errors=True)
        r["got"].append(x)
        save(s)
    return good, bad, lost


def after():
    """Every picture at full quality into the owner's folder (and a small copy to look at), and held against the preview."""
    said = []
    for tool, *arg in (("keep.py", os.path.join(ROOT, "plates")), ("gallery.py", "film"), ("verify.py",)):
        q = sh(sys.executable, os.path.join(HERE, tool), *arg, most=1500, cwd=None, env={**os.environ, "ONLY_NEW": "1"})
        out = (q.stdout.strip().splitlines() or q.stderr.strip().splitlines()[-3:] or ["?"])[:14]
        said += out
        print(" ", tool, "\n    ".join(out), flush=True)
    return said


def step(n="12"):
    """Bring back what is ready, for as long as it takes to have n jobs more."""
    n, t0, news = int(n), time.time(), 0
    while True:
        s = load()
        out = {i: r for i, r in s["runs"].items() if not r.get("back")}
        if not out:
            left = [x for x in wanted() if x[0] not in have()]
            print("nothing is under way;", len(left), "pictures left to be drawn")
            return
        ended = wrong = False
        for i, r in out.items():
            st, end = status(r)
            new = [x for x in artifacts(r["run"]) if x not in r["got"]]
            if new:
                good, bad, lost = fetch(s, i, new)
                news += len(new)
                wrong |= bool(bad) or len(good) < 0.5 * r["per"] * len(new)
                print(time.strftime("%H:%M"), i, "jobs", " ".join(x.split("-")[-1] for x in new[:20]), len(good), "good", ("BAD " + " ".join(bad[:9])) if bad else "", ("NOT FETCHED " + " ".join(lost[:9])) if lost else "", f"{rate(s):.1f} min a picture", flush=True)
                after()
            if st == "completed" and not [x for x in artifacts(r["run"]) if x not in r["got"]]:
                r["back"] = time.time()
                save(s)
                print(i, "has ended:", end, "; not drawn of it:", len(set(r["names"]) - have()), flush=True)
                ended |= end != "cancelled"          # (stopped by hand: nothing to be said about it)
            f = jobs(r).get("failure", [])
            if len(f) > r.get("failed", 0):
                r["failed"] = len(f)
                save(s)
                wrong = True
                print(i, "JOBS FAILED:", len(f), f[-3:], flush=True)
        if news >= n or ended or wrong or time.time() - t0 > 11 * 3600:
            state()
            return
        print(time.strftime("%H:%M"), "nothing else is ready", flush=True)          # (so that anyone can see it is alive)
        time.sleep(180)


def stop(only=None):
    s = load()
    for i, r in s["runs"].items():
        if not r.get("back") and only in (None, i):
            print(i, sh("gh", "run", "cancel", str(r["run"]), "--repo", REPO).stdout.strip() or "asked to stop")


def state():
    s = load()
    w, h = wanted(), have()
    left = [x for x in w if x[0] not in h]
    print(len(w), "pictures in all,", len(w) - len(left), "there,", len(left), "left:", f"{len(left) * rate(s) / 60 / MACHINES:.0f} h at {rate(s):.1f} min each on {MACHINES} machines")
    for i, r in s["runs"].items():
        if not r.get("back"):
            print(" under way:", i, r["first"], "to", r["last"], len(r["names"]), "pictures, sent", time.strftime("%a %H:%M", time.localtime(r["sent"])), "jobs:", {k: len(v) for k, v in jobs(r).items()}, "fetched", len(r["got"]))


def again(a, b=None):
    """What stands of a stretch (again 5334 9601; again way: the way in) is set aside, to be drawn anew. The owner's folder keeps the old picture until the new one takes its place."""
    n = 0
    for f in have():
        if (a == "way" and f[0] == "n") or (a != "way" and re.fullmatch(r"\d{5}", f) and int(a) <= int(f) < int(b)):
            for d, e in (("plates", ".jxl"), ("plates", ".png"), ("plates", ".z.png"), ("look", ".jpg")):
                p = os.path.join(ROOT, d, f + e)
                if os.path.exists(p):
                    os.makedirs(os.path.join(ROOT, "old"), exist_ok=True)
                    os.replace(p, os.path.join(ROOT, "old", f + e))
            n += 1
    print(n, "pictures set aside, to be drawn again")


if __name__ == "__main__":
    if sys.argv[1] == "send":
        lst = [(q[0], float(q[1])) for q in map(str.split, open(sys.argv[2])) if len(q) == 2] if len(sys.argv) > 2 and sys.argv[2] != "-" else None
        if not send(load(), lst, int(sys.argv[3]) if len(sys.argv) > 3 else PER):
            print("nothing left to send")
    else:
        globals()[sys.argv[1]](*sys.argv[2:])
