"""
release.py: THE FILM'S FILES, FROM A RELEASE OF THIS REPOSITORY INTO THE SITE.

They are too many megabytes for the repository itself (every clone and every worktree would carry them from then on). So
they lie in a release of it, in a few packs, and the repository holds the list of them with their sums
(tools/film/files.json). The deploy fetches the packs, looks at every single file and puts them into the site; if one is
missing or not what the list says, it fails, and the site that is up stays up. Nothing but Python's own library.

  python tools/film/release.py pack <folder with film.json> <folder for the packs> [--without hevc-1440,...]
      The packs, and the list. Then, by hand (docs/STORY.md): make the release, commit the list and the start screen's stills.

  python tools/film/release.py fetch out/story [--from <folder with the packs>]
      What the deploy runs after the build. (Without --from: `gh`, with GH_TOKEN, from the release the list names.)

  python tools/film/release.py check <folder with film.json>
      Is it the film of the list, whole and unharmed?
"""

import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

LIST = Path(__file__).with_name("files.json")
# What the page shows before any script has run: these lie in the repository, beside the page (public/story/door/).
OWN = "door/"
# GitHub: a file of a release is at most 2 GB, a site at most 1 GB.
MOST = 1.9e9
SITE = 1e9
# The site grows, the film doesn't: where both together would come too near to that, the film goes without one of its
# versions rather than hold the whole site up. Those in question, the one that is missed least first: for cards that
# take nothing newer (they get the light one), for very large windows (they get 1080), and the lighter of the light ones.
SPARE = ("h264", "hevc-1440", "av1-720")
ROOM = 0.98 * SITE


def stop(why):
    sys.exit(f"release.py: {why}")


def named(doc):
    """Every file a film.json names, and the pack it goes into."""
    out = {}
    for s in doc["streams"]:
        out.update({c[0]: s["name"] for c in s["chunks"]})
    for s in (doc.get("door") or {}).get("streams", []):
        out.update({c[0]: "rest" for c in s["chunks"]})
    out.update({f: "rest" for f in doc["posters"]["sheets"]})
    out.update({i[1]: "rest" for k in ("rest", "lamps") for i in (doc.get(k) or {}).get("items", [])})
    # (A still comes in two sizes: sharp.ts.)
    out.update({i[4]: "rest" for i in (doc.get("rest") or {}).get("items", []) if len(i) > 4})
    out.update({p[0]: "tape" for p in (doc.get("tape") or {}).get("pieces", [])})
    if doc.get("camera"):
        out[doc["camera"]["file"]] = "rest"
    return out


def tally(f):
    """Its size and its sum."""
    h, n = hashlib.sha256(), 0
    with open(f, "rb") as r:
        while b := r.read(1 << 20):
            h.update(b)
            n += len(b)
    return n, h.hexdigest()


def mb(n):
    return f"{n / 1e6:.1f} MB"


