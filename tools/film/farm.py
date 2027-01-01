"""
THE FILM, ENCODED ON OTHER MACHINES. Its stretches of 96 pictures (encode.py: "cells") go out to the host's free runners, a
few to a job. Each job fetches the plates it needs from the render's own results, and brings back finished folders; at home they
only have to be put side by side. The laptop does nothing but ask and unpack.

    python tools/film/farm.py plan E01 [--cells 10,11,20-23] [--per 2] [--machines 18] [-- --hevc 27 ...]
                                          writes farm/encode.json: what each job makes, and where what it needs lies. Without --cells:
                                          every cell whose plates are all at home and that isn't finished yet. Nothing is sent.
    python tools/film/farm.py plan T01 --tape
                                          the same for the fallback video, once all cells are finished: one job
    python tools/film/farm.py send        commits that file and pushes this branch as farm/encode: that starts the run
    python tools/film/farm.py home story-test fade.zip 5916 5975
                                          pictures that were finished at home and that no run has: into a draft of a release, where the machines find them
    python tools/film/farm.py get E01     brings home what is finished, as often as you like, into <shelves>/E01

On the machine itself (.github/workflows/film-encode.yml): `farm.py matrix` says which jobs there are, `farm.py job 3` does one.

Then, at home: encode.py ... --shelves <shelves> --join (or without --join: what is still missing is made here, or filled with the preview).
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TREE = HERE.parent.parent
sys.path.insert(0, str(HERE))

REPO = "artinamr/baybymaybe"
BRANCH = "farm/encode"
PLAN = TREE / "farm" / "encode.json"
# At home: what the studio knows about its runs, its plates and moves, the film's meta, and where the finished cells lie.
FINAL = Path("C:/Nerodyn/story-film/final")
META = Path("C:/Nerodyn/story-film/film.meta.json")
SHELVES = Path("C:/Nerodyn/story-film/player/shelves")
# The runs that worked out how far everything goes by itself, THE NEWEST FIRST: a picture takes its moves from the first that has
# it. `of`: the film's pictures in it, from .. up to (sixtieths of a second; before 0: the way in), as many stretches as there are,
# in the order they were given out; all of them together were cut into `parts` equal parts, called <name>-0, <name>-1 ... (or
# from `first` on). The last picture of the film has none of its own (nothing comes after it).
MOVES = [
    {"run": 53104441026, "name": "v6", "of": [[6790, 7100]], "parts": 3},
    {"run": 53076098475, "name": "v5", "of": [[5232, 5782], [9048, 9143], [1020, 1650], [1700, 2010], [2400, 2432], [3390, 3856], [57, 60], [687, 690], [885, 888], [-68, -58]], "parts": 18},
    {"run": 52869744818, "name": "v2", "of": [[1040, 1700], [2560, 3560], [4680, 9600]], "parts": 40},
    {"run": 52499938889, "name": "v1", "of": [[-240, 9600]], "parts": 40},
]
# Pictures that were finished at home (two drawings of a moment laid over each other, the studio's tools/fadein.py), so that no run
# has them: FINAL/home.json, [{"release": "<a draft>", "asset": "<name>.zip", "names": ["05916", ...]}]; `farm.py home` makes it.
HOME = FINAL / "home.json"
# The stream: 240 pictures of the way in, brought up to whole cells, then the film.
WAY, LEAD, CELL, REACH = 240, 288, 96, 3


def sh(*a, **k):
    return subprocess.run([str(x) for x in a], cwd=TREE, capture_output=True, text=True, encoding="utf8", **k)


def name(k):
    """What the studio calls the film's picture `k` (before the film: milliseconds)."""
    return f"{k:05d}" if k >= 0 else f"n{round(-k * 1000 / 60):05d}"


def length():
    """The film's pictures, from its map."""
    return round(float(json.loads(META.read_text(encoding="utf-8"))["map"][-1][1]) * 60) + 1


