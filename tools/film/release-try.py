"""
release-try.py: publishing (release.py), tried on this machine: right, and with everything that can be wrong with it.

  python tools/film/release-try.py <folder with a finished film.json> [<folder to work in>]

It packs that film into the working folder (default: a new one among the temporary files; as much room as the film takes
twice), takes it apart again as the deploy would, and harms it in every way it can think of. Nothing goes out: `gh` is a
stand-in that hands over files of this machine. A list that is already in the repository (files.json) is put back at the end.
"""

import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
import release as R

film = Path(sys.argv[1])
work = Path(sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(prefix="release-"))
OUT, PACKS = work / "out" / "story", work / "packs"
kept = R.LIST.read_bytes() if R.LIST.exists() else None
real = subprocess.run
R.time.sleep = lambda s: None
bad = 0


def clean():
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(film / "door", OUT / "door")


def go(name, want, f):
    global bad
    said = io.StringIO()
    try:
        with contextlib.redirect_stdout(said):
            f()
        end = "done"
    except SystemExit as e:
        end = str(e.code)
    good = (end == "done") == (want is None) and (want is None or want in end)
    bad += not good
    print("PASS" if good else "FAIL", f"{name}: {end if end != 'done' else said.getvalue().strip().splitlines()[-1]}")


@contextlib.contextmanager
def harmed(f, change):
    was = f.read_bytes()
    change(f, was)
    yield
    f.write_bytes(was)


def gone(f, was):
    f.unlink()


def rewritten(how):
    # (A file may be one of several names of the same bytes on the disk: never write into it.)
    def change(f, was):
        f.unlink()
        f.write_bytes(how(was))

    return change


try:
    go("packed", None, lambda: R.pack(film, PACKS, []))
    clean()
    go("fetched from a folder", None, lambda: R.fetch(OUT, PACKS))
    go("looked at again", None, lambda: R.check(OUT))
    go("once more over it", None, lambda: R.fetch(OUT, PACKS))
    (OUT / "film" / "stray.bin").write_bytes(b"x")
    go("a file too many", "too many", lambda: R.fetch(OUT, PACKS))
    (OUT / "film" / "stray.bin").unlink()

    one = next(p for p in sorted(PACKS.glob("*.tar")) if "rest" in p.name)
    with harmed(one, gone):
        go("a pack that isn't there", "is not there", lambda: R.fetch(OUT, PACKS))
    with harmed(one, rewritten(lambda b: b[: len(b) // 2] + bytes([b[len(b) // 2] ^ 1]) + b[len(b) // 2 + 1 :])):
        go("one wrong bit", "damaged", lambda: R.fetch(OUT, PACKS))
    with harmed(one, rewritten(lambda b: b[:-70000])):
        go("a pack cut short", "should have", lambda: R.fetch(OUT, PACKS))
    with harmed(OUT / "door" / "1920.avif", rewritten(lambda b: b[:-1])):
        go("another still behind the start screen", "not this film's", lambda: R.fetch(OUT, PACKS))
    with harmed(next((OUT / "film").glob("rest-*")), rewritten(lambda b: b[:-1] + bytes([b[-1] ^ 1]))):
        go("a file harmed afterwards", "not what the list says", lambda: R.check(OUT))
    with harmed(R.LIST, gone):
        go("no list at all", "never packed", lambda: R.fetch(OUT, PACKS))
    with harmed(R.LIST, rewritten(lambda b: b[: len(b) // 2])):
        go("half a list", "can't be read", lambda: R.fetch(OUT, PACKS))

    # A site that has grown: the film goes without one of its versions, or two, and stays whole without them.
    def streams():
        return [s["name"] for s in json.loads((OUT / "film.json").read_text(encoding="utf-8"))["streams"]]

    room, every = R.ROOM, [s["name"] for s in json.loads((film / "film.json").read_text(encoding="utf-8"))["streams"]]
    spare = [s for s in R.SPARE if s in every and len(every) > 1]
    for n in range(1, len(spare) + 1):
        clean()
        left, _ = R.without(R.listed(), spare[:n - 1])
        R.ROOM = left["bytes"] + sum(f.stat().st_size for f in (OUT / "door").iterdir()) - 1
        go(f"no room for all of it: without {', '.join(spare[:n])}", None, lambda: R.fetch(OUT, PACKS))
        good = streams() == [s for s in every if s not in spare[:n]]
        bad += not good
        print("PASS" if good else "FAIL", f"   its film.json names {', '.join(streams())}")
        go("   looked at again", None, lambda: R.check(OUT))
    R.ROOM = room

    # Through `gh`: one that hands out the files of the folder, one that stumbles, one that knows of no such release.
    calls = []
    mood = "well"

    def gh(args, **k):
        calls.append(args)
        assert args[:3] == ["gh", "release", "download"]
        name, to = args[args.index("--pattern") + 1], Path(args[args.index("--dir") + 1])
        if mood == "gone" or (mood == "stumbles" and len(calls) % 3):
            return subprocess.CompletedProcess(args, 1, "", "release not found" if mood == "gone" else "error connecting to api.github.com")
        shutil.copyfile(PACKS / name, to / name)
        return subprocess.CompletedProcess(args, 0, "", "")

    R.subprocess.run = gh
    clean()
    go("from the release", None, lambda: R.fetch(OUT, None))
    clean()
    mood = "stumbles"
    go("a line that stumbles", None, lambda: R.fetch(OUT, None))
    clean()
    mood = "gone"
    go("no such release", "doesn't give", lambda: R.fetch(OUT, None))
finally:
    R.subprocess.run = real
    R.LIST.write_bytes(kept) if kept is not None else R.LIST.unlink(missing_ok=True)
    if len(sys.argv) < 3:
        shutil.rmtree(work, ignore_errors=True)
print("all is well" if not bad else f"{bad} FAILED")
sys.exit(1 if bad else 0)
