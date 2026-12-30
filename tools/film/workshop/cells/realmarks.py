"""Are the host's own files byte for byte those at home? One part of the moves and one of the plates, really fetched.
python -B cells/realmarks.py"""
import shutil, sys, json, time
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import farm, encode
F, room = farm.FINAL, Path("C:/Nerodyn/story-film/player/cells/real")
def fetch(run, part):
    to = room / f"{run}-{part}"
    shutil.rmtree(to, ignore_errors=True)
    t = time.time()
    r = farm.sh("gh", "run", "download", run, "--repo", farm.REPO, "-n", part, "-D", to)
    print(part, "of", run, "fetched" if not r.returncode else r.stderr[-300:], f"{time.time() - t:.0f} s")
    return to
last = farm.length() - 1
p = int(sys.argv[1]) if len(sys.argv) > 1 else 1024
run, part = farm.moved(p, last)
d = fetch(run, part)
fs = sorted(d.rglob("*.m.png"))
same = [encode.mark(f) == encode.mark(F / "moves" / f.name) for f in fs if (F / "moves" / f.name).exists()]
print(f"moves: {len(fs)} files, {sum(same)} the same as at home, {len(same) - sum(same)} not; {farm.name(p)} in it: {any(f.name.startswith(farm.name(p)) for f in fs)}")
where = farm.runs()
run, part = where[farm.name(p)][0]
d = fetch(run, part)
fs = sorted(d.rglob("*.jxl")) + sorted(d.rglob("*.z.png"))
same = {f.name: encode.mark(f) == encode.mark(F / "plates" / f.name) for f in fs if (F / "plates" / f.name).exists()}
print(f"plates: {len(fs)} files, {sum(same.values())} the same as at home, {len(same) - sum(same.values())} not; names", [f.name for f in fs][:6])
shutil.rmtree(room, ignore_errors=True)