def pictures(cell, last, reach=REACH):
    """The film's pictures a cell is made of, and those next to them that have a say in it (develop.py holds the light still by them)."""
    a = cell * CELL - LEAD
    return list(range(max(-WAY, a - reach), min(last, a + CELL - 1 + reach) + 1))


def numbers(text):
    """10,11,20-23"""
    out = []
    for x in text.split(","):
        a, _, b = x.partition("-")
        out += range(int(a), int(b or a) + 1)
    return out


def runs():
    """Where every picture lies: {name: [(run, part)]}. Drawn twice: from the newest run first (of those that were brought home from there)."""
    s = json.loads((FINAL / "state.json").read_text())
    for f in sorted((FINAL / "new").glob("*.json")) if (FINAL / "new").is_dir() else []:
        s["runs"].setdefault(f.stem, json.loads(f.read_text()))
    out = {}
    for i, r in s["runs"].items():
        for j, n in enumerate(r["names"]):
            part = f"{i}-{j // r['per']}"
            out.setdefault(n, []).append((part not in r.get("got", []), -r.get("sent", 0), r["run"], part))
    return {n: [q[2:] for q in sorted(qs)] for n, qs in out.items()}


def finished_at_home():
    """{name: [release, asset]} of those that only the laptop has."""
    return {n: [z["release"], z["asset"]] for z in json.loads(HOME.read_text(encoding="utf-8")) for n in z["names"]} if HOME.exists() else {}


def home(a):
    """Puts the plates from .. to (both of them too) into a zip on a draft of a release, where the machines can fetch them and nobody else sees them."""
    import tempfile
    import zipfile

    import encode

    ns = [name(k) for k in range(a.first, a.last + 1)]
    with tempfile.TemporaryDirectory() as d:
        z = Path(d) / a.asset
        with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as f:
            for n in ns:
                for e in (".jxl", ".z.png"):
                    f.write(FINAL / "plates" / (n + e), n + e)
        r = sh("gh", "release", "upload", a.release, z, "--repo", REPO, "--clobber")
    if r.returncode:
        sys.exit(r.stderr)
    was = json.loads(HOME.read_text(encoding="utf-8")) if HOME.exists() else []
    HOME.write_text(json.dumps([q for q in was if q["asset"] != a.asset] + [{"release": a.release, "asset": a.asset, "names": ns}]), encoding="utf-8")
    print(f"{len(ns)} pictures in {a.asset} on {a.release}; the first: {encode.mark(FINAL / 'plates' / (ns[0] + '.jxl'))}")


