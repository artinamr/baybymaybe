"""tools/film/farm.py without the host: which run each picture's moves come from, and a job's fetching with pretended downloads.
python -B cells/farmtry.py"""
import json, os, random, shutil, subprocess, sys, types
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import farm, encode

last = 9600
# ---- the list, newest first
v1 = farm.MOVES[-1]
new = {"run": 7, "name": "v2", "of": [[2628, 3492], [1116, 1644], [6816, 9600], [4728, 5256]], "parts": 17}
more = {"run": 9, "name": "v3", "of": [[7836, 8592]], "parts": 5, "first": 20}
farm.MOVES[:] = [more, new, v1]
todo = {}
for m in reversed(farm.MOVES):
    names = [p for a, b in m["of"] for p in range(a, b)]
    for i in range(m["parts"]):
        for p in names[i * len(names) // m["parts"] : (i + 1) * len(names) // m["parts"]]:
            todo[p] = (m["run"], f"{m['name']}-{m.get('first', 0) + i}")
bad = [p for p in range(-240, 9601) if farm.moved(p, last) != todo[min(p, 9599)]]
print("moves from the run that has them, newest first:", "right for all" if not bad else f"WRONG for {len(bad)}: {bad[:5]}")
farm.MOVES[:] = [new]
try:
    farm.moved(5000, last), farm.moved(100, last)
    print("NOT LOUD where nothing covers a picture")
except SystemExit as e:
    print("loud:", e)

# ---- a job: 40 real pictures, one of them drawn twice, moves from two runs
farm.MOVES[:] = [{"run": 7, "name": "v2", "of": [[1030, 1041]], "parts": 2}, v1]
room = Path("C:/Nerodyn/story-film/player/cells/farmtry")
shutil.rmtree(room, ignore_errors=True)
host = room / "host"
F = farm.FINAL
pics = list(range(1021, 1059))
where = {}
def put(run, part, files):
    d = host / f"{run}-{part}"
    d.mkdir(parents=True, exist_ok=True)
    for src, n in files:
        shutil.copyfile(src, d / n)
for i, p in enumerate(pics):
    n = farm.name(p)
    part = f"F0-{i // 10}"
    put(1, part, [(F / f"plates/{n}.jxl", f"{n}.jxl"), (F / f"plates/{n}.z.png", f"{n}.z.png")])
    where[n] = [(1, part)]
# (1025: a newer run's part lies first, but it isn't the one at home.)
n = "01025"
put(2, "F9-0", [(F / "plates/01026.jxl", f"{n}.jxl"), (F / "plates/01026.z.png", f"{n}.z.png")])
where[n] = [(2, "F9-0"), (1, "F0-0")]
for p in pics:
    run, part = farm.moved(p, last)
    n = farm.name(p)
    put(run, part, [(F / f"moves/{n}.m.png", f"{n}.m.png")])
    put(52499938889, "v1-5", [(F / "moves/00100.m.png", f"{n}.m.png")] if run == 7 else [])   # (an older run's, worked out differently)
farm.runs = lambda: where
farm.pictures = lambda cell, last, reach=3: pics
farm.PLAN = room / "encode.json"
farm.finished = lambda: {}
a = types.SimpleNamespace(id="E00", cells="13", per=2, machines=3, more=["--quick"], tape=False)
farm.plan(a)
doc = json.loads(farm.PLAN.read_text())
j = doc["jobs"][0]
print("  fetches", j["get"], "| if need be", j["also"])

was = farm.sh
def sh(*a, **k):
    if a[:3] == ("gh", "run", "download"):
        run, part, to = a[3], a[a.index("-n") + 1], Path(a[a.index("-D") + 1])
        src = host / f"{run}-{part}"
        if src.is_dir():
            shutil.copytree(src, to)
            return types.SimpleNamespace(returncode=0, stderr="")
        return types.SimpleNamespace(returncode=1, stderr="no such artifact")
    return was(*a, **k)
farm.sh = sh
farm.time.sleep = lambda s: None
farm.subprocess = types.SimpleNamespace(run=lambda cmd: print("  then:", " ".join(cmd)[:400]) or types.SimpleNamespace(returncode=0))
def job(name):
    shelf = room / name / "shelf"
    shelf.mkdir(parents=True, exist_ok=True)
    try:
        farm.job(types.SimpleNamespace(i=0, room=str(room / name), shelf=str(shelf), studio="STUDIO", threads=2))
        got = room / name
        right = all(encode.mark(got / f"plates/{farm.name(p)}.jxl") == encode.mark(F / f"plates/{farm.name(p)}.jxl") and encode.mark(got / f"moves/{farm.name(p)}.m.png") == encode.mark(F / f"moves/{farm.name(p)}.m.png") for p in pics)
        print(name, "- every picture and its moves are those at home:", right)
    except SystemExit as e:
        print(name, "- stopped:", str(e).replace("\n", " | ")[:300])
job("a")
# the newest run of the moves lacks one; and one of them is another than the one at home
(host / "7-v2-0" / "01031.m.png").unlink()
shutil.copyfile(F / "moves/00100.m.png", host / "7-v2-1" / "01038.m.png")
job("b")
shutil.rmtree(room, ignore_errors=True)