def pack(folder, to, without):
    folder, to = Path(folder), Path(to)
    try:
        doc = json.loads((folder / "film.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        stop(f"{folder / 'film.json'}: {e}")
    known = {s["name"] for s in doc["streams"]}
    if set(without) - known:
        stop(f"--without {','.join(without)}: this film has {', '.join(sorted(known))}")
    if doc.get("drafts"):
        stop(f"this film still has stand-ins in it ({len(doc['drafts'])} stretches): not one to publish")
    if without:
        doc["streams"] = [s for s in doc["streams"] if s["name"] not in without]
        if doc.get("door"):
            doc["door"]["streams"] = [s for s in doc["door"]["streams"] if s["name"] not in without]
        if not doc["streams"]:
            stop("nothing is left of it")
    where = named(doc)
    gone = [f for f in where if not (folder / f).is_file()]
    if gone:
        stop(f"{len(gone)} of the files film.json names are not there: {', '.join(gone[:5])} ...")
    own = sorted(f"{OWN}{f.name}" for f in (folder / OWN).glob("*") if f.is_file())
    if not own:
        stop(f"{folder / OWN} is empty: the start screen's stills belong to the film")
    more = [f.name for f in (folder / "film").iterdir() if f"film/{f.name}" not in where]
    if more:
        print(f"left out: {len(more)} files film.json doesn't name ({', '.join(more[:3])} ...)")

    to.mkdir(parents=True, exist_ok=True)
    tag = f"film-{doc['id']}" + "".join(f"-no-{w}" for w in without)
    if old := sorted(to.glob("film-*.tar")):
        stop(f"{to} has packs in it already ({old[0].name} ...): another folder, or clear it")
    packs, files = [], []
    # (film.json comes with the rest, written as it is published.)
    text = json.dumps(doc, separators=(",", ":")).encode()
    groups = [s["name"] for s in doc["streams"]] + ["tape", "rest"]
    for g in groups:
        mine = sorted(f for f, w in where.items() if w == g)
        if g == "rest":
            mine.append("film.json")
        if not mine:
            continue
        p = to / f"{tag}-{g}.tar"
        with tarfile.open(p, "w", format=tarfile.USTAR_FORMAT) as t:
            for f in mine:
                # (No times and no names of who made them: the same film gives the same pack.)
                i = tarfile.TarInfo(f)
                if f == "film.json":
                    i.size, h = len(text), hashlib.sha256(text).hexdigest()
                    t.addfile(i, io.BytesIO(text))
                else:
                    i.size, h = tally(folder / f)
                    with open(folder / f, "rb") as r:
                        t.addfile(i, r)
                files.append([f, i.size, h, len(packs)])
        n, h = tally(p)
        if n > MOST:
            stop(f"{p.name} is {mb(n)}: more than a release takes in one file")
        packs.append([p.name, n, h])
        print(f"  {p.name}: {len(mine)} files, {mb(n)}")
    stills = [[f, *tally(folder / f)] for f in own]
    all_ = sum(f[1] for f in files)
    if all_ > 0.9 * SITE:
        print(f"WARNING: {mb(all_)}, and a site on GitHub Pages may have 1 GB in all")
    rows = lambda v: "[\n" + ",\n".join("  " + json.dumps(x) for x in v) + "\n ]"
    LIST.write_text(f'{{\n "v": 1,\n "film": {json.dumps(doc["id"])},\n "tag": {json.dumps(tag)},\n "bytes": {all_},\n "packs": {rows(packs)},\n "own": {rows(stills)},\n "files": {rows(files)}\n}}\n', encoding="utf-8", newline="\n")
    print(f"{len(files)} files, {mb(all_)}, in {len(packs)} packs; the list: {LIST}")
    print(f"now: gh release create {tag} {to.as_posix()}/{tag}-*.tar --prerelease --title \"The film {doc['id']}\" --notes \"The story film's files. The deploy fetches them (tools/film/release.py).\"")
    print(f"and commit {LIST.name} together with the stills of public/story/{OWN}")


def listed():
    try:
        d = json.loads(LIST.read_text(encoding="utf-8"))
        assert d["v"] == 1 and d["tag"] and d["packs"] and d["files"] and d["own"]
        return d
    except FileNotFoundError:
        stop(f"there is no {LIST.name}: the film was never packed, so there is nothing to publish the story with")
    except (ValueError, KeyError, AssertionError) as e:
        stop(f"{LIST.name} can't be read ({e!r})")


def safe(to, name):
    """Where a file goes: inside, and nowhere else."""
    f = (to / name).resolve()
    if to.resolve() not in f.parents or "\\" in name or ".." in name.split("/"):
        stop(f"a file named {name}")
    return f


def bring(tag, name, to, tries=4):
    """One pack of the release."""
    for k in range(tries):
        (to / name).unlink(missing_ok=True)
        try:
            r = subprocess.run(["gh", "release", "download", tag, "--pattern", name, "--dir", str(to)], capture_output=True, text=True, timeout=300)
            if r.returncode == 0 and (to / name).is_file():
                return to / name
            why = (r.stderr.strip() or "nothing came").splitlines()[-1]
        except subprocess.TimeoutExpired:
            why = "not here after five minutes"
        print(f"  {name}: {why}" + (", once more" if k + 1 < tries else ""), flush=True)
        if k + 1 < tries:
            time.sleep(5 * 3**k)
    stop(f"the release {tag} doesn't give {name}: nothing is published")


def spared(d, site):
    """Which versions of the film there is no room for, beside a site of so many bytes."""
    out, all_ = [], site + d["bytes"]
    for s in SPARE:
        k = next((k for k, p in enumerate(d["packs"]) if p[0] == f"{d['tag']}-{s}.tar"), None)
        if all_ > ROOM and k is not None:
            out.append(s)
            all_ -= sum(f[1] for f in d["files"] if f[3] == k)
    return out


def without(d, out):
    """The list, without the packs of these versions."""
    gone = {k for k, p in enumerate(d["packs"]) if p[0] in {f"{d['tag']}-{s}.tar" for s in out}}
    files = [f for f in d["files"] if f[3] not in gone]
    return {**d, "files": files, "bytes": sum(f[1] for f in files)}, gone


def fetch(to, source):
    to, d, t0 = Path(to), listed(), time.time()
    if not to.is_dir():
        stop(f"{to} is not there: build the site first")
    site = sum(f.stat().st_size for f in to.parent.rglob("*") if f.is_file() and to / "film" not in f.parents and f != to / "film.json")
    out = spared(d, site)
    d, gone = without(d, out)
    if out:
        print(f"::warning::The site alone has {mb(site)}. With all of the film it would have more than GitHub Pages takes, so the film goes without {', '.join(out)} (release.py SPARE; docs/STORY.md, Publishing it)")
    # The stills behind the start screen come with the site: are they this film's?
    for f, n, h in d["own"]:
        if not (to / f).is_file() or tally(to / f) != (n, h):
            stop(f"{f} is not this film's (commit public/story/{f} together with the list)")
    want = {}
    for f, n, h, k in d["files"]:
        want.setdefault(k, {})[f] = (n, h)
    temp = Path(tempfile.mkdtemp(prefix="film-"))
    try:
        for k, (name, size, sum_) in enumerate(d["packs"]):
            if k in gone:
                continue
            p = Path(source) / name if source else bring(d["tag"], name, temp)
            if not p.is_file():
                stop(f"{p} is not there")
            if tally(p) != (size, sum_):
                stop(f"{name} is not what the list says: {mb(p.stat().st_size)}, and it should have {mb(size)}" if p.stat().st_size != size else f"{name} is damaged (another sum)")
            left = dict(want.get(k, {}))
            with tarfile.open(p, "r:") as t:
                for i in t:
                    if not i.isreg() or i.name not in left:
                        stop(f"{name} has something in it that isn't in the list: {i.name}")
                    n, h = left.pop(i.name)
                    dst = safe(to, i.name)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    with t.extractfile(i) as r, open(dst, "wb") as w:
                        shutil.copyfileobj(r, w, 1 << 20)
                    if tally(dst) != (n, h):
                        stop(f"{i.name} is damaged (another sum)")
            if left:
                stop(f"{name}: {len(left)} files are missing, {next(iter(left))} ...")
            print(f"  {name}: {len(want.get(k, {}))} files, {mb(size)}", flush=True)
            if not source:
                p.unlink()
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    if out:
        f = to / "film.json"
        doc = json.loads(f.read_text(encoding="utf-8"))
        doc["streams"] = [s for s in doc["streams"] if s["name"] not in out]
        f.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8", newline="\n")
    check(to, d)
    all_ = sum(f.stat().st_size for f in to.parent.rglob("*") if f.is_file())
    print(f"the film {d['film']} is in {to}: {len(d['files'])} files, {mb(d['bytes'])}, all as listed, in {time.time() - t0:.0f} s; the whole site has {mb(all_)}")
    if all_ > SITE:
        stop("more than the 1 GB that GitHub Pages allows for a site")


def check(folder, d=None):
    """Everything there, and nothing that doesn't belong there; and film.json names just these."""
    folder, quiet = Path(folder), d is not None
    d = d or listed()
    if not quiet:
        # (As it was fetched: perhaps without some of its versions. Then its film.json is not the one of the list.)
        has = {s["name"] for s in json.loads((folder / "film.json").read_text(encoding="utf-8"))["streams"]}
        d, gone = without(d, out := [s for s in SPARE if s not in has])
        if gone:
            print(f"(without {', '.join(out)})")
            d["files"] = [f for f in d["files"] if f[0] != "film.json"]
    names = {f[0] for f in d["files"]} | {"film.json"}
    if not quiet:
        for f, n, h, *_ in [*d["files"], *d["own"]]:
            if not (folder / f).is_file():
                stop(f"{f} is not there")
            if tally(folder / f) != (n, h):
                stop(f"{f} is not what the list says")
    here = {f"film/{f.name}" for f in (folder / "film").iterdir()} | {"film.json"}
    if here - names:
        stop(f"{len(here - names)} files too many in {folder / 'film'}: {sorted(here - names)[0]} ...")
    says = set(named(json.loads((folder / "film.json").read_text(encoding="utf-8")))) | {"film.json"}
    if says != names:
        stop(f"film.json and the list don't name the same files: {sorted(says ^ names)[:3]}")
    if not quiet:
        print(f"the film {d['film']}: {len(names)} files, {mb(d['bytes'])}, all as listed")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    q = p.add_subparsers(dest="do", required=True)
    a = q.add_parser("pack")
    a.add_argument("folder")
    a.add_argument("to")
    a.add_argument("--without", default="")
    b = q.add_parser("fetch")
    b.add_argument("to")
    b.add_argument("--from", dest="source")
    c = q.add_parser("check")
    c.add_argument("folder")
    o = p.parse_args()
    if o.do == "pack":
        pack(o.folder, o.to, [x for x in o.without.split(",") if x])
    elif o.do == "fetch":
        fetch(o.to, o.source)
    else:
        check(o.folder)


if __name__ == "__main__":
    main()