def moved(p, last):
    """Where the moves of the film's picture `p` lie: (run, part), in the newest run that has it."""
    p = min(p, last - 1)
    for m in MOVES:
        n, before = sum(b - a for a, b in m["of"]), 0
        for a, b in m["of"]:
            if a <= p < b:
                q = before + p - a
                j = next(j for j in range(m["parts"]) if q < (j + 1) * n // m["parts"])
                return m["run"], f"{m['name']}-{m.get('first', 0) + j}"
            before += b - a
    sys.exit(f"{name(p)}: none of the runs in MOVES has its moves. Nothing planned.")


def finished():
    """The cells that are at home, and what they were made of: {number: note}."""
    out = {}
    for f in SHELVES.rglob("cell-*/note.json") if SHELVES.is_dir() else []:
        k, note = int(f.parent.name[5:]), json.loads(f.read_text(encoding="utf-8"))
        if note.get("when", 0) >= out.get(k, {}).get("when", 0):
            out[k] = note
    return out


def plan(a):
    import encode

    assert CELL == encode.CELL
    last = length() - 1
    cells = -(-(LEAD + last + 1) // CELL)
    base = {"id": a.id, "map": json.loads(META.read_text(encoding="utf-8"))["map"], "machines": a.machines, "args": a.more}
    if a.tape:
        got = sorted(SHELVES.glob("*/*/from.json"))
        there = {**{k: n for k, n in finished().items()}}
        gone = [k for k in range(cells) if k not in there]
        if gone:
            sys.exit(f"the fallback is made of the whole film; not finished: {encode.ranges(gone)}")
        jobs = [{"i": 0, "what": "tape", "get": [[*json.loads(f.read_text()), "shelves"] for f in got]}]
        return write({**base, "jobs": jobs})
    where, plates, moves, mine = runs(), FINAL / "plates", FINAL / "moves", finished_at_home()
    done = finished()
    ready, wait = [], []
    for k in numbers(a.cells) if a.cells else range(cells):
        if not a.cells and k in done:
            continue
        need = [name(p) for p in pictures(k, last)]
        still = [name(min(p, last - 1)) for p in pictures(k, last) if not (moves / f"{name(min(p, last - 1))}.m.png").exists()]
        if still:
            sys.exit(f"cell {k}: the moves of {len(still)} of its pictures are not at home ({still[0]} ...): tools/moveshome.py. Nothing planned.")
        (ready if all((plates / f"{n}.jxl").exists() and (plates / f"{n}.z.png").exists() for n in need) else wait).append(k)
    if a.cells and wait:
        sys.exit(f"their plates are not all at home yet: cells {encode.ranges(wait)}")
    # Neighbours go together: they share most of what has to be fetched.
    groups, some = [], []
    for k in ready:
        if some and (k != some[-1] + 1 or len(some) >= a.per):
            groups.append(some)
            some = []
        some.append(k)
    groups += [some] if some else []
    jobs = []
    for i, ks in enumerate(groups):
        ps = sorted({p for k in ks for p in pictures(k, last)})
        get, also, marks, going = [], [], {}, {}
        for p in ps:
            n = name(p)
            if n not in where:
                sys.exit(f"{n}: no run has drawn it")
            # (The one that is at home is the one that counts. Drawn twice, it is the newest run's; should it not be, the others are looked through.)
            marks[n] = encode.mark(plates / f"{n}.jxl")
            if n in mine:
                if [*mine[n], "asset"] not in get:
                    get.append([*mine[n], "asset"])
                continue
            for run, part in where[n][:1]:
                if [run, part, "plates"] not in get:
                    get.append([run, part, "plates"])
            for run, part in where[n][1:]:
                if [run, part, "plates"] not in also:
                    also.append([run, part, "plates"])
        for n, p in {name(min(p, last - 1)): p for p in ps}.items():
            run, part = moved(p, last)
            going[n] = [part, encode.mark(moves / f"{n}.m.png")]
            if [run, part, "moves"] not in get:
                get.append([run, part, "moves"])
        also = [q for q in also if q not in get]
        jobs.append({"i": i, "what": encode.ranges(ks).replace(" ", ""), "first": ps[0], "last": ps[-1], "get": get, "also": also, "marks": marks, "moves": going})
    write({**base, "jobs": jobs})
    if wait:
        print(f"not drawn yet: cells {encode.ranges(wait)}")


def write(doc):
    PLAN.parent.mkdir(exist_ok=True)
    PLAN.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    n = len(doc["jobs"])
    print(f"{PLAN}: {doc['id']}, {n} job{'s' if n != 1 else ''}, {doc['machines']} machines at once" + (f"; for encode.py: {' '.join(doc['args'])}" if doc["args"] else ""))
    for j in doc["jobs"]:
        kinds = {k: sum(g[2] == k for g in j["get"]) for k in ("plates", "moves", "shelves", "asset")}
        print(f"  {j['i']:3d}  cells {j['what']}  fetches " + ", ".join(f"{v} parts of the {k}" for k, v in kinds.items() if v))


def send(a):
    """The coordinator's step: nothing else in here writes to the host."""
    doc = json.loads(PLAN.read_text(encoding="utf-8"))
    sh("git", "add", PLAN)
    r = sh("git", "commit", "-m", f"Film, encoded: {doc['id']}\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>")
    print((r.stdout or r.stderr).strip().splitlines()[0])
    r = sh("git", "push", "origin", f"HEAD:{BRANCH}")
    print((r.stderr or r.stdout).strip().splitlines()[-1])
    if r.returncode:
        sys.exit(1)


def run_of(i):
    sha = sh("git", "log", "--all", "--format=%H", "-1", "--grep", f"^Film, encoded: {i}$").stdout.strip()
    r = json.loads(sh("gh", "run", "list", "--repo", REPO, "--commit", sha, "--json", "databaseId").stdout or "[]") if sha else []
    if not r:
        sys.exit(f"{i}: no run of that name")
    return r[0]["databaseId"]


def get(a):
    """What is finished of a run, home."""
    import encode

    run, to = run_of(a.id), SHELVES / a.id
    q = sh("gh", "api", "--paginate", f"repos/{REPO}/actions/runs/{run}/artifacts?per_page=100", "--jq", ".artifacts[] | select(.expired | not) | .name")
    new = [n for n in q.stdout.split() if not (to / n / "from.json").exists()]

    def one(n):
        tmp = SHELVES / "tmp" / n
        shutil.rmtree(tmp, ignore_errors=True)
        if sh("gh", "run", "download", run, "--repo", REPO, "-n", n, "-D", tmp).returncode:
            return False
        (tmp / "from.json").write_text(json.dumps([run, n]))
        shutil.rmtree(to / n, ignore_errors=True)
        (to / n).parent.mkdir(parents=True, exist_ok=True)
        tmp.replace(to / n)
        return True

    with ThreadPoolExecutor(3) as pool:
        fine = list(pool.map(one, new))
    st = json.loads(sh("gh", "run", "view", run, "--repo", REPO, "--json", "status,conclusion").stdout or "{}")
    print(f"{a.id}: {sum(fine)} new, {len(new) - sum(fine)} not fetched; the run: {st.get('status')} {st.get('conclusion') or ''}")
    done = finished()
    print(f"finished cells at home: {encode.ranges(sorted(done)) or 'none'}")


# ---- on the machine ---------------------------------------------------------------------------


def matrix(a):
    doc = json.loads(PLAN.read_text(encoding="utf-8"))
    print("matrix=" + json.dumps({"include": [{"i": j["i"], "what": j["what"]} for j in doc["jobs"]]}))
    print("id=" + doc["id"])
    print("machines=" + str(doc["machines"]))


def job(a):
    """Fetches what the job needs, makes its cells, and leaves them in ./shelf (nothing but them)."""
    import encode

    doc = json.loads(PLAN.read_text(encoding="utf-8"))
    j = next(j for j in doc["jobs"] if j["i"] == a.i)
    t0 = time.time()
    said = lambda s: print(f"{time.time() - t0:5.0f} s  {s}", flush=True)
    room = Path(a.room)
    got, plates, moves, shelves = room / "got", room / "plates", room / "moves", room / "shelves"
    for d in (got, plates, moves, shelves):
        d.mkdir(parents=True, exist_ok=True)

    def fetch(q):
        run, part, kind = q
        to = shelves / part if kind == "shelves" else got / f"{run}-{part}"
        for k in range(5):
            shutil.rmtree(to, ignore_errors=True)
            if kind == "asset":
                r = sh("gh", "release", "download", run, "--repo", os.environ.get("GITHUB_REPOSITORY", REPO), "-p", part, "-D", to)
                if not r.returncode:
                    shutil.unpack_archive(to / part, to)
                    break
                time.sleep(5 * (k + 1))
                continue
            r = sh("gh", "run", "download", run, "--repo", os.environ.get("GITHUB_REPOSITORY", REPO), "-n", part, "-D", to)
            if not r.returncode:
                break
            time.sleep(5 * (k + 1))
        else:
            return f"{part} of run {run}: {r.stderr.strip()[-300:]}"
        if kind != "shelves":
            # (Only what this job needs stays on its disk.)
            for f in [f for f in to.rglob("*") if f.is_file()]:
                if f.name.split(".")[0] not in need:
                    f.unlink()
        return None

    need = {name(p) for p in range(j["first"], j["last"] + 1)} if "first" in j else set()
    drawn = lambda n: [f for f in got.rglob(f"{n}.jxl") if encode.mark(f) == j["marks"].get(n)]
    with ThreadPoolExecutor(3) as pool:
        lost = [x for x in pool.map(fetch, j["get"]) if x]
        if any(not drawn(n) for n in need) and j.get("also"):
            said("not every picture is the one at home: the other runs that drew them")
            lost += [x for x in pool.map(fetch, j["also"]) if x]
    old = time.time() - 3600
    for n in sorted(need):
        there, mine = list(got.rglob(f"{n}.jxl")), drawn(n)
        if not mine:
            lost.append(f"{n}: " + ("another drawing of it than the one at home" if there else "not in any of the parts"))
            continue
        for f, to in ((mine[0], plates / f"{n}.jxl"), (mine[0].with_name(f"{n}.z.png"), plates / f"{n}.z.png")):
            f.replace(to)
            os.utime(to, (old, old))
    # Its moves from the newest run that has them, and from no other.
    for n, (part, mark) in j.get("moves", {}).items():
        f = next((f for d in got.glob(f"*-{part}") for f in d.rglob(f"{n}.m.png")), None)
        if not f:
            lost.append(f"{n}: no moves of it in {part}")
        elif encode.mark(f) != mark:
            lost.append(f"{n}: the moves in {part} are not those at home (is MOVES newest first, and were they brought home?)")
        else:
            f.replace(moves / f.name)
    shutil.rmtree(got, ignore_errors=True)
    if lost:
        sys.exit("not everything is here:\n  " + "\n  ".join(lost[:40]))
    said(f"{len(need)} pictures are here")
    meta = room / "meta.json"
    meta.write_text(json.dumps({"map": doc["map"]}))
    cmd = [sys.executable, "-B", HERE / "encode.py", "--frames", f"plates:{plates}", "--before", WAY / 60, "--meta", meta, "--work", a.shelf, "--out", room / "site", "--make", j["what"], *doc["args"]]
    if j["what"] == "tape":
        cmd += ["--shelves", shelves]
    else:
        cmd += ["--moves", moves, "--develop", Path(a.studio) / "tools" / "develop.py", "--threads", a.threads]
    r = subprocess.run([str(x) for x in cmd])
    # Only what has to go home (and that is finished, should it have gone wrong on the way: not its masters, a hundred megabytes each).
    for f in Path(a.shelf).iterdir() if Path(a.shelf).is_dir() else []:
        if f.is_file() and not re.fullmatch(r"tape-\w+-\d+\.mp4", f.name) or f.is_dir() and j["what"] == "tape":
            shutil.rmtree(f) if f.is_dir() else f.unlink()
    if r.returncode:
        sys.exit(r.returncode)
    size = sum(f.stat().st_size for f in Path(a.shelf).rglob("*") if f.is_file())
    said(f"finished: {size / 1e6:.1f} MB for the shelf")


def main():
    argv, more = sys.argv[1:], []
    if "--" in argv:
        argv, more = argv[: argv.index("--")], argv[argv.index("--") + 1 :]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="do", required=True)
    q = s.add_parser("plan")
    q.add_argument("id")
    q.add_argument("--cells")
    q.add_argument("--per", type=int, default=2, help="cells a job")
    q.add_argument("--machines", type=int, default=18)
    q.add_argument("--tape", action="store_true")
    s.add_parser("send")
    q = s.add_parser("get")
    q.add_argument("id")
    q = s.add_parser("home")
    q.add_argument("release")
    q.add_argument("asset")
    q.add_argument("first", type=int)
    q.add_argument("last", type=int)
    s.add_parser("matrix")
    q = s.add_parser("job")
    q.add_argument("i", type=int)
    q.add_argument("--room", default="room", help="where what is fetched lies")
    q.add_argument("--shelf", default="shelf", help="where the finished cells go")
    q.add_argument("--studio", default="studio", help="the studio's checkout (tools/develop.py)")
    q.add_argument("--threads", default="4", help="plates developed at once")
    a = p.parse_args(argv)
    a.more = more
    {"plan": plan, "send": send, "get": get, "home": home, "matrix": matrix, "job": job}[a.do](a)


if __name__ == "__main__":
    main()
